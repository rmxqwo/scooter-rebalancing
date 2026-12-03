# Benchmark results

Objective for SA/GA/Hybrid: `distance_km + 0.5 * makespan_min`. Plan metrics come from the travel-time matrix (no road blocks); the *sim* columns replay the plan in the simulator with the benchmark's road-block events and online A* replanning.

| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid | sim makespan w/ blocks (min) | sim+reopt makespan (min) | reorders | replans | balanced after sim | fits slot |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|
| easy | Greedy | 56.7 | 48.1 | 0 | yes | 56.7 | 56.7 | 0 | 0 | yes | yes |
| easy | SA | 48.4 | 35.8 | 343 | yes | 48.4 | 48.4 | 0 | 0 | yes | yes |
| easy | GA | 55.6 | 35.2 | 184 | yes | 55.6 | 55.6 | 0 | 0 | yes | yes |
| easy | Hybrid | 53.7 | 31.2 | 264 | yes | 53.7 | 53.7 | 0 | 0 | yes | yes |
| medium | Greedy | 96.3 | 108.7 | 0 | yes | 96.3 | 96.3 | 0 | 1 | yes | yes |
| medium | SA | 79.5 | 85.3 | 629 | yes | 79.5 | 79.5 | 0 | 0 | yes | yes |
| medium | GA | 74.8 | 83.5 | 468 | yes | 74.8 | 74.8 | 0 | 0 | yes | yes |
| medium | Hybrid | 69.9 | 75.6 | 573 | yes | 69.9 | 69.9 | 0 | 0 | yes | yes |
| hard | Greedy | 121.6 | 216.7 | 0 | yes | 124.6 | 124.6 | 0 | 4 | yes | yes |
| hard | SA | 99.2 | 190.0 | 1120 | yes | 99.2 | 99.2 | 0 | 0 | yes | yes |
| hard | GA | 86.2 | 171.5 | 532 | yes | 86.2 | 86.2 | 0 | 1 | yes | yes |
| hard | Hybrid | 94.1 | 181.0 | 771 | yes | 97.9 | 97.9 | 0 | 0 | yes | yes |

## A* vs Dijkstra (200 random node pairs per benchmark)

| benchmark | Dijkstra expanded (avg) | A* expanded (avg) | saved | Dijkstra ms | A* ms | max cost diff |
|---|---:|---:|---:|---:|---:|---:|
| easy | 16.1 | 10.1 | 38% | 0.013 | 0.011 | 0.00e+00 |
| medium | 34.7 | 19.6 | 44% | 0.030 | 0.023 | 0.00e+00 |
| hard | 51.0 | 30.0 | 41% | 0.043 | 0.034 | 0.00e+00 |
