---
title: Role 5: regenerate results/ and build docs/slides.md from metrics.json
paths: results/, docs/slides.md
done: pytest -q tests/test_run_benchmarks.py tests/test_make_slides.py && python scripts/run_benchmarks.py --no-plots && python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md && test -s docs/slides.md
kind: agent
priority: 5
---
## Context
Many algorithm changes were merged (SA auto-temperature 004, hybrid 015, replan reorder 003/014).
`results/` still holds numbers from the first baseline. Scripts: `scripts/run_benchmarks.py`
(writes `results/*.json`, `summary.md`, `metrics.json`, PNGs), `scripts/make_slides.py`.
Do not modify any script or `src/` — only regenerate outputs.

## What to do
1. `python scripts/run_benchmarks.py` (with plots) — must exit 0.
2. `python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md`.
3. In the final message list the new table (benchmark × algo makespan/distance) and the
   improvement of the best algorithm vs Greedy on hard.

## Check
The `done` command above. All plans valid and balanced (the script exits 1 otherwise).
