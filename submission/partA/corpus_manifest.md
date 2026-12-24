# Corpus Manifest — Part A1 (FLORES-200 `devtest`, 6 Languages)

## 1. Source, Version & Licensing

- **Dataset:** FLORES-200 (Meta AI / No Language Left Behind, `facebookresearch/flores`)
- **Upstream repository:** `https://github.com/facebookresearch/flores`
- **Direct archive URL:** `https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz`
- **Archive version / revision metadata (from HTTP headers):**
  - `content-length`: `25,585,843` bytes (~24.4 MiB)
  - `last-modified`: `Thu, 14 Jul 2022 04:18:34 GMT`
  - `etag`: `"b6580e4f865a6cad1bb83cdbbc5f662d-4"`
  - `x-amz-version-id`: `KJZoZnGvyduN3osrx.67C_UQ7C9oNDic`
  - `sha256` (local tarball): `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`
- **Split:** `devtest` (`204` `.devtest` files exist in the archive; 6 selected below)
- **Retrieval method:** `curl -fSL` download of the official tarball; selective extraction via `tar` / Python `tarfile` (`prepare_corpus.py --extract`). No extra Python packages installed.
- **License & access conditions:** **CC-BY-SA 4.0** (publicly downloadable without gating or credentials, as verified via `facebookresearch/flores`). Note: the extracted `README` file inside the tarball does not restate the license text itself; license attribution comes from the upstream repository.

## 2. Selected Languages & Exact Identifiers

Verified directly from archive filenames under `./flores200_dataset/devtest/`:

| Language | Exact FLORES-200 Code | Script | Raw Filename | Sentences |
|---|---|---|---|---:|
| English | `eng_Latn` | Latin | `devtest/eng_Latn.devtest` | 1,012 |
| Hindi | `hin_Deva` | Devanagari | `devtest/hin_Deva.devtest` | 1,012 |
| Kannada | `kan_Knda` | Kannada | `devtest/kan_Knda.devtest` | 1,012 |
| Tamil | `tam_Taml` | Tamil | `devtest/tam_Taml.devtest` | 1,012 |
| Telugu | `tel_Telu` | Telugu | `devtest/tel_Telu.devtest` | 1,012 |
| Malayalam | `mal_Mlym` | Malayalam | `devtest/mal_Mlym.devtest` | 1,012 |

*(Each language has exactly one matching file prefix in `devtest/`.)*

## 3. Domain & Metadata Summary

From `raw/metadata_devtest.tsv` (`1,012` rows, columns: `URL`, `domain`, `topic`, `has_image`, `has_hyperlink`):

- **Unique source URLs:** `281`
- **Domain breakdown:**
  - `wikibooks`: `351` sentences (34.7%) *(note: described as Wikijunior in the FLORES paper; labeled `wikibooks` in the TSV)*
  - `wikinews`: `341` sentences (33.7%)
  - `wikivoyage`: `320` sentences (31.6%)
- **`has_image`:** `yes`: `639`, `no`: `373`
- **`has_hyperlink`:** `yes`: `412`, `no`: `600`

## 4. Parallel Alignment Verification

- **Source format limitation (verified fact):** The raw FLORES-200 tarball does **not** include an explicit `sentence_id` column. Per `raw/README`, `devtest/<lang>.devtest` and `metadata_devtest.tsv` store sentences in identical positional row order.
- **Verification performed:**
  1. Asserted identical row counts: `1,012` sentences in every `.devtest` file and `1,012` data rows in `metadata_devtest.tsv` (`1,013` lines incl. header).
  2. Verified no empty/whitespace-only lines or CRLF breaks shift row indices.
  3. Assigned stable 1-based `sentence_id` (`1..1012`) aligned to `metadata_devtest.tsv` in `processed/flores200_devtest_6lang.jsonl` and asserted `rec["sentence_id"] == i` across all 1,012 records.
  4. Spot-checked semantic alignment across languages on sampled rows (`sentence_id` 1, 250, 500, 750, 1012):
     - `sentence_id=1`: all 6 languages describe 4-month-old mice that used to be diabetic and are now non-diabetic.
     - `sentence_id=250`: `eng_Latn` and `hin_Deva` both report NHK stating the Kashiwazaki Kariwa nuclear power plant in Niigata prefecture operated normally.
     - `sentence_id=500`: `eng_Latn` and `hin_Deva` both describe subcultures bringing together like-minded people neglected by societal standards.
     - `sentence_id=750`: all 6 languages refer to the 1537 foundation of Asunción and Paraguay retaining indigenous identity *(see Tamil proper-noun quirk in §7)*.
     - `sentence_id=1012`: all 6 languages refer to workers getting superiors' approval *(see Telugu truncation quirk in §7)*.

