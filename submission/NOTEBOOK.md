# Lab Notebook

Chronological log of hypotheses, experiments, results, and revisions.

---

## Entry 001 — Phase 1: Environment Setup & Original Baseline Reproduction

**Date:** 2026-12-24

### Objective
Establish a clean, reproducible Python 3.13 environment inside `submission/.venv`, install only the minimal dependency required for the default GPT-2 tokenizer (`tiktoken`), and reproduce the exact numbers in `starter_kit/REPORT_v0.md` §1 using the unmodified `starter_kit/fertility.py` before auditing or fixing anything.

### Hypothesis
Running the unmodified `starter_kit/fertility.py` with `--tokenizer gpt2` and `--corpus eng=... --corpus hin=...` on `starter_kit/corpus_sample/` will reproduce the numbers reported in `REPORT_v0.md` (`eng`: 1.27 tok/word, 0.226 tok/char; `hin`: 7.45 tok/word, 1.579 tok/char; ratio: 5.89×). Any apparent gap between `7.45 / 1.27 = 5.87×` and reported `5.89×` is expected to come from rounding full-precision values at print time rather than a discrepancy.

### Environment
- OS: macOS (arm64)
- Base Python: `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3` (`Python 3.13.7`)
- Virtual environment: `submission/.venv` (`Python 3.13.7`)
- Note: System default `python3` was Homebrew `Python 3.15.2`; Python 3.13 was chosen deliberately for reliable prebuilt wheels.
- Installed packages (`submission/requirements.txt`):
  - `tiktoken==0.14.0`
  - `regex==2026.12.23`
  - `requests==2.34.2`
  - `certifi==2026.11.20`
  - `charset-normalizer==3.5.3`
  - `idna==3.22`
  - `urllib3==2.8.1`
- No large ML frameworks (`transformers`, `torch`, `datasets`) installed yet.

### Installation & Setup Commands
```bash
mkdir -p submission/partA submission/partB submission/partC
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m venv submission/.venv
submission/.venv/bin/pip install tiktoken
```
- **Compatibility / sandbox note:** First `pip install tiktoken` attempt inside the offline sandbox failed with DNS resolution error (`[Errno 8] nodename nor servname provided, or not known`). Re-running outside the sandbox succeeded cleanly with prebuilt `macosx_11_0_arm64` wheels for `tiktoken-0.14.0` and `regex-2026.12.23`.
- **First-run encoding cache note:** The first run of `fertility.py` inside the offline sandbox also failed with `NameResolutionError` while fetching GPT-2's `vocab.bpe` and `encoder.json` from `openaipublic.blob.core.windows.net`. Running once with network access populated the local `tiktoken` cache; Run 2 succeeded offline inside the sandbox.

### Exact Experiment Command (Run 1 & Run 2)
```bash
submission/.venv/bin/python starter_kit/fertility.py \
  --corpus eng=starter_kit/corpus_sample/eng_sample.txt \
  --corpus hin=starter_kit/corpus_sample/hin_sample.txt \
  --tokenizer gpt2
```

### Observed Output

**Run 1 (exit code 0, stdout):**
```text
tokenizer: gpt2
lang      fertility (tok/word)    tok/char
------------------------------------------
eng                       1.27       0.226
hin                       7.45       1.579

hin is 5.89x the fertility of eng (worse tokenization)
```
*(stderr: empty)*

**Run 2 (offline from cache, exit code 0, stdout):**
```text
tokenizer: gpt2
lang      fertility (tok/word)    tok/char
------------------------------------------
eng                       1.27       0.226
hin                       7.45       1.579

hin is 5.89x the fertility of eng (worse tokenization)
```
*(stderr: empty)*

**Unrounded precision inspection (read-only helper call, no script edits):**
- `eng` unrounded: `fertility = 1.26520563`, `tok/char = 0.22563594`
- `hin` unrounded: `fertility = 7.44845238`, `tok/char = 1.57910822`
- Unrounded fertility ratio: `7.44845238 / 1.26520563 = 5.88714768` → prints as `5.89x`
- Rounded-input fertility ratio: `7.45 / 1.27 = 5.86614173` (`5.87x`)
- Unrounded `tok/char` ratio: `1.57910822 / 0.22563594 = 6.99847832` → rounds to `7.0x`
- Rounded-input `tok/char` ratio: `1.579 / 0.226 = 6.98672566` (`6.99x`)

### Comparison with `starter_kit/REPORT_v0.md`

| Metric | `REPORT_v0.md` | Measured (Run 1 & Run 2) | Exact Match? |
|---|---:|---:|---|
| English fertility (tok/word) | `1.27` | `1.27` (`1.26520563`) | Yes |
| Hindi fertility (tok/word) | `7.45` | `7.45` (`7.44845238`) | Yes |
| English tok/char | `0.226` | `0.226` (`0.22563594`) | Yes |
| Hindi tok/char | `1.579` | `1.579` (`1.57910822`) | Yes |
| Fertility ratio (`hin / eng`) | `5.89×` | `5.89x` (`5.88714768`) | Yes |
| `tok/char` ratio (`hin / eng`) | `7.0×` | `7.0x` (derived unrounded: `6.99847832`) | Yes (derived; not printed by script) |

