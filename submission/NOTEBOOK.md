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

---

## Entry 003 — Phase 3 (Part A2): Evidence-Rule Audit of `starter_kit/fertility.py`

**Date:** 2026-12-24

### Objective
Audit `starter_kit/fertility.py` line-by-line under the evidence rule using GPT-2 (`tiktoken==0.14.0`) only, isolating each suspected implementation flaw, fragile design choice, conceptual weakness, and harmless/justified choice—without modifying `starter_kit/` and without starting Part A3's multi-tokenizer comparison.

### Dependencies Used
- Already installed in `submission/.venv` (no new packages installed): `tiktoken==0.14.0`, `regex==2026.12.23` (used for `\X` Unicode Extended Grapheme Clusters), Python 3.13.7 stdlib.

### Exact Commands Executed
```bash
# Tests E1, E2, F, F2 — directly on unmodified starter_kit/fertility.py
submission/.venv/bin/python starter_kit/fertility.py \
  --corpus eng=starter_kit/corpus_sample/eng_sample.txt \
  --corpus hin=starter_kit/corpus_sample/hin_sample.txt --tokenizer gpt2
submission/.venv/bin/python starter_kit/fertility.py \
  --corpus hin=starter_kit/corpus_sample/hin_sample.txt \
  --corpus eng=starter_kit/corpus_sample/eng_sample.txt --tokenizer gpt2
submission/.venv/bin/python starter_kit/fertility.py \
  --corpus eng=starter_kit/corpus_sample/eng_sample.txt \
  --corpus eng=starter_kit/corpus_sample/hin_sample.txt \
  --corpus hin=starter_kit/corpus_sample/hin_sample.txt --tokenizer gpt2

# Tests A, B, C, D, G + conceptual alignment check
submission/.venv/bin/python submission/partA/audit_fertility.py
```
Plus one read-only Python check inspecting real ZWJ-containing words (`mal_Mlym` `sid=6`, `kan_Knda` `sid=34`, `hin_Deva` `sid=719`) in raw FLORES-200.

### Surprises & Revised Intuitions (Key Value of the Evidence Rule!)
1. **Lowercasing direction surprised us:** It *increased* English GPT-2 tokens (`+3` on `sample_eng`, `+2.918%`; **`+950` on FLORES `eng_Latn`, `+3.450%`**; acronyms `+20.0%`; mixed case `+22.2%`) while leaving caseless Hindi unchanged (`0%` on sample, `+8` embedded-ASCII tokens on FLORES)—shrinking the `hin/eng` ratio from `6.059 → 5.887` (sample) and `6.320 → 6.109` (FLORES).
2. **NFC normalization flips sign across scripts:** On `corpus_sample/` it changed **0 lines** (zero effect on `REPORT_v0.md`). On FLORES-200 raw, NFC *increased* Hindi tokens (`+221`, `+0.1102%`, e.g., `sid=6` `219 → 221`) because Unicode's Composition Exclusion Table decomposes precomposed nukta letters (`U+095B → U+091C U+093C`), while *decreasing* Dravidian tokens (`kan −39`, `tel −15`, `mal −12`, `tam −6`; up to `−15` tokens on a single line).
3. **Minor harness quirk caught honestly:** Two initial example labels in `audit_fertility.py` (`kan_zwj_zwnj` and `mal_chillu_zwj`) contained `ZWNJ=1, ZWJ=0`; we ran a targeted follow-up check on actual `ZWJ=1` words (`തന്\u200dറെ`, `ಗಜಿಯಾನ್\u200d\u200cಟೆಪ್\u200cನ`, `प्रतिष्\u200dठा`) rather than mislabeling ZWNJ as ZWJ.
4. **GPT-2 hits near-raw-byte fallback on Dravidian scripts:** `tok/UTF-8 byte` on FLORES-200 raw is `0.979–0.997` for Kannada/Tamil/Telugu/Malayalam vs. `0.595` for Hindi and `0.205` for English.
5. **Duplicate CLI key edge case:** Test F2 silently overwrites `results['eng']` and prints `hin is 1.00x the fertility of eng (better tokenization)` with exit code `0`.

