---
title: Web app 1/5: Python service layer — generate city, solve, simulate, compare (src/rebalance/service.py)
paths: src/rebalance/service.py, tests/test_service.py
done: pytest -q tests/test_service.py
priority: 5
---
## Context
We are building a web app: the user generates a city in the browser, runs our algorithms and watches the
result in 2D/3D, clicking roads to block them live. **The contract is `docs/web_api.md` — read it first and
follow it exactly** (function names, JSON shapes, limits, budgets). Other tasks build the HTTP server (057)
and the front-end (058, 059) against the same contract in parallel.
Existing code to reuse (do not modify): `generator.generate_scenario(name, rows, cols, n_zones, n_vans,
n_scooters, seed, imbalance_level, n_block_events, van_capacity, ...)`, `Scenario.from_dict/to_dict`,
`pathfinding.scenario_matrix`, `allocation.greedy_allocate`, `optimizer.simulated_annealing / genetic_algorithm /
hybrid`, `metrics.validate / evaluate`, `io.routes_to_json / routes_from_json`, `simulation.Simulation`
(`block_edge`, `step`, `van_position`, `replans`). The timeline format and frame logic are in
`scripts/export_sim.py` (`_frame`) and `docs/sim_json_format.md` — produce the same format (copy the frame
logic into the service; do not import from `scripts/`).

## What to do
Implement every function of the "Python service layer" section of `docs/web_api.md`:
- input validation + clamping to the limits table, `ServiceError(message, field)` on bad input;
- `generate` returns a scenario dict that passes `scripts/validate_benchmark.check_benchmark` (load it via
  importlib in the test) and a summary (nodes, edges, zones, vans, scooters, scooters to move, blocks);
- `solve` with `budget` fast/full as in the contract, metrics incl. `runtime_ms`, `valid`, `errors`;
- `simulate` merges `extra_events` into the scenario events (sorted by time), rejects blocks that would
  disconnect the graph (`ServiceError`, field `extra_events`), returns the timeline (`meta` incl. `algo`
  if known, `seed`, `reoptimize`) + `{sim_makespan_min, replans, balanced}`;
- `compare` runs several algorithms and returns the results list.
Pure functions, no global state, deterministic for a seed, JSON-serialisable outputs only.

## Check
`tests/test_service.py`: generate with defaults and with limits exceeded (clamped); generated scenario valid;
solve for all 4 algos on a small generated city (fast budget, < 3 s each), plans valid; simulate without extra
events reproduces `evaluate` makespan (no scheduled blocks, tolerance 1e-6); an extra block on a van's path at
t=5 creates ≥ 1 replan and stays balanced; a disconnecting block → ServiceError; round trip through `json.dumps`;
benchmarks list has easy/medium/hard.
