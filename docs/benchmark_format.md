# Benchmark format (v1.0)

Every benchmark is **one self-contained JSON file**: graph, zones, current and target
scooter counts, vans, parameters and road-block events. You do **not** need our
generator or our code to use it. Any language that reads JSON can solve it.

Files: `benchmarks/easy.json`, `benchmarks/medium.json`, `benchmarks/hard.json`.

| benchmark | nodes | roads | zones | vans | scooters | scooters to move | road blocks |
|---|---:|---:|---:|---:|---:|---:|---:|
| easy   | 30  | 45  | 15 | 2 | 150 | 30  | 0 |
| medium | 64  | 105 | 30 | 3 | 175 | 62  | 1 |
| hard   | 100 | 167 | 50 | 5 | 200 | 109 | 3 |

## Top-level fields

| field | type | meaning |
|---|---|---|
| `format_version` | string | `"1.0"` |
| `name` | string | `easy` / `medium` / `hard` |
| `description` | string | human-readable summary |
| `seed` | int | seed used by `scripts/generate_benchmarks.py` |
| `slot` | string | slot in which the vans drive: decides traffic (`night`) |
| `target_slot` | string | slot whose demand defines the targets (`morning`) |
| `params` | object | see below |
| `depot` | int | node id of the depot |
| `vans` | list | see below |
| `zones` | list | see below |
| `events` | list | road blocks during the simulation, see below |
| `nodes` | list | graph nodes |
| `edges` | list | graph roads (undirected) |
| `traffic` | object | `traffic[slot][category]` = multiplier of `base_time_min` |

### `params`

| field | default | meaning |
|---|---|---|
| `service_time_per_scooter_min` | 0.5 | minutes to load or unload one scooter |
| `return_to_depot` | false | must vans return to the depot at the end? |
| `slot_window_min` | 540 | time available (night 22:00–07:00), makespan must fit in it |

### `nodes`
```json
{"id": 0, "x": 0.12, "y": -0.08}
```
`x`, `y` are coordinates in **km** on a plane (useful for A* heuristics and drawing).

### `edges`
```json
{"u": 0, "v": 1, "length_km": 1.2152, "base_time_min": 1.6203, "category": "arterial"}
```
* Roads are **undirected**.
* `category` ∈ `center` | `arterial` | `residential`.
* Travel time in the current slot: `base_time_min * traffic[slot][category]`.
* Guaranteed: `length_km >= euclidean distance(u, v)`, the graph is connected,
  and it stays connected when all `events` roads are blocked.

### `zones`
```json
{"node": 0, "type": "university", "scooters": 13, "target": 17}
```
* `type` ∈ `residential`, `transport_hub`, `university`, `business`, `mall`, `park`, `nightlife`.
* `imbalance = scooters - target`: **> 0** means surplus (pick up), **< 0** means deficit (drop off).
* `sum(scooters) == sum(target)` and `sum(imbalance) == 0`.
* Targets are already computed. You do **not** need our demand model.

### `vans`
```json
{"id": 0, "start_node": 16, "capacity": 10, "initial_load": 0}
```

### `events`
```json
{"type": "block_edge", "time_min": 30.5, "u": 7, "v": 8}
```
At simulation time `time_min` (minutes after the start of rebalancing), road `(u, v)` is
closed for the rest of the night. Vans already driving towards it must replan.
`unblock_edge` is also allowed (reopen a road). The events were chosen so that they
hit vans of the greedy baseline while they are driving.

## Expected solution format

One route per van (same order as `vans`). Each stop is a zone and a signed amount:
```json
[
  [{"zone": 12, "delta": 7}, {"zone": 30, "delta": -7}],
  [{"zone": 4, "delta": 10}, {"zone": 9, "delta": -6}, {"zone": 21, "delta": -4}]
]
```
`delta > 0` means pick up, `delta < 0` means drop off.

**Feasible** iff:
1. pick-ups only at surplus zones, drop-offs only at deficit zones;
2. van load stays in `[0, capacity]` after every stop (vans start with `initial_load`);
3. at the end every zone has `scooters == target`.

**Metrics** (vans start at `start_node`, travel on fastest paths in slot `slot`):
* `makespan_min` = time of the slowest van (travel + service);
* `total_distance_km` = sum of road lengths driven by all vans.

## Use from Python (our code)
```python
from rebalance.io import load_benchmark
from rebalance.pathfinding import scenario_matrix
from rebalance.allocation import greedy_allocate
from rebalance.metrics import validate, evaluate

scen = load_benchmark("benchmarks/hard.json")
m = scenario_matrix(scen)
routes = greedy_allocate(scen, m)
print(validate(scen, routes), evaluate(scen, routes, m).as_dict())
```

## Benchmark statistics

Numbers below are read from the JSON files themselves and guarded by
`tests/test_benchmark_realism.py`. The imbalance columns are absolute values,
`|scooters - target|`.

**Zone counts by type**

| benchmark | residential | transport_hub | university | business | mall | park | nightlife |
|---|---:|---:|---:|---:|---:|---:|---:|
| easy | 5 | 3 | 3 | 1 | 0 | 3 | 0 |
| medium | 14 | 7 | 2 | 2 | 1 | 3 | 1 |
| hard | 19 | 7 | 5 | 8 | 5 | 4 | 2 |

**Movement and imbalance**

| benchmark | scooters | to move | mean imbalance | max imbalance |
|---|---:|---:|---:|---:|
| easy | 150 | 30 | 4.00 | 6 |
| medium | 175 | 62 | 4.13 | 7 |
| hard | 200 | 109 | 4.36 | 8 |

**Roads by category**

| benchmark | center | arterial | residential |
|---|---:|---:|---:|
| easy | 6 | 13 | 26 |
| medium | 13 | 29 | 63 |
| hard | 18 | 54 | 95 |

Realism assumptions checked by the test: residential zones sit farther from the city
centre than business/mall/nightlife; `center` roads are slower per km than `arterial`;
morning targets favour hubs and universities; no single zone has an imbalance above 25
scooters; `hard` moves at least 100 scooters.

## Regenerate
```bash
python scripts/generate_benchmarks.py   # deterministic: same seeds, same files
```

## Reference results (our baseline)
See `results/summary.md`. Please cite this repository if you use the benchmark.
