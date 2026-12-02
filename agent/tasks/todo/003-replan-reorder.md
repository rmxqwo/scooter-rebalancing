---
title: Role 2: re-optimize order of remaining stops after a road block
paths: src/rebalance/simulation.py, tests/test_replan_reorder.py
done: pytest -q tests/test_replan_reorder.py tests/test_simulation.py
priority: 5
---
## Context
Now `Simulation.block_edge(u, v)` replans only the **path** to the current target; the order
of the van's remaining stops (`VanAgent.stops`) is kept. Contracts: `docs/interfaces.md`
(public API of `Simulation` must not change; adding an optional keyword is allowed).

## What to do
- Add `Simulation(scenario, routes, apply_events=True, reoptimize=False)`.
- When `reoptimize=True` and a van is affected by a block: reorder that van's remaining stops
  (excluding the stop it is currently driving to) to minimise its remaining travel time on the
  **current** graph (with blocks), keeping load feasibility: load after every stop in `[0, capacity]`.
  Use a simple course method: best-improvement 2-opt / relocate hill climbing on the stop list,
  travel times from A* (`astar`) — cache them per (a, b) within the call.
- Log the reorder in `self.log` (`van k reordered N stops, saved X min`).
- Default `reoptimize=False` must behave exactly as before.

## Check
`tests/test_replan_reorder.py`: on `hard` with greedy plan, `reoptimize=True` keeps `balanced` and
`all_done` True; every van's load stays within `[0, capacity]` (check through `sim.log`/state or by
re-validating executed stops); makespan with reoptimize <= makespan without + 1e-6 on `hard`
(if not, assert at least non-increase of the affected van's remaining time); existing
`tests/test_simulation.py` still passes.
