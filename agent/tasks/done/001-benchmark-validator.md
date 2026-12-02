---
title: Role 1: benchmark validator script for other teams
paths: scripts/validate_benchmark.py, tests/test_validate_benchmark.py
done: pytest -q tests/test_validate_benchmark.py
priority: 5
---
## Context
We share `benchmarks/*.json` with other teams (+1% bonus). Format: `docs/benchmark_format.md`.
Contracts: `docs/interfaces.md`. Do NOT regenerate or modify `benchmarks/*.json`.

## What to do
Create `scripts/validate_benchmark.py` that works with **only the standard library + json**
(other teams may not have our package), with:
- `check_benchmark(data: dict) -> list[str]` returning a list of human-readable errors (empty = OK). Checks:
  1. required top-level fields exist (`nodes, edges, zones, vans, depot, slot, traffic, params, events`);
  2. node ids unique; every edge endpoint exists; no self-loops; no duplicate undirected edges;
  3. `length_km >= euclidean(u, v) - 1e-3` for every edge; `base_time_min > 0`; category in `center|arterial|residential`;
  4. graph is connected (BFS), and still connected when all `events` roads are blocked;
  5. `sum(scooters) == sum(target)`; scooters/targets are non-negative ints; zone nodes exist; zone types valid;
  6. vans: `0 <= initial_load <= capacity`, `start_node` exists; depot exists;
  7. every event edge exists, `time_min >= 0`, type in `block_edge|unblock_edge`.
- CLI: `python scripts/validate_benchmark.py benchmarks/*.json` prints `OK <file>` or the errors, exit code 1 if any file fails.

## Constraints
- Only files from `paths`. Do not import from `src/rebalance` inside the script.

## Check
`tests/test_validate_benchmark.py`: all 3 real benchmarks pass; each of at least 5 corrupted
copies (deep-copied dicts: missing field, broken sum, edge to unknown node, disconnected graph,
event on non-existing edge) yields a non-empty error list; CLI exit code via `subprocess`.
