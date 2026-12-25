# Part B2 — Long-Context (`prompt_len=3584`) Throughput Anomaly

**Sources:** [model_spec.md](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/model_spec.md) · [bench_log.csv](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/bench_log.csv) · [b1_kv_cache_reconciliation.md](file:///Users/manavpatel/Desktop/flam/submission/partB/b1_kv_cache_reconciliation.md)

## Main Finding

You might expect larger batch sizes to always deliver higher throughput. In the long-context sweep (`prompt_len=3584`, `gen_len=512`, total `4,096` tokens/sequence), **`reported_tok_s` peaks at batch size 24 (`1,607.4 tok/s`) and then *drops*** at batch sizes 32 and 48.

| `batch_size` | Total Tokens (`N×4096`) | Est. KV Needed (GB) | `wall_clock_s` | `reported_tok_s` | `ttft_ms_p50` | `itl_ms_p50` | `e2e_ms_p95` | `preempted_seqs` | `kv_cache_util` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 32,768 | 3.76 | 36.30 | 902.6 | 519.0 | 62.26 | 39,982.9 | 0 | 0.31 |
| 16 | 65,536 | 7.52 | 49.97 | 1,311.4 | 498.3 | 77.20 | 54,602.1 | 0 | 0.62 |
| **24** | **98,304** | **11.27** | **61.16** | **1,607.4** | **500.5** | **96.07** | **69,221.3** | **0** | **0.93** |
| **32** | **131,072** | **15.03** | **94.71** | **1,384.0 (−13.9%)** | **636.9** | **101.79** | **97,465.7** | **7** | **0.97** |
| **48** | **196,608** | **22.55** | **151.41** | **1,298.5 (−19.2%)** | **955.4** | **100.00** | **105,427.5** | **23** | **0.97** |

*(Row `B=4`: `16,384` tok, `28.98 s`, `565.4 tok/s`, `0` preempted, `0.16` util.)*

## What Happens Past Batch Size 24

- **Batch 4 → 24:** Throughput climbs steadily (`565.4 → 1,607.4 tok/s`), time to first token (`ttft_ms_p50`) stays flat around `~500 ms`, and **`preempted_seqs = 0`**.
- **Batch 24 → 32:** Throughput **drops `13.9%`** (`1,607.4 → 1,384.0`), `kv_cache_util` pins at **`0.97`**, and **`7`** sequences are preempted.
- **Batch 24 → 48:** Throughput **drops `19.2%`** (`1,607.4 → 1,298.5`), `kv_cache_util` stays pinned at **`0.97`**, **`23`** sequences are preempted, `ttft_ms_p50` nearly doubles (`500.5 → 955.4 ms`), and p95 latency jumps past `105 s`.

## Why It Happens

From B1, the GPU's KV-cache pool (`~12.08 GB`, `~105,329` tokens) can hold at most **`25`** full `4,096`-token sequences at once. At batch 32 (`15.03 GB` needed) and batch 48 (`22.55 GB` needed), there is simply not enough memory for every request's KV cache. In both rows, exactly **`25`** sequences are *not* preempted (`32 − 7 = 25`, `48 − 23 = 25`), and median decode speed (`itl_ms_p50`) flattens near `~100 ms`.

When the scheduler has to pause or evict requests mid-run to free KV space (**preemption**), the GPU wastes time managing evictions and resuming work instead of making steady progress—causing throughput to *fall* instead of just leveling off.

**Important caveat (correlation vs. causation):** The log shows strong correlation between exceeding 25 sequences, `kv_cache_util` hitting `0.97`, preemptions rising, and throughput falling. Because the files do not identify the serving engine or whether preemption uses recomputation or CPU swapping, we cannot prove the exact internal overhead breakdown from the CSV alone.

## Recommended Change & Predicted Effect *(Estimate, Not Measured)*

**Cap active concurrent long-context requests at `max_num_seqs = 24`** (queue extra requests instead of letting them start and get preempted).

- **Why `24`:** `B=24` uses `11.27 GB` (`0.93` util, `~7,025` tokens of safety headroom) with **`0` preemptions** and no accuracy trade-off. *(For mixed short + long traffic, gate on available KV memory/blocks so short requests like `B=64, L=768` at `0.47` util are not slowed down.)*
- **Predicted effect** *(assuming queued requests run near `B=24`'s observed `1,607.4 tok/s`)*:
  - Preemptions drop from **`7` (`B=32`) and `23` (`B=48`) → `0`**; peak KV util drops from **`0.97 → ~0.93`**.
  - **For 32 requests (`131,072` tok):** predicted `~81.5 s` vs. observed `94.71 s` (**`~+16.1%` throughput**).
  - **For 48 requests (`196,608` tok):** predicted `~122.3 s` vs. observed `151.41 s` (**`~+23.8%` throughput** — matched even by running two separate `B=24` waves back to back: `2 × 61.16 = 122.32 s`).
  - *Trade-off:* Queued requests wait for a free slot instead of starting immediately, which trades preemption overhead for clean queue wait time.
