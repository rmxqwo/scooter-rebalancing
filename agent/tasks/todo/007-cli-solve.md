---
title: Role 5: CLI `python -m rebalance solve` for us and other teams
paths: src/rebalance/__main__.py, src/rebalance/cli.py, tests/test_cli.py
done: pytest -q tests/test_cli.py
priority: 1
---
## Context
Public API in `docs/interfaces.md`: `load_benchmark`, `scenario_matrix`, `greedy_allocate`,
`simulated_annealing`, `genetic_algorithm`, `validate`, `evaluate`, `route_sheets`,
`routing.format_route_sheet`, `Simulation`. Do not change any existing module.

## What to do
`src/rebalance/cli.py` with `main(argv: list[str] | None = None) -> int` (argparse) and
`src/rebalance/__main__.py` calling it. Commands:
- `solve <benchmark.json> --algo {greedy,sa,ga} [--seed N] [--out plan.json] [--sheets]`:
  prints metrics + validity; `--sheets` prints text route sheets; `--out` writes
  `{"plan": routes_to_json(...), "metrics": ..., "valid": ...}`.
- `check <benchmark.json> <plan.json>`: validates a plan produced by anyone (format in
  `docs/benchmark_format.md`, key `plan`), prints metrics, exit code 1 if invalid.
- `simulate <benchmark.json> <plan.json>`: runs `Simulation` with events, prints makespan,
  replans, balanced.

## Check
`tests/test_cli.py`: `main(["solve", "benchmarks/easy.json", "--algo", "greedy", "--out", p])`
returns 0 and writes a valid plan; `check` on it returns 0; `check` on a corrupted plan returns 1;
`simulate` returns 0; also run `python -m rebalance solve ...` via `subprocess` with
`PYTHONPATH=src`.
