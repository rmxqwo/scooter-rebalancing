---
title: Role 5: generate slide markdown from results/metrics.json
paths: scripts/make_slides.py, tests/test_make_slides.py
done: pytest -q tests/test_make_slides.py
priority: 1
---
## Context
`scripts/run_benchmarks.py` now writes `results/metrics.json` (schema: `generated_at`, `lam`,
`benchmarks[name][algo]{makespan_min,total_distance_km,runtime_ms,valid,sim_makespan_min,replans,
balanced,fits_slot}`, `astar_vs_dijkstra[name]{...}`, `best[name]`). Slide plan:
`docs/presentation_outline.md`. Do not modify other files.

## What to do
`scripts/make_slides.py` with `build_slides(metrics: dict, outline_path, team: dict | None) -> str`
producing a Marp-compatible markdown deck (`---` between slides, `marp: true` front matter):
title, problem & model, responsibilities (5 roles; names from `team` or `_TBD_`), algorithms,
results table (from metrics, best algorithm in bold per benchmark), improvement of best vs Greedy
in % (makespan and distance), A* vs Dijkstra table, demo, Pros & Cons and Future Work (copied from
the outline drafts), repo link `https://github.com/rmxqwo/scooter-rebalancing`, other teams' work.
CLI: `python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md`.

## Check
`tests/test_make_slides.py` with a small synthetic metrics dict: 10+ slides; best algorithm bold;
percentages computed correctly (e.g. Greedy 100 → GA 80 gives `-20%`); `_TBD_` appears when no
team; Pros & Cons section is non-empty; CLI writes the file to `tmp_path`.