## 5. Raw Data Quality Report (Unmodified `.devtest` Files)

All 6 files have `0` empty/whitespace-only lines, `0` duplicate sentences, `0` tabs, `0` non-breaking spaces (`U+00A0`), `0` replacement chars (`U+FFFD`), `0` BOM (`U+FEFF`), `0` control chars (`Cc`), `0` HTML tags/entities, and LF (`\n`) line endings with trailing newline.

| Code | File Bytes | Total Chars (Mean/Sent) | UTF-8 Bytes excl. `\n` (Mean/Sent) | Bytes/Char | Lead/Trail WS Lines | Repeated Space Lines | Not-NFC Lines | Not-NFKC Lines | ZWJ (Lines) | ZWNJ (Lines) | Triple-Quote `"""` Lines | Target-Script CP | ASCII Alpha CP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eng_Latn` | 133,108 | 131,966 (130.40) | 132,096 (130.53) | 1.0010 | 0 | 0 | 0 | 3 | 0 (0) | 0 (0) | 0 | 107,033 | 106,996 |
| `hin_Deva` | 338,106 | 131,079 (129.52) | 337,094 (333.10) | 2.5717 | 18 | 6 | 93 | 94 | 2 (2) | 0 (0) | 0 | 102,843 | 205 |
| `kan_Knda` | 376,492 | 138,140 (136.50) | 375,480 (371.03) | 2.7181 | 83 | 213 | 7 | 9 | 70 (60) | 458 (284) | 0 | 118,138 | 296 |
| `tam_Taml` | 422,653 | 154,133 (152.31) | 421,641 (416.64) | 2.7356 | 0 | 75 | 2 | 3 | 0 (0) | 0 (0) | 16 | 133,736 | 354 |
| `tel_Telu` | 354,723 | 132,505 (130.93) | 353,711 (349.52) | 2.6694 | 30 | 136 | 1 | 4 | 0 (0) | 228 (139) | 39 | 110,340 | 1,515 |
| `mal_Mlym` | 412,765 | 149,336 (147.57) | 411,753 (406.87) | 2.7572 | 0 | 54 | 4 | 4 | 147 (53) | 302 (214) | 17 | 130,742 | 120 |

### Notable Unicode & Formatting Findings (Why We Did *Not* Blindly Normalize)

- **Whitespace noise is strongly asymmetric:** `eng_Latn` has `0` repeated-space or leading/trailing-whitespace lines, whereas Indic files have `6`–`213` repeated-space lines (21% of `kan_Knda`!) and `0`–`83` leading/trailing-whitespace lines.
- **Non-NFC behaves differently in Devanagari vs. Dravidian scripts:**
  - `hin_Deva` has `93` non-NFC lines containing precomposed nukta letters such as `U+095B` (`ज़`). Because `U+095B` is in Unicode's Composition Exclusion Table, NFC actually *decomposes* it into `U+091C U+093C` (lengthening line 6 from 143 → 144 code points).
  - Dravidian non-NFC lines (`kan_Knda`: 7, `tam_Taml`: 2, `tel_Telu`: 1, `mal_Mlym`: 4) contain decomposed multi-part vowel signs that NFC *composes* (e.g., `kan_Knda` L215 `U+0CC6 U+0CC2 U+0CD5` → `U+0CCB`, 148 → 143 code points; `tam_Taml` L103 `U+0BC6 U+0BBE` → `U+0BCA`; `tel_Telu` L855 `U+0C46 U+0C56` → `U+0C48`; `mal_Mlym` L369 `U+0D47 U+0D3E` → `U+0D4B`).
  - `eng_Latn` has `0` non-NFC lines and `3` non-NFKC lines (lines 405, 724, 736: `¾`, `½`, `²`).
- **ZWJ (`U+200D`) and ZWNJ (`U+200C`) are meaningful:** Heavily used in `mal_Mlym` (147 ZWJ, 302 ZWNJ), `kan_Knda` (70 ZWJ, 458 ZWNJ), and `tel_Telu` (228 ZWNJ) for orthographic shaping (e.g., chillu/conjunct forms). They must **not** be stripped.
- **Upstream triple quotes (`"""`):** Present in `tam_Taml` (16 lines), `tel_Telu` (39), and `mal_Mlym` (17), likely CSV-escaping artifacts in the upstream dataset. Preserved verbatim so preprocessing remains conservative and transparent.
- **Embedded Latin letters:** `tel_Telu` contains `1,515` ASCII alphabetic code points (4–12× more than the other Indic files), driven by untransliterated proper nouns/phrases (e.g., `sid=428` `Machu Picchu`, `Intihuatana`, `Temple of the Sun`; `sid=208` `The Haitian Institute for Justice and Democracy`; `sid=829` `backwoods`).

## 6. Raw vs. Processed Data & Preprocessing Decisions

### Directory Layout (`submission/partA/`)
- `raw/` — **Untouched** upstream archive (`flores200_dataset.tar.gz`), `README`, `metadata_devtest.tsv`, and `devtest/<lang>.devtest`.
- `processed/` — Derived datasets produced by `prepare_corpus.py`:
  - `<lang>.txt` (6 files, 1,012 lines each)
  - `flores200_devtest_6lang.jsonl` (1,012 records with `sentence_id`, `domain`, `topic`, `url`, `has_image`, `has_hyperlink`, `text`, and per-language `is_nfc_raw`)
- `metadata/` — `quality_report.json` (raw + processed stats) and `checksums.sha256`.
- `prepare_corpus.py` — Stdlib-only reproducible extraction/audit/preprocessing script.

### Preprocessing Applied vs. Intentionally Skipped
- **Applied:** (1) `line.strip()` to remove leading/trailing whitespace; (2) `re.sub(r" +", " ", ...)` to collapse repeated internal ASCII spaces.
  - Lines modified: `eng_Latn`: `0`, `hin_Deva`: `24`, `kan_Knda`: `244`, `tam_Taml`: `75`, `tel_Telu`: `154`, `mal_Mlym`: `54`.
  - Byte/char deltas match removed spaces only (`eng_Latn`: 0, `hin_Deva`: −27, `kan_Knda`: −477, `tam_Taml`: −100, `tel_Telu`: −274, `mal_Mlym`: −71).
  - Post-processing checks: `lead_trail=0`, `multi_sp=0`, `sentence_count=1012` for all 6 languages.
- **Intentionally NOT applied:**
  - **No lowercasing** (preserves case so Phase A2 can isolate lowercasing bias).
  - **No NFC/NFKC/NFD normalization** (preserves exact upstream Devanagari nukta and Dravidian vowel-sign sequences; Phase A2/A3 can test raw vs. NFC explicitly).
  - **No ZWJ/ZWNJ stripping** (protects Indic orthography).
  - **No triple-quote rewriting** (avoids silently modifying upstream text; flagged as a caveat instead).
  - **No filtering/deduplication** (all 1,012 parallel items kept intact).

## 7. What This Corpus *Cannot* Tell You (Limitations & Caveats)

FLORES-200 `devtest` is a high-value, clean parallel benchmark, but it cannot measure everything relevant to real assistant traffic. First, **domain and register mismatch**: every sentence comes from professionally edited Wikipedia-family articles (`wikibooks`, `wikinews`, `wikivoyage`)—formal, encyclopedic prose with zero casual chat, slang, Hinglish/Kanglish code-mixing, typos, emojis, markdown, or multi-turn instructions. Real conversational traffic will behave differently, especially in Indic languages where users frequently mix Romanized words and English nouns. Second, **sample size and clustering**: 1,012 sentences come from only 281 unique source articles (roughly 3.6 sentences per article), so it captures sentence-level translation ratios well but under-represents long-context documents, rare terminology, and domain variance (and is small for estimating rare-token tail behavior). Third, **translation artifacts**: FLORES-200 is translated *from* English, producing occasional translationese, untransliterated English proper nouns (especially in `tel_Telu` with 1,515 ASCII letters), upstream `"""` quote artifacts in Tamil/Telugu/Malayalam, a mistranslated proper noun spotted in `tam_Taml` `sid=750` (`Asunción` → `ஏற்றத்தின்`), and an apparent clause truncation spotted in `tel_Telu` `sid=1012`. These quirks must be remembered when interpreting cross-language token-count differences in later phases.

## 8. Exact Reproduction Commands

```bash
# 1. Download official upstream tarball (requires internet)
mkdir -p submission/partA/raw submission/partA/processed submission/partA/metadata
curl -fSL -o submission/partA/raw/flores200_dataset.tar.gz \
  https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz

# 2. Extract raw files (verifies SHA-256), verify alignment, audit quality, and build processed data
submission/.venv/bin/python submission/partA/prepare_corpus.py --extract

# 3. Verify all raw and processed checksums
(cd submission/partA && shasum -a 256 -c metadata/checksums.sha256)
```
