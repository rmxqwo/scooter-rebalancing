---
title: Role 5: Pros & Cons and Future Work with real numbers from results/metrics.json
paths: docs/presentation_outline.md, tests/test_outline_numbers.py
done: pytest -q tests/test_outline_numbers.py
priority: 5
---
## Context
Pros & Cons (1%) and Future Work (1%) are graded separately. `docs/presentation_outline.md` has
draft text written before tuning; its numbers (e.g. "GA −29% makespan", "~40% fewer nodes") may be
stale. Fresh numbers: `results/metrics.json`, `results/summary.md`, `results/pathfinding_report.md`
(if present), `results/tuning.md` (if present). Do not modify any other file.

## What to do
Rewrite sections "Draft: Pros & Cons" and "Draft: Future Work":
- every quantitative claim cites a number that exists in `results/metrics.json` (or is computed from
  it: percent change best vs Greedy, A* vs Dijkstra savings) — write numbers with 1 decimal or as %;
- Cons must be honest and specific: e.g. replan reordering effect (`reorders` column), SA vs GA gap,
  synthetic city, constant traffic within a slot, stochastic results; no "everything is great";
- Future Work: 5–7 items, each tied to a concrete weakness above (min-cost flow / CVRP formulation,
  time-dependent A*, real OSM map, demand forecast from trip data, 3D/live dashboard).
- Keep the slide list (sections 1–10) intact.

## Check
`tests/test_outline_numbers.py`: parse every number followed by `%`, `min` or `km` inside the two
sections; each must match a value derivable from `results/metrics.json` (raw metric rounded to 1
decimal, or a percent change between two algorithms on the same benchmark rounded to integer, or an
A*/Dijkstra saving); at least 3 Pros, 3 Cons, 5 Future Work bullets; no "TODO".
