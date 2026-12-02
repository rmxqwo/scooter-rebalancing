---
title: Bonus (shared benchmark): leaderboard for other teams' plans
paths: scripts/leaderboard.py, submissions/README.md, submissions/our-team/, tests/test_leaderboard.py
done: pytest -q tests/test_leaderboard.py
priority: 3
---
## Context
+1% bonus goes to the team that makes a benchmark shared by all teams. We already have the frozen
benchmarks (`benchmarks/{easy,medium,hard}.json`), the format doc (`docs/benchmark_format.md`, plan
format `{"plan": [[{"zone": int, "delta": int}, ...], ...]}`), a validator and a stdlib example
solver. What is missing is a place where other teams' results are compared fairly.
Use `rebalance.io.load_benchmark`, `rebalance.io.routes_from_json`, `rebalance.metrics.validate`,
`rebalance.metrics.evaluate`, `rebalance.pathfinding.scenario_matrix`, `rebalance.simulation.Simulation`.
Do not modify `src/` or other scripts.

## What to do
- Layout: `submissions/<team>/<benchmark>.json` (plan files) + optional `submissions/<team>/team.txt`
  (one line: team name, algorithm).
- `scripts/leaderboard.py`: `score(bench_path, plan_path) -> dict` (valid, errors, makespan_min,
  total_distance_km, sim_makespan_min with the benchmark's road blocks, balanced);
  `build(submissions_dir, benchmarks_dir) -> list[dict]`; `to_markdown(rows) -> str` with one table per
  benchmark sorted by makespan then distance, invalid plans listed at the bottom with the first error;
  CLI `python scripts/leaderboard.py --out results/leaderboard.md`.
- `submissions/our-team/`: our GA plans for the 3 benchmarks (generate them with
  `python -m rebalance solve <bench> --algo ga --out ...`, PYTHONPATH=src) + `team.txt`.
- `submissions/README.md`: how another team submits (fork/PR or send the JSON), rules (same metrics,
  plan must pass the validator, no changes to benchmark files).

## Check
`tests/test_leaderboard.py`: our-team plans score valid on all 3 benchmarks; a corrupted plan in a
`tmp_path` submission (overloaded van) is ranked as invalid with an error message; sorting is by
makespan then distance; markdown has a table per benchmark; deterministic output.
