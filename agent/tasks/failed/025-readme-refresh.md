---
title: Role 5: README refresh — all scripts, CLI, variants, 3D, agent workflow
paths: README.md, tests/test_readme.py
done: pytest -q tests/test_readme.py
priority: 1
---
## Context
New since the baseline: `python -m rebalance` CLI (007), `scripts/validate_benchmark.py`,
`pathfinding_report.py`, `render_video.py`, `export_sim.py`, `generate_variants.py`,
`make_slides.py`, `benchmarks/variants/`, `agent/` task queue. README lists only the first scripts.

## What to do
Update `README.md`: install, quick start, a table "script → what it does → output", CLI
examples (`solve/check/simulate`), section for other teams (benchmark + validator + CLI),
how the team works (`agent/README.md`, `TASKS.md`). Results table: point to `results/summary.md`
instead of copying numbers.

## Check
`tests/test_readme.py`: every `scripts/*.py` file is mentioned in README; every path mentioned in
README inside backticks that looks like `scripts/...py`, `docs/...md`, `benchmarks/...` exists;
the CLI commands `solve`, `check`, `simulate` are mentioned.


---
REVERTED 02.12 18:10 by orchestrator: after merge, tests/test_readme.py::test_all_scripts_mentioned failed: scripts not mentioned in README.md: [contrib_report.py] (branch older than task 026). Follow-up: 025b.
