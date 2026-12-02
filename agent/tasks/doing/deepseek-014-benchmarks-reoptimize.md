---
title: Role 2: benchmark column for replanning with stop reordering
paths: scripts/run_benchmarks.py, tests/test_run_benchmarks.py
done: pytest -q tests/test_run_benchmarks.py
priority: 1
---
## Context
`Simulation(..., reoptimize=True)` (task 003) reorders a van's remaining stops after a road block.
`scripts/run_benchmarks.py` has `run_all(out_dir, fast, plots, lam)` and writes `metrics.json`.

## What to do
In `run_all`, for every benchmark × algorithm also run `Simulation(scen, routes, reoptimize=True)`
and add `sim_reopt_makespan_min` and `reorders` (count of "reordered" lines in `sim.log`) to
`metrics.json` and two columns to the summary table. Keep all existing keys.

## Check
Extend `tests/test_run_benchmarks.py`: new keys present for 3×3 runs; `balanced` still True;
on `hard` for Greedy `sim_reopt_makespan_min <= sim_makespan_min + 1e-6`.
