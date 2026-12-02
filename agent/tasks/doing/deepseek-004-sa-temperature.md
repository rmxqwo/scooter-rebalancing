---
title: Role 3: tune simulated annealing (initial temperature, cooling)
paths: src/rebalance/optimizer.py, tests/test_optimizer_tuning.py
done: pytest -q tests/test_optimizer_tuning.py tests/test_allocation_and_validator.py
priority: 5
---
## Context
`simulated_annealing` in `src/rebalance/optimizer.py` starts at `T0 = max(1, 0.05 * cost)`.
`results/convergence_hard.png` shows ~35% of iterations without any improvement (too hot).
Contracts: `docs/interfaces.md` — keep the signature; you may add keyword args with defaults.

## What to do
- Choose `T0` automatically from the sampled neighbourhood: sample ~200 random moves from the
  initial plan, take the mean positive Δcost, set `T0 = -mean_delta / ln(p0)` with `p0 = 0.5`
  (standard acceptance-rate rule). Keep `t_start` override.
- Optional: reheating if no improvement for 20% of iterations. Keep everything seeded.
- Return the same `OptResult`; `history` keeps one point per 200 iterations.

## Check
`tests/test_optimizer_tuning.py`: on `hard` (default params, seed 0) SA cost <= 0.97 * greedy cost
(objective from `optimizer.objective` with lam 0.5); on all 3 benchmarks the plan is valid
(`metrics.validate`); with seeds 0..2 on `medium` mean SA cost is lower than greedy;
determinism: same seed → identical routes.
