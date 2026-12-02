# Multi-seed tuning

Mean ± std over 5 seeds; same parameters for every benchmark.

| benchmark | algo | makespan (min) | distance (km) | runtime (ms) | valid |
|---|---:|---:|---:|---:|---:|
| easy | SA | 50.58 ± 0.84 | 37.01 ± 0.65 | 149.6 ± 2.3 | yes |
| easy | GA | 51.51 ± 2.36 | 37.20 ± 2.89 | 48.8 ± 3.0 | yes |
| medium | SA | 92.00 ± 5.04 | 98.50 ± 5.51 | 255.3 ± 0.9 | yes |
| medium | GA | 86.70 ± 4.85 | 102.78 ± 4.83 | 87.8 ± 16.9 | yes |
| hard | SA | 112.44 ± 7.98 | 211.30 ± 7.75 | 460.8 ± 11.6 | yes |
| hard | GA | 102.27 ± 4.57 | 192.23 ± 3.80 | 139.0 ± 6.0 | yes |

Compare both makespan and distance: lambda weights makespan in `distance_km + lambda * makespan_min`. Standard deviations describe the variation across seeds; runtime depends on the host machine.
