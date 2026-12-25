# AI Usage Log

This file honestly tracks where AI helped across this assignment, what was verified against real files/outputs, and real mistakes or surprises caught along the way.

## Where AI Helped

- **Discovery & setup (Phases 0–1):** Read the assignment and starter files, planned the steps, set up the Python 3.13 virtual environment (`submission/.venv`), installed `tiktoken==0.14.0`, and ran the unmodified `fertility.py` baseline twice.
- **Part A (Phases 2–5):** Downloaded FLORES-200 `devtest` and wrote `prepare_corpus.py` (A1), wrote `audit_fertility.py` and ran the isolated audit tests (A2), installed `tokenizers==1.0.0` and `huggingface_hub==2.8.0` and wrote `benchmark_tokenizers.py` (A3), and drafted the A4 memo.
- **Part B (Phases 6–9):** Worked through the KV-cache derivation, `bench_log.csv` reconciliation, prompt-3584 preemption anomaly, two independent `B=24` goodput calculations, and the B4 diagnostic counter.
- **Part C (Phase 10):** Drafted the option comparison, back-of-envelope arithmetic, success threshold, kill criterion, and Day-1 experiment in `partC/memo.md`.
- **Final QA & simplification (Phase 11):** Audited deliverables against the PDF and raw JSON/CSV files, fixed P0/P1 gaps, verified PDF page counts via headless Chrome, and simplified the writing across Markdown reports for live-interview readability.

## Real Mistakes, Surprises & Corrections Caught

- **Temporary `__pycache__` in `starter_kit/` (Phase 1):** A read-only Python helper imported `fertility` directly and created `starter_kit/__pycache__/`. It was caught and deleted immediately; later checks avoided importing from `starter_kit/`.
- **Silent `curl -sI` failure in offline sandbox (Phase 2):** Piping `curl -sI ... | head` hid the error with exit code `0` and empty output. Caught and re-run with network access.
- **Mislabeled ZWJ example names (Phase 3):** Two test strings in `audit_fertility.py` (`kan_zwj_zwnj`, `mal_chillu_zwj`) actually had `ZWJ=0, ZWNJ=1`. Caught from the script output and checked separately on real `ZWJ=1` words from FLORES-200.
- **`tokenizers==1.0.0` API mismatch (Phase 4):** Initial inspection assumed older methods (`.get_vocab_size()`, `.encode()`, `.tokens`), which failed on `tokenizers==1.0.0`. Checked `dir()` and switched to `.compile()` and `id_to_token()`.
- **Initial word-count estimate (Phase 5):** An early `NOTEBOOK.md` note guessed `~570 words` for A4 before measuring with `wc` (`718` words). Trimmed and replaced with exact counts.
- **Part C draft overflowed onto 2 pages (Phase 10 & simplification):** Headless Chrome PDF rendering caught 2-page overflow twice when text length alone looked short; trimmed and re-verified **1 page** on both US Letter and A4.
- **QA audit catches (Phase 11):**
  - `tokenizer_comparison.md` §5 originally wrote GPT-2 macro-vs-micro `cp/gc/B` was `Within ±0.51%`; recalculating from `a3_benchmark_results.json` showed the real range is **`−0.13% to +1.01%`** (`eng_Latn` macro is `+1.01%` above micro).
  - `requirements.txt` was missing `tokenizers==1.0.0`, `huggingface_hub==2.8.0`, and 13 transitive packages added in Phase 4.
  - `benchmark_tokenizers.py` hard-coded `local_files_only=True`, which would fail on a fresh clone without cached tokenizer files (updated to download by default with `--offline` opt-in).
  - `partC/memo.md` initially wrote a rough `~5–40 GPU-h` SFT range and did not distinguish null `SE₀ ≈ 4.6%` from observed `SE ≈ 4.4%` or note that ties shrink decisive pairs.
  - This `AI_USAGE.md` file itself had stopped at Phase 1 until updated in Phase 11.

## What Was Verified vs. What I Still Need to Review

- **Programmatically verified in this environment:** `starter_kit/` SHA-256 hashes (6/6 unchanged), `partA/metadata/checksums.sha256` (16/16 `OK`), baseline `fertility.py` reproduction, A2/A3 JSON outputs (including `benchmark_tokenizers.py --offline` parity), all 13 `bench_log.csv` rows against B1–B3 formulas, `requirements.txt` exact match with `pip freeze`, and rendered 1-page PDFs for A4 and Part C on US Letter and A4.
- **User decisions:** Phase-by-phase approvals, 6-language FLORES-200 selection, tokenizer choices, asking for the read-only QA audit and writing simplification, and handling Git commits/pushes.
- **Before the live defense:** I should independently re-run the key commands from a clean terminal and make sure I can re-derive every headline number (especially B1 KV-cache math, B3 goodput, A3 `tok/parallel sentence`, and Part C reviewer capacity) without notes.
