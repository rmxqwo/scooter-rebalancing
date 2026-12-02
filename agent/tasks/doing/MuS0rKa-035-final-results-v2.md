---
title: Role 5: regenerate benchmark results and slides after the reorder fix (030)
paths: results/summary.md, results/metrics.json, results/easy_greedy.json, results/easy_sa.json, results/easy_ga.json, results/medium_greedy.json, results/medium_sa.json, results/medium_ga.json, results/hard_greedy.json, results/hard_sa.json, results/hard_ga.json, results/convergence_easy.png, results/convergence_medium.png, results/convergence_hard.png, results/routes_easy.png, results/routes_medium.png, results/routes_hard.png, docs/slides.md
done: python scripts/run_benchmarks.py && python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md && pytest -q
priority: 5
---
## Context
Task 030 changed `Simulation._reorder_remaining` (reorder from the next node, target included,
2-opt). Its author measured reorders on hard = 0 / 0 / 1 (Greedy / SA / GA). `results/` and
`docs/slides.md` were generated before that (task 020), so the `sim+reopt` and `reorders`
columns are stale. Plots were not regenerated last time either. Do not modify any script or `src/`.

## What to do
Run the two commands of `done` (plots ON). In the final message give the new hard row for each
algorithm (makespan, distance, sim makespan, sim+reopt makespan, reorders) and say whether any
number used in `docs/presentation_outline.md` changed (compare with the previous `results/metrics.json`
via `git diff`). If `pytest -q` fails because a doc test cites an old number, report it — do not
edit the doc (it belongs to task 031).

## Check
The `done` command: full results run exits 0 (all plans valid and balanced) and all tests pass.