### Summary of Classifications (`submission/partA/audit_findings.md`)
- **Confirmed implementation bugs (3):** `split(" ")` (Test A), silent `line.lower()` (Test B), duplicate `--corpus` key overwrite + `ratio > 1` label (Test F).
- **Confirmed conceptual weaknesses (6):** `len(line)` code points (Test C), tiny/non-parallel 10-line sample corpus, `tok/word` ≠ serving cost (FLORES word counts vary `1.72×` across the same 1,012 sentences), single-tokenizer evaluation, `tok/word` & `tok/char` correlated double-counting, Hindi-only extrapolated to all Indic.
- **Fragile design choices (3):** macro vs. micro averaging (Test D), `base = langs[0]` arg order (Test E), silent NFC normalization (Test G).
- **Not a flaw / justified choice (1 + note):** `add_special_tokens=False` (`fertility.py:33`, code-inspected; HuggingFace runtime verification deferred to A3). Unused `import sys` and `random.seed(1337)` noted as harmless dead code.

### Limitations
- `transformers` is not installed yet, so `add_special_tokens=False` was audited via code inspection only (runtime check deferred to A3).
- Finding 12's exact micro `tok/word` values were double-checked directly against `a2_audit_results.json` (`eng 1.2348`, `hin 7.8176`, `kan 22.8202`, `tam 25.0478`, `tel 20.7086`, `mal 27.4612`). All 6 `starter_kit/` SHA-256 checksums verified unchanged.

### Next Experiment
**Phase 4 (Part A3):** Install `transformers` (+ minimal tokenizer deps) if approved, compare `gpt2` against ≥1–2 multilingual/Indic-aware open tokenizers across multiple denominators (whitespace word, grapheme cluster, UTF-8 byte, **parallel sentence**) on the 6-language FLORES-200 corpus, and identify the single decision metric for routing and cost.

---

## Entry 004 — Phase 4 (Part A3): Multi-Tokenizer & Denominator Benchmark

**Date:** 2026-12-24

- **What was benchmarked:** `gpt2` (`tiktoken`), `xlm-roberta-base` (`e73636d4f7`, SentencePiece-style Unigram, 250,002 vocab), and `ai4bharat/IndicBERTv2-MLM-only` (`8598f13fe5`, WordPiece, 250,000 vocab) on all 6 processed FLORES-200 `devtest` languages (`1,012` aligned sentences each, content-only `add_special_tokens=False`, no lowercasing, no extra NFC, no truncation). Loaded tokenizer JSON files only (no model weights).
- **Headline results (`tok/parallel sentence`, micro, ratio vs. English):**
  - `GPT-2`: `eng 26.72 (1.00×)`, `hin 198.08 (7.41×)`, `tel 346.37 (12.96×)`, `kan 362.68 (13.57×)`, `mal 405.06 (15.16×)`, `tam 415.10 (15.53×)` — disproving `REPORT_v0.md`'s claim that the penalty is inherent to the script.
  - `XLM-R`: `eng 30.30 (1.00×)`, `hin 37.77 (1.25×)`, `tel 39.90 (1.32×)`, `tam 40.87 (1.35×)`, `kan 40.99 (1.35×)`, `mal 41.70 (1.38×)`.
  - `IndicBERTv2`: `eng 26.76 (1.00×)`, `tam 28.10 (1.05×)`, `tel 28.44 (1.06×)`, `kan 29.37 (1.10×)`, `mal 29.53 (1.10×)`, `hin 31.34 (1.17×)` — most token-efficient across all 5 Indic languages and tied with GPT-2 on English (`+0.13%`).
- **Key finding on denominators:** Denominator choice flips conclusions (e.g., on IndicBERTv2, `mal_Mlym` is `1.62×` English by `tok/word`, `0.98×` by `tok/cp`, `0.35×` by `tok/byte`, and `1.10×` by `tok/parallel sentence`). Only `tok/parallel sentence` holds semantic meaning constant for routing/cost comparisons.
- **Significant issues & limitations:** All 5 `<unk>` tokens in `XLM-R` occurred in `tel_Telu` `sid=855` from decomposed `U+0C56` (resolved to `0` under NFC). `IndicBERTv2` and `XLM-R` are encoder tokenizers (not drop-in decoder LLMs), and FLORES-200 reflects formal Wikipedia prose rather than casual chat. Under GPT-2, `233` Tamil and `214` Malayalam single sentences exceeded `512` tokens (max `1,122`).
- **Detailed outputs:** `submission/partA/benchmark_tokenizers.py`, `submission/partA/metadata/a3_benchmark_results.json`, `submission/partA/tokenizer_comparison.md`.

---

## Entry 005 — Phase 5 (Part A4): Corrected Findings Memo

**Date:** 2026-12-24

