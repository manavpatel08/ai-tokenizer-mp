# Lab Notebook

Chronological record of each phase: what was done, the main result, any surprises or fixes, and where the full evidence lives.

---

## Phase 1 — Setup & Baseline Reproduction (2026-12-24)
- **What we did:** Created a Python `3.13.7` virtual environment (`submission/.venv`), installed `tiktoken==0.14.0`, and ran the unmodified `starter_kit/fertility.py` twice on the English/Hindi sample files. Saved baseline SHA-256 hashes for all 6 files in `starter_kit/`.
- **Main result:** Reproduced `REPORT_v0.md` §1 exactly on both runs — English `1.27` tok/word (`0.226` tok/char), Hindi `7.45` tok/word (`1.579` tok/char), ratio `5.89×` (unrounded `7.4485 / 1.2652 = 5.887`; `7.0×` tok/char matches unrounded `1.5791 / 0.2256 = 6.998`).
- **Surprise:** Importing `fertility` briefly created `starter_kit/__pycache__/`; removed immediately.
- **Evidence:** `submission/requirements.txt`, `starter_kit/fertility.py`, `starter_kit/REPORT_v0.md`.

## Phase 2 — Part A1: Multilingual Eval Corpus (2026-12-24)
- **What we did:** Downloaded the official FLORES-200 `devtest` tarball (`facebookresearch/flores`, CC-BY-SA 4.0) and extracted 6 languages (English, Hindi, Kannada, Tamil, Telugu, Malayalam) using `prepare_corpus.py`. Kept `raw/` untouched and saved whitespace-cleaned copies in `processed/` (no lowercasing, no NFC, no ZWJ/ZWNJ removal, no drops).
- **Main result:** **1,012 aligned sentences per language** (from 281 Wikipedia-family articles), zero empty/duplicate/corrupt lines, 16/16 checksums `OK`.
- **Surprises:** Raw files have no explicit `sentence_id` column (alignment is positional with `metadata_devtest.tsv`). Indic files contain 6–213 repeated-space lines vs. 0 in English; Hindi has 93 non-NFC lines where NFC *splits* nukta letters (`U+095B`), while Dravidian non-NFC lines (1–7) *combine* split vowel signs; Telugu has 1,515 embedded ASCII letters; Tamil/Telugu/Malayalam have `"""` artifacts; spot-checks found quirks at `tam_Taml` `sid=750` and `tel_Telu` `sid=1012`. First offline `curl -sI | head` silently returned empty output before retrying with network access.
- **Evidence:** `submission/partA/prepare_corpus.py`, `submission/partA/corpus_manifest.md`, `submission/partA/metadata/quality_report.json`, `submission/partA/metadata/checksums.sha256`.

## Phase 3 — Part A2: Audit of `fertility.py` (2026-12-24)
- **What we did:** Audited `starter_kit/fertility.py` line by line using GPT-2 only—isolated ablation tests (A–D, G) in `audit_fertility.py`, plus direct CLI tests (E–F) on the unmodified script.
- **Main result:** Confirmed **3 code bugs** (`split(" ")` phantom words: Kannada `+1.99%` / `377` words; silent `.lower()` adding `+950` English tokens / `+3.45%` macro `tok/word`; duplicate `--corpus` IDs silently turning `5.89× worse` into `1.00× better`), **3 fragile choices** (macro vs. micro, `langs[0]` arg order, silent NFC), **4 conceptual weaknesses** (code-point `len()`, unaligned 10-line sample, `tok/word` ≠ cost / shared numerator double-counting, GPT-2 & Hindi overgeneralization), and **1 justified choice** (`add_special_tokens=False` avoids uneven `+2` BOS/EOS overhead).
- **Surprises:** Lowercasing *increased* English tokens instead of decreasing them; NFC *increased* Hindi GPT-2 tokens (`+221`) while slightly *decreasing* Dravidian (`−6` to `−39`); two initial ZWJ example labels turned out to have `ZWJ=0, ZWNJ=1` and were checked separately on real `ZWJ=1` words.
- **Evidence:** `submission/partA/audit_fertility.py`, `submission/partA/audit_findings.md`, `submission/partA/metadata/a2_audit_results.json`.

