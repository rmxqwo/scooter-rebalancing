# Results on benchmarks-v2 (another team's set)

1000 cases, seed 0, the same budgets and objective (`km + 0.5 * min`) as on our own benchmarks. All numbers come from the evaluator of the set. Baseline: the greedy of the set (`their_greedy`), a heuristic with no optimality guarantee. Closures are known from the input file only to the driving loop, which reveals each one at its minute; the set has no interface that would prove online reaction independently.

The two modes answer different questions and must not be mixed.

## Explicit paths (`edge_ids` on every leg, our A* and online replanning)

| group | method | complete | makespan, min | distance, km | replans | faster / shorter / both / lower cost than the baseline |
|---|---|---:|---:|---:|---:|---:|
| easy | their_greedy | 331/331 | 24.99 | 18.39 | 39 | - |
| easy | Greedy | 331/331 | 18.48 | 13.46 | 33 | 285 / 289 / 270 / 285 |
| easy | SA | 331/331 | 16.04 | 11.54 | 38 | 313 / 317 / 310 / 318 |
| easy | GA | 331/331 | 13.35 | 9.28 | 31 | 326 / 331 / 326 / 330 |
| easy | Hybrid | 331/331 | 13.29 | 9.22 | 29 | 327 / 331 / 327 / 330 |
| medium | their_greedy | 330/330 | 61.83 | 71.80 | 32 | - |
| medium | Greedy | 330/330 | 38.58 | 40.82 | 7 | 326 / 329 / 326 / 329 |
| medium | SA | 330/330 | 28.87 | 31.62 | 10 | 330 / 330 / 330 / 330 |
| medium | GA | 330/330 | 26.77 | 29.77 | 10 | 330 / 330 / 330 / 330 |
| medium | Hybrid | 330/330 | 25.27 | 27.87 | 13 | 330 / 330 / 330 / 330 |
| hard | their_greedy | 330/330 | 112.10 | 216.46 | 41 | - |
| hard | Greedy | 330/330 | 63.94 | 103.57 | 11 | 330 / 330 / 330 / 330 |
| hard | SA | 330/330 | 49.69 | 86.71 | 25 | 330 / 330 / 330 / 330 |
| hard | GA | 330/330 | 46.74 | 82.67 | 17 | 330 / 330 / 330 / 330 |
| hard | Hybrid | 330/330 | 45.13 | 78.38 | 17 | 330 / 330 / 330 / 330 |
| edge | their_greedy | 9/9 | 5.33 | 2.96 | 3 | - |
| edge | Greedy | 9/9 | 6.67 | 3.62 | 3 | 0 / 0 / 0 / 0 |
| edge | SA | 9/9 | 6.67 | 3.62 | 3 | 0 / 0 / 0 / 0 |
| edge | GA | 9/9 | 5.33 | 2.96 | 3 | 0 / 0 / 0 / 0 |
| edge | Hybrid | 9/9 | 5.33 | 2.96 | 3 | 0 / 0 / 0 / 0 |

## Stop plans only (the evaluator routes every van)

| group | method | complete | makespan, min | distance, km | replans | faster / shorter / both / lower cost than the baseline |
|---|---|---:|---:|---:|---:|---:|
| easy | their_greedy | 331/331 | 24.99 | 18.39 | 39 | - |
| easy | Greedy | 331/331 | 18.48 | 13.46 | 33 | 285 / 289 / 270 / 285 |
| easy | SA | 331/331 | 16.04 | 11.54 | 38 | 313 / 317 / 310 / 318 |
| easy | GA | 331/331 | 13.35 | 9.28 | 31 | 326 / 331 / 326 / 330 |
| easy | Hybrid | 331/331 | 13.29 | 9.22 | 29 | 327 / 331 / 327 / 330 |
| medium | their_greedy | 330/330 | 61.83 | 71.80 | 32 | - |
| medium | Greedy | 330/330 | 38.58 | 40.82 | 7 | 326 / 329 / 326 / 329 |
| medium | SA | 330/330 | 28.87 | 31.62 | 10 | 330 / 330 / 330 / 330 |
| medium | GA | 330/330 | 26.77 | 29.77 | 10 | 330 / 330 / 330 / 330 |
| medium | Hybrid | 330/330 | 25.27 | 27.87 | 13 | 330 / 330 / 330 / 330 |
| hard | their_greedy | 330/330 | 112.10 | 216.46 | 41 | - |
| hard | Greedy | 330/330 | 63.94 | 103.57 | 11 | 330 / 330 / 330 / 330 |
| hard | SA | 330/330 | 49.69 | 86.71 | 25 | 330 / 330 / 330 / 330 |
| hard | GA | 330/330 | 46.74 | 82.67 | 17 | 330 / 330 / 330 / 330 |
| hard | Hybrid | 330/330 | 45.13 | 78.38 | 17 | 330 / 330 / 330 / 330 |
| edge | their_greedy | 9/9 | 5.33 | 2.96 | 3 | - |
| edge | Greedy | 9/9 | 6.67 | 3.62 | 3 | 0 / 0 / 0 / 0 |
| edge | SA | 9/9 | 6.67 | 3.62 | 3 | 0 / 0 / 0 / 0 |
| edge | GA | 9/9 | 5.33 | 2.96 | 3 | 0 / 0 / 0 / 0 |
| edge | Hybrid | 9/9 | 5.33 | 2.96 | 3 | 0 / 0 / 0 / 0 |
