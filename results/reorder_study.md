# Stop reordering under random closures

Hard benchmark, 50 paired trials per solver. Each pair uses the same road closures.
A negative delta means reordering completed the run sooner.

| Solver | Reorders | Helped | Hurt | Same | Mean Δ (min) | Median Δ (min) | Max Δ (min) | Mean runtime Δ (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Greedy | 25 | 16.0% | 0.0% | 84.0% | -2.88 | +0.00 | +0.00 | +1.22 |
| SA | 28 | 8.0% | 0.0% | 92.0% | -0.05 | +0.00 | +0.00 | +1.82 |
| GA | 30 | 12.0% | 0.0% | 88.0% | -0.32 | +0.00 | +0.00 | +1.06 |

## Conclusions

- Reordering changed the stop sequence 83 times.
- It helped 18 paired trials and hurt 0 out of 150.
- Average added simulation time was +1.36 ms per trial.
