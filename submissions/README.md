# Submissions: shared benchmark leaderboard

We publish the frozen benchmarks, so any team can solve them and compare plans on
the same metrics. This directory is where plans are collected.

## How to submit

1. Solve a benchmark in the documented format (`docs/benchmark_format.md`):
   a plan is one route per van, each stop is `{"zone": <node>, "delta": <signed amount>}`.
2. Put the files here:

   ```
   submissions/<your-team>/easy.json
   submissions/<your-team>/medium.json
   submissions/<your-team>/hard.json
   submissions/<your-team>/team.txt
   ```

   `team.txt` — one line: team name and algorithm, e.g.
   `Team Rocket — SA (50k iterations, seed 0)`.
   The plan file is `{"plan": [[{"zone": 12, "delta": 7}, ...], ...]}` or the bare list.
3. Open a pull request to this repository (or send the JSON to the team lead) — we rerun
   the leaderboard and merge it.

## Rules

* **Do not edit** `benchmarks/*.json`; everyone must solve the same files.
* A plan is valid only if our validator accepts it: pick-ups only at surplus zones,
  drop-offs only at deficit zones, van load stays within `[0, capacity]`, and after the
  last stop every zone has `scooters == target`.
* Metrics are computed by us from the plan: makespan and distance from the travel-time
  matrix, plus makespan after replaying the benchmark's road-block events in our
  simulator (`sim makespan`). Sorted by makespan, then distance.
* Invalid plans are listed with their first error instead of a rank.

## Run it yourself

```bash
python scripts/leaderboard.py --out results/leaderboard.md
```

Reference implementations: `examples/solve_greedy_stdlib.py` (no dependencies) and the
CLI `python -m rebalance solve benchmarks/hard.json --algo ga --out plan.json`.
