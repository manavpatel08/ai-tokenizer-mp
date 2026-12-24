# AI Usage Log

This file honestly tracks where AI assistance was used during this assignment, what was verified programmatically, and any surprises or mistakes encountered.

## Phase 0 — Workspace Discovery & Assignment Understanding
- **AI helped with:** Inspecting the workspace layout, reading `AI_Intern_Assignment_2026.pdf`, `fertility.py`, `REPORT_v0.md`, `corpus_sample/`, and `bench/`, drafting the task-to-file mapping, preliminary issue triage, and phase-wise execution plan.
- **Verification note:** Preliminary arithmetic checks on `bench_log.csv` and raw-byte checks on `corpus_sample/` were executed via shell commands in this session; no tokenizer numbers were claimed in Phase 0 because `tiktoken` was not yet installed.

## Phase 1 — Environment Setup & Original Baseline Reproduction
- **AI helped with:**
  - Setting up `submission/` and the Python 3.13.7 virtual environment (`submission/.venv`).
  - Identifying and installing the minimal dependency (`tiktoken==0.14.0` and its transitive dependencies) and pinning them in `submission/requirements.txt`.
  - Explaining `fertility.py`'s loading, preprocessing, and metric formulas.
  - Executing the unmodified `starter_kit/fertility.py` baseline twice and writing the unrounded-precision check.
  - Drafting `submission/NOTEBOOK.md` and this `AI_USAGE.md` file.
- **Surprises / minor mistake caught:** Running a read-only Python helper with `sys.path.insert(0, 'starter_kit')` and `import fertility` created a `starter_kit/__pycache__/` directory inside `starter_kit/`. This was caught and immediately removed (next time, use `python -B` / `PYTHONDONTWRITEBYTECODE=1` to avoid touching `starter_kit/`).
- **Human verification status:** All commands and outputs in Phase 1 were run directly inside this agent-assisted environment; the user has **not** yet independently re-run them from their own terminal (clean-terminal reproduction commands are provided in the Phase 1 report so the user can verify directly before the defense).