- Created the ≤1-page executive memo `submission/partA/corrected_findings_memo.md` synthesizing verified A1–A3 results without rerunning or modifying earlier phases.
- Core message: reject `REPORT_v0.md` §1's 6× Hindi budget / script-blame claim (`GPT-2` `7.41×–15.53×` vs. `XLM-R` `1.25×–1.38×` and `IndicBERTv2` `1.05×–1.17×` per parallel sentence), do **not** treat encoder tokenizers (`IndicBERTv2`/`XLM-R`) as drop-in generative models, highlight domain/register + model-class mismatch as the biggest caveat, and monitor live language-segmented `prompt_tokens + output_tokens` per served request in production.
- Verified every quoted metric directly against `a2_audit_results.json` and `a3_benchmark_results.json`; confirmed memo fits cleanly on one page (`35` lines, `23` non-empty, `578` words incl. Markdown table syntax).
- `starter_kit/` and all A1–A3 outputs remain unchanged. *(Not pushed to GitHub.)*

---

## Entry 006 — Part B, Phase B1: KV Cache Capacity Reconciliation

**Date:** 2026-12-24

- Derived exact KV cache size per token from `starter_kit/bench/model_spec.md`: `2 × 28 × 8 × 128 × 2 = 114,688 bytes/token` (`112.0 KiB/token`, `448.0 MiB` per `4,096`-token sequence).
- Calculated theoretical concurrency on 1× L4 (`24`, `gpu_memory_utilization=0.92`, `4.2B` fp16 weights = `8.400e9 B`, `~1.6` non-KV overhead): **`25` concurrent `4,096`-token sequences** (`105,329` tokens, `12.080 GB`) under decimal GB vs. **`28`** (`118,497` tokens, `12.657 GiB`) under binary GiB.
- Reconciled against `bench_log.csv`: decimal GB matches all 11 non-preempted rows' `kv_cache_util` to 2 decimal places (`0.01`–`0.93`) and matches preemption leaving `25` unpreempted sequences (`32−7=25`, `48−23=25`) at `0.97`. Detailed report: `submission/partB/b1_kv_cache_reconciliation.md`.
- `starter_kit/` and all Part A files remain unchanged. *(Not committed or pushed.)*

---

## Entry 007 — Part B, Phase B2: Long-Context (`prompt_len=3584`) Throughput Anomaly

**Date:** 2026-12-24

- Analyzed all 6 rows of the `prompt_len=3584, gen_len=512` sweep in `starter_kit/bench/bench_log.csv`. `reported_tok_s` scales up to `B=24` (`1,607.4 tok/s`, `0` preemptions, `kv_cache_util=0.93`) and then **drops** at `B=32` (`1,384.0 tok/s`, `−13.9%`, `7` preempted) and `B=48` (`1,298.5 tok/s`, `−19.2%`, `23` preempted), with `kv_cache_util` pinned at `0.97` and `itl_ms_p50` flat near `~100 ms`.
- Mechanism: B1's `105,329`-token KV pool caps concurrent `4,096`-token sequences at `25`; `B=32` (`1.24×`) and `B=48` (`1.87×`) oversubscribe it, leaving exactly `25` unpreempted sequences (`32−7`, `48−23`) while preemption/eviction overhead degrades throughput and spikes `ttft_ms_p50`/`e2e_ms_p95`. Engine-internal eviction policy (recompute vs. swap) is not disclosed in the files.
- Proposed change: cap `max_num_seqs = 24` (`11.274 GB`, `0.93` util, `~7,025` tokens headroom, `0` preemptions). Predicted continuous-batching effect: `+16.1%` vs. `B=32` (`81.54 s` vs. `94.71 s`) and `+23.8%` vs. `B=48` (`122.31 s` vs. `151.41 s`, matched even by two non-overlapping `B=24` waves at `122.32 s`). Detailed report: `submission/partB/b2_long_context_anomaly.md`.
- `starter_kit/`, Part A, and B1 outputs remain unchanged. *(Not committed or pushed.)*

---

## Entry 008 — Phase 8 (Part B3): Misread Column & Honest Goodput

**Date:** 2026-12-25

