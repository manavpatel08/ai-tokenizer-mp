# Part C — Decision Memo: Casual Conversational Tone

**To:** Product & Engineering Leadership | **From:** AI Audit | **Launch Review:** Week 3  
**Constraints:** 1× A100-80GB (2 weeks) · 1 Hindi/Kannada reviewer (10 h/week) · \$0 external API · 6 languages (Hindi, Kannada, Tamil, Telugu, Bengali, Marathi)

## Recommendation: **(c) Prompt Engineering First**

Launch **(c) prompt engineering** for all six languages—validate Hindi and Kannada with our reviewer, flag Tamil, Telugu, Bengali, and Marathi as **beta (unreviewed)**, and defer full SFT/rewriter work until reviewers cover all six. **Reviewer time—not GPU compute—is the bottleneck.**

| Option | Trade-off | Bottom Line |
|---|---|---|
| **(a) SFT on synthetic pairs** | Needs synthetic data plus reliable human review to catch unnatural tone or accuracy drift. | Too risky across four unreviewed languages. |
| **(b) ≤1B rewriter model** | Adds a second model call per reply, increasing latency, memory, and fact-editing risk. | Same unreviewed data problem, plus serving overhead. |
| **(c) Prompt engineering (Rec.)** | Fastest to test, no training time or extra latency, instant rollback, weights untouched. | Best fit for a 3-week launch review. |

## 1. Assumptions
- **Reviewer pace:** ~2–3 min per blind comparison (**20–30 pairs/hour**), budgeted on **20 hours** in Weeks 1–2 (Week 3's 10 hours reserved for final sign-off).
- **Synthetic data (a/b):** Must be generated locally on our A100 with an open model (\$0 API), which may still sound formal.
- **Unreviewed languages:** Automated checks catch format or length issues, not naturalness in Tamil, Telugu, Bengali, or Marathi.

## 2. Back-of-the-Envelope Arithmetic
- **Reviewer capacity:** `20 h × 20–30 pairs/h` = **400–600 pairs** (**200–300/language**, Hindi and Kannada only).
- **Data volume (a/b):** **1,500–3,000/language × 6** = **9,000–18,000 pairs** — reviewer inspects only **~2%–3%** (**0%** of the other four).
- **Compute (a/b):** On one A100-80GB, generating those pairs takes ~**1 h** and one SFT run takes ~**1–2 h** (**~4–23 GPU-h** with retries/tuning for a ~4B model). A ≤1B rewriter adds ~**1.5–3.7 s** per reply on an L4-class GPU.
- **Eval budget (c):** Day-1 (**80**) + iteration (**40**) + final (**240**) = **360 pairs** (**12–18 reviewer-hours**).

## 3. Success Metric
On **240 held-out blind comparisons** (**120 Hindi + 120 Kannada**, side-by-side vs. baseline):
- **Tone:** **≥ 65% win rate** among non-tied pairs in *both* Hindi and Kannada (ties reported explicitly, since they reduce decisive pairs).
- **Quality & safety:** **≥ 95% meaning/fact preservation** in Hindi and Kannada, and **≤ 2 percentage-point drop** on automated format, script, and length checks across all six languages. *(Tamil, Telugu, Bengali, and Marathi have no native-speaker sign-off.)*

## 4. Kill Criterion and Deadline
**By end of Day 5 (Week 1)**, after 2–3 prompt iterations, **stop expanding (c)** if Hindi or Kannada scores **< 55% win rate** or **< 95% meaning preservation** on the first **60+ pairs per language**, or automated checks drop **> 2 percentage points** in any language. **Fallback:** spend Week 2's A100 time on a **Hindi + Kannada-only LoRA fine-tuning pilot**—do not fine-tune the four unreviewed languages.

## 5. Day-1 Experiment
Test **two** short casual-tone system prompts (everyday phrasing, fewer textbook words, matching user politeness) against the baseline on **40 Hindi + 40 Kannada** prompts (**80 blind pairs**). Generate locally on the A100 (**~10 min, \$0 API**); reviewer scores all 80 (**~3–4 hours**) for *(1) more casual/natural* and *(2) meaning preserved*. This immediately shows whether the model can already speak casually when guided by a prompt.
