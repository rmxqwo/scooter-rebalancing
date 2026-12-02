---
title: Role 3: memetic hybrid (GA then SA on the best plan)
paths: src/rebalance/optimizer.py, tests/test_hybrid.py
done: pytest -q tests/test_hybrid.py tests/test_allocation_and_validator.py tests/test_optimizer_tuning.py
priority: 1
---
## Context
`genetic_algorithm` and `simulated_annealing(initial=...)` exist in `src/rebalance/optimizer.py`.
Keep both signatures (`docs/interfaces.md`).

## What to do
Add `hybrid(scenario, matrix, *, seed=0, generations=100, sa_iterations=20000, lam=0.5) -> OptResult`:
run GA, then SA starting from GA's best routes (`initial=`), return the better feasible plan,
`history` = GA history followed by SA history, `runtime_ms` total.

## Check
`tests/test_hybrid.py`: on medium and hard, plan valid (`metrics.validate`), cost <= GA cost with
the same seed and generations; deterministic for a seed; `history` non-increasing at the end.
