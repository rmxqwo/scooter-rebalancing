---
title: Role 3: compare algorithms on benchmark variants (evening traffic, return to depot)
paths: scripts/compare_variants.py, tests/test_compare_variants.py
done: pytest -q tests/test_compare_variants.py
priority: 0
---
## Context
`benchmarks/variants/*.json` (019): `<name>_evening.json`, `<name>_depot.json`.
Optimizers: `greedy_allocate`, `simulated_annealing`, `genetic_algorithm`, `hybrid`.
Do not modify `src/` or other scripts.

## What to do
`scripts/compare_variants.py`: `compare(paths, fast=False) -> list[dict]` (variant, algo,
makespan_min, total_distance_km, runtime_ms, valid) and `main(out_dir="results", fast=False)`
writing `results/variants.md` (table + 3 bullet conclusions computed from the numbers, e.g.
"evening traffic raises makespan by X% on average").

## Check
`tests/test_compare_variants.py` with `fast=True` on the easy variants: all valid; evening
makespan > night makespan for Greedy; markdown file created in `tmp_path` with the table.
