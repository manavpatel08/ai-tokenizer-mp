# Part B2 — Long-Context (`prompt_len=3584`) Throughput Anomaly

**Sources:** [starter_kit/bench/model_spec.md](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/model_spec.md), [starter_kit/bench/bench_log.csv](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/bench_log.csv), [submission/partB/b1_kv_cache_reconciliation.md](file:///Users/manavpatel/Desktop/flam/submission/partB/b1_kv_cache_reconciliation.md)  
**Scope:** B2 only (identifying the prompt-3584 throughput anomaly, mechanism, and one quantitatively justified config change).

---

## 1. Executive Answer

- **Anomaly:** In the `prompt_len=3584, gen_len=512` sweep (`4,096` total tokens/sequence), `reported_tok_s` **peaks at `batch_size=24` (`1,607.4 tok/s`) and then *drops*** at higher batch sizes: **`1,384.0 tok/s` (`−13.9%`) at `batch_size=32`** and **`1,298.5 tok/s` (`−19.2%`) at `batch_size=48`**, directly contradicting naive "throughput scales with batch" expectations.
- **Mechanism:** From B1, the GPU's KV-cache pool (`~12.080 GB` decimal ≈ `105,329` tokens) holds at most **`25` concurrent `4,096`-token sequences** (`448 MiB` / `469.76 MB` each). Requesting `32` or `48` simultaneous sequences oversubscribes the KV pool by `1.24×` and `1.87×`, pinning `kv_cache_util` at **`0.97`** and triggering **`7` (`B=32`) and `23` (`B=48`) preemptions**—leaving exactly `25` unpreempted sequences in both cases.
- **Proposed change:** Cap maximum concurrent active sequences (**`max_num_seqs = 24`**, admission control/queuing instead of oversubscribing). At `B=24`, KV usage is `11.274 GB` (`0.93` util, `~7,025` tokens / `~0.806 GB` headroom) with `0` preemptions. Under steady continuous batching near the observed `B=24` rate, this eliminates preemption and predicts **`~+16.1%` throughput vs. `B=32`** (`1,384.0 → ~1,607.4 tok/s`, saving `~13.2 s`) and **`~+23.8%` vs. `B=48`** (`1,298.5 → ~1,607.4 tok/s`, saving `~29.1 s` — *matched even by two non-overlapping `B=24` waves*). These are **predictions**, not measured runs.

---

## 2. Long-Context Sweep Rows (`bench_log.csv`, `prompt_len=3584, gen_len=512`)

`total_tok_per_seq = prompt_len + gen_len = 4,096`. `total_tokens_processed = num_requests × 4,096` (all requests run to exact `gen_len`, no early stopping). `est_kv_GB = total_tokens_processed × 114,688 B/tok ÷ 10⁹`.

| `batch_size` | `num_requests` | Total Tokens (`N×4096`) | Est. KV Needed (GB, dec.) | `wall_clock_s` (Δ vs. prev) | `reported_tok_s` (Δ vs. prev) | `ttft_ms_p50` | `itl_ms_p50` | `e2e_ms_p95` | `preempted_seqs` | `kv_cache_util` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 4 | 16,384 | 1.88 | 28.98 (—) | 565.4 (—) | 483.2 | 51.33 | 32,673.3 | 0 | 0.16 |
| 8 | 8 | 32,768 | 3.76 | 36.30 (+25.3%) | 902.6 (+59.6%) | 519.0 | 62.26 | 39,982.9 | 0 | 0.31 |
| 16 | 16 | 65,536 | 7.52 | 49.97 (+37.7%) | 1,311.4 (+45.3%) | 498.3 | 77.20 | 54,602.1 | 0 | 0.62 |
| **24** | **24** | **98,304** | **11.27** | **61.16 (+22.4%)** | **1,607.4 (+22.6%)** | **500.5** | **96.07** | **69,221.3** | **0** | **0.93** |
| **32** | **32** | **131,072** | **15.03** | **94.71 (+54.9%)** | **1,384.0 (−13.9%)** | **636.9** | **101.79** | **97,465.7** | **7** | **0.97** |
| **48** | **48** | **196,608** | **22.55** | **151.41 (+59.9%)** | **1,298.5 (−19.2% vs. B=24)** | **955.4** | **100.00** | **105,427.5** | **23** | **0.97** |

*(Derived check: `N × 4,096 / wall_clock_s` equals `reported_tok_s` within `±0.1 tok/s` across all 6 rows.)*

### What Changes Above `batch_size = 24`
- **From `B=4 → 24` (healthy scaling regime):** `reported_tok_s` rises monotonically (`565.4 → 902.6 → 1,311.4 → 1,607.4 tok/s`), `ttft_ms_p50` stays flat (`483.2–519.0 ms`), `kv_cache_util` scales linearly (`0.16 → 0.31 → 0.62 → 0.93`), and `preempted_seqs = 0`.
- **From `B=24 → 32` (+33.3% work):** `wall_clock_s` jumps **`+54.9%`** (`61.16 → 94.71 s`), `reported_tok_s` **drops `−13.9%`**, `ttft_ms_p50` jumps **`+27.3%`** (`500.5 → 636.9 ms`), `e2e_ms_p95` jumps **`+40.8%`**, `preempted_seqs` flips `0 → 7`, and `kv_cache_util` pins at `0.97`.
- **From `B=24 → 48` (+100% work):** `wall_clock_s` jumps **`+147.6%`** (`61.16 → 151.41 s`), `reported_tok_s` **drops `−19.2%`**, `ttft_ms_p50` jumps **`+90.9%`** (`500.5 → 955.4 ms`), `e2e_ms_p95` jumps **`+52.3%`**, `itl_ms_p50` flattens near `100 ms` (`101.79` at `B=32`, `100.00` at `B=48`), `preempted_seqs` jumps to **`23`**, and `kv_cache_util` remains pinned at **`0.97`**.

---

## 3. Mechanism Explaining the Anomaly

1. **Hard KV-cache ceiling (from B1):** Available KV pool is `12.080 GB` (decimal) ≈ `105,329` tokens. Each `4,096`-token sequence needs `469.76 MB` (`448 MiB`). So max concurrent `4,096`-token sequences = `floor(105,329 / 4,096) = 25` (`102,400` tokens = `97.2%` utilization, leaving `~2,929` tokens—not enough for a 26th sequence).
2. **Oversubscription triggers preemption:** At `B=32` (`131,072` tokens needed, `15.032 GB`, **`1.24×` pool**) and `B=48` (`196,608` tokens needed, `22.549 GB`, **`1.87×` pool**), all sequences cannot keep their KV cache resident simultaneously. In both rows, `kv_cache_util` plateaus at `0.97`, and the exact number of *unpreempted* sequences is **`25`** (`32 − 7 = 25`, `48 − 23 = 25`).
3. **Why throughput falls instead of merely flattening:** If the extra requests simply waited cleanly in a queue at zero cost, throughput would plateau near `B=24`'s rate (`~1,607 tok/s`), not drop `13.9%–19.2%`. Preemption occurs when admitted sequences run out of free KV blocks mid-flight; the scheduler must evict/pause them (`preempted_seqs > 0`) and later pay overhead to resume/recompute or swap them back in, wasting GPU time without producing net completed tokens. Simultaneously, `itl_ms_p50` flattens around `~100 ms` (consistent with the active batch being clamped near the ~25-sequence memory ceiling), while `ttft_ms_p50` and `e2e_ms_p95` surge because evicted/delayed sequences wait longer to finish.

**Correlation vs. confirmed causation:** The benchmark CSV *establishes strong correlation* between crossing `25` sequences, `kv_cache_util` pinning at `0.97`, `preempted_seqs` rising (`0 → 7 → 23`), and `reported_tok_s` dropping (`1,607.4 → 1,384.0 → 1,298.5`). Combined with B1's exact KV-memory calculation, KV-cache exhaustion/preemption is the most plausible mechanism. However, `model_spec.md` and `bench_log.csv` do **not** record the serving engine name, preemption policy (recompute vs. CPU-RAM swap), KV block size, or scheduler queue metrics—so the exact internal cost breakdown (how much loss came from recompute vs. swapping vs. scheduling bubbles) cannot be confirmed from these files alone.

---

## 4. Proposed Configuration / Deployment Change

### Recommendation: Cap `max_num_seqs = 24` (admission control / queue excess requests)

Restrict the scheduler to at most **`24` active concurrent sequences** for this `max_model_len = 4096` deployment (holding extra arriving requests in a FIFO queue *before* allocating KV blocks, rather than admitting them and preempting mid-flight).

- **Why `24` (and not `25`):**
  - `B=24` uses `24 × 4,096 = 98,304` tokens = **`11.274 GB`** (`0.9333` of `12.080 GB` KV pool, exact match to logged `kv_cache_util = 0.93`), leaving **`~7,025` tokens (`~0.806 GB`)** of safety headroom for block-tail waste and runtime variance.
  - `B=25` uses `102,400` tokens (`11.744 GB`, `0.9722`), leaving only `~2,929` tokens (`~0.336 GB`) headroom—tighter margin before preemption.
  - Zero accuracy/model-change risk (unlike KV quantization, which would require quality validation).

### Predicted Quantitative Effect *(estimates, NOT measured results)*

1. **Memory & preemption:**
   - Peak `kv_cache_util`: **`0.97 → ~0.93`** (`98,304 / 105,329.24 = 0.9333`).
   - `preempted_seqs`: **`7` (`B=32`) and `23` (`B=48`) → `0`**.
2. **Throughput & wall-clock time (assuming steady continuous batching sustains `B=24`'s observed `1,607.4 tok/s`):**
   - For `N=32` (`131,072` tokens):
     - Predicted wall clock: `131,072 ÷ 1,607.4 = 81.54 s` vs. observed `94.71 s` → **saves `~13.17 s` (`−13.9%` wall clock, `+16.1%` throughput)**.
   - For `N=48` (`196,608` tokens):
     - Predicted wall clock: `196,608 ÷ 1,607.4 = 122.31 s` vs. observed `151.41 s` → **saves `~29.10 s` (`−19.2%` wall clock, `+23.8%` throughput)**.
3. **Conservative non-overlapping wave check (zero continuous batching, using logged single-wave times):**
   - `N=48` as two separate `B=24` waves: `61.16 + 61.16 = 122.32 s` (**`1,607.3 tok/s`**) — **still `29.09 s` faster (`+23.8%`) than observed `B=48` (`151.41 s`)!**
   - `N=32` as `wave(24) + wave(8)`: `61.16 + 36.30 = 97.46 s` (`1,344.9 tok/s`) — slightly *slower* than observed `B=32` (`94.71 s`), because a non-overlapping trailing wave of `8` runs at only `902.6 tok/s`. Under continuous batching (admitting queued requests as slots open), that small-wave penalty largely disappears, and real mixed traffic avoids synchronized 48-request bursts.

*(Alternative worth testing later if higher concurrency >24 is required: `fp8` KV cache halves KV memory to `57,344 B/tok`, lifting capacity from `25 → 51` concurrent `4,096`-tok seqs, but requires kernel/hardware validation and output-quality checks.)*

---

## 5. Limitations & Assumptions

- Predictions reuse `B=24`'s observed `1,607.4 tok/s` assuming identical `3,584/512` workload and negligible queue/scheduler overhead; **not** measured on the GPU.
- `bench_log.csv` has simultaneous burst arrivals and uniform lengths; real traffic has staggered arrivals and variable sequence lengths, so `max_num_seqs = 24` should still be paired with a **token-budget cap** (e.g., max total KV tokens/blocks) if short-context traffic mixes with long-context traffic (`B=64` at `768` tok uses only `kv_cache_util = 0.47`!).
- The files do not disclose the serving framework, exact preemption mode (recompute vs. swap), block size, or `ttft`/`e2e` breakdown of queued vs. active requests (capping `max_num_seqs` trades preemption waste for explicit **queue wait time**, so queued requests still see higher TTFT during bursts).

---

## 6. Likely Live-Defense Questions (Concise Answers)

1. **Why cap at `24` globally if short-context (`512/256`) ran fine at `B=64`?**  
   Good catch: a global `max_num_seqs = 24` would needlessly throttle short-context traffic (`B=64, L=768` uses only `0.47` KV util). In production, gate on **available KV blocks / token budget** (or separate long-context queue/tier) rather than capping short requests to `24`.
2. **Wait—does capping at `24` hurt `ttft_ms_p50` for the 25th–48th requests during a burst?**  
   Yes, queued requests wait for slots instead of entering prefill immediately—but they were already delayed at `B=48` (`ttft_ms_p50` jumped `500.5 → 955.4 ms`, `e2e_ms_p95` hit `105.4 s`). Queuing avoids wasting GPU work on eviction/recomputation.
3. **Why didn't `itl_ms_p50` jump dramatically from `B=32` (`101.79 ms`) to `B=48` (`100.00 ms`)?**  
   Because the KV pool caps active decoding sequences near `25` in both runs (`32−7=25`, `48−23=25`), so the per-step active decode batch stopped growing.
4. **Can you prove from this CSV alone that recompute caused the drop rather than CPU swap?**  
   No—the CSV only reports `preempted_seqs` and `kv_cache_util`, not swap traffic or recomputed-token counters. We confirm correlation with KV exhaustion, not the engine's internal eviction implementation.
