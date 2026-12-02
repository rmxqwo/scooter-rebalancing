---
title: Role 5: CLI support for hybrid algorithm and replanning with reordering
paths: src/rebalance/cli.py, tests/test_cli.py
done: pytest -q tests/test_cli.py
priority: 1
---
## Context
`src/rebalance/cli.py` (task 007) has `solve --algo {greedy,sa,ga}`, `check`, `simulate`.
New in main: `optimizer.hybrid(scenario, matrix, *, seed, generations, sa_iterations, lam)` (015)
and `Simulation(scenario, routes, apply_events=True, reoptimize=False)` (003).
Do not modify other modules; keep existing CLI behaviour and exit codes.

## What to do
- `solve --algo hybrid` (with `--generations`, `--sa-iterations` options, sensible defaults that run
  < 10 s on hard).
- `simulate --reoptimize`: run with stop reordering, print `reorders` (count of "reordered" lines in
  `sim.log`) next to makespan / replans / balanced.
- `--lam` option for `solve` (default 0.5) passed to SA/GA/hybrid.

## Check
Extend `tests/test_cli.py`: `solve benchmarks/easy.json --algo hybrid --out p` returns 0 and the plan
passes `check`; `simulate benchmarks/hard.json <greedy plan> --reoptimize` returns 0 and prints
`reorders`; `--lam 2` changes nothing in validity. Existing tests keep passing.
