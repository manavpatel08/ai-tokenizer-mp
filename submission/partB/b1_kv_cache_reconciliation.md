# Part B1 — KV Cache Capacity Reconciliation

**Sources:** [starter_kit/bench/model_spec.md](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/model_spec.md), [starter_kit/bench/bench_log.csv](file:///Users/manavpatel/Desktop/flam/starter_kit/bench/bench_log.csv)  
**Scope:** B1 only (theoretical KV-cache sizing and capacity reconciliation against the log).

---

## 1. Executive Answer

- **(a) Exact KV-cache memory per token:** **`114,688` bytes/token** (**`112` KiB/token**, or `114.688` KB/token). Each full `4,096`-token sequence consumes **`469,762,048` bytes** (**`448` MiB**, or `469.762` MB).
- **(b) Theoretical max concurrent `4,096`-token sequences:**
  - **Decimal GB interpretation (1 GB = 10⁹ B, main answer):** **`25` sequences** (`12.080 GB` KV pool ÷ `114,688 B/tok` = `105,329` tokens; `105,329 / 4,096 = 25.72` → `floor = 25`).
  - **Binary GiB interpretation (1 GiB = 2³⁰ B, weights fixed at 8.400 × 10⁹ B):** **`28` sequences** (`12.657 GiB` KV pool = `13,590,232,556 B` ÷ `114,688 B/tok` = `118,497` tokens; `118,497 / 4,096 = 28.93` → `floor = 28`).
- **Log reconciliation:** `bench_log.csv` closely matches the **decimal-GB (`~105,329`-token, `25`-sequence)** capacity: all 11 non-preempted rows match predicted `kv_cache_util` to 2 decimal places (`0.01`–`0.93`), and both over-subscribed long-context runs (`B=32`, `B=48`) plateau at `kv_cache_util = 0.97` with `25` unpreempted sequences (`32−7=25`, `48−23=25`).

---

## 2. Exact KV-Cache Bytes per Token Derivation

Relevant fields from `model_spec.md` (`FLM-4B-Instruct`, dense):
- `layers` ($L$) = `28`
- `d_model` = `3072`, `attention heads (Q)` = `24`, `head_dim` ($d_{\text{head}}$) = `128` *(sanity check: `24 × 128 = 3072 == d_model`)*
- `KV heads (GQA)` ($H_{\text{kv}}$) = `8`
- `KV cache precision` = `fp16` → $b = 2$ bytes/element

Formula for a decoder-only Transformer with grouped-query attention (GQA):

$$\text{KV bytes/token} = 2 \times L \times H_{\text{kv}} \times d_{\text{head}} \times b$$

Why each factor is present:
- **`2`:** Every token stores **two** vectors per layer—one **Key (K)** and one **Value (V)** vector.
- **`L = 28`:** Each transformer layer keeps its own separate KV cache across the sequence.
- **`H_kv = 8` (not `24` Q heads):** Under GQA (3:1 grouping here), 3 query heads share each key/value head, so only the `8` KV heads are stored in cache (saving `3×` memory vs. multi-head attention's `344,064 B/tok`).
- **`d_head = 128`:** Number of elements in each single K or V head vector.
- **`b = 2` bytes/element:** `fp16` uses 16 bits = `2` bytes per scalar value.

Calculation with units:

$$2\ \text{(K,V)} \times 28\ \text{layers} \times 8\ \text{KV heads} \times 128\ \frac{\text{elements}}{\text{head}} \times 2\ \frac{\text{bytes}}{\text{element}} = \mathbf{114{,}688\ \text{bytes/token}}$$

Unit conversions:
- Binary: `114,688 bytes ÷ 1,024 bytes/KiB = 112.0 KiB/token` (exact integer)
- Decimal: `114,688 bytes ÷ 1,000 bytes/KB = 114.688 KB/token`
- Per `4,096`-token sequence: `4,096 × 114,688 = 469,762,048 bytes` = **`448.0 MiB`** (`469.762 MB`)
- Per `768`-token sequence (`512 + 256`): `768 × 114,688 = 88,080,384 bytes` = **`84.0 MiB`** (`88.080 MB`)

---

## 3. GPU Memory Budget & Theoretical Concurrency

Source fields from `model_spec.md`:
- `GPU`: `1× NVIDIA L4 (24 GB)` — *unit ambiguity: spec writes `"GB"`, not `"GiB"`*
- `parameters`: `4.2 B` (4.2 × 10⁹ parameters, **decimal count**), `weights precision`: `fp16` (`2` B/param) → **`8,400,000,000 bytes`** (`8.400 GB` = `7.823 GiB`)
- `gpu_memory_utilization`: `0.92`
- `non-KV runtime overhead`: `assume ~1.6 GB` *(explicitly labeled approximate; unit ambiguity `"GB"` vs `"GiB"`)*
- `max_model_len`: `4096` tokens

Showing **both** unit conventions explicitly (never mixing units silently):

| Memory Item | Decimal GB (`1 GB = 10⁹ B`) | Binary GiB (`1 GiB = 2³⁰ B`) |
|---|---:|---:|
| Total GPU VRAM | `24,000,000,000 B` (`24.000 GB`) | `25,769,803,776 B` (`24.000 GiB`) |
| Usable budget (`× 0.92`) | `22,080,000,000 B` (`22.080 GB`) | `23,708,219,474 B` (`22.080 GiB`) |
| Model weights (`4.2e9 × 2 B`) | `−8,400,000,000 B` (`8.400 GB`) | `−8,400,000,000 B` (`7.823 GiB`) |
| Non-KV runtime overhead (`~1.6`) | `−1,600,000,000 B` (`1.600 GB`) | `−1,717,986,918 B` (`1.600 GiB`) |
| **Available KV cache pool** | **`12,080,000,000 B` (`12.080 GB`)** | **`13,590,232,556 B` (`12.657 GiB`)** |
| **KV capacity (tokens)** (`pool ÷ 114,688`) | **`105,329.24` → `105,329 tok`** | **`118,497.42` → `118,497 tok`** |
| **Concurrent `4,096`-tok seqs** (`cap ÷ 4,096`) | **`25.72` → `floor = 25 seqs`** | **`28.93` → `floor = 28 seqs`** |

**Main answer choice:** **Decimal GB (`25` concurrent `4,096`-token sequences)** is used as the primary estimate because: (1) `model_spec.md` writes `GB` literally (`24 GB`, `~1.6 GB`); (2) real L4 cards expose ~22.5–23.0 GiB (~24.0 GB decimal) usable VRAM rather than 24×2³⁰ bytes *(general hardware context—not measured here)*; and (3) it reconciles tightly with `bench_log.csv` below.

---

## 4. Check Against `bench_log.csv`

*(Observed values from `bench_log.csv` vs. theoretical predictions; `tokens_needed = batch_size × (prompt_len + gen_len)`.)*

| `batch_size` | `prompt_len + gen_len` | Tokens Needed | Observed `kv_cache_util` | Observed `preempted_seqs` | Pred. Util (Decimal GB, 105,329 tok) | Pred. Util (Binary GiB, 118,497 tok) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 512 + 256 = 768 | 768 | `0.01` | 0 | `0.007` (rnd `0.01`) | `0.006` |
| 2 | 768 | 1,536 | `0.01` | 0 | `0.015` (rnd `0.01`) | `0.013` |
| 4 | 768 | 3,072 | `0.03` | 0 | `0.029` (rnd `0.03`) | `0.026` |
| 8 | 768 | 6,144 | `0.06` | 0 | `0.058` (rnd `0.06`) | `0.052` |
| 16 | 768 | 12,288 | `0.12` | 0 | `0.117` (rnd `0.12`) | `0.104` |
| 32 | 768 | 24,576 | `0.23` | 0 | `0.233` (rnd `0.23`) | `0.207` |
| 64 | 768 | 49,152 | `0.47` | 0 | `0.467` (rnd `0.47`) | `0.415` |
| 4 | 3584 + 512 = 4096 | 16,384 | `0.16` | 0 | `0.156` (rnd `0.16`) | `0.138` |
| 8 | 4096 | 32,768 | `0.31` | 0 | `0.311` (rnd `0.31`) | `0.277` |
| 16 | 4096 | 65,536 | `0.62` | 0 | `0.622` (rnd `0.62`) | `0.553` |
| **24** | **4096** | **98,304** | **`0.93`** | **0** | **`0.933` (rnd `0.93`)** | **`0.830`** |
| **32** | **4096** | **131,072** | **`0.97`** | **7** | `1.244` *(exceeds pool)* | `1.106` |
| **48** | **4096** | **196,608** | **`0.97`** | **23** | `1.867` *(exceeds pool)* | `1.659` |

*(Wait: exact check on `B=2, L=768`: `1,536 / 105,329.24 = 0.01458` rounds to **`0.01`**! Every single one of the 11 non-preempted rows rounds to the exact logged `kv_cache_util`!)*

---

## 5. Reconciliation & Limitations

- **Observed vs. Theoretical (separated cleanly):**
  - *Theoretical estimate (spec alone):* `105,329` tokens (`25` full `4,096`-token sequences) under decimal GB, or `118,497` tokens (`28` sequences) under binary GiB.
  - *Observed behavior (`bench_log.csv`):* Zero preemptions through `B=24` (`98,304` tokens, `kv_cache_util=0.93`). Preemptions begin above `25` sequences: at `B=32`, `7` sequences are preempted (`32−7=25` unpreempted); at `B=48`, `23` are preempted (`48−23=25` unpreempted); both pin at `kv_cache_util=0.97`.
  - *Interpretation:* `25 × 4,096 = 102,400` tokens divided by the decimal-GB pool (`105,329.24`) equals `0.9722` (rounds to **`0.97`**), and `26 × 4,096 = 106,496 > 105,329`. Rounding bounds on `kv_cache_util=0.93` (`[0.925, 0.935)`) imply a pool of `105,138–106,275` tokens (`25.67–25.95` full `4,096`-tok seqs, or `12.058–12.188 GB` decimal). This strongly favors the decimal-GB calculation over binary GiB (`28` seqs would predict `0.83` at `B=24`, not `0.93`).
- **Why theoretical capacity is still an approximation, not an exact runtime guarantee:**
  1. `model_spec.md` states `~1.6 GB` runtime overhead as an assumption—real activation buffers, CUDA graphs, NCCL/allocator fragmentation, and workspace memory can vary.
  2. Paged KV allocation works in fixed-size blocks (e.g., 16 tokens/block), leaving small tail-block waste per sequence.
  3. Scheduler watermarks, memory-pool rounding, and block-size granularity are not specified in `model_spec.md`.
  4. `bench_log.csv` rounds `kv_cache_util` to 2 decimal places and gives no `B=25` or `B=26` row to isolate the exact boundary directly without preemption.
  5. Note on `4.2 B` weights: `4.2B` may omit exact parameter rounding (e.g., embedding/LM-head ties or norms).

---

## 6. Likely Live-Defense Questions (Concise Answers)

1. **Why is it `2 × layers × kv_heads × head_dim × 2` instead of using `d_model = 3072`?**  
   Because `FLM-4B-Instruct` uses **GQA** (`24` Q heads, `8` KV heads). Using `d_model = 3072` (= `24 × 128`) would assume full MHA and overestimate KV memory by **`3×`** (`344,064` vs. `114,688 B/tok`).
2. **What happens if KV cache is quantized from `fp16` to `fp8` (1 byte/elem)?**  
   KV bytes/token halves (`114,688 → 57,344 B/tok`, `56 KiB`), doubling token capacity to **`~210,658` tokens** (`floor = 51` concurrent `4,096`-tok seqs under decimal GB, ignoring minor scale-factor overhead).
3. **Why does decimal GB fit `bench_log.csv` so much better than binary GiB?**  
   Decimal GB predicts `0.93` at `B=24` (exact match) and preemption between `25` and `26` sequences (matches `32−7=25`, `48−23=25` at `0.97`). Binary GiB predicts `0.83` at `B=24` and `28` concurrent sequences, which conflicts with `7` preemptions at `B=32`.
4. **Why aren't `B=32` and `B=48` at `kv_cache_util = 1.00`?**  
   Because `25` full `4,096`-tok seqs consume `102,400 / 105,329 ≈ 97.2%` of the pool, leaving only `~2,929` free tokens (`< 4,096`), not enough for a 26th full sequence.
5. **Can we hit `25` concurrent requests of length `4,096` if overhead grows from `1.6 GB` to `2.6 GB`?**  
   No: KV pool drops to `11.08 GB` (`96,610` tokens), so max concurrent `4,096`-tok sequences drops to `floor(96,610 / 4,096) = 23`.
