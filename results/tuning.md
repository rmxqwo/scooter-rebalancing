# Multi-seed tuning

Mean ± std over 5 seeds; same parameters for every benchmark.

| benchmark | algo | makespan (min) | distance (km) | runtime (ms) | valid |
|---|---:|---:|---:|---:|---:|
| easy | SA | 51.73 ± 0.26 | 38.20 ± 1.09 | 104.2 ± 0.2 | yes |
| easy | GA | 51.51 ± 2.36 | 37.20 ± 2.89 | 37.1 ± 2.3 | yes |
| medium | SA | 89.76 ± 4.08 | 95.35 ± 6.73 | 185.8 ± 0.5 | yes |
| medium | GA | 86.70 ± 4.85 | 102.78 ± 4.83 | 66.4 ± 12.6 | yes |
| hard | SA | 107.64 ± 7.47 | 212.55 ± 7.63 | 330.2 ± 0.9 | yes |
| hard | GA | 102.27 ± 4.57 | 192.23 ± 3.80 | 106.3 ± 4.6 | yes |

Compare both makespan and distance: lambda weights makespan in `distance_km + lambda * makespan_min`. Standard deviations describe the variation across seeds; runtime depends on the host machine.
