# Benchmark variant comparison

Plan metrics use each scenario's traffic and depot settings.

| Benchmark | Algorithm | Makespan (min) | Distance (km) | Runtime (ms) | Valid |
| --- | --- | ---: | ---: | ---: | --- |
| easy | Greedy | 56.70 | 48.08 | 0.03 | yes |
| easy | SA | 49.11 | 36.23 | 378.00 | yes |
| easy | GA | 55.60 | 35.21 | 183.77 | yes |
| easy | Hybrid | 53.68 | 31.24 | 271.82 | yes |
| medium | Greedy | 96.27 | 108.74 | 0.05 | yes |
| medium | SA | 88.12 | 97.17 | 652.86 | yes |
| medium | GA | 74.77 | 83.47 | 485.35 | yes |
| medium | Hybrid | 74.77 | 83.47 | 595.53 | yes |
| hard | Greedy | 121.59 | 216.69 | 0.12 | yes |
| hard | SA | 98.87 | 196.09 | 1186.01 | yes |
| hard | GA | 86.23 | 171.53 | 521.75 | yes |
| hard | Hybrid | 95.50 | 183.55 | 1150.52 | yes |
| easy_evening | Greedy | 94.64 | 54.37 | 0.03 | yes |
| easy_evening | SA | 64.80 | 35.96 | 398.44 | yes |
| easy_evening | GA | 68.90 | 39.85 | 192.66 | yes |
| easy_evening | Hybrid | 68.90 | 39.85 | 306.82 | yes |
| easy_depot | Greedy | 62.66 | 57.02 | 0.03 | yes |
| easy_depot | SA | 55.06 | 42.92 | 388.26 | yes |
| easy_depot | GA | 56.31 | 42.78 | 210.33 | yes |
| easy_depot | Hybrid | 56.31 | 42.78 | 292.90 | yes |
| medium_evening | Greedy | 126.69 | 109.74 | 0.06 | yes |
| medium_evening | SA | 114.83 | 88.72 | 659.51 | yes |
| medium_evening | GA | 106.03 | 93.90 | 321.81 | yes |
| medium_evening | Hybrid | 102.22 | 84.06 | 478.81 | yes |
| medium_depot | Greedy | 102.64 | 117.34 | 0.06 | yes |
| medium_depot | SA | 99.37 | 104.86 | 677.90 | yes |
| medium_depot | GA | 92.07 | 106.07 | 567.27 | yes |
| medium_depot | Hybrid | 89.78 | 100.52 | 626.22 | yes |
| hard_evening | Greedy | 148.96 | 218.11 | 0.13 | yes |
| hard_evening | SA | 147.61 | 205.65 | 1113.28 | yes |
| hard_evening | GA | 127.03 | 183.57 | 675.24 | yes |
| hard_evening | Hybrid | 136.35 | 185.95 | 883.28 | yes |
| hard_depot | Greedy | 128.37 | 235.00 | 0.13 | yes |
| hard_depot | SA | 106.00 | 205.45 | 1224.37 | yes |
| hard_depot | GA | 95.00 | 187.67 | 538.01 | yes |
| hard_depot | Hybrid | 96.27 | 189.59 | 795.90 | yes |

## Conclusions

- Evening traffic changes Greedy makespan by +40.3% on average.
- Returning to the depot changes Greedy makespan by +7.6% on average.
- 24 of 24 variant plans pass validation.
