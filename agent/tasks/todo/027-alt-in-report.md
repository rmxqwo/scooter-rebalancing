---
title: Role 2: add ALT (landmarks) to the pathfinding comparison report
paths: scripts/pathfinding_report.py, tests/test_pathfinding_report.py
done: pytest -q tests/test_pathfinding_report.py tests/test_landmarks.py
priority: 1
---
## Context
`scripts/pathfinding_report.py` (task 002) compares Dijkstra vs A* (`compare_search`) and writes
`results/pathfinding_report.md` + `results/astar_vs_dijkstra.png`. Task 018 added
`src/rebalance/landmarks.py`: `choose_landmarks(city, k=4) -> table`, `alt_astar(city, src, dst, table)`.
Do not modify `src/`.

## What to do
- Extend `compare_search` to also measure ALT (landmarks chosen once per benchmark; time of
  `choose_landmarks` reported separately as preprocessing ms): avg expanded, avg ms, max cost diff.
- Add an `k` sweep (k = 1, 2, 4, 8) on `hard`: expanded nodes vs k → table in the report.
- Chart: three bars per benchmark (Dijkstra, A*, ALT).

## Check
Extend `tests/test_pathfinding_report.py`: on `easy` ALT `max_cost_diff < 1e-9`; on `hard`
ALT avg expanded <= A* avg expanded; k-sweep is non-increasing within 10% noise; report and PNG are
written into `tmp_path`. Existing tests keep passing.
