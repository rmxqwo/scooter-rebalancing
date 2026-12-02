---
title: Role 2: A* vs Dijkstra + replanning statistics report
paths: scripts/pathfinding_report.py, tests/test_pathfinding_report.py
done: pytest -q tests/test_pathfinding_report.py
priority: 1
---
## Context
`src/rebalance/pathfinding.py` has `dijkstra`, `astar` (returns `PathResult` with `expanded`).
`src/rebalance/simulation.py` logs `ReplanRecord(time_min, van, edge, old_path, new_path, ms, expanded, ok)`.
Contracts: `docs/interfaces.md`. Do not modify anything in `src/`.

## What to do
`scripts/pathfinding_report.py` with:
- `compare_search(scen, pairs=200, seed=0) -> dict` — avg expanded nodes and avg ms for A* and Dijkstra, `max_cost_diff`.
- `replan_stats(scen, routes) -> dict` — run `Simulation(scen, routes).run()`; return `count`, `mean_ms`, `max_ms`,
  and `detour_min` for each replan = (time of new path) − (time of the old remaining path computed with the road still open).
- `main()` — for easy/medium/hard (greedy plan via `greedy_allocate`): write `results/pathfinding_report.md`
  (two markdown tables) and `results/astar_vs_dijkstra.png` (grouped bar chart, matplotlib Agg backend).

## Check
Tests: on `benchmarks/easy.json` A* avg expanded <= Dijkstra avg expanded and `max_cost_diff < 1e-9`;
on `hard` `replan_stats` gives `count >= 3` and all `detour_min >= -1e-9`; `main()` creates both files
(use `tmp_path` via an `out_dir` argument so tests do not write to the repo).
