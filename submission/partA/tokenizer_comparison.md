# Part A3 — Corrected Multi-Tokenizer & Denominator Analysis

**Script:** [submission/partA/benchmark_tokenizers.py](file:///Users/manavpatel/Desktop/flam/submission/partA/benchmark_tokenizers.py)  
**Machine-readable results:** [submission/partA/metadata/a3_benchmark_results.json](file:///Users/manavpatel/Desktop/flam/submission/partA/metadata/a3_benchmark_results.json)  
**Dataset:** FLORES-200 `devtest` processed corpus ([submission/partA/processed/flores200_devtest_6lang.jsonl](file:///Users/manavpatel/Desktop/flam/submission/partA/processed/flores200_devtest_6lang.jsonl)), `1,012` parallel sentences × `6` languages = `6,072` sentences.

---

## 1. Tokenizer Details & Configuration

All HuggingFace tokenizers were loaded from their **cached `tokenizer.json` files only** (no model weights downloaded) via `tokenizers==1.0.0` (`.compile()` API) + `huggingface_hub==2.8.0`. GPT-2 used `tiktoken==0.14.0`. Grapheme clusters used `regex==2026.12.23` (`\X`).

| Tokenizer | Repo / Encoding | Revision / SHA | Algorithm | Vocab Size | Internal Normalizer | Pre-tokenizer | Default Special Tokens | Content-Only Setting | UNK Token (ID) | Truncation | `model_max_length` (config) |
|---|---|---|---|---:|---|---|---|---|---|---|---:|
| **GPT-2** | `tiktoken:gpt2` | hash-pinned by `tiktoken` | Byte-level BPE | 50,257 | None | GPT-2 regex | None added | `enc.encode(s)` | None (byte fallback) | None | 1,024 |
| **XLM-R** | `xlm-roberta-base` | `e73636d4f797dec63c3081bb6ed5c7b0bb3f2089` | Unigram (SentencePiece-style) | 250,002 | `Precompiled` charsmap (built into `tokenizer.json`) | `WhitespaceSplit` + `Metaspace(▁)` | `<s> ... </s>` (+2) | `add_special_tokens=False` | `<unk>` (`3`) | None | 512 |
| **IndicBERTv2** | `ai4bharat/IndicBERTv2-MLM-only` | `8598f13fe52443bc3fc054fcd665944560145b5c` | WordPiece (`##`, `max_input_chars_per_word=100`) | 250,000 | None (`null`) | `Whitespace` | `[CLS] ... [SEP]` (+2) | `add_special_tokens=False` | `[UNK]` (`0`) | None | N/A (`tokenizer_config.json` omits) |

**Special-token verification (on `eng_Latn` `sentence_id=1`):**
- `XLM-R`: `29` tokens (`add_special_tokens=False`) vs. `31` (`True`, `+2` for `<s>`, `</s>`).
- `IndicBERTv2`: `24` tokens (`add_special_tokens=False`) vs. `26` (`True`, `+2` for `[CLS]`, `[SEP]`).
- `GPT-2`: no BOS/EOS added by `tiktoken.encode()`.

Using `add_special_tokens=False` ensures all three tokenizers measure pure content tokens without adding `+2` framing overhead unevenly on short sentences.

*(Note: `IndicBERTv2` uses **WordPiece**, not SentencePiece—confirmed from `tokenizer.json`. `XLM-R` includes SentencePiece's `Precompiled` normalizer inside its own `tokenizer.json`; no additional script-level normalization was added.)*

---

## 2. Dataset & Denominator Totals (Constant Across All 3 Tokenizers)

Preprocessing applied in `processed/`: `strip()` + collapse consecutive ASCII spaces only. No lowercasing, no external NFC/NFKC normalization, no ZWJ/ZWNJ removal, no sentence drops, no truncation.

| Language | Code | Sentences | Whitespace Words | Codepoints | Graphemes (`\X`) | UTF-8 Bytes |
|---|---|---:|---:|---:|---:|---:|
| English | `eng_Latn` | 1,012 | 21,901 | 131,966 | 131,966 | 132,096 |
| Hindi | `hin_Deva` | 1,012 | 25,643 | 131,052 | 85,950 | 337,067 |
| Kannada | `kan_Knda` | 1,012 | 16,100 | 137,663 | 89,994 | 375,003 |
| Tamil | `tam_Taml` | 1,012 | 16,775 | 154,033 | 99,624 | 421,541 |
| Telugu | `tel_Telu` | 1,012 | 16,938 | 132,231 | 76,328 | 353,437 |
| Malayalam | `mal_Mlym` | 1,012 | 14,930 | 149,265 | 79,346 | 411,682 |

*(Notice: for the **exact same 1,012 sentences**, whitespace word counts vary **`1.72×`** (`hin 25,643` vs. `mal 14,930`), grapheme counts vary **`1.73×`** (`eng 131,966` vs. `tel 76,328`), and UTF-8 bytes vary **`3.19×`** (`tam 421,541` vs. `eng 132,096`).)*

---

## 3. Main Comparison Table (Micro Averages + Token Totals + Diagnostics)

**Micro average** = `sum(tokens) / sum(denominator)` across all 1,012 sentences.

### GPT-2 (`byte-level BPE`, vocab 50,257)

| Lang | Total Tokens | `tok/sent` | `tok/word` (µ) | `tok/cp` (µ) | `tok/gc` (µ) | `tok/byte` (µ) | UNK | Max Tok/Sent | `>512` Tok |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eng_Latn` | 27,044 | 26.72 | 1.235 | 0.2049 | 0.2049 | 0.2047 | 0 | 72 | 0 |
| `hin_Deva` | 200,461 | 198.08 | 7.817 | 1.5296 | 2.3323 | 0.5947 | 0 | 592 | 2 |
| `kan_Knda` | 367,028 | 362.68 | 22.797 | 2.6661 | 4.0784 | 0.9787 | 0 | 1,035 | 124 |
| `tam_Taml` | 420,077 | 415.10 | 25.042 | 2.7272 | 4.2166 | 0.9965 | 0 | 1,122 | 233 |
| `tel_Telu` | 350,524 | 346.37 | 20.695 | 2.6508 | 4.5923 | 0.9918 | 0 | 968 | 90 |
| `mal_Mlym` | 409,924 | 405.06 | 27.456 | 2.7463 | 5.1663 | 0.9957 | 0 | 1,024 | 214 |

### XLM-R (`SentencePiece-style Unigram`, vocab 250,002)

| Lang | Total Tokens | `tok/sent` | `tok/word` (µ) | `tok/cp` (µ) | `tok/gc` (µ) | `tok/byte` (µ) | UNK | Max Tok/Sent | `>512` Tok |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eng_Latn` | 30,661 | 30.30 | 1.400 | 0.2323 | 0.2323 | 0.2321 | 0 | 84 | 0 |
| `hin_Deva` | 38,222 | 37.77 | 1.491 | 0.2917 | 0.4447 | 0.1134 | 0 | 112 | 0 |
| `kan_Knda` | 41,482 | 40.99 | 2.577 | 0.3013 | 0.4609 | 0.1106 | 0 | 125 | 0 |
| `tam_Taml` | 41,357 | 40.87 | 2.465 | 0.2685 | 0.4151 | 0.0981 | 0 | 115 | 0 |
| `tel_Telu` | 40,377 | 39.90 | 2.384 | 0.3054 | 0.5290 | 0.1142 | **5** | 123 | 0 |
| `mal_Mlym` | 42,197 | 41.70 | 2.826 | 0.2827 | 0.5318 | 0.1025 | 0 | 120 | 0 |

### IndicBERTv2 (`WordPiece`, vocab 250,000)

| Lang | Total Tokens | `tok/sent` | `tok/word` (µ) | `tok/cp` (µ) | `tok/gc` (µ) | `tok/byte` (µ) | UNK | Max Tok/Sent | `>512` Tok |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eng_Latn` | 27,078 | 26.76 | 1.236 | 0.2052 | 0.2052 | 0.2050 | 0 | 75 | 0 |
| `hin_Deva` | 31,715 | 31.34 | 1.237 | 0.2420 | 0.3690 | 0.0941 | 0 | 86 | 0 |
| `kan_Knda` | 29,723 | 29.37 | 1.846 | 0.2159 | 0.3303 | 0.0793 | 0 | 91 | 0 |
| `tam_Taml` | 28,439 | 28.10 | 1.695 | 0.1846 | 0.2855 | 0.0675 | 0 | 77 | 0 |
| `tel_Telu` | 28,783 | 28.44 | 1.699 | 0.2177 | 0.3771 | 0.0814 | 0 | 82 | 0 |
| `mal_Mlym` | 29,883 | 29.53 | 2.002 | 0.2002 | 0.3766 | 0.0726 | 0 | 78 | 0 |

---

## 4. Ratios Relative to English (Micro) — How Denominators Flip Conclusions

| Tokenizer | Lang | `tok/sent` | `tok/word` | `tok/cp` | `tok/gc` | `tok/byte` |
|---|---|---:|---:|---:|---:|---:|
| **GPT-2** | `eng_Latn` | 1.000× | 1.000× | 1.000× | 1.000× | 1.000× |
| | `hin_Deva` | 7.412× | 6.331× | 7.464× | 11.381× | 2.905× |
| | `kan_Knda` | 13.572× | 18.461× | 13.010× | 19.901× | 4.781× |
| | `tam_Taml` | **15.533×** | 20.280× | 13.308× | 20.576× | 4.868× |
| | `tel_Telu` | 12.961× | 16.759× | 12.935× | 22.409× | 4.844× |
| | `mal_Mlym` | 15.158× | **22.235×** | 13.401× | **25.210×** | 4.864× |
| **XLM-R** | `eng_Latn` | 1.000× | 1.000× | 1.000× | 1.000× | 1.000× |
| | `hin_Deva` | 1.247× | 1.065× | 1.255× | 1.914× | 0.489× |
| | `kan_Knda` | 1.353× | 1.840× | 1.297× | 1.984× | 0.477× |
| | `tam_Taml` | 1.349× | 1.761× | 1.156× | 1.787× | 0.423× |
| | `tel_Telu` | 1.317× | 1.703× | 1.314× | 2.277× | 0.492× |
| | `mal_Mlym` | 1.376× | 2.019× | 1.217× | 2.289× | 0.442× |
| **IndicBERTv2** | `eng_Latn` | 1.000× | 1.000× | 1.000× | 1.000× | 1.000× |
| | `hin_Deva` | 1.171× | 1.000× | 1.179× | 1.798× | 0.459× |
| | `kan_Knda` | 1.098× | 1.493× | 1.052× | 1.610× | 0.387× |
| | `tam_Taml` | **1.050×** | 1.371× | **0.900×** | 1.391× | **0.329×** |
| | `tel_Telu` | 1.063× | 1.374× | 1.061× | 1.838× | 0.397× |
| | `mal_Mlym` | 1.104× | **1.619×** | **0.976×** | 1.835× | **0.354×** |

### Which Tokenizer Is Most Efficient?
- **Across all 5 Indic languages (every denominator):** **IndicBERTv2** produces the fewest tokens—`6.3×` fewer than GPT-2 on Hindi (`31.34` vs `198.08 tok/sent`) and **`12.2×–14.8×` fewer** than GPT-2 on Dravidian languages (`28.10–29.53` vs `346.37–415.10 tok/sent`), and `17%–31%` fewer than XLM-R.
- **On English:** GPT-2 (`27,044` tokens, `26.72 tok/sent`) and IndicBERTv2 (`27,078`, `26.76`) are **virtually tied** (`+0.13%`), both beating XLM-R (`30,661`, `30.30`).
- **Note:** This ranks *token count efficiency only*—it does **not** compare model quality, vocabulary embedding size (250k vs. 50k increases embedding/softmax compute!), or pretrained generation ability.

### Do Conclusions Change Depending on the Denominator?
**Yes—dramatically.** Using **IndicBERTv2** as an example:
- **`tok/word`** claims `mal_Mlym` (`2.002`) is **62% worse** than `eng_Latn` (`1.236`) and **62% worse** than `hin_Deva` (`1.237`).
- **`tok/grapheme`** claims `mal_Mlym` (`0.3766`) is **84% worse** than `eng_Latn` (`0.2052`).
- **`tok/codepoint`** claims `mal_Mlym` (`0.2002`) is **2.4% *better*** than `eng_Latn` (`0.2052`) and `tam_Taml` (`0.1846`) is **10% *better***.
- **`tok/UTF-8 byte`** claims `tam_Taml` (`0.0675`) is **3.0× *better*** than `eng_Latn` (`0.2050`).
- **`tok/parallel sentence`** shows the ground-truth volume per equivalent message: `mal_Mlym` (`29.53`) is **+10.4%** vs. `eng_Latn` (`26.76`) and actually **5.8% *fewer* tokens** than `hin_Deva` (`31.34`)!

What each denominator measures (and its limitation):
- **`tok/word`:** Subwords per whitespace unit. Useful for checking morphological fragmentation *within* one language, **misleading across languages** because agglutinative Dravidian languages pack multiple English words into one whitespace word.
- **`tok/codepoint`:** Tokens per Unicode scalar value. Confounds script representation (matras/virama/nukta/ZWJ) with tokenizer efficiency.
- **`tok/grapheme`:** Tokens per visual character (`\X`). Closest to human reading width, still varies with language verbosity/orthography (1.73× fewer graphemes in Telugu than English for the same sentences).
- **`tok/UTF-8 byte`:** Byte compression ratio. Great diagnostic for spotting raw-byte fallback in byte-level BPE (e.g., GPT-2 `0.979–0.997 tok/B` on Dravidian), **misleading for cost** because UTF-8 encodes Indic at ~3 bytes/char (~3× English bytes/sentence).
- **`tok/parallel sentence` (ratio to English):** Holds **semantic meaning** constant across languages.

### Which Single Number Should Drive a Routing-and-Cost Decision, and Why?
**Relative `tok/parallel sentence` (micro-averaged total tokens ÷ aligned sentence count, normalized to English)**—e.g., under IndicBERTv2: `hin 1.17×`, `kan 1.10×`, `mal 1.10×`, `tel 1.06×`, `tam 1.05×` (vs. GPT-2: `hin 7.41×`, `tel 12.96×`, `kan 13.57×`, `mal 15.16×`, `tam 15.53×`). Because LLM API pricing, context-window budget, KV-cache footprint, and decode step count scale with **total tokens required to convey a given user meaning**, the denominator *must* hold **meaning** constant across languages. Neither words, codepoints, graphemes, nor UTF-8 bytes stay constant across English/Hindi/Dravidian—only parallel sentences do (subject to translation quality and domain representativeness).

---

## 5. Macro vs. Micro Comparison

Macro averages = mean of per-sentence ratios across 1,012 lines (for `tok/sent`, macro and micro are mathematically identical because every sentence has weight 1).

| Tokenizer | `tok/word` Macro vs Micro Range | `tok/cp` / `tok/gc` / `tok/B` Macro vs Micro |
|---|---|---|
| **GPT-2** | Macro is **+0.51% to +0.88% higher** (`kan`: `22.998` vs `22.797`; `mal`: `27.685` vs `27.456`) | **`−0.13% to +1.01%`** (`eng_Latn`: `0.2070` vs `0.2049` on `cp`/`gc`, `0.2068` vs `0.2047` on `B`, `+1.01%`; `tel tok/gc`: `4.616` vs `4.592`, `+0.51%`) |
| **XLM-R** | Macro is **+0.81% to +1.09% higher** (`kan`: `2.605` vs `2.577`) | Within `+0.2% to +1.0%` |
| **IndicBERTv2** | Macro is **+0.68% to +1.19% higher** (`tel`: `1.720` vs `1.699`) | Within `+0.5% to +1.6%` |

Macro consistently sits slightly above micro because shorter sentences contain proportionally more punctuation/boundary splits. For volume and cost estimation, **micro** (`sum(tokens) / sum(denom)`) is the right aggregation.

---

## 6. Sensitivity Checks & UNK Diagnostic

- **XLM-R `<unk>` root cause (verified):** All **5** `<unk>` tokens across all 6,072 sentences occurred in **one** Telugu sentence (`tel_Telu` `sid=855`, `63` tokens, `5` `<unk>`). It contains **5 occurrences of `U+0C56`** (Telugu AI Length Mark, decomposed `U+0C46 U+0C56`). Applying NFC composes them to `U+0C48`, dropping `<unk>` from **`5 → 0`** and sentence length **`63 → 58`**. `GPT-2` and `IndicBERTv2` produced **`0` UNK tokens** across all 6,072 sentences.
- **Raw vs. processed (`strip()` + collapse `"  "`):**
  - `GPT-2`: drops tokens wherever repeated spaces existed (`eng 0`, `hin -22`, `kan -476 [-0.130%]`, `tam -100`, `tel -273`, `mal -71`).
  - `XLM-R` & `IndicBERTv2`: **`0` delta** on all 6 languages (their pre-tokenizers collapse spaces).
- **Lowercasing (`processed`):** Hurts **all three** case-sensitive tokenizers on English while barely affecting caseless Indic scripts:
  - `GPT-2`: `eng +950 (+3.513% total tokens)` vs. Indic `+0.003% to +0.029%`. *(Note: A2/A4 cite `+3.45%` for the **same `+950` tokens** measured as `macro tok/word` change on raw FLORES `eng_Latn`, `1.2444 → 1.2874`, whereas `+3.513%` is `27,044 → 27,994` total tokens.)*
  - `XLM-R`: `eng +558 (+1.820%)` vs. Indic `+0.016% to +0.173%`.
  - `IndicBERTv2`: `eng +724 (+2.674%)` vs. Indic `+0.025% to +0.302%`.
- **NFC normalization (`processed`):** Flips sign depending on tokenizer vocabulary! On `hin_Deva`, NFC yields **`+221 (+0.110%)`** for GPT-2, **`−1 (−0.003%)`** for XLM-R, and **`−54 (−0.170%)`** for IndicBERTv2. Dravidian deltas are tiny (`−0.000%` to `−0.055%`).

---

## 7. Why Fertility Alone Cannot Establish Inference Cost (and Limitations)

- **Tokenizer efficiency ≠ serving cost:** A 250k-vocab model has a **5× larger embedding and LM-head projection** than a 50k-vocab model (though still small for large LLMs, it matters for smaller models), and *architecture*, *precision*, *batching*, *KV-cache pressure* (Part B), *system-prompt overhead*, and *model output length* all affect end-to-end cost.
- **Encoder vs. decoder mismatch:** `XLM-R` and `IndicBERTv2` are **masked-language-model encoders**, not causal LLM decoders—their tokenizers prove that Indic scripts do *not* inherently require 7–15× more tokens than English, **not** that you can drop IndicBERTv2 directly into a generative chat pipeline.
- **Corpus caveats (from A1 manifest):** FLORES-200 is formal Wikipedia-family prose (281 articles, translated from English), with untransliterated ASCII in `tel_Telu` (`1,515` chars), triple-quote `"""` artifacts in Tamil/Telugu/Malayalam, and occasional translation quirks (`tam_Taml` `sid=750`, `tel_Telu` `sid=1012`). Production chat traffic with code-mixing/slang/emojis must still be measured.
- **Context-window warning for GPT-2:** Under GPT-2, `233` Tamil, `214` Malayalam, `124` Kannada, `90` Telugu, and `2` Hindi single sentences exceed `512` tokens (max `1,122` in Tamil—exceeding GPT-2's `1,024` limit!). XLM-R and IndicBERTv2 peak at `125` and `91` tokens respectively (`0` sentences `>512`).
- **Validation passed:** Equal counts (`1,012` each), contiguous aligned `sentence_id`s (`1..1012`), `0` empty tokenizations, `sum(sentence)` totals match stored totals, micro averages independently verified against totals, `0` truncation, `starter_kit/` SHA-256 unchanged.
- **Reproduction commands:** `submission/.venv/bin/python submission/partA/benchmark_tokenizers.py` (downloads pinned tokenizer JSONs only if uncached; no model weights) or append `--offline` when already cached.
