# AI Usage Log

This file honestly tracks where AI assistance was used across this assignment, what was verified programmatically against actual files/outputs, and real mistakes or surprises encountered.

## Summary by Phase

| Phase | How AI Helped | Verification Performed |
|---|---|---|
| **0 — Discovery** | Inspected workspace layout, assignment PDF, `fertility.py`, `REPORT_v0.md`, sample corpora, and `bench/`; drafted task-to-file mapping and execution plan. | Read-only shell checks on raw file bytes and `bench_log.csv` arithmetic. No tokenizer metrics claimed before `tiktoken` was installed. |
| **1 — Env & Baseline** | Created `submission/` and Python 3.13.7 `.venv`, installed `tiktoken==0.14.0`, explained `fertility.py`, ran unmodified baseline twice, drafted `NOTEBOOK.md` and `AI_USAGE.md`. | Exact reproduction of `REPORT_v0.md` (`1.27 / 0.226 / 7.45 / 1.579 / 5.89x`) across two runs; SHA-256 baseline captured for all 6 `starter_kit/` files. |
| **2 — Part A1 (Corpus)** | Selected and downloaded official FLORES-200 `devtest` tarball, wrote stdlib-only `prepare_corpus.py`, ran alignment/quality checks, drafted `corpus_manifest.md`. | Verified 1,012 aligned sentences × 6 languages against `metadata_devtest.tsv`, spot-checked 5 sentence IDs, verified 16 SHA-256 entries in `checksums.sha256`. |
| **3 — Part A2 (Audit)** | Built isolated ablation harness `audit_fertility.py` (Tests A–D, G), executed Tests E–F directly on unmodified `fertility.py`, drafted `audit_findings.md`. | Verified every claimed bug/choice against exact commands and `a2_audit_results.json`; kept `starter_kit/` untouched. |
| **4 — Part A3 (Benchmark)** | Checked HuggingFace repo availability/revisions, installed `tokenizers==1.0.0` and `huggingface-hub==2.8.0` (no model weights), wrote `benchmark_tokenizers.py`, drafted `tokenizer_comparison.md`. | Verified `0` empty tokenizations, `0` truncation, sum-of-sentence totals matching stored totals, micro recalculation across 18 pairs, and XLM-R `<unk>` root cause (`tel_Telu` `sid=855`, `U+0C56`). |
| **5 — Part A4 (Memo)** | Drafted ≤1-page `corrected_findings_memo.md` synthesizing A1–A3. | Every quoted value cross-checked against `a2_audit_results.json` and `a3_benchmark_results.json`; PDF rendering confirmed in Phase 11 (1 page Letter & A4). |
| **6–9 — Part B (B1–B4)** | Derived KV-cache bytes/token and GB vs. GiB capacity (B1), analyzed prompt-3584 preemption anomaly and cap-24 fix (B2), reconstructed `reported_tok_s` and derived `B=24` goodput two ways (B3), drafted B4 diagnostic-counter paragraph. | All arithmetic verified with Python against `model_spec.md` and all 13 rows of `bench_log.csv` (`max |diff| = 0.1932 tok/s`). |
| **10 — Part C (Memo)** | Compared SFT, `≤1B` rewriter, and prompt engineering; computed back-of-envelope GPU/reviewer/latency math; drafted `partC/memo.md`. | Arithmetic verified in Python; rendered PDF verified 1 page on US Letter & A4 via headless Chrome. |
| **11 — Final QA Fixes** | Performed read-only audit of all deliverables, caught P0/P1 discrepancies below, updated `AI_USAGE.md`, `requirements.txt`, `tokenizer_comparison.md`, `partC/memo.md`, and `benchmark_tokenizers.py`. | Re-verified `starter_kit/` SHA-256 hashes, `partA` checksums, script imports, JSON/CSV consistency, PDF page counts, and `git diff`. |

## Honest Mistakes, API Surprises & Corrections Caught

