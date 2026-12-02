# Benchmark results

Objective for SA/GA: `distance_km + 0.5 * makespan_min`. Plan metrics come from the travel-time matrix (no road blocks); the *sim* columns replay the plan in the simulator with the benchmark's road-block events and online A* replanning.

| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid | sim makespan w/ blocks (min) | sim+reopt makespan (min) | reorders | replans | balanced after sim | fits slot |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|
| easy | Greedy | 56.7 | 48.1 | 0 | yes | 56.7 | 56.7 | 0 | 0 | yes | yes |
| easy | SA | 49.1 | 36.2 | 375 | yes | 49.1 | 49.1 | 0 | 0 | yes | yes |
| easy | GA | 55.6 | 35.2 | 184 | yes | 55.6 | 55.6 | 0 | 0 | yes | yes |
| medium | Greedy | 96.3 | 108.7 | 0 | yes | 96.3 | 96.3 | 0 | 1 | yes | yes |
| medium | SA | 88.1 | 97.2 | 646 | yes | 88.6 | 88.6 | 0 | 0 | yes | yes |
| medium | GA | 74.8 | 83.5 | 564 | yes | 74.8 | 74.8 | 0 | 0 | yes | yes |
| hard | Greedy | 121.6 | 216.7 | 0 | yes | 124.6 | 124.6 | 0 | 4 | yes | yes |
| hard | SA | 98.9 | 196.1 | 1250 | yes | 103.1 | 103.1 | 0 | 2 | yes | yes |
| hard | GA | 86.2 | 171.5 | 511 | yes | 86.2 | 86.2 | 0 | 1 | yes | yes |

## A* vs Dijkstra (200 random node pairs per benchmark)

| benchmark | Dijkstra expanded (avg) | A* expanded (avg) | saved | Dijkstra ms | A* ms | max cost diff |
|---|---:|---:|---:|---:|---:|---:|
| easy | 16.1 | 10.1 | 38% | 0.014 | 0.011 | 0.00e+00 |
| medium | 34.7 | 19.6 | 44% | 0.047 | 0.037 | 0.00e+00 |
| hard | 51.0 | 30.0 | 41% | 0.046 | 0.034 | 0.00e+00 |
