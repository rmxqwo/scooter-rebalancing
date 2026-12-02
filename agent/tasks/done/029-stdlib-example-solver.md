---
title: Bonus: stdlib-only example solver for other teams using our benchmark
paths: examples/solve_greedy_stdlib.py, examples/README.md, tests/test_example_solver.py
done: pytest -q tests/test_example_solver.py
priority: 1
---
## Context
The shared benchmark (+1% bonus) is easier to adopt if another team can run a solver without our
package. Format: `docs/benchmark_format.md` (plan format: `{"plan": [[{"zone", "delta"}, ...], ...]}`).
Our validator: `scripts/validate_benchmark.py`; our plan checker: `python -m rebalance check <bench> <plan>`.
Do not import anything from `src/rebalance` in the example.

## What to do
`examples/solve_greedy_stdlib.py` — one file, Python stdlib only (json, heapq, math, argparse):
load a benchmark JSON, run Dijkstra (time = base_time_min * traffic[slot][category], skip nothing —
events are for simulation), nearest-zone greedy (same rule as `docs/algorithms.md` §3), print
makespan and total distance, write the plan JSON. CLI:
`python examples/solve_greedy_stdlib.py benchmarks/hard.json --out plan.json`.
`examples/README.md`: 10-line how-to for other teams, including how to verify with our checker.

## Check
`tests/test_example_solver.py`: for easy/medium/hard the produced plan passes
`rebalance.metrics.validate` (load with `rebalance.io.load_benchmark` in the test only); its makespan
and distance equal ours from `greedy_allocate` + `evaluate` within 1e-6 (same algorithm); the script
runs via `subprocess` with `-I` (isolated, proves no package import).
