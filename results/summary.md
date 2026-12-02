# Benchmark results

Objective for SA/GA: `distance_km + 0.5 * makespan_min`. Plan metrics come from the travel-time matrix (no road blocks); the *sim* columns replay the plan in the simulator with the benchmark's road-block events and online A* replanning.

| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid | sim makespan w/ blocks (min) | sim+reopt makespan (min) | reorders | replans | balanced after sim | fits slot |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|
| easy | Greedy | 56.7 | 48.1 | 0 | yes | 56.7 | 56.7 | 0 | 0 | yes | yes |
| easy | SA | 49.1 | 36.2 | 499 | yes | 49.1 | 49.1 | 0 | 0 | yes | yes |
| easy | GA | 55.6 | 35.2 | 236 | yes | 55.6 | 55.6 | 0 | 0 | yes | yes |
| medium | Greedy | 96.3 | 108.7 | 0 | yes | 96.3 | 96.3 | 0 | 1 | yes | yes |
| medium | SA | 89.5 | 93.9 | 876 | yes | 89.5 | 89.5 | 0 | 0 | yes | yes |
| medium | GA | 74.8 | 83.5 | 603 | yes | 74.8 | 74.8 | 0 | 0 | yes | yes |
| hard | Greedy | 121.6 | 216.7 | 0 | yes | 124.6 | 124.6 | 0 | 4 | yes | yes |
| hard | SA | 104.8 | 214.6 | 1512 | yes | 106.0 | 106.0 | 0 | 0 | yes | yes |
| hard | GA | 86.2 | 171.5 | 659 | yes | 86.2 | 86.2 | 0 | 1 | yes | yes |

## A* vs Dijkstra (200 random node pairs per benchmark)

| benchmark | Dijkstra expanded (avg) | A* expanded (avg) | saved | Dijkstra ms | A* ms | max cost diff |
|---|---:|---:|---:|---:|---:|---:|
| easy | 16.1 | 10.1 | 38% | 0.017 | 0.013 | 0.00e+00 |
| medium | 34.7 | 19.6 | 44% | 0.036 | 0.027 | 0.00e+00 |
| hard | 51.0 | 30.0 | 41% | 0.051 | 0.038 | 0.00e+00 |
