---
title: Role 2: update docs/algorithms.md with everything merged since the baseline
paths: docs/algorithms.md, tests/test_docs_algorithms.py
done: pytest -q tests/test_docs_algorithms.py
priority: 1
---
## Context
Methodology is 2% of the grade and each member must explain their part. Merged since the
baseline: SA auto initial temperature + reheating (004, `optimizer.initial_temperature`),
replanning with stop reordering (003, `Simulation(reoptimize=True)`), memetic hybrid (015,
`optimizer.hybrid`), pathfinding report (002), ALT heuristic (018, may land later). Read the code.

## What to do
Update `docs/algorithms.md`: new sections for each item (idea, pseudo-code, complexity, pros/cons),
fix the numbers to match `results/summary.md` (do not invent numbers; if results are stale say
"see results/summary.md").

## Check
`tests/test_docs_algorithms.py`: every public function of `optimizer.py`, `pathfinding.py`,
`allocation.py` (names not starting with `_`, discovered via `inspect`) is mentioned in the doc;
the doc mentions `reoptimize`, `initial_temperature`, `hybrid`, "admissible"; no "TODO".
