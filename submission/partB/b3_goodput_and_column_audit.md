# Part B3 — Misread Column & Honest Goodput Audit

**Sources:** [starter_kit/REPORT_v0.md](file:///Users/manavpatel/Desktop/flam/starter_kit/REPORT_v0.md) (§2), [starter_kit/bench/bench_log.csv](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/bench_log.csv), [starter_kit/bench/model_spec.md](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/model_spec.md), [b1_kv_cache_reconciliation.md](file:///Users/manavpatel/Desktop/flam/submission/partB/b1_kv_cache_reconciliation.md), [b2_long_context_anomaly.md](file:///Users/manavpatel/Desktop/flam/submission/partB/b2_long_context_anomaly.md)  
**Scope:** B3 only.

---

## 1. The Exact Misread Column & Actual Definition

- **Column misread:** **`reported_tok_s`** in `bench_log.csv`.
- **What `model_spec.md` says:** Only *"the harness's built-in throughput counter"* — it does **not** specify whether prompt tokens are included.
- **What `reported_tok_s` actually measures (verified across all 13 rows within `±0.19 tok/s`):**

$$\text{reported\_tok\_s} = \frac{\text{num\_requests} \times (\text{prompt\_len} + \text{gen\_len})}{\text{wall\_clock\_s}}$$

It counts **total processed tokens per second (prefill + decode combined)**, **not** output-only generated tokens per second (goodput).

- **Why reading it as output-generation throughput is wrong:** Prefill processes all prompt tokens in parallel (compute-bound, high FLOP efficiency), whereas decode generates one output token per step sequentially (memory-bandwidth-bound, slow). Mixing both into one numerator rewards runs with larger prompt shares (`prompt_len / (prompt_len + gen_len)`), even when the user receives **fewer** generated tokens per second.

---

## 2. How Both `REPORT_v0.md` §2 Conclusions Break Down

1. **Claim 1 — *"At batch 16, long prompts hit 1311 tok/s vs only 883 tok/s for short prompts. Longer prompts clearly give better GPU utilization."***
   - Calculation behind the claim: `reported_tok_s` at `B=16, P=3584, G=512` is `16 × 4,096 / 49.97 = 1,311.5` (logged `1,311.4 tok/s`), vs. `B=16, P=512, G=256` at `16 × 768 / 13.91 = 883.4` (logged `883.2 tok/s`) — making long prompts look **`1.48×` (`+48.5%`) faster**.
   - What actually changed: **prefill share jumped from `66.7%`** (`512/768`) **to `87.5%`** (`3,584/4,096`). Measured by **honest output goodput**, long prompts at `B=16` drop from **`294.46 tok/s` → `163.94 tok/s` (`0.56×`, `−44.3%`)**! Longer prompts look faster *only* because the counter is dominated by bulk parallel prefill.

2. **Claim 2 — *"Assume ~1600 tok/s per L4 (best observed) and scale linearly with batch size, so batch 48 should give us ~3200 tok/s."***
   - Calculation behind the claim: Took `B=24, P=3584` **`reported_tok_s = 1,607.4`** (`≈1,600`), ignored short-context `B=64` (`reported_tok_s = 2,267.3 tok/s`, output goodput `755.72 tok/s`!), and doubled linearly (`2 × 1,600 = 3,200 tok/s`).
   - Why it fails twice:
     1. **Wrong metric:** `1,607.4 tok/s` is **`87.5%` prefill** (`1,406.5 tok/s`) and only **`12.5%` decode output** (`200.9 tok/s`).
     2. **Broken linear-scaling assumption:** As shown in B1–B2, the `12.080 GB` KV pool holds at most `25` concurrent `4,096`-token sequences. At `B=48`, `23` sequences are preempted and **`reported_tok_s` actually drops to `1,298.5 tok/s`** (`2.46×` below `3,200`; `3,200` overestimates total tok/s by **`+146.4%`**). Honest `B=48` output goodput is **`162.31 tok/s`** — **`3,200` overestimates output goodput by `19.7×`**.

---

## 3. Honest Goodput of the Batch-24 Long-Prompt Row (Two Independent Methods)

Target row: `batch_size = 24`, `prompt_len = 3584`, `gen_len = 512`, `num_requests = 24`, `wall_clock_s = 61.16`, `reported_tok_s = 1607.4`.

### Method 1 — Directly from raw benchmark fields

$$\text{goodput}_{\text{M1}} = \frac{\text{batch\_size} \times \text{gen\_len}}{\text{wall\_clock\_s}} = \frac{24 \times 512}{61.16} = \frac{12{,}288}{61.16} = \mathbf{200.9156\ \text{tok/s}} \approx \mathbf{200.9\ \text{tok/s}}$$

### Method 2 — Removing prompt-token contribution from `reported_tok_s`

Each request processes `3,584 + 512 = 4,096` tokens, of which output tokens are `512 / 4,096 = 0.125` (`12.5%`) and prompt tokens are `3,584 / 4,096 = 0.875` (`87.5%`).

- Prompt (prefill) share: `1,607.4 × (3,584 / 4,096) = 1,406.475 tok/s`
- Subtracting prefill (equivalently multiplying by output fraction `512 / 4,096`):

$$\text{goodput}_{\text{M2}} = 1{,}607.4 - 1{,}406.475 = 1{,}607.4 \times \frac{512}{4{,}096} = \mathbf{200.9250\ \text{tok/s}} \approx \mathbf{200.9\ \text{tok/s}}$$

### Cross-Check
- Method 1: **`200.9156 tok/s`** (`200.9 tok/s`)
- Method 2: **`200.9250 tok/s`** (`200.9 tok/s`)
- Difference: **`+0.0094 tok/s` (`+0.0047%`)** — exact match to 1 decimal place; the tiny residual comes solely from `reported_tok_s` being rounded to 1dp and `wall_clock_s` to 2dp.

*(Clarifying note: steady-state decode rate `batch_size / (itl_ms_p50 / 1000) = 24 / 0.09607 = 249.8 tok/s` excludes prefill and per-run overhead; end-to-end output goodput including prefill is `200.9 tok/s`.)*

---

## 4. Corrected Comparison of Relevant `bench_log.csv` Rows

| `batch_size` | `prompt_len` / `gen_len` | `wall_clock_s` | `reported_tok_s` (total) | Calc. Total (`N(P+G)/W`) | Prefill Share | Honest Goodput (`NG/W`) | `reported × G/(P+G)` | `preempted_seqs` | `kv_cache_util` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 512 / 256 | 13.91 | 883.2 | 883.39 | 66.7% | **294.46** | 294.40 | 0 | 0.12 |
| 32 | 512 / 256 | 16.50 | 1,489.6 | 1,489.45 | 66.7% | **496.48** | 496.53 | 0 | 0.23 |
| 64 | 512 / 256 | 21.68 | **2,267.3** | 2,267.16 | 66.7% | **755.72** | 755.77 | 0 | 0.47 |
| 4 | 3584 / 512 | 28.98 | 565.4 | 565.36 | 87.5% | **70.67** | 70.67 | 0 | 0.16 |
| 8 | 3584 / 512 | 36.30 | 902.6 | 902.70 | 87.5% | **112.84** | 112.83 | 0 | 0.31 |
| 16 | 3584 / 512 | 49.97 | 1,311.4 | 1,311.51 | 87.5% | **163.94** | 163.93 | 0 | 0.62 |
| **24** | **3584 / 512** | **61.16** | **1,607.4** | **1,607.33** | **87.5%** | **200.92** | **200.93** | **0** | **0.93** |
| 32 | 3584 / 512 | 94.71 | 1,384.0 | 1,383.93 | 87.5% | **172.99** | 173.00 | 7 | 0.97 |
| 48 | 3584 / 512 | 151.41 | 1,298.5 | 1,298.51 | 87.5% | **162.31** | 162.31 | 23 | 0.97 |

*(Short-context `B=1–8` follow the same formula exactly: `B=1: 70.2 / 23.40`, `B=2: 132.3 / 44.10`, `B=4: 261.0 / 87.00`, `B=8: 495.4 / 165.16` tok/s. Notice also why linear batch scaling fails even before preemption: short-context `B=16 → 64` is `4×` batch size but only `2.57×` throughput.)*

---

## 5. Replacement Paragraph for `REPORT_v0.md` Section 2

> **Serving throughput (corrected):** `reported_tok_s` in `bench_log.csv` measures **total tokens/s (prefill + decode)**, not output-generation goodput. Comparing `batch_size=16` across prompt lengths, long prompts (`3584/512`, `87.5%` prefill) show higher *total* throughput (`1,311.4` vs. `883.2 tok/s`) solely because of bulk parallel prefill—their honest **output-token goodput** is **`44.3%` lower** (`163.9` vs. `294.5` output tok/s). Do **not** encourage clients to pack longer prompts for throughput. At `prompt_len=3584, gen_len=512`, honest output goodput peaks at **`batch_size=24` (`200.9` output tok/s; `1,607.4` total tok/s; `0` preemptions; `kv_cache_util=0.93`)** and **cannot** scale linearly to `~3,200 tok/s` at `batch_size=48`: the L4's `25`-sequence KV pool forces `23` preemptions at `B=48`, dropping throughput to **`1,298.5` total tok/s (`162.3` output tok/s)**. For capacity planning on `FLM-4B-Instruct` per L4, plan separately by workload shape (e.g., **`~200.9` output tok/s** at `3584/512` capped near `24` active sequences; **`~755.7` output tok/s** observed at `512/256, B=64` with `0.47` KV util).

---

## 6. Assumptions & Rounding Limitations

- **Uniform workload assumption:** `model_spec.md` states all requests in a row are identical with exact `prompt_len` and `gen_len` and no early stopping—making `N × (P + G)` and `N × G` exact here. Real production logs with variable lengths must sum actual prompt and generated tokens separately.
- **No harness source code:** The exact implementation of `reported_tok_s` is inferred from exact agreement (`±0.19 tok/s`) with `num_requests × (prompt_len + gen_len) / wall_clock_s` across all 13 rows, not read from benchmark-harness source code.
- **Rounding precision:** `wall_clock_s` is rounded to 2dp and `reported_tok_s` to 1dp, explaining the `0.009 tok/s` (`0.0047%`) gap between Method 1 and Method 2 and the `±0.19 tok/s` residuals across the 13 rows.
- **End-to-end vs. steady-state decode:** Goodput (`200.9 tok/s`) divides by total wall-clock time (including prefill); it is not directly comparable to `batch_size / itl_ms_p50`.
