# Part A1 — Corpus Manifest (FLORES-200 `devtest`)

## Why This Corpus Was Chosen

The starter sample files only contain 10 sentences per language and are not aligned line-by-line. To compare tokenizers fairly across languages, we replaced them with **FLORES-200 `devtest`**, a well-known parallel benchmark where every language translates the exact same set of sentences. It covers English, Hindi, and all four major Dravidian languages (Kannada, Tamil, Telugu, Malayalam), and downloads as a single public archive with no extra Python libraries needed.

## Source & Coverage

- **Dataset:** FLORES-200 (`facebookresearch/flores`, **CC-BY-SA 4.0** license per the upstream repository)
- **Archive URL:** `https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz` (25.6 MB, `last-modified: 14 Jul 2022`)
- **Archive SHA-256:** `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`
- **Split:** `devtest` — **1,012 aligned sentences per language** (from **281** Wikipedia-family articles)
- **Domains (`raw/metadata_devtest.tsv`):** `wikibooks` (351), `wikinews` (341), `wikivoyage` (320)

| Language | FLORES-200 Code | Sentences | Raw Chars (mean/sent) | UTF-8 Bytes (no `\n`) | Repeated `"  "` Lines | Lead/Trail Space Lines | Not-NFC Lines |
|---|---|---:|---:|---:|---:|---:|---:|
| English | `eng_Latn` | 1,012 | 131,966 (130.40) | 132,096 | 0 | 0 | 0 |
| Hindi | `hin_Deva` | 1,012 | 131,079 (129.52) | 337,094 | 6 | 18 | 93 |
| Kannada | `kan_Knda` | 1,012 | 138,140 (136.50) | 375,480 | 213 | 83 | 7 |
| Tamil | `tam_Taml` | 1,012 | 154,133 (152.31) | 421,641 | 75 | 0 | 2 |
| Telugu | `tel_Telu` | 1,012 | 132,505 (130.93) | 353,711 | 136 | 30 | 1 |
| Malayalam | `mal_Mlym` | 1,012 | 149,336 (147.57) | 411,753 | 54 | 0 | 4 |

All six files have **0** empty lines, **0** duplicate sentences, and **0** replacement/corrupt characters (`U+FFFD`).

## Alignment Check

FLORES-200 does not include an explicit `sentence_id` column inside the raw files; per its bundled `README`, every language file matches the row order of `metadata_devtest.tsv`. We verified identical line counts (1,012) across all six files and metadata, assigned 1-based `sentence_id` (`1..1012`) in the processed JSONL file, and spot-checked five rows (`1, 250, 500, 750, 1012`) to confirm the translations describe the same meaning.

## Raw vs. Processed Data & Preprocessing Decisions

- **`raw/`** keeps the downloaded tarball, `README`, `metadata_devtest.tsv`, and original `.devtest` files untouched.
- **`processed/`** stores cleaned `<lang>.txt` files and `flores200_devtest_6lang.jsonl` (text + `sentence_id` + domain metadata + `is_nfc_raw` flag).
- **`metadata/`** stores `quality_report.json` and `checksums.sha256` (16/16 verified `OK`).

**What we changed in `processed/`:** Only trimmed leading/trailing spaces and collapsed repeated internal ASCII spaces (`"  "` → `" "`). Lines changed: English `0`, Hindi `24`, Kannada `244`, Tamil `75`, Telugu `154`, Malayalam `54`.

**What we deliberately kept unchanged:**
- **No lowercasing** — so Part A2 can measure its effect separately.
- **No NFC/NFKC normalization** — raw data shows opposite NFC behavior: Hindi's 93 non-NFC lines contain precomposed nukta letters (`U+095B`) that NFC *splits* into two code points, while Dravidian non-NFC lines (1–7 per language) *combine* split vowel signs.
- **No ZWJ/ZWNJ removal** — Kannada (70 ZWJ, 458 ZWNJ), Telugu (228 ZWNJ), and Malayalam (147 ZWJ, 302 ZWNJ) use these invisible joiners for valid spelling and conjunct shaping.
- **No quote cleanup or sentence drops** — all 1,012 rows stay aligned verbatim.

## Limitations (What This Corpus Cannot Tell You)

1. **Formal prose, not chat:** Every sentence comes from edited Wikipedia-family articles. It contains no casual chat, slang, Hinglish/Kanglish code-mixing, typos, emojis, or multi-turn prompts—so live assistant traffic may tokenize differently.
2. **Small, clustered sample:** The 1,012 sentences come from only 281 source articles (~3.6 sentences/article), which is great for sentence-level comparison but misses long documents and rare-domain vocabulary.
3. **Minor upstream quirks:** Telugu contains **1,515** untransliterated ASCII letters (4–12× the other Indic files, e.g., English place/organization names), Tamil/Telugu/Malayalam contain `16`/`39`/`17` triple-quote (`"""`) export artifacts, and spot-checking caught a mistranslated city name in Tamil (`sid=750`, `Asunción` → `ஏற்றத்தின்`) and a shortened sentence in Telugu (`sid=1012`).
4. **Spot-checked alignment:** Semantic alignment was checked on 5 sentence IDs, not manually read across all 6,072 sentences.

## How to Reproduce

```bash
curl -fSL -o submission/partA/raw/flores200_dataset.tar.gz \
  https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz
submission/.venv/bin/python submission/partA/prepare_corpus.py --extract
(cd submission/partA && shasum -a 256 -c metadata/checksums.sha256)
```
