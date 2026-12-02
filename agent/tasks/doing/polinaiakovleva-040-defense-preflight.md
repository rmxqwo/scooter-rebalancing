---
title: Role 4: preflight check for the defense laptop
paths: scripts/preflight.py, tests/test_preflight.py
done: pytest -q tests/test_preflight.py
priority: 5
---
## Context
On 03.12 at 11:00 the live demo runs on one laptop. If anything is missing there (Python version,
packages, display, fonts, benchmark files, backup GIF, PDF), we lose the 3% demo grade.
Do not modify other scripts.

## What to do
`scripts/preflight.py`: `run_checks(root) -> list[dict]` with `name`, `ok`, `detail`, `fix` for:
Python >= 3.11; numpy/matplotlib/pygame/pytest importable (versions); `benchmarks/{easy,medium,hard}.json`
pass `scripts/validate_benchmark.check_benchmark`; `scripts/demo.py --headless --frames 30` runs and
writes a screenshot; GA plan for hard computes in < 5 s; backup files exist and are non-empty:
`results/demo.gif`, `results/presentation.pdf` (warn, not fail, if missing — they are produced by other
tasks); free disk > 500 MB; screen resolution via pygame `display.Info()` when not headless (skip in
headless). CLI prints a ✅/❌ table and exits 1 if any hard check fails; `--headless` flag.

## Check
`tests/test_preflight.py`: in the repo with `--headless` all hard checks pass; a fake root in `tmp_path`
without benchmarks makes the benchmark check fail with a non-empty `fix`; missing GIF is a warning, not a
failure; output table contains every check name.
