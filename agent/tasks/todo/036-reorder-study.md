---
title: Role 2: when does replan reordering help? Study with random road blocks
paths: scripts/reorder_study.py, tests/test_reorder_study.py, README.md
done: pytest -q tests/test_reorder_study.py && pytest -q tests/test_readme.py
priority: 1
---
## Context
After task 030, `Simulation(..., reoptimize=True)` reorders a van's remaining stops after a block
(log lines containing "reordered ... saved X min"). On the 3 scheduled benchmark events it fires
only once (hard × GA), and its author notes the gain is myopic (a later block cost +0.95 min).
For the methodology slide we need an honest, quantified answer instead of one anecdote.
Do not modify `src/` or other scripts.

## What to do
`scripts/reorder_study.py`:
- `random_blocks(scen, routes, n, seed)` — n scenarios, each blocks 1–3 roads that lie ahead of
  driving vans at random times (keep the graph connected; reuse the idea from
  `generator._make_block_events`, but implement it here).
- `study(bench, algo, n=50, seed=0) -> dict`: for each scenario run the simulation with and without
  `reoptimize`; return number of reorders, mean/median/max makespan delta, share of scenarios where
  reorder helped / hurt / no change, mean runtime overhead in ms.
- `main(out_dir="results")` → `results/reorder_study.md` (table for hard × Greedy/SA/GA + 3 bullet
  conclusions computed from the numbers) and `results/reorder_study.png` (histogram of deltas).

## Check
`tests/test_reorder_study.py` (small n, e.g. 6, on easy and hard): all runs balanced; helped+hurt+same
== n; deterministic for a seed; every random block keeps the graph connected; files are written to
`tmp_path`; runtime < 90 s.

## README
This task adds a new script, so add one row for it to the scripts table in README.md (only that line) — `tests/test_readme.py::test_all_scripts_mentioned` requires every `scripts/*.py` to be mentioned.
