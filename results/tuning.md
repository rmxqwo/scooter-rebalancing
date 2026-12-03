# Multi-seed tuning

Mean ± std over several seeds (0–9 in the full run). The budgets are those of the official run: SA 50 000 iterations, GA 150 generations, Hybrid 100 generations + 20 000 SA iterations.

| benchmark | algo | makespan (min) | distance (km) | cost | runtime (ms) | valid |
|---|---:|---:|---:|---:|---:|---:|
| easy | SA | 49.66 ± 1.31 | 37.00 ± 1.33 | 61.83 ± 1.91 | 313.8 ± 0.7 | yes |
| easy | GA | 51.05 ± 2.41 | 36.12 ± 2.27 | 61.65 ± 2.48 | 165.3 ± 9.1 | yes |
| easy | Hybrid | 49.79 ± 2.18 | 34.62 ± 2.29 | 59.52 ± 2.00 | 234.7 ± 7.7 | yes |
| medium | SA | 84.98 ± 4.29 | 89.23 ± 4.32 | 131.72 ± 5.44 | 560.5 ± 1.7 | yes |
| medium | GA | 80.13 ± 5.26 | 91.55 ± 7.93 | 131.61 ± 10.28 | 384.2 ± 72.0 | yes |
| medium | Hybrid | 77.13 ± 5.35 | 82.52 ± 5.37 | 121.09 ± 7.05 | 485.5 ± 48.6 | yes |
| hard | SA | 108.00 ± 7.51 | 207.69 ± 11.53 | 261.69 ± 13.64 | 993.6 ± 2.2 | yes |
| hard | GA | 96.56 ± 6.47 | 183.38 ± 9.35 | 231.66 ± 11.27 | 508.4 ± 36.9 | yes |
| hard | Hybrid | 97.71 ± 4.53 | 185.87 ± 7.57 | 234.73 ± 7.80 | 712.1 ± 31.7 | yes |

Compare both makespan and distance: lambda weights makespan in `distance_km + lambda * makespan_min`. Standard deviations describe the variation across seeds; runtime depends on the host machine.
