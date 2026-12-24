# Part A4 — Corrected Findings & Routing Memo

**To:** Leadership | **From:** AI Audit | **Re:** `REPORT_v0.md` §1 (Tokenization & Routing)

## 1. Corrected Findings & Headline Numbers

Do **not** act on `REPORT_v0.md` §1's claim that Hindi costs ~6× English because of the Devanagari script. That claim rested on 10 unaligned sentences (only 1/10 matched by line index; 5/10 unmatched each) and a buggy script (`fertility.py`): `split(" ")` adds phantom empty words (raw FLORES-200 Kannada: `377` extra words, deflating `tok/word` by `1.99%`); silent `.lower()` breaks English BPE merges (`+950` tokens / `+3.45%` on FLORES `eng_Latn`, shifting `hin/eng` `6.320 → 6.109`); and duplicate `--corpus` IDs silently overwrite results (`1.00×`, mislabeled `"better"`). Both v0 metrics share the same `len(tokens)` numerator, so agreement is not independent validation. Silent NFC normalization had `0` effect on the sample files and small opposite-signed effects on FLORES-200 raw (`hin_Deva +221` / `+0.110%`, `kan_Knda −39` / `−0.011%`).

**Measured A3 results** (FLORES-200 `devtest`, `1,012` parallel sentences × `6` languages, micro `tok/parallel sentence`, `add_special_tokens=False`, no lowercasing, no extra NFC):

| Language | GPT-2 (50,257) | XLM-R (250,002) | IndicBERTv2 (250,000) |
|---|---:|---:|---:|
| `eng_Latn` | **26.72** (1.000×) | 30.30 (1.000×) | 26.76 (1.000×) |
| `hin_Deva` | 198.08 (7.412×) | 37.77 (1.247×) | **31.34** (1.171×) |
| `kan_Knda` | 362.68 (13.572×) | 40.99 (1.353×) | **29.37** (1.098×) |
| `tam_Taml` | 415.10 (15.533×) | 40.87 (1.349×) | **28.10** (1.050×) |
| `tel_Telu` | 346.37 (12.961×) | 39.90 (1.317×) | **28.44** (1.063×) |
| `mal_Mlym` | 405.06 (15.158×) | 41.70 (1.376×) | **29.53** (1.104×) |

**Interpretation:** The 7–15× Indic overhead is a **GPT-2 vocabulary limitation**, not a script property (`0.979–0.997 tok/UTF-8 byte` on Dravidian; `233` Tamil and `214` Malayalam sentences exceed `512` tokens, max `1,122`). On the exact same text, `XLM-R` drops Indic/English to **`1.247×–1.376×`** (`5` `<unk>` tokens, all from `U+0C56` in `tel_Telu` `sid=855`, cleared by NFC), and `IndicBERTv2` drops them to **`1.050×–1.171×`** (`0` `[UNK]`, English `+0.13%` vs. GPT-2). Rankings also flip by denominator: on IndicBERTv2, `mal_Mlym` is `1.619×` English by `tok/word`, `0.354×` by `tok/byte`, and `1.104×` by `tok/parallel sentence`.

## 2. Routing Recommendation

- **Hold off on splitting traffic or budgeting 6× for Hindi.** Avoid legacy English-centric 50k BPE tokenizers (GPT-2 class) for Indic languages.
- **Do *not* deploy `IndicBERTv2` or `XLM-R` as drop-in generative tokenizers:** both are **encoder** tokenizers (WordPiece / Unigram), not causal LLM decoders. Their scores prove low Indic token inflation is achievable, not how a deployed generator performs.
- **Recommended next step:** Benchmark our actual candidate multilingual **decoder** model(s) on all 6 languages; route to a separate Indic stack only if measured end-to-end cost and quality justify maintaining two serving pools.

## 3. Biggest Caveat

**Domain and model-class mismatch.** FLORES-200 `devtest` is formal Wikipedia-family prose translated from English—no casual chat, slang, Hinglish/Kanglish code-mixing, emojis, or multi-turn prompts (plus minor quirks like `1,515` ASCII letters in `tel_Telu`). Paired with evaluating encoder tokenizers rather than a deployed generative LLM, these ratios **cannot** directly predict production generative token counts.

## 4. Production Metric to Monitor

Track **language-segmented `p50`/`p95` total tokens per served request (`prompt_tokens + output_tokens`) using the deployed model's actual tokenizer**, alongside cost / GPU-seconds per resolved request.  
*Why offline ratios alone are insufficient:* `tok/word` breaks across scripts (word counts vary **`1.72×`** across identical sentences: `hin 25,643` vs. `mal 14,930`). Even `tok/parallel sentence`—best for offline meaning-constant comparisons—misses chat-template special tokens, code-mixing, model output verbosity, KV-cache contention, retries, and 250k-vs-50k embedding overhead. Re-audit on sampled live traffic if any language drifts materially from its expected baseline.
