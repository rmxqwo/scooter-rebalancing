---
title: Role 2: replan reordering never fires on benchmarks (reorders = 0 everywhere) — diagnose and fix
paths: src/rebalance/simulation.py, tests/test_replan_reorder.py
done: pytest -q tests/test_replan_reorder.py tests/test_simulation.py
priority: 5
---
## Context
Task 003 added `Simulation(..., reoptimize=True)` → `_reorder_remaining(agent)` after a road block.
Task 020 regenerated `results/summary.md`: column `reorders` is **0 in all 9 runs**
(easy/medium/hard × Greedy/SA/GA), even on hard/Greedy with 4 replans. So the feature we will
present on the methodology slide currently has no visible effect. Contracts: `docs/interfaces.md`
(no signature changes; `reoptimize=False` must behave exactly as now).

## What to do
1. Measure first: for hard × Greedy run `Simulation(scen, routes, reoptimize=True)` and for every
   replan record `len(agent.stops)`, whether `feasible(movable)` passes, `cost(movable)` vs best
   found. Put the findings in the docstring of `_reorder_remaining` (2–4 lines, real numbers).
2. Fix the real cause. Likely candidates (check, do not guess): the current target `stops[0]` is
   frozen so few stops remain movable; affected vans often have < 3 stops left; only relocate/swap
   are tried, not 2-opt; greedy order is already locally optimal under the load constraint.
   Allowed improvements: include the current target in the reorder when the van is still at a
   node (`edge_elapsed == 0`), add 2-opt, include service order of same-zone stops.
3. Keep load feasibility (`0 <= load <= capacity` after each stop) and determinism.

## Check
`tests/test_replan_reorder.py`: (a) a constructed case (copy `easy`, set a van's remaining stops to a
deliberately bad order with a feasible better one, block a road on its path) → a "reordered" log line
and remaining travel time strictly decreases; (b) hard × Greedy: `balanced` and `all_done` True,
makespan with reoptimize <= without + 1e-6; (c) existing tests pass. In the final message report how
many reorders happen on hard × Greedy/SA/GA after the fix (honestly, even if still 0 — then explain why).