### Interpretation
The hypothesis is confirmed. `REPORT_v0.md`'s printed numbers are reproduced exactly with the unmodified script and `tiktoken==0.14.0`. The apparent mismatch between `7.45 / 1.27 = 5.87×` and `5.89×` is purely from computing the ratio on unrounded floating-point values before formatting to 2 decimal places (`5.8871... → 5.89`). Note that `fertility.py` does *not* print the `tok/char` ratio; `7.0×` in `REPORT_v0.md` matches the unrounded ratio (`6.9985...`) rounded to 1 decimal place.

### Integrity Check (`starter_kit/` SHA-256)
All starter files verified unchanged before and after Phase 1:
- `fertility.py`: `93528e332d552adad2bda677e82b6615a0d024be3a529fd146c6b4756e81d9d4`
- `REPORT_v0.md`: `a461006b351881bc6c6545f855a66c6ac58664a8f4e93d6f42f8b5b436b66437`
- `corpus_sample/eng_sample.txt`: `a9a232fdaab367df3eae3476d84bb91ed092d76f32fd0b4bb54ce4f8802473ed`
- `corpus_sample/hin_sample.txt`: `8c3c668744b3ae971a7be645201746e6da98810a55014055d2d6e1658ae8f4da`
- `bench/bench_log.csv`: `e6081ebfb5898b871929773c24ae1192dcd2e1cc6bf00aea647683ad39e98b89`
- `bench/model_spec.md`: `1544a15f1e1fe2d46b78d41efa02963c631cfa2f7d4ac3b044cb2767919b67f2`

*(Minor surprise: importing `fertility` in the precision helper briefly created `starter_kit/__pycache__/`; this was immediately removed.)*

