---
title: Role 1: extra benchmark variants (evening traffic, return to depot)
paths: scripts/generate_variants.py, benchmarks/variants/, tests/test_variants.py
done: pytest -q tests/test_variants.py
priority: 0
---
## Context
Main benchmarks `benchmarks/{easy,medium,hard}.json` are frozen — do NOT touch them.
`Scenario.from_dict/to_dict`, `City.set_slot`, `return_to_depot` param exist (`docs/interfaces.md`).

## What to do
`scripts/generate_variants.py` writes into `benchmarks/variants/`: for each base benchmark
`<name>_evening.json` (slot `evening`, i.e. heavy traffic, same zones) and `<name>_depot.json`
(`return_to_depot: true`). Deterministic. Add `benchmarks/variants/README.md` (1 paragraph).

## Check
`tests/test_variants.py`: 6 files exist and load; zones/targets identical to the base file;
greedy plan valid; evening makespan > night makespan for the same greedy plan; depot variant
makespan >= base makespan.
