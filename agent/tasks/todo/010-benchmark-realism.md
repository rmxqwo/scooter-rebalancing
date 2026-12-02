---
title: Role 1: realism checks of the shared benchmarks + stats in the format doc
paths: tests/test_benchmark_realism.py, docs/benchmark_format.md
done: pytest -q tests/test_benchmark_realism.py
priority: 1
---
## Context
`benchmarks/*.json` are frozen (do NOT modify or regenerate them). Zones have types; the city
centre is the middle of the node bounding box. Format: `docs/benchmark_format.md`.

## What to do
- `tests/test_benchmark_realism.py` (load JSON with `json`, no generator): for every benchmark
  1. mean distance to centre of `residential` zones > mean distance of `business|mall|nightlife` zones;
  2. `center` roads are slower on average (km/min) than `arterial` roads;
  3. morning targets favour hubs/universities: total target at `transport_hub|university` >= total current there;
  4. the largest single imbalance is <= 25 scooters (one zone is not absurd);
  5. on `hard`, total surplus >= 100 scooters (large imbalance as promised).
- In `docs/benchmark_format.md` add a section "Benchmark statistics" with a table per benchmark:
  zone counts by type, total to move, mean/max imbalance, road counts by category (numbers must
  match the JSON — the test may parse nothing from the doc, just keep it accurate).

## Check
`pytest -q tests/test_benchmark_realism.py` passes on the existing files without touching them.
If a realism check genuinely fails, do not weaken it silently: mark it `xfail(strict=True)` with the
measured numbers in the reason and say so in the final report.
