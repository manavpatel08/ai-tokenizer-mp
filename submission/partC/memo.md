# Part C — Decision Memo: Casual Tone (6 Indic Languages)

**To:** Product & Eng. Leadership | **From:** AI Audit | **Launch Review:** Week 3  
**Constraints:** 1× A100-80GB (2 wks) · 1 reviewer (HI+KN only, 10 h/wk) · \$0 external API · `hi, kn, ta, te, bn, mr`

## Recommendation: Staged **(c) Prompt-Engineering First** (+ HI/KN LoRA Fallback)

Ship **(c) prompt engineering** across all 6 languages (`hi, kn` validated; `ta, te, bn, mr` flagged **beta/unvalidated**). Defer full 6-language **(a) SFT** and any **(b) ≤1B rewriter** until native reviewers cover all 6 languages. **Human review (`20 h`, Wks 1–2), not GPU compute (`336 raw h`), is the binding bottleneck.**

| Dimension | (a) SFT on Synthetic Pairs | (b) ≤1B Inference Rewriter | **(c) Prompt Engineering (Rec.)** |
|---|---|---|---|
| **Effort & timeline** | Gen + filter + train + eval (`1.5–2 wks`) | Rewrite pairs + train + 2-stage (`2+ wks`) | **Low: `1–2 d` pilot, `2 wks` eval** |
| **Data / GPU / serve** | `9k–18k` pairs; `4.2B: ~4–23h`, `14B: ~11–50h` | `9k–18k` pairs; **`+1.5–3.7 s` L4**, `+2.5–3.5 GB` | `0` train pairs/h; `~100–200` tok |
| **4-lang risk (`ta,te,bn,mr`)** | **High** (unreviewed register baked into weights) | **High** (meaning drift, double-call failure) | **Medium** (instant rollback; weights untouched) |
| **Evaluable by Wk 3?** | No (`2.2–3.3%` audited; `0%` of 4 langs) | No (same blind-4-lang & QA gap) | **Yes (HI+KN)**; auto checks only for 4 langs |

## A. Assumptions *(estimates, not measured benchmarks)*
- **Reviewer:** `2–3 min`/blind pair = **`20–30/h`**. Budget on **`20 h`** (Wks 1–2; Wk 3 `+10 h` sign-off).
- **Synthetic data (a/b):** `1.5k–3k/lang × 6` = `9k–18k` pairs (`~500` tok: `150` in + `350` gen), local A100 @ `1.5k–3k` tok/s (**\$0 API**); synthetic ≠ natural slang.
- **Compute:** Main model ≈ `4.2B` fp16/bf16 (Part B); A100 `312 TFLOPS` @ `35%` MFU (`109.2` eff.); `70%` usable (`~235 h`).
- **Rewriter (b):** `1B` fp16 = `2.0 GB` weights (`+0.5–1.5 GB` KV), serial on L4 (`300 GB/s`, `45–65%` eff., `150–250` tok).

## B. Back-of-the-Envelope Arithmetic
1. **Data volume (a/b):** `9,000–18,000` pairs (`4.5M–9.0M` total tok; `3.15M–6.30M` gen tok) → local gen: **`0.3–1.2` GPU-h** (excl. retries/filtering).
2. **SFT cost (a):** `C ≈ 6 × N × D × 2 epochs ÷ (109.2e12 × 3,600)` → `4.2B`: **`0.6–1.2` GPU-h** (`14B`: `1.9–3.9` GPU-h). With `5–10×` iteration/eval overhead on `(gen + train)`: **`4.2B: ~4–23` GPU-h**; **`14B: ~11–50` GPU-h** (±3× uncertainty from MFU, packing, LoRA vs. full SFT, Indic tokenization).
3. **Rewriter serve cost (b):** L4 decode floor `2.0 GB ÷ (300 GB/s × 0.45–0.65) =` **`10.3–14.8 ms/tok`** → **`+1.5–3.7 s` serial latency** for `150–250` tok (excl. prefill/queue; A100 `2 TB/s` @ 50% ≈ `+0.40 s` for `200` tok); **`+23.8%` FLOPs** vs. `4.2B` main model.
4. **Reviewer throughput (Wks 1–2):** `20 h × (20–30/h) =` **`400–600` pairs (`200–300`/lang, HI+KN only)** — only **`2.2%–3.3%`** of `18k` pairs (**`0%`** of `ta, te, bn, mr`). Option **(c)** budget: Day-1 (`80`) + iteration (`40`) + final (`240`) = **`360` pairs → `12.0–18.0 h`** (`2–8 h` spare).

## C. Success Metric *(Launch-Review Gate)*
- **Eval set:** `240` held-out blind A/B pairs (`120 HI + 120 KN`, randomized order, chat prompts).
- **Thresholds:** **`≥ 65%` casual-tone win rate** (non-tied; report win/tie/loss) in **both** HI and KN (if all `n=120` are non-tied: `SE ≈ 4.4%` at `p=0.65`, `95% CI [56.5%, 73.5%]`; `z=3.29` vs. `50%` using null `SE₀ = √(0.25/120) ≈ 4.6%` — ties reduce effective non-tied `n < 120/lang` and widen SE/CI); **`≥ 95%` meaning/fact preservation** in HI+KN; **`≤ 2 pp` drop** on automated format/script/length checks across all 6 languages.
- **Unreviewed gap:** `ta, te, bn, mr` receive **no** native-speaker validation; launch them as flagged beta until native QA exists.

## D. Kill Criterion & Deadline
**By end of Day 5 (Week 1),** after 2–3 prompt iterations: abandon expanding **(c)** if HI **or** KN hits **`< 55%` casual win rate** OR **`< 95%` meaning preservation** on cumulative Day-1 + iteration items (`n ≥ 60/lang`, `SE ≈ 6.5%`), or auto checks drop **`> 2 pp`** in any language. **Pivot:** use Week 2's A100 window for a **HI+KN-only LoRA SFT pilot** (do **not** SFT unreviewed `ta, te, bn, mr`).

## E. Day-1 Experiment
Test **2** casual-register system prompts (everyday spoken phrasing, avoid stiff textbook verbs, match user politeness) vs. baseline on **`40 HI + 40 KN`** realistic prompts (`80` blind pairs) locally on A100 (**`~5–10 min` GPU, \$0 API**). Reviewer scores all `80` (`2.7–4.0 h`) on *(1) more casual?* and *(2) meaning preserved?*. Eliminates the top risk immediately: whether the base model can already speak casually when steered by prompt.

**Deferred post-launch:** Full 6-language SFT and any `≤1B` rewriter (revisit after hiring `ta/te/bn/mr` reviewers + live feedback).
