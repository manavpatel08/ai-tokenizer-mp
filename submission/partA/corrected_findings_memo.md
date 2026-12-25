# Part A4 — Corrected Findings & Routing Memo

**To:** Leadership | **From:** AI Audit | **Re:** `REPORT_v0.md` §1 (Tokenization & Routing)

## 1. Corrected Findings

Do **not** budget **6× serving cost** for Hindi or blame Indic scripts as `REPORT_v0.md` §1 recommends. Its conclusion came from 10 unaligned sentences (only `1/10` matched by line index) and bugs in `fertility.py`: `split(" ")` adds phantom empty words (`+377` words / `1.99%` drop on raw FLORES-200 Kannada), silent `.lower()` adds **`+950`** English GPT-2 tokens (`+3.45%` macro `tok/word` on raw FLORES, shifting `hin/eng` `6.320 → 6.109`), and duplicate language flags silently overwrite results (`1.00×`, mislabeled `"better"`). Both v0 metrics also reuse the same token-count numerator, so their agreement is not independent proof.

**Corrected benchmark** (FLORES-200 `devtest`, `1,012` parallel sentences × `6` languages, micro **`tok/parallel sentence`**, content-only, ratio vs. English):

| Language | GPT-2 (50k) | XLM-R (250k) | IndicBERTv2 (250k) |
|---|---:|---:|---:|
| `eng_Latn` | **26.72** (1.00×) | 30.30 (1.00×) | 26.76 (1.00×) |
| `hin_Deva` | 198.08 (7.41×) | 37.77 (1.25×) | **31.34** (1.17×) |
| `kan_Knda` | 362.68 (13.57×) | 40.99 (1.35×) | **29.37** (1.10×) |
| `tam_Taml` | 415.10 (15.53×) | 40.87 (1.35×) | **28.10** (1.05×) |
| `tel_Telu` | 346.37 (12.96×) | 39.90 (1.32×) | **28.44** (1.06×) |
| `mal_Mlym` | 405.06 (15.16×) | 41.70 (1.38×) | **29.53** (1.10×) |

**Takeaway:** The 7–15× overhead is a **GPT-2 vocabulary limit**, not a script limit (`0.979–0.997 tok/byte` on Dravidian; `233` Tamil and `214` Malayalam sentences exceed `512` tokens). Using the exact same text, IndicBERTv2 keeps all five Indic languages within **`1.05×–1.17×`** of English (`0` UNKs), and XLM-R within **`1.25×–1.38×`** (`5` `<unk>` tokens, all from `U+0C56` in one Telugu sentence).

## 2. Routing Recommendation

- **Pause the split-stack decision and 6× Hindi budget.** Avoid legacy English-centric 50k tokenizers (GPT-2 class) for Indic languages.
- **Do *not* deploy IndicBERTv2 or XLM-R directly for generation:** both are **encoder** tokenizers, not generative chat LLMs.
- **Next step:** Benchmark our actual candidate multilingual **decoder** model(s) across all six languages; split traffic only if real end-to-end cost and quality justify running two stacks.

## 3. Biggest Caveat

**Formal benchmark text and encoder tokenizers.** FLORES-200 is edited Wikipedia-family prose—no casual chat, slang, code-mixing, or emojis—and XLM-R/IndicBERTv2 are encoders, not our deployed generator. These numbers prove the GPT-2 penalty is avoidable, **not** what live generative billing will look like.

## 4. Production Metric to Monitor

Track **median and p95 total tokens per served request (`prompt_tokens + output_tokens`), broken down by language, using the deployed model's real tokenizer**, paired with cost or GPU-seconds per resolved request.  
*Why offline metrics fall short:* `tok/word` breaks across scripts (same 1,012 sentences vary `1.72×` in word count), and even `tok/parallel sentence` misses chat templates, code-mixing, reply length, KV-cache pressure, and retries. If live Indic usage drifts far above our expected range, re-audit on sampled production traffic.
