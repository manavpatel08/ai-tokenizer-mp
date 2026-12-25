# Part B3 — Misread Column & Honest Goodput

**Sources:** [REPORT_v0.md](file:///Users/manavpatel/Desktop/flam/starter_kit/REPORT_v0.md) (§2) · [bench_log.csv](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/bench_log.csv) · [model_spec.md](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/model_spec.md)

## Which Column Was Misread

Both incorrect claims in `REPORT_v0.md` §2 come from misreading **`reported_tok_s`**. `model_spec.md` only calls it *"the harness's built-in throughput counter"*, but checking all 13 rows of `bench_log.csv` (within `±0.19 tok/s` rounding) shows it actually measures **total tokens—prompt AND generated combined**:

$$\text{reported\_tok\_s} = \frac{\text{num\_requests} \times (\text{prompt\_len} + \text{gen\_len})}{\text{wall\_clock\_s}}$$

That mixes two very different workloads: **prefill** (reading the prompt in parallel, which is fast) and **decode** (generating output tokens one by one, which is slow). Treating it as output-generation speed makes prompt-heavy runs look artificially fast.

---

## Honest Output Goodput for Batch 24 (`prompt_len=3584`, `gen_len=512`, `wall_clock_s=61.16`)

**Two independent derivations:**

1. **Directly from raw columns:**
   $$\frac{24 \times 512}{61.16} = \frac{12{,}288}{61.16} = \mathbf{200.92\ \text{tok/s}} \approx \mathbf{200.9\ \text{output tok/s}}$$

2. **Removing prompt tokens from `reported_tok_s` (`1,607.4`):**  
   Each request is `3,584 + 512 = 4,096` tokens, so output tokens are `512 / 4,096 = 12.5%` (and prompt tokens are `87.5%`, or `1,406.5 tok/s`).
   $$1{,}607.4 \times \frac{512}{4{,}096} = 1{,}607.4 - 1{,}406.475 = \mathbf{200.93\ \text{tok/s}} \approx \mathbf{200.9\ \text{output tok/s}}$$

Both methods agree to **`0.01 tok/s`** (`0.005%`), differing only because the CSV rounds `wall_clock_s` to 2 decimals and `reported_tok_s` to 1 decimal.

---

## Why Both `REPORT_v0.md` §2 Conclusions Are Wrong

| `batch_size` | `prompt / gen` | Prefill Share | `reported_tok_s` (total) | Honest Output Goodput (`NG/W`) | `preempted_seqs` |
|---:|---:|---:|---:|---:|---:|
| 16 | `512 / 256` | 66.7% | 883.2 | **294.46** | 0 |
| 64 | `512 / 256` | 66.7% | 2,267.3 | **755.72** | 0 |
| 16 | `3584 / 512` | 87.5% | 1,311.4 | **163.94** | 0 |
| **24** | `3584 / 512` | 87.5% | **1,607.4** | **200.92** | 0 |
| 32 | `3584 / 512` | 87.5% | 1,384.0 | **172.99** | 7 |
| **48** | `3584 / 512` | 87.5% | **1,298.5** | **162.31** | 23 |

1. **"Longer prompts give better throughput" (`B=16`):** `reported_tok_s` is `+48.5%` higher (`1,311.4` vs. `883.2`) only because prefill jumped from `66.7%` to `87.5%` of total tokens. Honest **output goodput actually drops `44.3%`** (`294.46 → 163.94 tok/s`).
2. **"Batch 48 will deliver ~3,200 tok/s":** This took `B=24`'s total throughput (`1,607.4`, 87.5% prefill) and doubled it—ignoring the `25`-sequence KV-cache limit (B1–B2). Actual `B=48` is **`1,298.5` total tok/s** (`2.46×` below `3,200`) and only **`162.31` output tok/s** (**`19.7×`** below `3,200`).

*(Note: because the harness source code is not included, the definition of `reported_tok_s` is verified empirically from exact numeric agreement across all 13 rows.)*

## What `REPORT_v0.md` Section 2 Should Have Said

> `reported_tok_s` counts **total tokens/s (prompt + generated)**, not generated output speed. At `batch_size=16`, long prompts (`3584/512`) appear faster in `reported_tok_s` (`1,311.4` vs. `883.2`) only because of bulk prefill—their actual output goodput is **`44.3%` lower** (`163.9` vs. `294.5 tok/s`). Do not ask clients to pack longer prompts for throughput. On one L4, `3584/512` output goodput peaks at **`batch_size=24` (`200.9` output tok/s; `1,607.4` total tok/s; `0` preemptions)** and drops to **`162.3` output tok/s (`1,298.5` total)** at `batch_size=48` due to KV-cache preemption. Plan capacity separately by workload shape (e.g., `~200.9` output tok/s at `3584/512, B=24` vs. `~755.7` output tok/s at `512/256, B=64`).