- **Phase 1 — Temporary `__pycache__` in `starter_kit/`:** A read-only helper using `sys.path.insert(0, 'starter_kit')` and `import fertility` briefly created `starter_kit/__pycache__/`. Immediately caught and removed; subsequent checks avoided importing from `starter_kit/`.
- **Phase 2 — Silent `curl -sI` inside offline sandbox:** Piping `curl -sI ... | head -n 25` returned exit code `0` with empty output because `head` succeeded. Diagnosed and re-ran with network access outside the sandbox.
- **Phase 3 — Mislabeled ZWJ example names in `audit_fertility.py`:** Two example labels (`kan_zwj_zwnj`, `mal_chillu_zwj`) actually contained `ZWJ=0, ZWNJ=1`. Caught from the script's own printout and supplemented with a separate check on real `ZWJ=1` words (`തന്\u200dറെ`, `ಗಜಿಯಾನ್\u200d\u200cಟೆಪ್\u200cನ`, `प्रतिष्\u200dठा`) rather than mislabeling ZWNJ as ZWJ.
- **Phase 4 — `tokenizers==1.0.0` API breaking changes:** Initial inspection assumed legacy `tokenizers` methods (`.get_vocab_size()`, `.encode()`, `e_no.tokens`), which failed on `tokenizers==1.0.0`. Inspected `dir()` live and switched to `Tokenizer.from_file(...).compile()` and `compiled.id_to_token()`.
- **Phase 5 — Initial A4 word-count estimate:** Draft `NOTEBOOK.md` Entry 005 initially wrote `~570 words / ~51 non-empty lines` before measuring with `wc` (`718` words). Tightened the memo to `578` words (`35` lines, `23` non-empty) and replaced the estimate with measured counts.
- **Phase 10 — Part C initial draft overflowed to 2 pages:** Relying on text length alone would have missed the page limit. Headless Chrome PDF rendering caught the overflow onto page 2; the memo was tightened ~24% (`1,021 → 774` words) and re-rendered to 1 page on both US Letter and A4.
- **Phase 11 QA audit — Real discrepancies caught & fixed:**
  1. `tokenizer_comparison.md` §5 misstated GPT-2 `cp/gc/B` macro-vs-micro range as `Within ±0.51%`; recalculating directly from `a3_benchmark_results.json` showed `−0.13% to +1.01%` (`eng_Latn` macro is `+1.01%` above micro).
  2. `requirements.txt` had not been updated after Phase 4 installed `tokenizers==1.0.0`, `huggingface_hub==2.8.0`, and 13 transitive deps.
  3. `benchmark_tokenizers.py` hard-coded `local_files_only=True`, breaking fresh clones without pre-cached tokenizer JSONs (fixed with `--offline` opt-in).
  4. `partC/memo.md` rounded SFT `5–10×` overhead to `~5–40 GPU-h` without breaking out `4.2B` (`~4–23 GPU-h`) vs. `14B` (`~11–50 GPU-h`), did not distinguish null `SE₀ ≈ 4.6%` (`z=3.29`) from observed `SE ≈ 4.4%`, and did not note that ties shrink effective non-tied `n < 120/lang`.
  5. `AI_USAGE.md` itself had fallen behind after Phase 1.

## Division of Responsibility & Human Verification Status

- **User decisions:** Phase-by-phase approvals, 6-language FLORES-200 selection, tokenizer choices (`gpt2`, `xlm-roberta-base`, `ai4bharat/IndicBERTv2-MLM-only`), Git commit/push actions (e.g., `6836725`, `affee91`, `0f15919`, `4f3a468`), and requesting the read-only QA audit before final submission.
- **AI-assisted work:** Scripts, statistical/arithmetic checks, Markdown reports, and PDF render verification listed above were drafted and executed inside this agent-assisted environment.
- **Human verification reminder:** Before the 30-minute live defense, the user should independently re-run key commands from a clean terminal and confirm they can re-derive every headline number (especially B1 KV-cache math, B3 goodput derivations, A3 `tok/parallel sentence` flip, and Part C reviewer/kill-criterion math).
