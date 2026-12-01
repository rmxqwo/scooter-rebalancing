# Benchmark results

Objective for SA/GA: `distance_km + 0.5 * makespan_min`. Plan metrics come from the travel-time matrix (no road blocks); the *sim* columns replay the plan in the simulator with the benchmark's road-block events and online A* replanning.

| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid | sim makespan w/ blocks (min) | replans | balanced after sim | fits slot |
|---|---|---:|---:|---:|---|---:|---:|---|---|
| easy | Greedy | 56.7 | 48.1 | 0 | yes | 56.7 | 0 | yes | yes |
| easy | SA | 49.7 | 35.8 | 358 | yes | 49.7 | 0 | yes | yes |
| easy | GA | 55.6 | 35.2 | 179 | yes | 55.6 | 0 | yes | yes |
| medium | Greedy | 96.3 | 108.7 | 0 | yes | 96.3 | 1 | yes | yes |
| medium | SA | 91.7 | 102.7 | 645 | yes | 91.7 | 0 | yes | yes |
| medium | GA | 74.8 | 83.5 | 475 | yes | 74.8 | 0 | yes | yes |
| hard | Greedy | 121.6 | 216.7 | 0 | yes | 124.6 | 4 | yes | yes |
| hard | SA | 109.3 | 203.1 | 1134 | yes | 111.9 | 2 | yes | yes |
| hard | GA | 86.2 | 171.5 | 527 | yes | 86.2 | 1 | yes | yes |

## A* vs Dijkstra (200 random node pairs per benchmark)

| benchmark | Dijkstra expanded (avg) | A* expanded (avg) | saved | Dijkstra ms | A* ms | max cost diff |
|---|---:|---:|---:|---:|---:|---:|
| easy | 16.1 | 10.1 | 38% | 0.013 | 0.011 | 0.00e+00 |
| medium | 34.7 | 19.6 | 44% | 0.029 | 0.022 | 0.00e+00 |
| hard | 51.0 | 30.0 | 41% | 0.043 | 0.033 | 0.00e+00 |
