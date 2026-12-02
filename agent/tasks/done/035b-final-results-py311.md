---
title: Role 5: regenerate results/ and slides with Python 3.11 (retry of 035) + fix reorder bullet
paths: results/summary.md, results/metrics.json, results/easy_greedy.json, results/easy_sa.json, results/easy_ga.json, results/medium_greedy.json, results/medium_sa.json, results/medium_ga.json, results/hard_greedy.json, results/hard_sa.json, results/hard_ga.json, results/convergence_easy.png, results/convergence_medium.png, results/convergence_hard.png, results/routes_easy.png, results/routes_medium.png, results/routes_hard.png, docs/slides.md, docs/presentation_outline.md
done: python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" && python scripts/run_benchmarks.py && python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md && pytest -q
priority: 5
---
## Context
Task 035 (MuS0rKa) was merged and **reverted**: it was run with the system Python 3.9, which gives
different SA plans than Python 3.11 (hard SA: 104.8 min / 214.6 km on 3.9 vs 98.9 / 196.1 on 3.11;
reorders 0/0/0 instead of 0/0/1). `tests/test_outline_numbers.py` then failed:
`98.9 min is not a metric from metrics.json`. The project requires Python >= 3.11 (README,
requirements). Official numbers must come from 3.11.

## What to do
1. Use a Python >= 3.11 environment: `python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt`,
   then run everything with `.venv/bin/python` / activate it. The `done` command refuses older Pythons.
2. `python scripts/run_benchmarks.py` (plots on), `python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md`.
3. In `docs/presentation_outline.md` update only the Cons bullet about reordering so it matches the new
   `reorders` column (e.g. fires once on hard × GA) and keep every other number valid — run
   `pytest -q tests/test_outline_numbers.py`.
4. Final message: hard rows (makespan, distance, sim, sim+reopt, reorders) for Greedy/SA/GA.

## Check
The `done` command: Python >= 3.11, results run exits 0, full `pytest -q` green.
