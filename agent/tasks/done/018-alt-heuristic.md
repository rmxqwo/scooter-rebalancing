---
title: Role 2: ALT landmark heuristic for A* (compare with straight-line)
paths: src/rebalance/landmarks.py, tests/test_landmarks.py
done: pytest -q tests/test_landmarks.py
priority: 0
---
## Context
`pathfinding.astar(city, src, dst, v_max)` uses straight-line/v_max. ALT uses triangle
inequality with precomputed distances to a few landmarks: h(n) = max_L |d(L,goal) - d(L,n)|
(undirected graph). Do not modify `pathfinding.py`; reuse `pathfinding.dijkstra_all` and
`pathfinding._search` (call it with your own h).

## What to do
`src/rebalance/landmarks.py`: `choose_landmarks(city, k=4)` (farthest-point selection),
`alt_astar(city, src, dst, landmarks_table) -> PathResult`. Note: landmark distances become
invalid (still admissible only if roads are not faster) when roads are blocked — blocking only
increases costs, so h stays admissible; say this in the docstring.

## Check
`tests/test_landmarks.py`: cost == Dijkstra cost on 200 random pairs of hard (also with the 3
benchmark events blocked); mean expanded nodes of ALT < straight-line A* on hard.
