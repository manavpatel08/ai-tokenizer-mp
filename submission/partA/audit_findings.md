# Part A2 — Evidence-Rule Audit of `starter_kit/fertility.py`

**Scope:** Isolated, experimentally verified audit of [starter_kit/fertility.py](file:///Users/manavpatel/Desktop/flam/starter_kit/fertility.py) using **GPT-2 (`tiktoken==0.14.0`) only** and `regex==2026.12.23` (`\X` extended grapheme clusters). Full cross-tokenizer comparison is reserved for Part A3. No file in `starter_kit/` was modified.

**Machine-readable evidence:** [submission/partA/metadata/a2_audit_results.json](file:///Users/manavpatel/Desktop/flam/submission/partA/metadata/a2_audit_results.json)  
**Audit harness:** [submission/partA/audit_fertility.py](file:///Users/manavpatel/Desktop/flam/submission/partA/audit_fertility.py)

---

## Task 1 — Line-by-Line Walkthrough of `starter_kit/fertility.py`

| Lines | Code | What it actually does |
|---|---|---|
| `20–23` | `import argparse, random, sys, unicodedata` | Imports stdlib modules. `random` is only used by `random.seed(1337)`; `sys` is never used anywhere. |
| `25` | `random.seed(1337)` | Seeds Python's PRNG, although nothing in the script performs random sampling or shuffling. |
| `28–39` | `load_tokenizer(spec)` | If `spec` starts with `"hf:"`, imports `transformers.AutoTokenizer`, loads pretrained tokenizer, returns `lambda s: tok.encode(s, add_special_tokens=False)`. Otherwise imports `tiktoken`, calls `tiktoken.get_encoding(spec)`, and returns `enc.encode`. |
| `41–51` | `read_lines(path)` | Reads UTF-8 file line-by-line, runs `raw.strip()`, skips blank lines, and silently applies `unicodedata.normalize("NFC", line)` to every line before returning the list. |
| `54–67` | `analyze(lines, encode)` | Loops over lines: lowercases (`line.lower()`), tokenizes (`encode(line)`), splits on **literal single ASCII space** (`line.split(" ")`), measures `len(line)` (**Unicode code points**, including spaces/punctuation/combining marks), appends per-line `len(tokens)/len(words)` and `len(tokens)/len(line)`, then returns the **unweighted arithmetic mean** of those per-line ratios (macro-average). |
| `70–80` | `main()` arg parsing | Accepts repeatable `--corpus LANG=PATH` (no duplicate check) and `--tokenizer` (default `"gpt2"`). |
| `87–93` | Corpus loop | Splits `spec.split("=", 1)` (safe if path contains `=`), runs `read_lines` and `analyze`, prints row immediately, then stores `results[lang] = (fert, tpc)` (silently overwriting duplicates). |
| `95–102` | Relative ratio | Sets `base = langs[0]` (depends on CLI argument order), computes `results[lang][0] / results[base][0]` using unrounded fertility only, and labels `'worse' if ratio > 1 else 'better'` (so `1.00x` prints `"better tokenization"`). |

---

## Task 2 & Task 3 & Task 4 — Detailed Findings

### Finding 1 — `line.split(" ")` creates phantom empty words and breaks on tabs (Test A)

1. **Finding title:** Whitespace word-counting bug (`split(" ")` instead of `split()`)
2. **Classification:** **Confirmed implementation bug**
3. **Exact original code location:** `starter_kit/fertility.py:62`
4. **What the original implementation does:** Splits lowercased line on a single literal ASCII space character (`" "`), producing empty string `""` elements for consecutive/leading/trailing spaces and leaving tab-separated tokens unsplit.
5. **Why it matters:** Phantom `""` items inflate the word-count denominator and artificially lower fertility. Because Indic FLORES-200 files contain far more repeated spaces than English (6–213 lines vs. 0 in English), the bug biases cross-language comparisons unevenly. *(Limitation: even `split()` only counts whitespace-delimited units, not linguistically accurate words in every language—e.g., agglutinative Dravidian compounds or hyphenated English tokens.)*
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python submission/partA/audit_fertility.py
   ```
   *(Test A holds `NFC=True` and `lowercase=True` constant and swaps only `split(" ")` vs. `split()`.)*
7. **Original measurement (`split(" ")`):**
   - Controlled strings: `"the cat  sat"` → `['the', 'cat', '', 'sat']` (**4** words, `1.000 tok/w`); `"the   cat    sat"` → **8** words (`1.000 tok/w`); `"  the cat sat  "` → **7** words (`0.857 tok/w`); `"the\tcat\tsat"` → `['the\tcat\tsat']` (**1** word, `5.000 tok/w`).
   - Sample corpora: `eng` = **79** words, macro **`1.265206`**; `hin` = **62** words, macro **`7.448452`**; ratio = **`5.887148`**.
   - FLORES-200 raw: `eng_Latn` = **21,901** words (`1.287365`); `hin_Deva` = **25,649** (`7.865102`); `kan_Knda` = **16,477** (`22.569814`); `tam_Taml` = **16,875** (`25.127005`); `tel_Telu` = **17,177** (`20.565612`); `mal_Mlym` = **15,001** (`27.584493`).
8. **Alternative measurement (`split()`):**
   - Controlled strings: all 5 cases yield `['the', 'cat', 'sat']` (**3** words); `tok/w` = `1.000`, `1.333`, `2.667`, `2.000`, `1.667`.
   - Sample corpora: `eng` = **78** words, macro **`1.283063`**; `hin` = **61** words, macro **`7.598452`**; ratio = **`5.922121`**.
   - FLORES-200 raw: `eng_Latn` = **21,901** (`1.287365`); `hin_Deva` = **25,643** (`7.866883`); `kan_Knda` = **16,100** (`23.019266`); `tam_Taml` = **16,775** (`25.252269`); `tel_Telu` = **16,938** (`20.829847`); `mal_Mlym` = **14,930** (`27.689375`).
9. **Before-and-after numerical result:**
   - Sample `eng`: `−1` phantom word (`1.265206 → 1.283063`, **`+1.411%`**). Sample `hin`: `−1` phantom word (`7.448452 → 7.598452`, **`+2.014%`**). Sample `hin/eng` ratio: `5.887148 → 5.922121` (**`+0.035`**).
   - FLORES-200 raw phantom words removed & fertility delta: `eng_Latn` `0` (`0.000%`), `hin_Deva` `6` (`+0.023%`), **`kan_Knda` `377` (`+1.991%`)**, `tam_Taml` `100` (`+0.499%`), **`tel_Telu` `239` (`+1.285%`)**, `mal_Mlym` `71` (`+0.380%`).
10. **Conclusion:** Confirmed bug. `split(" ")` systematically deflates fertility whenever repeated spaces occur, hitting Kannada and Telugu hardest on FLORES-200 raw. Fix: use `line.split()` (or collapse whitespace explicitly) while documenting that whitespace splitting is only a rough word proxy.

---

### Finding 2 — Silent lowercasing distorts English tokenization relative to caseless Indic scripts (Test B)

1. **Finding title:** Asymmetric silent lowercasing (`line.lower()`)
2. **Classification:** **Confirmed implementation bug** *(silent asymmetric input mutation affecting reported ratios)*
3. **Exact original code location:** `starter_kit/fertility.py:60`
4. **What the original implementation does:** Calls `line.lower()` on every sentence before calling `encode(line)`, discarding original casing.
5. **Why it matters:** GPT-2 is a **case-sensitive** byte-level BPE tokenizer whose vocabulary merges common capitalized words and acronyms. Lowercasing breaks those merges in English (Latin script), **increasing** English token counts, while leaving caseless Indic scripts virtually untouched (changing only embedded ASCII letters). This silently shrinks the `Indic / English` fertility ratio and does not reflect real production prompts.
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python submission/partA/audit_fertility.py
   ```
   *(Test B holds `NFC=True` and `split(" ")` constant and swaps only `lowercase=False` vs. `lowercase=True`.)*
7. **Original measurement (`lowercase=True`):**
   - Controlled examples: `capitalized` `11`, `uppercase_acronyms` (`"NASA and ISRO announced a GPU cluster update."`) `12`, `proper_nouns` `12`, `mixed_case` (`"iPhone MacBook PyTorch OpenAI GPT"`) `11`, `hindi_caseless` `61`.
   - Sample corpora: `eng` = **99** tokens, macro **`1.265206`**; `hin` = **459** tokens, macro **`7.448452`**; `hin/eng` = **`5.887148`**.
   - FLORES-200 raw: `eng_Latn` = **27,994** tokens (`1.287365`); `hin_Deva` = **200,696** (`7.865102`); `tel_Telu` = **350,848** (`20.565612`); `hin/eng` = **`6.109457`**.
8. **Alternative measurement (`lowercase=False`, case preserved):**
   - Controlled examples: `capitalized` `11`, `uppercase_acronyms` `10`, `proper_nouns` `11`, `mixed_case` `9`, `hindi_caseless` `61`.
   - Sample corpora: `eng` = **96** tokens, macro **`1.229329`**; `hin` = **459** tokens, macro **`7.448452`**; `hin/eng` = **`6.058958`**.
   - FLORES-200 raw: `eng_Latn` = **27,044** tokens (`1.244428`); `hin_Deva` = **200,688** (`7.864745`); `tel_Telu` = **350,748** (`20.559786`); `hin/eng` = **`6.319969`**.
9. **Before-and-after numerical result (effect of enabling `.lower()`):**
   - Controlled: acronyms **`+2 tok (+20.0%)`**, proper nouns **`+1 (+9.1%)`**, mixed case **`+2 (+22.2%)`**, Hindi **`0 (0.0%)`**.
   - Sample `eng`: **`+3 tokens`**, macro `+2.918%` (`1.229329 → 1.265206`); `hin`: `0` (`0.000%`). Sample `hin/eng` ratio shifts **`6.059 → 5.887` (`−0.172`, `−2.8%`)**.
   - FLORES-200 raw `eng_Latn`: **`+950 tokens`**, macro **`+3.450%`** (`1.244428 → 1.287365`). Indic deltas are tiny (embedded ASCII only): `hin_Deva` `+8 (+0.005%)`, `kan_Knda` `+22 (+0.006%)`, `tam_Taml` `+23 (+0.006%)`, `tel_Telu` `+100 (+0.028%)`, `mal_Mlym` `+11 (+0.002%)`. FLORES `hin/eng` ratio shifts **`6.320 → 6.109` (`−0.211`, `−3.3%`)**.
10. **Conclusion:** Confirmed bug. Lowercasing is counterproductive here—it *adds* ~3–3.5% noise specifically to English and artificially lowers the reported Indic/English ratio. Preserve original casing by default.

---

### Finding 3 — `len(line)` counts Unicode code points, not visual characters or UTF-8 bytes (Test C)

1. **Finding title:** Misleading character denominator (`len(line)` code points vs. grapheme clusters vs. UTF-8 bytes)
2. **Classification:** **Confirmed conceptual weakness** *(code computes Python `len()` accurately, but calling it a cross-script "character" hides script encoding structure)*
3. **Exact original code location:** `starter_kit/fertility.py:63`
4. **What the original implementation does:** Computes `chars = len(line)` (UTF-32 / Unicode code points, including spaces, punctuation, matras, viramas, nuktas, ZWJ, ZWNJ) and labels the ratio `tok/char`.
5. **Why it matters:** For ASCII English, 1 code point = 1 grapheme cluster = 1 UTF-8 byte. For Indic abugidas, vowel signs, virama, nukta, ZWJ, and ZWNJ are separate code points (`0.53–0.66` graphemes per code point) and each code point takes ~3 UTF-8 bytes (`2.57–2.76` bytes per code point). None of these three denominators is universally "right"—they answer different questions (`tok/cp` = per Unicode scalar value; `tok/gc` = per visual character; `tok/byte` = byte-level compression efficiency, crucial for byte-level BPE like GPT-2).
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python submission/partA/audit_fertility.py
   ```
   Plus ZWJ word verification:
   ```bash
   submission/.venv/bin/python -c "..." # real ZWJ words in raw FLORES-200
   ```
7. **Original measurement (`len(line)` code points, FLORES-200 raw, NFC=False, case-preserved):**
   - `eng_Latn`: `131,966` cp → `0.2049 tok/cp`
   - `hin_Deva`: `131,058` cp → `1.5296 tok/cp`
   - `kan_Knda`: `138,040` cp → `2.6616 tok/cp`
   - `tam_Taml`: `154,133` cp → `2.7261 tok/cp`
   - `tel_Telu`: `132,470` cp → `2.6479 tok/cp`
   - `mal_Mlym`: `149,336` cp → `2.7455 tok/cp`
8. **Alternative measurements (grapheme clusters via `regex \X` and UTF-8 bytes):**
   - Word examples showing divergence (incl. ZWJ & ZWNJ):
     - `eng` `"coffee"`: `cp=6, gc=6, bytes=6, tok=2`
     - `eng` `"café"` (NFC vs NFD): NFC `cp=4, gc=4, bytes=5, tok=3` vs NFD `cp=5, gc=4, bytes=6, tok=4`
     - `hin` `"हफ़्ते"`: `cp=6, gc=2, bytes=18, tok=12`
     - `hin` `"प्रतिष्\u200dठा"` (`zwj=1`): `cp=10, gc=3, bytes=30, tok=19`
     - `kan` `"ಎಪಿಸೋಡ್\u200cನಲ್ಲಿ"` (`zwnj=1`): `cp=13, gc=7, bytes=39, tok=38`
     - `kan` `"ಗಜಿಯಾನ್\u200d\u200cಟೆಪ್\u200cನ"` (`zwj=1, zwnj=2`): `cp=15, gc=7, bytes=45, tok=41`
     - `tam` `"நீரிழிவு"`: `cp=8, gc=4, bytes=24, tok=24`
     - `tel` `"ప్రస్తుతం"`: `cp=9, gc=3, bytes=27, tok=27`
     - `mal` `"തന്\u200dറെ"` (`zwj=1`): `cp=6, gc=2, bytes=18, tok=17`
     - `mal` `"സ്ഥാപിതമായത് മുതൽ\u200c"` (`zwnj=1`): `cp=18, gc=10, bytes=52, tok=51`
   - FLORES-200 raw corpus:

     | Lang | `tok/cp` | `tok/gc` (`\X`) | `tok/UTF-8 B` | `gc/cp` | `B/cp` |
     |---|---:|---:|---:|---:|---:|
     | `eng_Latn` | 0.2049 | 0.2049 | 0.2047 | 1.000 | 1.001 |
     | `hin_Deva` | 1.5296 | 2.3322 | 0.5947 | 0.656 | 2.572 |
     | `kan_Knda` | 2.6616 | 4.0655 | 0.9788 | 0.655 | 2.719 |
     | `tam_Taml` | 2.7261 | 4.2134 | 0.9965 | 0.647 | 2.736 |
     | `tel_Telu` | 2.6479 | 4.5811 | 0.9918 | 0.578 | 2.670 |
     | `mal_Mlym` | 2.7455 | 5.1626 | 0.9957 | 0.532 | 2.757 |

9. **Before-and-after numerical result:** Switching from `tok/cp` to `tok/gc` leaves English unchanged (`1.00×`) while increasing Indic numbers by `1.52×` (`hin`) to `1.88×` (`mal`). Switching to `tok/byte` reveals GPT-2 runs near **~1 token per UTF-8 byte (`0.979–0.997`)** for all four Dravidian languages (virtually no multi-byte merging), versus `0.595` for Hindi and `0.205` for English.
10. **Conclusion:** `tok/cp` conflates script encoding with tokenizer compression. Report the exact denominator used (grapheme clusters, UTF-8 bytes, etc.) and never compare raw `len()` across scripts as if one code point equals one character.

---

### Finding 4 — Macro averaging (`mean(tok_i/w_i)`) differs from corpus micro averaging (`sum(tok)/sum(w)`) (Test D)

1. **Finding title:** Unweighted macro-average of per-line ratios
2. **Classification:** **Fragile design choice** *(not a crash/bug—it answers "mean per-line ratio", not "total corpus tokens per word")*
3. **Exact original code location:** `starter_kit/fertility.py:64–67`
4. **What the original implementation does:** Averages per-line `len(tokens) / len(words)` equally regardless of sentence length.
5. **Why it matters:** Short sentences carry disproportionate weight in a macro-average. For total cost/capacity over a stream of requests, **micro-averaging** (`sum(tokens) / sum(words)`) weights every word/token by actual volume.
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python submission/partA/audit_fertility.py
   ```
   *(Test D holds `NFC=True`, `lowercase=True`, `split(" ")` constant.)*
7. **Original measurement (macro):**
   - Controlled 2-line English toy (`"Okay."` [1w, 2tok] + 17-word sentence [17w, 18tok]): **`1.529412`**.
   - Sample `eng`: **`1.265206`**; `hin`: **`7.448452`**.
   - FLORES-200 raw: `eng_Latn` **`1.287365`**, `hin_Deva` **`7.865102`**, `kan_Knda` **`22.569814`**, `tam_Taml` **`25.127005`**, `tel_Telu` **`20.565612`**, `mal_Mlym` **`27.584493`**.
8. **Alternative measurement (micro):**
   - Controlled 2-line English toy: `20 / 18` = **`1.111111`**.
   - Sample `eng`: **`1.253165`**; `hin`: **`7.403226`**.
   - FLORES-200 raw: `eng_Latn` **`1.278206`**, `hin_Deva` **`7.824711`**, `kan_Knda` **`22.297020`**, `tam_Taml` **`24.900385`**, `tel_Telu` **`20.425453`**, `mal_Mlym` **`27.331111`**.
9. **Before-and-after numerical result (micro − macro):**
   - Toy example: **`−0.418301` (`−27.3%`)**.
   - Sample: `eng` `−0.012041` (`−0.952%`), `hin` `−0.045227` (`−0.607%`).
   - FLORES-200 raw: consistently lower by **`−0.514%` to `−1.209%`** (`kan_Knda`: `−0.273`, `mal_Mlym`: `−0.253`, `tam_Taml`: `−0.227`, `tel_Telu`: `−0.140`).
10. **Conclusion:** Moderate impact (~0.5–1.2%) on FLORES-200, potentially much larger on skewed chat lengths (as shown by the 27.3% toy delta). Always state whether ratios are macro or micro, and prefer micro-averaging when estimating total token volume.

---

### Finding 5 — Baseline depends silently on CLI argument order (Test E)

1. **Finding title:** Implicit baseline selection (`base = langs[0]`)
2. **Classification:** **Fragile design choice**
3. **Exact original code location:** `starter_kit/fertility.py:95–102`
4. **What the original implementation does:** Picks the first `--corpus` argument as the comparison denominator (`base = langs[0]`) without an explicit `--baseline` flag.
5. **Why it matters:** Reordering identical arguments flips the summary ratio and narrative (`worse` ↔ `better`), which can confuse automated pipelines or readers copying a CLI invocation.
6. **Exact commands used to test it:**
   ```bash
   submission/.venv/bin/python starter_kit/fertility.py \
     --corpus eng=starter_kit/corpus_sample/eng_sample.txt \
     --corpus hin=starter_kit/corpus_sample/hin_sample.txt --tokenizer gpt2

   submission/.venv/bin/python starter_kit/fertility.py \
     --corpus hin=starter_kit/corpus_sample/hin_sample.txt \
     --corpus eng=starter_kit/corpus_sample/eng_sample.txt --tokenizer gpt2
   ```
7. **Original measurement (`eng` first):** `eng=1.27`, `hin=7.45` → `hin is 5.89x the fertility of eng (worse tokenization)`.
8. **Alternative measurement (`hin` first):** `hin=7.45`, `eng=1.27` → `eng is 0.17x the fertility of hin (better tokenization)`.
9. **Before-and-after numerical result:** Per-language values unchanged (`1.27`, `7.45`); printed ratio flips from **`5.89x`** to **`0.17x`** (`1 / 5.8871 = 0.1699`).
10. **Conclusion:** Individual values are order-invariant, but the printed baseline ratio depends strictly on argument order. Add an explicit `--baseline` flag in a corrected script.

---

### Finding 6 — Duplicate language IDs silently overwrite results and mislabel `1.00x` as "better" (Test F)

1. **Finding title:** Unvalidated duplicate `--corpus` language keys + `ratio > 1` label edge case
2. **Classification:** **Confirmed implementation bug** *(input validation / silent state overwrite)*
3. **Exact original code location:** `starter_kit/fertility.py:87–93` and `starter_kit/fertility.py:100–102`
4. **What the original implementation does:** Stores results in a plain dict keyed by `lang` (`results[lang] = (fert, tpc)`) without checking for duplicate keys, and formats the comparison label using `'worse' if ratio > 1 else 'better'`.
5. **Why it matters:** Passing the same `lang` code twice prints both rows, silently overwrites the first value when computing ratios, and emits zero error/warning. In Test F2, Hindi is compared against the overwritten `eng` entry (actually `hin_sample.txt`) and reported as `1.00x ... (better tokenization)`.
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python starter_kit/fertility.py \
     --corpus eng=starter_kit/corpus_sample/eng_sample.txt \
     --corpus eng=starter_kit/corpus_sample/hin_sample.txt \
     --corpus hin=starter_kit/corpus_sample/hin_sample.txt \
     --tokenizer gpt2
   ```
7. **Original output (exact stdout, exit code 0, stderr empty):**
   ```text
   tokenizer: gpt2
   lang      fertility (tok/word)    tok/char
   ------------------------------------------
   eng                       1.27       0.226
   eng                       7.45       1.579
   hin                       7.45       1.579

   hin is 1.00x the fertility of eng (better tokenization)
   ```
8. **Expected / corrected behavior:** Reject duplicate `lang` codes immediately with a non-zero exit error (and handle `ratio == 1` as `"identical"`/`"equal"`, not `"better"`).
9. **Before-and-after numerical result:** Intended `hin/eng` ratio is `5.89x (worse)`; duplicate-key overwrite silently turns it into **`1.00x (better)`**.
10. **Conclusion:** Confirmed bug. Validate unique language identifiers before running analysis.

---

### Finding 7 — Silent NFC normalization has zero effect on sample files, tiny opposite-signed effects on FLORES-200 (Test G)

1. **Finding title:** Silent `unicodedata.normalize("NFC", line)` preprocessing
2. **Classification:** **Fragile design choice** *(not a major distortion on these datasets—zero effect on `corpus_sample/` and ≤0.11% total on FLORES-200—but silent and direction-reversing across scripts)*
3. **Exact original code location:** `starter_kit/fertility.py:49`
4. **What the original implementation does:** Applies Unicode NFC normalization to every input line silently inside `read_lines()`.
5. **Why it matters:** NFC is often assumed to "shorten/clean" text, but Unicode's Composition Exclusion Table causes NFC to **decompose** Devanagari precomposed nukta letters (`U+095B` → `U+091C U+093C`), *increasing* code points, bytes, and GPT-2 tokens—while **composing** split Dravidian vowel signs, *decreasing* them. Applying normalization silently hides these differences.
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python submission/partA/audit_fertility.py
   ```
   *(Test G holds `lowercase=False` and `split()` constant and toggles `nfc=False` vs. `nfc=True`.)*
7. **Original measurement (`NFC=True`) vs. 8. Alternative (`NFC=False`, raw):**
   - `starter_kit/corpus_sample/`: **0 lines changed** in both `eng_sample.txt` and `hin_sample.txt` (zero numerical effect on `REPORT_v0.md`).
   - FLORES-200 raw corpus:

     | Lang | Non-NFC Lines | `tok(raw)` | `tok(NFC)` | `Δ tok` (%) | `Δ cp` | Example `sid`: cp / bytes / GPT-2 tok |
     |---|---:|---:|---:|---:|---:|---|
     | `eng_Latn` | 0 | 27,044 | 27,044 | `0` (0.0000%) | 0 | — |
     | `hin_Deva` | 93 | 200,467 | 200,688 | **`+221` (+0.1102%)** | `+122` | `sid=6`: `143→144`, `367→370`, `219→221 (+2)` |
     | `kan_Knda` | 7 | 367,405 | 367,366 | **`−39` (−0.0106%)** | `−13` | `sid=215`: `148→143`, `396→381`, `388→373 (−15)` |
     | `tam_Taml` | 2 | 420,177 | 420,171 | `−6` (−0.0014%) | `−2` | `sid=103`: `181→180`, `497→494`, `497→494 (−3)` |
     | `tel_Telu` | 1 | 350,763 | 350,748 | `−15` (−0.0043%) | `−5` | `sid=855`: `191→186`, `521→506`, `521→506 (−15)` |
     | `mal_Mlym` | 4 | 409,995 | 409,983 | `−12` (−0.0029%) | `−4` | `sid=369`: `125→124`, `341→338`, `341→338 (−3)` |

9. **Before-and-after numerical result:** Zero change on `corpus_sample/`. On FLORES-200 raw, NFC increases Hindi tokens by `+221 (+0.110%)` and decreases Dravidian tokens by `−6` to `−39` (`−0.001%` to `−0.011%`), with individual lines shifting by up to `−15` tokens.
10. **Conclusion:** **Not** the cause of `REPORT_v0.md`'s errors (zero effect on the sample files, tiny aggregate effect on FLORES-200), but make NFC an explicit, logged flag (`--normalize {none,nfc}`) rather than hiding it inside `read_lines()`.

---

### Finding 8 — Sample corpus is tiny (10 lines) and NOT parallel line-by-line (Task 3A)

1. **Finding title:** Tiny, misaligned toy sample corpus treated as parallel
2. **Classification:** **Confirmed conceptual weakness** *(data validity flaw)*
3. **Exact original code location:** `starter_kit/corpus_sample/{eng,hin}_sample.txt` (referenced by `REPORT_v0.md` §1)
4. **What the original implementation does:** Evaluates 10 English lines and 10 Hindi lines independently and compares their averages as if they represent equivalent content.
5. **Why it matters:** Direct line-by-line comparison shows only **1/10** matches at the same index (`L3`), **4/10** are shuffled (`ENG 4↔HIN 7`, `ENG 5↔HIN 6`, `ENG 7↔HIN 10`, `ENG 8↔HIN 4`), and **5/10** per language have no counterpart at all. Comparing unrelated sentences confounds tokenizer efficiency with topic, length, and proper-noun differences (e.g., `"NASA and ISRO"` / `"GPU cluster"` only exist in English).
6. **Exact command used to test it:**
   ```bash
   submission/.venv/bin/python submission/partA/audit_fertility.py
   ```
   *(plus full inspection of `corpus_sample/` in Phase 0 and `corpus_manifest.md` in Phase 2).*
7. **Original measurement:** 10 sentences per language, 1/10 line-aligned, 5/10 unmatched per language.
8. **Alternative dataset (Phase 2 manifest):** FLORES-200 `devtest` — **1,012** parallel sentences per language across **6** languages (`281` unique URLs, 3 domains), verified aligned with `metadata_devtest.tsv`.
9. **Before-and-after numerical result:** Sample size increases **`10 → 1,012` (101.2×)** and language coverage increases **`2 → 6` (3×)**. *(Cross-language GPT-2 `hin/eng` ratio on aligned FLORES-200 raw with original settings is `7.865 / 1.287 = 6.11×` vs. `5.89×` on the 10-line toy sample.)*
10. **Conclusion:** Confirmed conceptual flaw. Never derive routing or budgeting decisions from 10 unaligned smoke-test sentences.

---

### Finding 9 — Equating `tok/word` fertility directly with serving cost (Task 3B)

1. **Finding title:** Treating fertility (`tok/word`) as a direct serving-cost multiplier
2. **Classification:** **Confirmed conceptual weakness**
3. **Exact original code location:** `starter_kit/REPORT_v0.md` §1 (*"Serving Hindi will cost us roughly 6× more per request"*)
4. **What the original implementation does:** Multiplies the English-to-Hindi `tok/word` ratio directly into a serving-cost claim.
5. **Why it matters:** `tok/word` does not hold meaning constant across languages (a word in agglutinative Dravidian languages packs suffixes/postpositions that take multiple words in English or Hindi—notice FLORES-200 raw has `25,643` Hindi words vs. `14,930` Malayalam words for the *exact same* 1,012 sentences!). Furthermore, serving cost depends on total prompt tokens, output tokens, system-prompt overhead, KV-cache memory, batching/preemption, prefill vs. decode latency, throughput, and actual token-count ratios on real user queries—not `tok/word` alone. *(No cost multiplier is claimed here.)*
6. **Exact command used to test it:** Verified word-count divergence on the aligned 1,012 FLORES-200 sentences via `submission/partA/audit_fertility.py` (`words_whitespace`).
7. **Original assumption:** Equal words ≈ equal semantic content (`REPORT_v0.md` §1).
8. **Observed evidence (identical 1,012 parallel sentences):** `hin_Deva` has **25,643** whitespace words vs. `eng_Latn` **21,901** vs. `tel_Telu` **16,938** vs. `tam_Taml` **16,775** vs. `kan_Knda` **16,100** vs. `mal_Mlym` **14,930**.
9. **Before-and-after numerical result:** Word counts differ by up to **1.72×** (`25,643 / 14,930`) for the **same exact meaning**!
10. **Conclusion:** Confirmed conceptual weakness. "Words" are not a constant semantic unit across languages, and serving cost cannot be read off `tok/word` alone.

---

### Finding 10 — Single-tokenizer evaluation (`gpt2` only) overgeneralizes to "the script" (Task 3C)

1. **Finding title:** Attributing GPT-2's tokenization inefficiency to the Devanagari script itself
2. **Classification:** **Confirmed conceptual weakness**
3. **Exact original code location:** `starter_kit/REPORT_v0.md` §1 (*"This is a property of the script, not the tokenizer."*)
4. **What the original implementation does:** Evaluates only `--tokenizer gpt2` (a 50k English-centric byte-level BPE tokenizer from 2019) and generalizes to *"any tokenizer will struggle"*.
5. **Why it matters:** Measuring only one tokenizer cannot separate a property of the *script* from a property of that tokenizer's *vocabulary and training corpus*. *(Full multi-tokenizer comparison is intentionally deferred to Part A3.)*
6. **Exact command used to test it:** Verified `starter_kit/REPORT_v0.md` §1 cites only `--tokenizer gpt2`; FLORES-200 `tok/byte` evidence in Test C shows `hin_Deva` achieves `0.595 tok/B` while Dravidian languages sit at `0.979–0.997 tok/B` (near raw byte fallback).
7. **Original measurement:** Only `gpt2` tested.
8. **Alternative:** Deferred to **Part A3** (multilingual/Indic-aware tokenizers vs. `gpt2`).
9. **Before-and-after numerical result:** N/A in Part A2 (strictly scoped to GPT-2).
10. **Conclusion:** Confirmed conceptual weakness (unsupported generalization). Testing ≥2 tokenizers is required in Part A3.

---

### Finding 11 — Treating `tok/word` and `tok/char` as independent corroboration (Task 3D)

1. **Finding title:** Double-counting correlated metrics as "robust" validation
2. **Classification:** **Confirmed conceptual weakness**
3. **Exact original code location:** `starter_kit/REPORT_v0.md` §1 (*"the two metrics agree, so the result is robust."*)
4. **What the original implementation does:** Presents `tok/word` (5.89×) and `tok/char` (7.0×) as independent confirmation of the same conclusion.
5. **Why it matters:** Both metrics share the **exact same numerator** (`len(tokens)`) on the **exact same 10-line files** with the **exact same tokenizer** (`gpt2`). Changing the denominator (`words` vs. `code points`) does not create an independent experiment—it simply rescales the same numerator!
6. **Exact command used to test it:** Code inspection (`starter_kit/fertility.py:61–65`) + `audit_fertility.py` (`total_tokens` is identical in both ratios).
7. **Original measurement:** `hin/eng` `tok/word` = `5.89×`, `tok/char` = `7.0×`.
8. **Alternative:** True robustness requires independent corpora, multiple tokenizers, aligned denominators, and end-to-end serving checks.
9. **Before-and-after numerical result:** Numerator `len(tokens)` correlation = identical source vector (single variable measured twice).
10. **Conclusion:** Confirmed conceptual weakness. Agreement between two ratios sharing the same numerator cannot validate either the corpus, the tokenizer choice, or the cost claim.

---

### Finding 12 — English/Hindi-only evaluation cannot generalize to Dravidian languages (Task 3E)

1. **Finding title:** Extrapolating Hindi (Devanagari) results to "all Indic traffic"
2. **Classification:** **Confirmed conceptual weakness**
3. **Exact original code location:** `starter_kit/REPORT_v0.md` §1 (*"route all Indic traffic to a separate Indic-specialized tokenizer/model"*)
4. **What the original implementation does:** Tests only Hindi (`hin_Deva`) yet recommends routing **all Indic traffic**.
5. **Why it matters:** Hindi is Indo-Aryan (Devanagari script), whereas Kannada, Tamil, Telugu, and Malayalam are Dravidian (four distinct scripts, more agglutinative morphology, heavy ZWJ/ZWNJ). As Test C already demonstrates even under GPT-2 alone, Hindi behaves very differently from all four Dravidian languages (`0.595 tok/B` vs. `0.979–0.997 tok/B`; `7.87 tok/word` vs. `20.57–27.58 tok/word`).
6. **Exact command used to test it:** `submission/.venv/bin/python submission/partA/audit_fertility.py` (FLORES-200 raw `gpt2` sweep across all 6 languages).
7. **Original measurement:** Hindi only (`7.45 tok/word`, `1.579 tok/cp` on toy sample).
8. **Alternative (Phase 2 FLORES-200 corpus):** Covers 6 languages (English, Hindi, Kannada, Tamil, Telugu, Malayalam).
9. **Before-and-after numerical result (GPT-2, FLORES-200 raw, `split()`, case-preserved, NFC=False):** micro `tok/word`: `eng_Latn` = **`1.23`** (`1.2348`), `hin_Deva` = **`7.82`** (`7.8176`, `0.595 tok/B`), vs. `kan_Knda` = **`22.82`** (`22.8202`), `tam_Taml` = **`25.05`** (`25.0478`), `tel_Telu` = **`20.71`** (`20.7086`), `mal_Mlym` = **`27.46`** (`27.4612`) — macro `split()` in Test A (`NFC=True, lower=True`) was `hin 7.87` vs. `20.83–27.69`.
10. **Conclusion:** Confirmed conceptual weakness. Evaluating Hindi alone misses ~3× worse GPT-2 tokenization on Dravidian scripts.

---

### Finding 13 — `add_special_tokens=False` is intentional and justified (Task 4)

1. **Finding title:** Omitting special tokens in HuggingFace `encode()` (`add_special_tokens=False`)
2. **Classification:** **Not a flaw / justified choice**
3. **Exact original code location:** `starter_kit/fertility.py:33`
4. **What the original implementation does:** Calls `tok.encode(s, add_special_tokens=False)` on the `hf:` tokenizer path.
5. **Why it matters:** Special tokens (like `BOS`, `EOS`, `<s>`, `</s>`, `[CLS]`, `[SEP]`) are framing markers added once per sequence by a model template, not representations of content words. On short sentences, including them adds a fixed `+1` or `+2` tokens per line—inflating short-sentence fertility unequally across tokenizer families (since GPT-2's `tiktoken.encode()` adds no BOS/EOS by default!). Excluding them keeps content-only comparisons fair across `tiktoken` and HuggingFace tokenizers. *(When to include them instead: when modeling end-to-end single-request prompt/chat token billing, where BOS/EOS/chat-template tokens are actually served.)*
6. **Exact command used to test it:** Direct code inspection of `starter_kit/fertility.py:33` and `37` (`transformers` is intentionally not installed in Phase 3; GPT-2-only scope).
7. **Original measurement:** N/A (code behavior inspection; HuggingFace runtime verification deferred to Part A3 when `transformers` is installed).
8. **Alternative:** Keeping `add_special_tokens=False` for content tokenization comparisons; optionally adding a separate explicit `--include-special-tokens` mode for full-request billing estimates.
9. **Before-and-after numerical result:** Not measured in A2 (`transformers` not installed; recorded honestly as code-inspected rather than fabricated).
10. **Conclusion:** **Not a bug.** Looks suspicious at first glance ("wait, why skip special tokens?"), but is actually the right default for apples-to-apples content fertility comparisons.

*(Code cleanliness note — NOT a measurement flaw: `import sys` on line 22 and `random.seed(1337)` on line 25 are unused dead code. They look suspicious when auditing for hidden randomness, but have zero effect on any output.)*

---

## Task 6 — Findings Summary Table

| Finding | Classification | Experiment performed | Measured impact | Action required |
|---|---|---|---|---|
| 1. `line.split(" ")` word count | **Confirmed implementation bug** | Test A (`audit_fertility.py`) on toy + 5 controlled strings + FLORES-200 raw | Sample: `eng +1.411%`, `hin +2.014%`. FLORES raw: **`kan +1.991%` (377 phantom words)**, `tel +1.285%` (239), `tam +0.499%` (100), `mal +0.380%` (71), `hin +0.023%` (6), `eng 0.000%`. Tabs unsplit (`1` vs `3`). | Replace with `split()` (and note whitespace ≠ linguistic word). |
| 2. Silent `line.lower()` | **Confirmed implementation bug** | Test B (`audit_fertility.py`) on 5 controlled strings + sample + FLORES-200 raw | Increases English GPT-2 tokens: acronyms `+20.0%`, sample `eng +3 tok (+2.918%)`, FLORES `eng +950 tok (+3.450%)`. Caseless `hin` ~0%. Shifts `hin/eng` ratio `6.059→5.887` (sample), `6.320→6.109` (FLORES). | Remove silent lowercasing; preserve case by default. |
| 3. `len(line)` code-point denominator | **Confirmed conceptual weakness** | Test C (`audit_fertility.py` + real ZWJ word check) | `gc/cp` = `1.000` (`eng`) vs `0.532–0.656` (Indic); `tok/gc` is `1.52–1.88×` `tok/cp` for Indic. `tok/B` exposes Dravidian byte fallback (`0.979–0.997`). | Explicitly label denominators; report graphemes/bytes/parallel sentence in A3. |
| 4. Macro vs. micro averaging | **Fragile design choice** | Test D (`audit_fertility.py`) | Toy skewed lengths: `−27.3%`. Sample: `−0.61%` to `−0.95%`. FLORES raw: `−0.514%` to `−1.209%`. | Report micro-average for volume/cost; label aggregation method clearly. |
| 5. `base = langs[0]` arg order | **Fragile design choice** | Test E (CLI reversed args on `starter_kit/fertility.py`) | Individual values unchanged; printed ratio flips `5.89x (worse)` ↔ `0.17x (better)`. | Add explicit `--baseline LANG` flag. |
| 6. Duplicate language IDs + `ratio > 1` label | **Confirmed implementation bug** | Test F (duplicate `--corpus eng=...` on `starter_kit/fertility.py`) | Silently overwrites `results['eng']`, prints `hin is 1.00x the fertility of eng (better tokenization)`, exit 0. | Raise validation error on duplicate IDs; handle `ratio == 1` properly. |
| 7. Silent NFC normalization | **Fragile design choice** | Test G (`audit_fertility.py`, raw vs. NFC) | Sample: `0` lines changed (`0%`). FLORES raw: `hin +221 tok (+0.110%)` (decomposes nukta!), Dravidian `−6` to `−39 tok` (`−0.001%` to `−0.011%`), up to `−15 tok` on single lines. | Make normalization an explicit opt-in CLI flag (`--normalize {none,nfc}`). |
| 8. 10-line non-parallel sample corpus | **Confirmed conceptual weakness** | Phase 0/2 inspection + Test Conceptual A | Only `1/10` line-aligned, `4/10` shuffled, `5/10` unmatched per language. | Replace with Phase 2 FLORES-200 6-lang parallel corpus (`1,012` aligned rows). |
| 9. `tok/word` equated to serving cost | **Confirmed conceptual weakness** | Parallel word-count check across FLORES-200 | Same 1,012 sentences vary `1.72×` in word count (`hin 25,643` vs `mal 14,930`). | Move to parallel-sentence/byte analysis in A3 + serving logs in Part B. |
| 10. Single tokenizer (`gpt2` only) | **Confirmed conceptual weakness** | Report inspection + Test C `tok/B` | Cannot separate script properties from GPT-2's English-centric BPE vocab. | Test ≥2 tokenizers (incl. Indic/multilingual) in Part A3. |
| 11. `tok/word` & `tok/char` double-counting | **Confirmed conceptual weakness** | Code inspection + formula check | Both reuse exact same `len(tokens)` numerator; not independent validation. | Stop citing denominator-variants as independent proof. |
| 12. Hindi-only generalized to all Indic | **Confirmed conceptual weakness** | FLORES-200 GPT-2 sweep (`audit_fertility.py`) | Dravidian languages show ~3× higher GPT-2 `tok/word` (`20.8–27.7` macro `split()`) and near-1.0 `tok/B` vs `hin` `0.595 tok/B`. | Evaluate all 6 languages in Part A3. |
| 13. `add_special_tokens=False` | **Not a flaw / justified choice** | Code inspection (`fertility.py:33`) | Intentional for content-only comparison without BOS/EOS noise on short lines. | Keep default `False` for content comparisons; document & optionally expose flag for billing estimates. |
| *(Note)* `import sys`, `random.seed(1337)` | **Not a flaw (dead code)** | Code inspection (`fertility.py:22,25`) | Zero numerical effect. | Optional cleanup only. |
