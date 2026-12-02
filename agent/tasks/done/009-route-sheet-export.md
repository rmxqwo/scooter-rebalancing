---
title: Role 5: export route sheets as CSV and Markdown per van
paths: src/rebalance/export.py, tests/test_export.py
done: pytest -q tests/test_export.py
priority: 0
---
## Context
`routing.route_sheets(scenario, routes)` returns a list of dicts (see `src/rebalance/routing.py`,
keys: `van`, `start_node`, `legs[]` with `from,to,path,travel_min,distance_km,arrive_min,service_min,
depart_min,delta,load_after,zone_type`, `finish_min`, `distance_km`). Contracts: `docs/interfaces.md`.
Do not modify existing modules (task 007 owns `cli.py`).

## What to do
New module `src/rebalance/export.py`:
- `sheets_to_csv(sheets, path)` — one row per leg, columns: van, step, from, to, zone_type, action
  (`pick`/`drop`/`return`), qty, travel_min, distance_km, arrive_min, depart_min, load_after, path
  (nodes joined by `-`). Use the `csv` module.
- `sheets_to_markdown(sheets, title) -> str` — one table per van + total line (finish, km), clock
  column `HH:MM` starting at 22:00.
- `export_all(scenario, routes, out_dir, name)` writes `<name>_routes.csv` and `<name>_routes.md`.

## Check
`tests/test_export.py` on `benchmarks/easy.json` with `greedy_allocate`: CSV row count == total
legs; sum of `qty` with sign == 0 for pick/drop; markdown contains one table per van and the clock
of the first arrival; files created in `tmp_path`; van with an empty route produces a table with
"no stops".
