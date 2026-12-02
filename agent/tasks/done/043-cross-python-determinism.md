---
title: Role 3: SA gives different plans on Python 3.9 vs 3.11 — find the cause, pin a golden test
paths: src/rebalance/optimizer.py, tests/test_determinism.py
done: pytest -q tests/test_determinism.py tests/test_optimizer_tuning.py tests/test_allocation_and_validator.py tests/test_hybrid.py
priority: 3
---
## Context
Same seed, same code: `simulated_annealing(hard, seed=0)` gives makespan 98.9 min / 196.1 km on Python
3.11 but 104.8 / 214.6 on Python 3.9 (found by task 035 on another worker). GA and Greedy are identical
on both. "Deterministic by seed" is one of our stated Pros, so this must be explained or fixed.
SA lives in `src/rebalance/optimizer.py`: `_neighbor`, `initial_temperature`, `simulated_annealing`
(uses `random.Random(seed)`: `rng.random`, `rng.choice`, `rng.sample`, `rng.randrange`). Keep all
signatures (`docs/interfaces.md`).

## What to do
1. Find the cause. Check (do not guess): which `random` methods changed between 3.9 and 3.11
   (e.g. `randrange`/`sample` implementation details), float summation order, iteration over sets/dicts.
   If a system `python3` 3.9 is available, compare the first divergent iteration (log the first 50 moves).
2. If it can be made version-independent cheaply (e.g. use only `rng.random()` and derive indices as
   `int(rng.random() * n)`), do it, keeping behaviour quality (SA cost on hard within 3% of now).
   Otherwise document the cause in the SA docstring and keep code as is.
3. `tests/test_determinism.py`: golden fingerprints (sha1 of `json.dumps(routes)`) of Greedy, SA, GA
   for `hard`, seed 0, default params, on the reference Python 3.11; two runs in one process are equal.

## Check
The `done` command on Python >= 3.11. In the final message: the root cause, whether it is fixed, and the
new hard SA makespan/distance if they changed (then results must be regenerated — say so).