### Limitations
- Reproducing `REPORT_v0.md` only proves *consistency* with the original script, not *validity* of the script or conclusions.
- Toy sample corpora contain only 10 sentences per language, are not aligned line-by-line, and include double spaces.
- `tiktoken` requires network access on first run to cache `vocab.bpe` / `encoder.json` if not already cached locally.
- The original `tiktoken` version used by the previous intern is not recorded in `starter_kit/` (assumed compatible because GPT-2's BPE files are hash-pinned by `tiktoken`).

### Next Experiment
**Phase 2 (Part A1):** Assemble and document a proper parallel multilingual evaluation corpus (≥4 languages: English, Hindi, and ≥2 Dravidian languages) so that both the A2 audit and A3 corrected analysis can be tested on realistic data.

---

## Entry 002 — Phase 2 (Part A1): Build FLORES-200 `devtest` 6-Language Parallel Corpus

**Date:** 2026-12-24

### Objective
Replace the 10-sentence non-parallel toy files in `starter_kit/corpus_sample/` with a verified, reproducible, parallel 6-language evaluation corpus (English, Hindi, Kannada, Tamil, Telugu, Malayalam) from FLORES-200 `devtest`, preserving raw files untouched and documenting quality anomalies and corpus limitations. No tokenizer or fertility calculations are run in this phase.

### Why FLORES-200
- Industry-standard, publicly available, CC-BY-SA-4.0 many-to-many parallel benchmark created by Meta AI (`facebookresearch/flores`).
- Covers all 6 required languages (English, Hindi, and all 4 major Dravidian languages) on the exact same 1,012 source sentences, enabling apples-to-apples cross-language comparisons later.
- Direct tarball download (`flores200_dataset.tar.gz`) requires **zero** new Python dependencies beyond stdlib (`tarfile`, `hashlib`, `json`, `re`, `unicodedata`).

### Dependencies Installed
- None. Only `curl` (system) and Python 3.13.7 stdlib inside `submission/.venv`.

### Exact Commands Executed
```bash
mkdir -p submission/partA/raw submission/partA/processed submission/partA/metadata
curl -sI -L https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz | head -n 25
curl -fSL -o submission/partA/raw/flores200_dataset.tar.gz https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz
shasum -a 256 submission/partA/raw/flores200_dataset.tar.gz
tar -xzf submission/partA/raw/flores200_dataset.tar.gz -C submission/partA/raw --strip-components=2 \
  ./flores200_dataset/README ./flores200_dataset/metadata_devtest.tsv \
  ./flores200_dataset/devtest/eng_Latn.devtest ./flores200_dataset/devtest/hin_Deva.devtest \
  ./flores200_dataset/devtest/kan_Knda.devtest ./flores200_dataset/devtest/tam_Taml.devtest \
  ./flores200_dataset/devtest/tel_Telu.devtest ./flores200_dataset/devtest/mal_Mlym.devtest
submission/.venv/bin/python submission/partA/prepare_corpus.py
```

### Minor Issue / Deviation
- Initial `curl -sI` inside the offline sandbox produced empty output (exit code 0 because of `| head -n 25`); re-running header check and download with network access succeeded immediately (`25,585,843` bytes in ~3 s).
- The raw FLORES-200 archive contains `204` `.devtest` files (200 languages + 4 extra script variants) and has **no explicit `sentence_id` column** in `metadata_devtest.tsv`; per the bundled `README`, alignment is positional. We assign 1-based `sentence_id` (`1..1012`) during JSONL export.

### Verified Facts & Quality Audit Results
- Tarball SHA-256: `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6` (`last-modified: Thu, 14 Jul 2022 04:18:34 GMT`, `etag: "b6580e4f865a6cad1bb83cdbbc5f662d-4"`).
- `metadata_devtest.tsv`: `1,012` rows, `281` unique URLs; domains: `wikibooks` (`351`), `wikinews` (`341`), `wikivoyage` (`320`); `has_image`: `yes=639, no=373`; `has_hyperlink`: `yes=412, no=600`.
- All 6 languages (`eng_Latn`, `hin_Deva`, `kan_Knda`, `tam_Taml`, `tel_Telu`, `mal_Mlym`) have exactly `1,012` lines, `0` empty lines, `0` duplicates, `0` `U+FFFD`, `0` BOM, `0` control chars, `0` HTML tags/entities, and LF endings.
- **Surprises discovered in raw data:**
  1. **Asymmetric whitespace noise:** `eng_Latn` has `0` repeated-space or leading/trailing-whitespace lines, while Indic files have `6`–`213` repeated-space lines (`kan_Knda`: 213!) and `0`–`83` leading/trailing-whitespace lines.
  2. **Opposite NFC effects across scripts:** `hin_Deva` has `93` non-NFC lines where NFC *decomposes* precomposed nukta letters (e.g., `U+095B` → `U+091C U+093C`, lengthening L6 from 143 to 144 code points), whereas Dravidian non-NFC lines (`kan_Knda`: 7, `tam_Taml`: 2, `tel_Telu`: 1, `mal_Mlym`: 4) *compose* split vowel signs (shortening text).
  3. **Heavy ZWJ/ZWNJ usage:** `kan_Knda` (70 ZWJ, 458 ZWNJ), `tel_Telu` (228 ZWNJ), `mal_Mlym` (147 ZWJ, 302 ZWNJ), `hin_Deva` (2 ZWJ). Preserved verbatim.
  4. **Triple-quote `"""` artifacts:** `tam_Taml` (16 lines), `tel_Telu` (39), `mal_Mlym` (17). Preserved verbatim.
  5. **Untransliterated ASCII in `tel_Telu`:** `1,515` ASCII alphabetic code points (4–12× higher than the other Indic files, e.g., `sid=428`, `sid=208`, `sid=829`).
  6. **Translation quirks spotted during alignment spot-check:** `tam_Taml` `sid=750` translates `Asunción` as `ஏற்றத்தின்`; `tel_Telu` `sid=1012` appears truncated compared to `eng_Latn` `sid=1012`.

### Preprocessing Decisions (`submission/partA/processed/`)
- **Applied:** `strip()` + collapse repeated internal ASCII spaces (`"  "+ -> " "`). Modified lines: `eng_Latn`: 0, `hin_Deva`: 24, `kan_Knda`: 244, `tam_Taml`: 75, `tel_Telu`: 154, `mal_Mlym`: 54.
- **Not applied:** no lowercasing, no NFC/NFKC/NFD normalization, no ZWJ/ZWNJ removal, no quote rewriting, no filtering/deduplication.
- Full manifest written to `submission/partA/corpus_manifest.md`; stats & hashes saved to `submission/partA/metadata/quality_report.json` and `submission/partA/metadata/checksums.sha256`.

### Facts vs. Assumptions
- **Verified facts:** file hashes, counts, metadata distributions, Unicode/whitespace anomalies, spot-checked alignment rows (`1, 250, 500, 750, 1012`), and unchanged `starter_kit/` SHA-256 hashes.
- **Assumptions / unverified:** CC-BY-SA 4.0 license is confirmed via upstream GitHub documentation (not bundled inside the tarball `README`). Semantic alignment was spot-checked on 5 sentence IDs, not manually read across all 1,012×6 = 6,072 sentences.

### Integrity Check
- All 6 files in `starter_kit/` verified byte-identical via SHA-256 (matching Phase 1 hashes).

### Next Experiment
**Phase 3 (Part A2):** Audit `starter_kit/fertility.py` systematically under the evidence rule—isolating each suspected bug/assumption (double-space splitting, lowercasing, `len()` code points vs. graphemes/bytes, mean-of-ratios vs. micro-average, non-parallel toy corpus, NFC vs. raw, `add_special_tokens=False`, `random.seed`) with exact commands, before/after deltas, and one-sentence proofs.
