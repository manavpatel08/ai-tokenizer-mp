# Part A3 — Multi-Tokenizer & Denominator Comparison

**Script:** [benchmark_tokenizers.py](file:///Users/manavpatel/Desktop/flam/submission/partA/benchmark_tokenizers.py) · **Results JSON:** [a3_benchmark_results.json](file:///Users/manavpatel/Desktop/flam/submission/partA/metadata/a3_benchmark_results.json)  
**Corpus:** Processed FLORES-200 `devtest` (`1,012` parallel sentences × `6` languages = `6,072` sentences). No lowercasing, no extra normalization, no truncation, and `add_special_tokens=False` so all three tokenizers measure content tokens only.

---

## Tokenizers Tested

Loaded from tokenizer files only (no model weights downloaded):
- **GPT-2** (`tiktoken:gpt2`): byte-level BPE, vocab `50,257`, no special tokens added, no `<unk>` (falls back to bytes).
- **XLM-R** (`xlm-roberta-base`, rev `e73636d4f7`): SentencePiece-style Unigram, vocab `250,002`, built-in `Precompiled` normalizer, `<unk>` token ID `3`, adds `<s>...</s>` (`+2`) if special tokens enabled.
- **IndicBERTv2** (`ai4bharat/IndicBERTv2-MLM-only`, rev `8598f13fe5`): WordPiece (`##`), vocab `250,000`, no internal normalizer, `[UNK]` token ID `0`, adds `[CLS]...[SEP]` (`+2`) if special tokens enabled.

*(Runtime check on `eng_Latn` `sid=1`: both XLM-R and IndicBERTv2 add exactly `+2` tokens when `add_special_tokens=True`.)*

---

## Headline Results (Micro Averages, 1,012 Parallel Sentences per Language)

**Micro average** = `sum(tokens) / sum(denominator)`. **Ratio vs. English** is shown in parentheses for `tok/sent`.

| Tokenizer | Lang | Total Tokens | `tok/sent` (vs. Eng) | `tok/word` | `tok/cp` | `tok/gc` | `tok/byte` | UNK | Max Tok (`>512`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **GPT-2** | `eng_Latn` | 27,044 | **26.72** (1.00×) | 1.235 | 0.2049 | 0.2049 | 0.2047 | 0 | 72 (0) |
| | `hin_Deva` | 200,461 | 198.08 (7.41×) | 7.817 | 1.5296 | 2.3323 | 0.5947 | 0 | 592 (2) |
| | `kan_Knda` | 367,028 | 362.68 (13.57×) | 22.797 | 2.6661 | 4.0784 | 0.9787 | 0 | 1,035 (124) |
| | `tam_Taml` | 420,077 | 415.10 (15.53×) | 25.042 | 2.7272 | 4.2166 | 0.9965 | 0 | 1,122 (233) |
| | `tel_Telu` | 350,524 | 346.37 (12.96×) | 20.695 | 2.6508 | 4.5923 | 0.9918 | 0 | 968 (90) |
| | `mal_Mlym` | 409,924 | 405.06 (15.16×) | 27.456 | 2.7463 | 5.1663 | 0.9957 | 0 | 1,024 (214) |
| **XLM-R** | `eng_Latn` | 30,661 | 30.30 (1.00×) | 1.400 | 0.2323 | 0.2323 | 0.2321 | 0 | 84 (0) |
| | `hin_Deva` | 38,222 | 37.77 (1.25×) | 1.491 | 0.2917 | 0.4447 | 0.1134 | 0 | 112 (0) |
| | `kan_Knda` | 41,482 | 40.99 (1.35×) | 2.577 | 0.3013 | 0.4609 | 0.1106 | 0 | 125 (0) |
| | `tam_Taml` | 41,357 | 40.87 (1.35×) | 2.465 | 0.2685 | 0.4151 | 0.0981 | 0 | 115 (0) |
| | `tel_Telu` | 40,377 | 39.90 (1.32×) | 2.384 | 0.3054 | 0.5290 | 0.1142 | **5** | 123 (0) |
| | `mal_Mlym` | 42,197 | 41.70 (1.38×) | 2.826 | 0.2827 | 0.5318 | 0.1025 | 0 | 120 (0) |
| **IndicBERTv2** | `eng_Latn` | 27,078 | 26.76 (1.00×) | 1.236 | 0.2052 | 0.2052 | 0.2050 | 0 | 75 (0) |
| | `hin_Deva` | 31,715 | **31.34** (1.17×) | 1.237 | 0.2420 | 0.3690 | 0.0941 | 0 | 86 (0) |
| | `kan_Knda` | 29,723 | **29.37** (1.10×) | 1.846 | 0.2159 | 0.3303 | 0.0793 | 0 | 91 (0) |
| | `tam_Taml` | 28,439 | **28.10** (1.05×) | 1.695 | 0.1846 | 0.2855 | 0.0675 | 0 | 77 (0) |
| | `tel_Telu` | 28,783 | **28.44** (1.06×) | 1.699 | 0.2177 | 0.3771 | 0.0814 | 0 | 82 (0) |
| | `mal_Mlym` | 29,883 | **29.53** (1.10×) | 2.002 | 0.2002 | 0.3766 | 0.0726 | 0 | 78 (0) |

**Main takeaway:** This disproves `REPORT_v0.md` §1's claim that the 7–15× Indic overhead is inherent to Indic scripts. It is caused by **GPT-2's English-centric 50k vocabulary** (falling back near raw bytes on Dravidian scripts: `0.979–0.997 tok/byte`). IndicBERTv2 uses **6.3× fewer** tokens than GPT-2 on Hindi, **12.2×–14.8× fewer** on Dravidian languages, **17%–31% fewer** than XLM-R, and is essentially tied with GPT-2 on English (`+0.13%`).

---

## Why the Denominator Flips the Conclusion

For the **exact same 1,012 sentences**, denominator totals shift dramatically across languages:
- Whitespace words vary **`1.72×`** (`hin 25,643` vs. `mal 14,930`).
- Grapheme clusters (`\X`) vary **`1.73×`** (`eng 131,966` vs. `tel 76,328`).
- UTF-8 bytes vary **`3.19×`** (`tam 421,541` vs. `eng 132,096`).

Look at **Malayalam vs. English** on **IndicBERTv2**:
- By **`tok/word`**: `1.619×` *(looks 62% worse — because Malayalam packs suffixes into fewer words)*.
- By **`tok/grapheme`**: `1.835×` *(looks 84% worse — fewer visual characters convey the same sentence)*.
- By **`tok/codepoint`**: `0.976×` *(looks 2% better)*.
- By **`tok/UTF-8 byte`**: `0.354×` *(looks 2.8× better — because UTF-8 uses ~3 bytes per Indic char)*.
- By **`tok/parallel sentence`**: **`1.104×`** *(actual volume: +10.4% tokens for the same meaning, and 5.8% **fewer** than Hindi!)*.

### Which Single Number Should Drive Routing & Cost Decisions?
**Micro-averaged `tok/parallel sentence` (ratio to English)**—e.g., IndicBERTv2 `1.05×–1.17×` vs. GPT-2 `7.41×–15.53×`. API pricing, context limits, KV-cache memory, and decode steps scale with **total tokens needed for the same user meaning**. Only parallel sentences hold meaning constant across languages.

---

## Macro vs. Micro Averages

**Micro** divides total tokens by total denominator (best for cost/volume). **Macro** averages each sentence's ratio equally (gives short sentences more weight). For `tok/sent`, they are identical because every sentence counts as `1`.

- **GPT-2:** Macro `tok/word` is `+0.51% to +0.88%` above micro; `tok/cp`, `tok/gc`, `tok/B` range from **`−0.13% to +1.01%`** (`eng_Latn` macro is `+1.01%` above micro on all three; `tel tok/gc` is `+0.51%`).
- **XLM-R:** Macro `tok/word` is `+0.81% to +1.09%` above micro; `cp/gc/B` `+0.22% to +0.98%`.
- **IndicBERTv2:** Macro `tok/word` is `+0.68% to +1.19%` above micro; `cp/gc/B` `+0.51% to +1.60%`.

---

## Sensitivity Checks & Notable Diagnostics

- **XLM-R `<unk>` tokens:** All **5** `<unk>` tokens came from one Telugu sentence (`tel_Telu` `sid=855`) containing 5 decomposed `U+0C56` marks. Applying NFC removes all 5 (`63 → 58` tokens, `0` `<unk>`). GPT-2 and IndicBERTv2 had **`0`** UNKs everywhere.
- **Raw vs. processed (space collapse):** GPT-2 drops `−22` to `−476` tokens (`kan −0.13%`); XLM-R and IndicBERTv2 change by **`0`**.
- **Lowercasing:** Hurts English on **all three** tokenizers (`GPT-2 +950 tok / +3.513%`, `XLM-R +558 / +1.820%`, `IndicBERTv2 +724 / +2.674%`). *(Note: A2/A4 quote `+3.45%` for the **same `+950` GPT-2 tokens** expressed as `macro tok/word` change on raw FLORES.)*
- **NFC normalization:** Opposite effects on Hindi depending on tokenizer (`GPT-2 +221`, `XLM-R −1`, `IndicBERTv2 −54`); tiny on Dravidian (`0.00% to −0.055%`).
- **GPT-2 length risk:** `233` Tamil, `214` Malayalam, `124` Kannada, `90` Telugu, and `2` Hindi single sentences exceed `512` tokens (max `1,122`). XLM-R peaks at `125` and IndicBERTv2 at `91` (`0` over `512`).

---

## Why Fertility Alone Cannot Predict Inference Cost & Limitations

- **Encoder ≠ decoder:** XLM-R and IndicBERTv2 are **encoder** tokenizers, not drop-in chat LLMs. They prove low Indic token counts are achievable—not what a deployed generative model will produce or how fast it will run.
- **Vocab & serving factors:** A 250k vocabulary requires a 5× larger embedding/LM-head matrix than 50k; actual serving cost also depends on batching, KV-cache memory, latency, and output verbosity (Part B).
- **Corpus limits:** FLORES-200 is formal Wikipedia-family prose, not casual chat/code-mixing (plus minor quirks noted in A1).

## Reproduction Commands

```bash
submission/.venv/bin/python submission/partA/benchmark_tokenizers.py            # downloads tokenizer JSONs if uncached
submission/.venv/bin/python submission/partA/benchmark_tokenizers.py --offline  # uses local cache only
```
*(No model weights downloaded. All checks passed: equal counts, aligned `sentence_id`s, zero empty tokenizations, zero truncation, totals & micro averages verified.)*
