---
title: Web (stage 1): export all runs to web/data/ with a manifest
paths: scripts/export_web_data.py, web/data/, tests/test_export_web_data.py, README.md
done: pytest -q tests/test_export_web_data.py && python scripts/export_web_data.py --out web/data && pytest -q tests/test_readme.py
priority: 3
---
## Context
The static web viewer (task 047, parallel) loads `web/data/index.json` and one sim.json per run.
`scripts/export_sim.py` has `export(bench, algo, out, dt=0.5)` writing one sim.json
(`docs/sim_json_format.md`). Official results: Python >= 3.11 (D29). Do not modify `src/` or
`scripts/export_sim.py` (import it via importlib, as other tests do).

Manifest format (shared with 047, do not change):
`{"version": 1, "runs": [{"id": "hard_ga", "bench": "hard", "algo": "GA", "file": "hard_ga.json",
"makespan_min": 86.2, "total_distance_km": 171.5}]}`

## What to do
`scripts/export_web_data.py`: `export_all(out_dir, benches=("easy","medium","hard"),
algos=("Greedy","SA","GA"), dt=0.5) -> dict` writes `<bench>_<algo lower>.json` for every pair and
`index.json` (runs sorted by bench then algo; metrics from the simulation without road blocks =
plan metrics, plus `sim_makespan_min` with blocks). Keep each file small: round coordinates to 3
decimals and times to 2; total size of `web/data/` < 15 MB. CLI `--out web/data`.
Commit the generated `web/data/` (it is the site's data).

## Check
`tests/test_export_web_data.py` (into `tmp_path`, easy only + one hard run): manifest has the exact keys
above; every `file` exists and loads; `makespan_min` equals `metrics.evaluate` of the same plan within
0.01; deterministic (two exports identical); size check. Then the `done` command writes the real data.

## README
This task adds a new script, so add one row for it to the scripts table in README.md (only that line) — `tests/test_readme.py::test_all_scripts_mentioned` requires every `scripts/*.py` to be mentioned.