- **Hypothesis:** `REPORT_v0.md` §2's two claims ("long prompts give better throughput" and "`B=48` ≈ `3,200 tok/s`") both stem from reading `reported_tok_s` (prefill + decode combined) as output-generation throughput, plus invalid linear scaling past the KV-cache ceiling.
- **Experiment:** Verified `num_requests × (prompt_len + gen_len) / wall_clock_s` against `reported_tok_s` across all 13 rows of `starter_kit/bench/bench_log.csv` and derived `B=24` (`3584/512`, `W=61.16 s`) output goodput two independent ways: direct (`24 × 512 / 61.16`) and removing prefill (`1,607.4 × 512 / 4,096`).
- **Result:** `reported_tok_s` matches total (prefill + decode) tok/s within `±0.19 tok/s` on all 13 rows. Both independent methods give **`200.9 tok/s`** for `B=24` (`200.9156` vs. `200.9250`, diff `0.0047%`). At `B=16`, long prompts show `+48.5%` *total* tok/s (`1,311.4` vs. `883.2`) only because prefill is `87.5%` vs. `66.7%`—output goodput is **`44.3%` lower** (`163.94` vs. `294.46 tok/s`). Actual `B=48` is `1,298.5` total / **`162.31` output tok/s** (`3,200` overestimates output goodput by `19.7×`).
- **Conclusion:** Report output-only goodput and workload-specific capacity separately; never pack prompts for throughput or linearly extrapolate past KV capacity. Detailed report: `submission/partB/b3_goodput_and_column_audit.md`.
- `starter_kit/`, Part A, B1, and B2 remain unchanged. *(Not committed or pushed.)*

---

## Entry 009 — Phase 9 (Part B4): Diagnostic Counter

**Date:** 2026-12-25

- Added the single-paragraph B4 answer in `submission/partB/b4_diagnostic_counter.md`, selecting the serving stack's **cumulative scheduler preemption-event counter** (illustrative generic name `scheduler_preemption_events_total`, since the serving engine is unspecified in `model_spec.md`).
- Clearly distinguished total preemption events from `bench_log.csv`'s `preempted_seqs` (*sequences preempted at least once*). Expected values on the `prompt_len=3584` sweep: **`0`** at `B=24` (`kv_cache_util=0.93`), **`≥ 7`** at `B=32` (`kv_cache_util=0.97`), and **`≥ 23`** at `B=48` (`kv_cache_util=0.97`), higher if sequences are evicted repeatedly.
- `starter_kit/`, Part A, B1, B2, and B3 remain unchanged. *(Not committed or pushed.)*

---

## Entry 010 — Phase 10 (Part C): Engineering Decision Memo

**Date:** 2026-12-25

- Created the 1-page decision memo `submission/partC/memo.md` comparing (a) SFT on synthetic pairs, (b) `≤1B` inference-time rewriter, and (c) prompt engineering across Hindi, Kannada, Tamil, Telugu, Bengali, and Marathi under the fixed constraints (`1× A100-80GB` for 2 wks, 1 HI+KN reviewer @ `10 h/wk`, launch review in 3 wks, `$0` API budget).
- Recommendation: staged **(c) prompt-engineering first** (with HI+KN-only LoRA fallback if Day-5 kill criterion trips), because **reviewer throughput (`20 h` → `400–600` pairs, `2.2%–3.3%` of `18k` synthetic pairs, `0%` of `ta/te/bn/mr`), not GPU compute (`~5–40` GPU-h vs. `~235` usable), is the binding bottleneck**.
- Verified rendered PDF page count via headless Chrome: **1 page on both US Letter and A4** (`40` lines, `774` words). Note: initial draft spilled to page 2 when rendered and was tightened ~25% before finalizing.
- `starter_kit/`, Part A, and Part B (B1–B4) remain unchanged. *(Not committed or pushed.)*

---

## Entry 011 — Phase 11: Final QA Corrections (P0 & P1)

**Date:** 2026-12-25

- Applied all P0 and P1 fixes from the read-only pre-submission QA audit without changing underlying experimental results or touching `starter_kit/`.
- Updated `submission/AI_USAGE.md` to cover Phases 0–11 honestly (incl. caught mistakes/API surprises and human-verification status) and updated `submission/requirements.txt` to pin all 22 installed packages (incl. `tokenizers==1.0.0`, `huggingface_hub==2.8.0`).
- Corrected GPT-2 `cp/gc/B` macro-vs-micro range in `submission/partA/tokenizer_comparison.md` §5 (`Within ±0.51%` → `−0.13% to +1.01%`), added explicit `+3.45%` macro `tok/word` vs. `+3.513%` total-token note for the same `+950` English lowercasing tokens, and added `--offline` flag (default download-if-needed) to `submission/partA/benchmark_tokenizers.py`.
- Tightened `submission/partC/memo.md` (`4.2B: ~4–23` GPU-h, `14B: ~11–50` GPU-h; null `SE₀ ≈ 4.6%` vs. observed `SE ≈ 4.4%`; ties shrink effective `n < 120/lang`) and visually re-verified **1 page on both US Letter and A4** for both `partA/corrected_findings_memo.md` and `partC/memo.md` *(initial post-edit Letter draft of Part C spilled 3 lines onto page 2 and was trimmed slightly before re-rendering)*.
- `starter_kit/` checksums and `partA/metadata/checksums.sha256` verified clean; nothing committed or pushed.
