# Part A2 — Audit of `starter_kit/fertility.py`

This audit checks [starter_kit/fertility.py](file:///Users/manavpatel/Desktop/flam/starter_kit/fertility.py) line by line using **GPT-2 (`tiktoken==0.14.0`) only**, without changing anything in `starter_kit/`. Each finding separates **code bugs**, **fragile choices**, **conceptual flaws**, and **harmless/justified behavior**.

**Scripts & data:** [audit_fertility.py](file:///Users/manavpatel/Desktop/flam/submission/partA/audit_fertility.py) · [a2_audit_results.json](file:///Users/manavpatel/Desktop/flam/submission/partA/metadata/a2_audit_results.json)

*(Run `submission/.venv/bin/python submission/partA/audit_fertility.py` to reproduce Tests A–D and G. Tests E and F run directly on `starter_kit/fertility.py`.)*

---

## Baseline Recap

Running unmodified `fertility.py` on `corpus_sample/` reproduces `REPORT_v0.md` §1 exactly: English **`1.27 tok/word` (`0.226 tok/char`)**, Hindi **`7.45 tok/word` (`1.579 tok/char`)**, ratio **`5.89×`** (unrounded `7.4485 / 1.2652 = 5.887`). The report's `7.0× tok/char` ratio also matches unrounded values (`1.5791 / 0.2256 = 6.998`), though the script itself does not print it.

---

## 1. Confirmed Implementation Bugs

### Bug 1: `line.split(" ")` creates phantom empty words (`fertility.py:62`, Test A)
- **What is the problem?** Splitting on a single literal space `" "` turns double spaces into empty `""` entries and fails to split tabs (`"the\tcat\tsat"` stays `1` word instead of `3`).
- **What evidence demonstrates it?** Controlled test in `audit_fertility.py`: `"the cat  sat".split(" ")` gives `['the', 'cat', '', 'sat']` (**4** words) instead of **3**. On real text, `eng_sample.txt` L7 and `hin_sample.txt` L10 each have a double space, and raw FLORES-200 Indic files have 6–213 repeated-space lines (vs. 0 in English).
- **How does it affect the result?** Extra empty words inflate the denominator and **deflate** `tok/word`. Fixing `split(" ")` → `split()` removes those phantom words and raises `tok/word`:
  - Toy sample: English **`1.265 → 1.283` (`+1.41%`)**, Hindi **`7.448 → 7.598` (`+2.01%`)**, ratio **`5.887 → 5.922`**.
  - Raw FLORES-200: English `0` extra words (`0.00%`), Hindi `6` (`+0.02%`), **Kannada `377` (`+1.99%`)**, Tamil `100` (`+0.50%`), **Telugu `239` (`+1.29%`)**, Malayalam `71` (`+0.38%`).
  *(Note: even `split()` only counts whitespace-separated chunks, not true linguistic words in every language.)*

### Bug 2: Silent lowercasing hurts English more than Indic scripts (`fertility.py:60`, Test B)
- **What is the problem?** `line.lower()` silently changes the text before tokenizing. GPT-2 is **case-sensitive**, so lowercasing breaks merges for capitalized words and acronyms in English—while Devanagari and Dravidian scripts have no uppercase/lowercase.
- **What evidence demonstrates it?** Controlled examples in `audit_fertility.py`: lowercasing `"NASA and ISRO announced a GPU cluster update."` increases GPT-2 tokens from **`10 → 12` (`+20.0%`)**; mixed case (`"iPhone MacBook PyTorch OpenAI GPT"`) jumps **`9 → 11` (`+22.2%`)**; Hindi stays unchanged (`61 → 61`).
- **How does it affect the result?** Lowercasing **adds** English tokens and **shrinks** the `hin/eng` ratio:
  - Toy sample: English **`96 → 99` tokens (`+3`, macro `tok/word` `+2.92%`)**, Hindi `0%`, ratio **`6.059 → 5.887`**.
  - Raw FLORES-200: English **`27,044 → 27,994` tokens (`+950`, macro `tok/word` `+3.45%` / total tokens `+3.51%`)**, Hindi `+8` tokens (`+0.005%` macro `tok/word`, from embedded ASCII), ratio **`6.320 → 6.109`**.

### Bug 3: Duplicate `--corpus` IDs silently overwrite results (`fertility.py:87–93, 100–102`, Test F)
- **What is the problem?** Results are stored in a plain dictionary keyed by language name (`results[lang]`) with no duplicate check. Also, `'worse' if ratio > 1 else 'better'` labels an exact tie (`1.00x`) as `"better tokenization"`.
- **What evidence demonstrates it?** Direct CLI run:
  ```bash
  submission/.venv/bin/python starter_kit/fertility.py \
    --corpus eng=starter_kit/corpus_sample/eng_sample.txt \
    --corpus eng=starter_kit/corpus_sample/hin_sample.txt \
    --corpus hin=starter_kit/corpus_sample/hin_sample.txt --tokenizer gpt2
  ```
  It exits `0` with no warning, prints `eng` twice (`1.27` and `7.45`), overwrites `results['eng']` with `7.45`, and prints: `hin is 1.00x the fertility of eng (better tokenization)`.
- **How does it affect the result?** Silent data corruption when a language code is accidentally reused (`5.89× worse` silently turns into `1.00× better`). Fix: reject duplicate IDs and label `ratio == 1` as equal.

---

## 2. Fragile Design Choices

### Fragile 1: Macro average vs. micro average (`fertility.py:64–67`, Test D)
- **What is the problem?** The script averages each sentence's ratio equally (**macro average**: `mean(tok_i / word_i)`), which gives short sentences the same weight as long ones. For total cost/volume, **micro average** (`sum(tokens) / sum(words)`) is more natural.
- **What evidence demonstrates it?** On a 2-line English test (`"Okay."` + a 17-word sentence), macro gives **`1.529`** vs. micro **`1.111`** (`−27.3%`).
- **How does it affect the result?** On the toy sample and raw FLORES-200, micro is consistently **`0.51%–1.21%` lower** than macro (e.g., FLORES Kannada `22.570 → 22.297`). Small here, but potentially large on chat logs with many 1-word replies.

### Fragile 2: Baseline depends on CLI argument order (`fertility.py:95–102`, Test E)
- **What is the problem?** The script sets `base = langs[0]` instead of taking an explicit `--baseline` flag.
- **What evidence demonstrates it?** Passing `eng` then `hin` prints `hin is 5.89x the fertility of eng (worse tokenization)`. Reversing the two flags prints `eng is 0.17x the fertility of hin (better tokenization)`.
- **How does it affect the result?** Per-language scores stay identical (`1.27`, `7.45`), but the summary ratio and narrative flip depending on flag order.

### Fragile 3: Silent NFC Unicode normalization (`fertility.py:49`, Test G)
- **What is the problem?** `read_lines()` quietly runs `unicodedata.normalize("NFC", line)`. Many people assume NFC always shortens or cleans text, but in Devanagari it can actually *split* precomposed nukta letters (`U+095B` → `U+091C U+093C`).
- **What evidence demonstrates it?** On `corpus_sample/`, NFC changes **0 lines** (no effect on `REPORT_v0.md`). On raw FLORES-200 (`audit_fertility.py`), NFC **increases** Hindi GPT-2 tokens (`200,467 → 200,688`, **`+221` / `+0.110%`**) and **decreases** Dravidian tokens slightly (`kan −39`, `tel −15`, `mal −12`, `tam −6`; up to `−15` tokens on a single line).
- **How does it affect the result?** Tiny aggregate impact here (≤0.11%) and **not** the cause of v0's bad conclusions—but normalization should be an explicit flag (`--normalize`), not hidden.

---

## 3. Conceptual Weaknesses (Right Code, Wrong Question)

### Conceptual 1: `len(line)` counts Unicode code points, not visual characters (`fertility.py:63`, Test C)
- **What is the problem?** Python's `len()` counts Unicode **code points**. For English, 1 code point = 1 visual character = 1 UTF-8 byte. For Indic scripts, vowel signs, viramas, nuktas, and ZWJ/ZWNJ joiners are separate code points (~3 UTF-8 bytes each).
- **What evidence demonstrates it?** Measured in `audit_fertility.py` (`\X` via `regex` counts grapheme clusters, i.e., visual characters):
  - Hindi `"हफ़्ते"`: **`6` code points**, **`2` graphemes**, **`18` UTF-8 bytes**, `12` GPT-2 tokens.
  - Real ZWJ examples from raw FLORES-200: Malayalam `'തന്\u200dറെ'` (`6` cp, `2` gc, `18` B, `17` tok); Kannada `'ಗಜಿಯಾನ್\u200d\u200cಟೆಪ್\u200cನ'` (`15` cp, `7` gc, `45` B, `41` tok); Hindi `'प्रतिष्\u200dठा'` (`10` cp, `3` gc, `30` B, `19` tok).
  - Across raw FLORES-200 (`tok/cp` vs. `tok/gc` vs. `tok/byte`, GPT-2): English is **`0.205 / 0.205 / 0.205`**, Hindi is **`1.530 / 2.332 / 0.595`**, and all four Dravidian languages hit **`0.979–0.997 tok/byte`** (almost 1 token per raw byte!).
- **How does it affect the result?** Calling `len()` a "character" hides how differently scripts encode text. None of these denominators is universally best—each answers a different question.

### Conceptual 2: Tiny, misaligned sample corpus treated as parallel (`corpus_sample/`)
- **What is the problem?** The intern called the 10-line English/Hindi files parallel line-by-line, but they are not.
- **What evidence demonstrates it?** Only **1/10** pairs match at the same line index (`L3`); **4/10** are shuffled (`ENG 4↔HIN 7`, `5↔6`, `7↔10`, `8↔4`); **5/10** in each file have no match at all (e.g., `"NASA and ISRO"` and `"GPU cluster"` only exist in English).
- **How does it affect the result?** Comparing unrelated topics and lengths confounds content differences with tokenizer differences. Replacing them with FLORES-200 increases size **`10 → 1,012`** aligned sentences (`101×`).

### Conceptual 3: Treating `tok/word` as serving cost, and `tok/word` + `tok/char` as independent proof (`REPORT_v0.md` §1)
- **What is the problem?** `REPORT_v0.md` turns `5.89× tok/word` directly into *"6× serving cost"* and argues that `7.0× tok/char` confirms it.
- **What evidence demonstrates it?** Across the **exact same 1,012 FLORES-200 sentences**, whitespace word counts vary **`1.72×`** (`hin 25,643` vs. `mal 14,930`), because Dravidian languages attach suffixes onto single words. Also, both `tok/word` and `tok/char` reuse the **exact same numerator** (`len(tokens)`).
- **How does it affect the result?** "Words" do not hold meaning constant across languages, and two ratios sharing the same numerator cannot independently verify each other. Real serving cost also depends on output length, KV-cache limits, batching, and latency (Part B).

### Conceptual 4: One tokenizer (`gpt2`) and one Indic language (`hin`) overgeneralized to everything (`REPORT_v0.md` §1)
- **What is the problem?** `REPORT_v0.md` concludes poor Hindi tokenization is *"a property of the script, not the tokenizer"* and recommends routing *"all Indic traffic"*—after testing only `gpt2` and only Hindi.
- **What evidence demonstrates it?** Even under GPT-2 alone on raw FLORES-200 (`split()`, case-preserved, no NFC), Hindi (`7.82` micro `tok/word`, `0.595 tok/byte`) behaves very differently from the four Dravidian languages (**`20.71–27.46` micro `tok/word`**, **`0.979–0.997 tok/byte`**). Separating script from tokenizer requires testing multiple tokenizers (Part A3).
- **How does it affect the result?** Blaming the script misleads architecture decisions, and testing Hindi alone misses ~3× worse GPT-2 fragmentation on Dravidian scripts.

---

## 4. Suspicious-Looking Behavior That Is Actually Fine

### `add_special_tokens=False` (`fertility.py:33`) — Justified choice
- **Why it looks suspicious:** Skipping special tokens (`<s>`, `</s>`, `[CLS]`, `[SEP]`) sounds like you might be undercounting tokens.
- **Why it is actually fine:** GPT-2's `tiktoken.encode()` adds **no** start/end tokens by default. If the HuggingFace path added `+2` special tokens to every short sentence, it would unfairly penalize HuggingFace tokenizers during a content-only comparison. *(When estimating real per-request serving cost, special tokens and chat-template wrappers should be added separately.)*
- **Note on verification:** This was verified by code inspection in A2 (and runtime-checked in A3: `+2` tokens confirmed on `eng_Latn` `sid=1` for both XLM-R and IndicBERTv2).
- **Harmless dead code:** `import sys` (`line 22`) and `random.seed(1337)` (`line 25`) are unused—messy, but zero effect on any number.

---

## Summary Table

| Finding | Type | Measured Impact | Recommended Action |
|---|---|---|---|
| `split(" ")` word count | Code bug | Inflates word count on double spaces; raw FLORES Kannada **`+1.99%`** (`377` phantom words), toy `eng +1.41%` / `hin +2.01%` | Use `split()` (and note whitespace ≠ linguistic word) |
| Silent `line.lower()` | Code bug | Adds English tokens: raw FLORES `eng` **`+950` tok** (`+3.45%` macro `tok/word`), shifts `hin/eng` `6.320 → 6.109` | Preserve case by default |
| Duplicate `--corpus` IDs | Code bug | Silent overwrite turns `5.89× worse` into **`1.00× (better)`**, exit `0` | Reject duplicate IDs; handle `1.00×` as equal |
| Macro vs. micro average | Fragile choice | Micro is `0.51%–1.21%` lower on FLORES (`−27.3%` on skewed 2-line toy) | Report micro for volume/cost; label both |
| `base = langs[0]` order | Fragile choice | Reversing args flips `5.89× (worse)` ↔ `0.17× (better)` | Add explicit `--baseline` flag |
| Silent NFC normalization | Fragile choice | `0` effect on sample; raw FLORES Hindi **`+221` tok (`+0.11%`)**, Dravidian `−6` to `−39` tok | Make normalization an explicit flag |
| `len()` code points | Conceptual | Hides script structure (`tok/gc` is `1.52–1.88× tok/cp` for Indic; Dravidian hits `0.979–0.997 tok/B`) | Name denominators clearly; compare multiple in A3 |
| 10-line unaligned sample | Conceptual | Only `1/10` line-aligned, `5/10` unmatched each | Use FLORES-200 (`1,012` parallel sentences) |
| `tok/word` = cost; double-counting | Conceptual | Same 1,012 sentences vary `1.72×` in words; `tok/word` & `tok/char` share numerator | Use parallel sentences in A3 + serving logs in Part B |
| Only `gpt2` & Hindi tested | Conceptual | Dravidian is ~3× worse than Hindi even under GPT-2 (`20.7–27.5` vs `7.8` micro `tok/w`) | Test 3 tokenizers × 6 languages in A3 |
| `add_special_tokens=False` | **Justified** | Avoids adding unequal `+2` BOS/EOS tokens on short lines | Keep default `False` for content comparisons |