## Phase 4 — Part A3: Multi-Tokenizer Benchmark (2026-12-24)
- **What we did:** Installed `tokenizers==1.0.0` and `huggingface_hub==2.8.0` (no model weights downloaded) and compared `gpt2`, `xlm-roberta-base` (250k Unigram), and `ai4bharat/IndicBERTv2-MLM-only` (250k WordPiece) across all 6 processed FLORES-200 languages (`add_special_tokens=False`, no lowercasing, no truncation).
- **Main result:** Micro `tok/parallel sentence` vs. English: **GPT-2 `7.41×–15.53×`**, **XLM-R `1.25×–1.38×`**, **IndicBERTv2 `1.05×–1.17×`** (and English tied with GPT-2 at `+0.13%`). Disproves `REPORT_v0.md` §1's claim that the penalty is inherent to Indic scripts. Chosen routing/cost metric: **micro `tok/parallel sentence` (ratio to English)**, because only parallel sentences hold meaning constant.
- **Surprises:** `tokenizers==1.0.0` required `.compile()` and `id_to_token()` instead of legacy methods. All **5** `<unk>` tokens in XLM-R came from decomposed `U+0C56` in one Telugu sentence (`sid=855`, cleared by NFC). Under GPT-2, 233 Tamil and 214 Malayalam single sentences exceeded 512 tokens.
- **Evidence:** `submission/partA/benchmark_tokenizers.py`, `submission/partA/tokenizer_comparison.md`, `submission/partA/metadata/a3_benchmark_results.json`.

## Phase 5 — Part A4: Corrected Findings Memo (2026-12-24)
- **What we did:** Wrote a ≤1-page memo summarizing corrected A1–A3 numbers, routing advice (do not deploy encoder tokenizers as chat LLMs), biggest caveat (formal text + encoder models), and live monitoring metric (`prompt_tokens + output_tokens` per request by language).
- **Validation:** Checked against A2/A3 JSONs; visually verified 1 page on Letter and A4 in Phase 11.
- **Evidence:** `submission/partA/corrected_findings_memo.md`.

## Phases 6–9 — Part B: Serving Capacity & Goodput (2026-12-24 to 2026-12-25)
- **B1 (KV cache):** Derived **`114,688 bytes/token` (`112 KiB/token`)** and **`25` concurrent `4,096`-token sequences** (decimal GB: `12.080 GB` KV pool, `105,329` tokens; binary GiB gives `28`). Decimal GB matches all 11 non-preempted `bench_log.csv` rows to 2 decimals and matches preemption leaving 25 unpreempted sequences (`32−7`, `48−23`) at `0.97` util.
- **B2 (long-context anomaly):** At `prompt_len=3584`, `reported_tok_s` peaks at `B=24` (`1,607.4`) then drops at `B=32` (`1,384.0`, `−13.9%`, 7 preempted) and `B=48` (`1,298.5`, `−19.2%`, 23 preempted). Recommended capping active long-context sequences at `max_num_seqs = 24` (predicted `~+16.1%` vs. `B=32` and `~+23.8%` vs. `B=48`).
- **B3 (misread column & goodput):** `reported_tok_s` counts **prompt + generated tokens combined**. Honest `B=24` output goodput is **`200.9 tok/s`** by two independent methods (`24×512/61.16 = 200.92` and `1,607.4×512/4,096 = 200.93`). At `B=16`, long prompts are actually `44.3%` *slower* in output goodput (`163.94` vs. `294.46`). Actual `B=48` is `162.31` output tok/s, not `~3,200`.
- **B4 (diagnostic counter):** Selected cumulative preemption-event counter (illustrative: `scheduler_preemption_events_total`), expecting `0` at `B=24`, `≥ 7` at `B=32`, and `≥ 23` at `B=48`.
- **Evidence:** `submission/partB/b1_kv_cache_reconciliation.md` through `b4_diagnostic_counter.md`.

## Phase 10 — Part C: Decision Memo (2026-12-25)
- **What we did:** Compared (a) synthetic-pair SFT, (b) ≤1B rewriter, and (c) prompt engineering under fixed limits (1× A100-80GB for 2 weeks, 1 Hindi/Kannada reviewer at 10 h/week, 3-week launch review, `$0` API budget, 6 languages).
- **Main decision:** Recommend **(c) prompt engineering first** (with a Day-5 kill criterion pivoting to a Hindi/Kannada-only LoRA pilot), because **reviewer time (20 h → 400–600 pairs), not GPU compute, is the bottleneck**.
- **Surprise / fix:** First draft spilled onto page 2 when rendered to PDF; tightened and verified **1 page** on both US Letter and A4.
- **Evidence:** `submission/partC/memo.md`.

## Phase 11 — Final QA Corrections & Simplification (2026-12-25)
- **What we did:** Ran a read-only audit, fixed all P0/P1 findings (`AI_USAGE.md` updated for all phases; `requirements.txt` pinned to all 22 installed packages; GPT-2 macro/micro range corrected from `±0.51%` to `−0.13% to +1.01%` in `tokenizer_comparison.md`; `--offline` option added to `benchmark_tokenizers.py`; Part C arithmetic clarified; A4 and Part C PDFs visually confirmed 1 page on Letter and A4), then simplified the writing across all Markdown reports for interview clarity without changing any experimental results, scripts, JSONs, CSVs, or `starter_kit/`.
- **Validation:** All 6 `starter_kit/` SHA-256 hashes unchanged; `partA/metadata/checksums.sha256` 16/16 `OK`; `benchmark_tokenizers.py --offline` produced identical results.
