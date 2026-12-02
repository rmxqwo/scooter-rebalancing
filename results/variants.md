# Benchmark variant comparison

Plan metrics use each scenario's traffic and depot settings.

| Benchmark | Algorithm | Makespan (min) | Distance (km) | Runtime (ms) | Valid |
| --- | --- | ---: | ---: | ---: | --- |
| easy | Greedy | 56.70 | 48.08 | 0.02 | yes |
| easy | SA | 48.36 | 35.76 | 258.69 | yes |
| easy | GA | 55.60 | 35.21 | 141.41 | yes |
| easy | Hybrid | 53.68 | 31.24 | 197.60 | yes |
| medium | Greedy | 96.27 | 108.74 | 0.04 | yes |
| medium | SA | 79.47 | 85.25 | 475.55 | yes |
| medium | GA | 74.77 | 83.47 | 369.52 | yes |
| medium | Hybrid | 69.94 | 75.64 | 436.97 | yes |
| hard | Greedy | 121.59 | 216.69 | 0.09 | yes |
| hard | SA | 99.20 | 190.02 | 833.52 | yes |
| hard | GA | 86.23 | 171.53 | 390.84 | yes |
| hard | Hybrid | 94.06 | 181.02 | 570.78 | yes |
| easy_evening | Greedy | 94.64 | 54.37 | 0.02 | yes |
| easy_evening | SA | 69.58 | 40.73 | 268.67 | yes |
| easy_evening | GA | 68.90 | 39.85 | 142.31 | yes |
| easy_evening | Hybrid | 68.62 | 38.10 | 201.89 | yes |
| easy_depot | Greedy | 62.66 | 57.02 | 0.02 | yes |
| easy_depot | SA | 54.62 | 44.43 | 267.80 | yes |
| easy_depot | GA | 56.31 | 42.78 | 156.87 | yes |
| easy_depot | Hybrid | 53.73 | 41.16 | 208.80 | yes |
| medium_evening | Greedy | 126.69 | 109.74 | 0.04 | yes |
| medium_evening | SA | 114.70 | 93.04 | 482.96 | yes |
| medium_evening | GA | 106.03 | 93.90 | 239.54 | yes |
| medium_evening | Hybrid | 106.03 | 93.90 | 348.88 | yes |
| medium_depot | Greedy | 102.64 | 117.34 | 0.04 | yes |
| medium_depot | SA | 94.93 | 103.61 | 482.05 | yes |
| medium_depot | GA | 92.07 | 106.07 | 396.22 | yes |
| medium_depot | Hybrid | 84.13 | 90.68 | 460.88 | yes |
| hard_evening | Greedy | 148.96 | 218.11 | 0.09 | yes |
| hard_evening | SA | 143.79 | 205.86 | 802.20 | yes |
| hard_evening | GA | 127.03 | 183.57 | 492.32 | yes |
| hard_evening | Hybrid | 136.35 | 185.95 | 640.49 | yes |
| hard_depot | Greedy | 128.37 | 235.00 | 0.09 | yes |
| hard_depot | SA | 105.30 | 223.16 | 858.47 | yes |
| hard_depot | GA | 95.00 | 187.67 | 395.23 | yes |
| hard_depot | Hybrid | 96.27 | 189.59 | 579.27 | yes |

## Conclusions

- Evening traffic changes Greedy makespan by +40.3% on average.
- Returning to the depot changes Greedy makespan by +7.6% on average.
- 24 of 24 variant plans pass validation.
