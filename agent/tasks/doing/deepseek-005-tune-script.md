---
title: Role 3: multi-seed tuning script and lambda trade-off
paths: scripts/tune.py, tests/test_tune.py
done: pytest -q tests/test_tune.py
priority: 1
---
## Context
Optimizers: `simulated_annealing`, `genetic_algorithm` in `src/rebalance/optimizer.py`
(keyword args: `seed`, `iterations`, `lam`, `pop_size`, `generations`). Metrics: `metrics.evaluate`.
Do not modify `src/`.

## What to do
`scripts/tune.py`:
- `multi_seed(scen, matrix, algo, seeds, **params) -> dict` with mean and std of makespan_min,
  total_distance_km, runtime_ms and `all_valid`.
- `lambda_sweep(scen, matrix, lams=(0, 0.25, 0.5, 1, 2), algo="GA", seed=0) -> list[dict]`.
- `main(out_dir="results", fast=False)` — writes `results/tuning.md` (table: benchmark × algo,
  mean ± std over 5 seeds) and `results/pareto_hard.png` (distance vs makespan for the λ sweep).
  `--fast` uses small iteration counts.

## Check
Tests (use `fast` sizes, `tmp_path` for outputs): `multi_seed` on easy with 2 seeds returns
finite means, `std >= 0`, `all_valid True`; `lambda_sweep` returns one point per λ, and with λ=2
makespan <= makespan with λ=0 + 1e-6 (or document if GA noise breaks it — then compare best of 2 seeds);
`main(fast=True)` creates both files.
