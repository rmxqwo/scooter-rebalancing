---
title: Role 5: results/metrics.json for slide generation
paths: scripts/run_benchmarks.py, tests/test_run_benchmarks.py
done: pytest -q tests/test_run_benchmarks.py
priority: 1
---
## Context
`scripts/run_benchmarks.py` writes per-run JSON and `results/summary.md`. Slides will be
generated from one machine-readable file. Do not modify `src/`.

## What to do
- Refactor `main()` into `run_all(out_dir: Path, fast: bool, plots: bool, lam: float) -> dict`
  + thin CLI; behaviour of the CLI stays the same.
- Additionally write `results/metrics.json`:
  `{"generated_at", "lam", "benchmarks": {name: {algo: {makespan_min, total_distance_km,
  runtime_ms, valid, sim_makespan_min, replans, balanced, fits_slot}}}, "astar_vs_dijkstra": {name: {...}},
  "best": {name: algo}}` (best = min of distance + lam*makespan).

## Check
`tests/test_run_benchmarks.py`: `run_all(tmp_path, fast=True, plots=False, lam=0.5)` creates
`metrics.json` and `summary.md`; JSON has 3 benchmarks × 3 algos, all `valid` and `balanced` True,
`best[name]` is one of the algos and really has the minimal cost; runtime of the test < 60 s.
