---
title: Role 3: generate the analysis artifacts for slides (tuning, pathfinding, variants, contributions)
paths: results/tuning.md, results/pareto_hard.png, results/pathfinding_report.md, results/astar_vs_dijkstra.png, results/variants.md, results/contributions.md
done: python scripts/tune.py && python scripts/pathfinding_report.py && python scripts/compare_variants.py && python scripts/contrib_report.py --out results/contributions.md && python -c "import os,sys; fs=['results/tuning.md','results/pareto_hard.png','results/pathfinding_report.md','results/astar_vs_dijkstra.png','results/variants.md','results/contributions.md']; sys.exit(0 if all(os.path.getsize(f)>200 for f in fs) else 1)" && pytest -q tests/test_tune.py tests/test_pathfinding_report.py tests/test_compare_variants.py tests/test_contrib_report.py
priority: 3
---
## Context
The analysis scripts are merged (005b `scripts/tune.py`, 002+027 `scripts/pathfinding_report.py`,
023 `scripts/compare_variants.py`, 026 `scripts/contrib_report.py`), but none of their outputs are in
`results/` yet — slides (037), Q&A prep (039) and the contribution slide need them.
Do not modify any script or `src/`; only generate outputs. Other `results/` files belong to tasks
033 and 035 — do not touch them.

## What to do
Run the four scripts with their default (full) settings so outputs land in `results/`. If a script
writes to a different path or lacks a CLI option, adapt the command (e.g. `--out-dir results`) — do not
edit the script; if impossible, report it. In the final message: the tuning table for hard
(mean ± std per algorithm), A*/Dijkstra/ALT expansions on hard, the 3 variant conclusions, and the
per-author table.

## Check
The `done` command (all six files exist and are non-trivial, related tests pass).
