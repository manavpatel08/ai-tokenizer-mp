# Part B1 — KV-Cache Capacity Reconciliation

**Sources:** [starter_kit/bench/model_spec.md](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/model_spec.md) · [starter_kit/bench/bench_log.csv](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/bench_log.csv)

## Executive Answer

- **(a) Exact KV-cache size per token:** **`114,688` bytes/token** (**`112` KiB/token**), or **`448` MiB** (`469.76 MB`) per full `4,096`-token sequence.
- **(b) Max concurrent `4,096`-token sequences:** **`25` sequences** using decimal GB (`12.080 GB` KV pool ÷ `114,688 B/tok` = `105,329` tokens → `floor(105,329 / 4,096) = 25`). *(Using binary GiB gives `28` sequences, which does not match the log as closely.)*

---

## What the KV Cache Is & Bytes per Token

During generation, the model saves each past token's attention **Key (K)** and **Value (V)** vectors so it does not recompute them at every new step. That saved memory is the **KV cache**.

From `model_spec.md` (`FLM-4B-Instruct`):
- `layers` = `28`
- `KV heads (GQA)` = `8` *(the model has `24` query heads, but grouped-query attention shares 3 query heads per KV head—so only the `8` KV heads are stored, saving 3× memory)*
- `head_dim` = `128` *(check: `24 × 128 = 3,072 = d_model`)*
- `KV cache precision` = `fp16` (`2` bytes per number)

$$\text{KV bytes/token} = 2\ (\text{K and V}) \times 28\ \text{layers} \times 8\ \text{KV heads} \times 128\ \text{elements} \times 2\ \text{bytes} = \mathbf{114{,}688\ \text{bytes/token}}$$

- `114,688 ÷ 1,024 = 112.0 KiB/token`
- One `4,096`-token sequence: `4,096 × 114,688 = 469,762,048 bytes` = **`448 MiB`** (`469.76 MB`)

---

## GPU Memory Budget & Sequence Capacity

From `model_spec.md`: `1× NVIDIA L4 (24 GB)`, `gpu_memory_utilization = 0.92`, `4.2B` parameters in `fp16` (`4.2 × 10⁹ × 2 = 8.4 GB`), `non-KV runtime overhead ≈ 1.6 GB`, `max_model_len = 4096`.

Because `"GB"` can mean decimal (`10⁹` B) or binary (`2³⁰` B, GiB), both are shown clearly:

| Memory Item | Decimal GB (`10⁹` B) — **Selected** | Binary GiB (`2³⁰` B) |
|---|---:|---:|
| Total VRAM | `24.000 GB` | `24.000 GiB` |
| Usable (`× 0.92`) | `22.080 GB` | `22.080 GiB` |
| Model weights (`4.2e9 × 2 B`) | `−8.400 GB` | `−7.823 GiB` |
| Non-KV overhead (assumed) | `−1.600 GB` | `−1.600 GiB` |
| **Available for KV cache** | **`12.080 GB`** | **`12.657 GiB`** |
| **Token capacity** (`pool ÷ 114,688`) | **`105,329` tokens** | **`118,497` tokens** |
| **Max `4,096`-token seqs** (`floor`) | **`25` seqs** (`25.72`) | **`28` seqs** (`28.93`) |

---

## Check Against `bench_log.csv`

Predicted KV utilization = `batch_size × (prompt_len + gen_len) ÷ 105,329` (decimal GB).

| `batch_size` | Total Seq Len (`P+G`) | Tokens Needed | Observed `kv_cache_util` | `preempted_seqs` | Predicted Util (Decimal GB) | Predicted Util (Binary GiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 16 | 768 | 12,288 | `0.12` | 0 | `0.12` (`0.117`) | `0.10` |
| 32 | 768 | 24,576 | `0.23` | 0 | `0.23` (`0.233`) | `0.21` |
| 64 | 768 | 49,152 | `0.47` | 0 | `0.47` (`0.467`) | `0.41` |
| 16 | 4,096 | 65,536 | `0.62` | 0 | `0.62` (`0.622`) | `0.55` |
| **24** | **4,096** | **98,304** | **`0.93`** | **0** | **`0.93` (`0.933`)** | **`0.83`** |
| **32** | **4,096** | **131,072** | **`0.97`** | **7** | *(exceeds pool)* | *(exceeds pool)* |
| **48** | **4,096** | **196,608** | **`0.97`** | **23** | *(exceeds pool)* | *(exceeds pool)* |

*(Across all **11** non-preempted rows in the CSV, including `B=1–8`, the decimal-GB estimate matches `kv_cache_util` exactly when rounded to 2 decimal places.)*

### Why This Matches (and Its Limits)
- **Matches well:** Zero preemptions happen through `B=24` (`0.93` util). At `B=32` (`32 − 7 = 25`) and `B=48` (`48 − 23 = 25`), exactly **`25`** sequences finish unpreempted and `kv_cache_util` stops at **`0.97`** (`25 × 4,096 ÷ 105,329 = 0.972`, leaving `~2,929` free tokens—not enough for a 26th sequence).
- **Still an estimate:** `~1.6 GB` overhead is assumed (not measured), block-allocation waste and scheduler thresholds are unspecified, `kv_cache_util` is rounded to 2 decimals, and no `B=25` or `B=26` row exists to test the exact edge directly.
