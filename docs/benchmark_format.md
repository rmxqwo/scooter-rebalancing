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

## Benchmark statistics

Scooters to move is the sum of zone surpluses. Mean and maximum are computed
from the absolute imbalance of every zone, including balanced zones.

### easy

| Metric | Value |
|---|---:|
| Zones: residential | 5 |
| Zones: transport_hub | 3 |
| Zones: university | 3 |
| Zones: business | 1 |
| Zones: mall | 0 |
| Zones: park | 3 |
| Zones: nightlife | 0 |
| Roads: center | 6 |
| Roads: arterial | 13 |
| Roads: residential | 26 |
| Scooters to move | 30 |
| Mean absolute imbalance (scooters) | 4.00 |
| Maximum absolute imbalance (scooters) | 6 |

### medium

| Metric | Value |
|---|---:|
| Zones: residential | 14 |
| Zones: transport_hub | 7 |
| Zones: university | 2 |
| Zones: business | 2 |
| Zones: mall | 1 |
| Zones: park | 3 |
| Zones: nightlife | 1 |
| Roads: center | 13 |
| Roads: arterial | 29 |
| Roads: residential | 63 |
| Scooters to move | 62 |
| Mean absolute imbalance (scooters) | 4.13 |
| Maximum absolute imbalance (scooters) | 7 |

### hard

| Metric | Value |
|---|---:|
| Zones: residential | 19 |
| Zones: transport_hub | 7 |
| Zones: university | 5 |
| Zones: business | 8 |
| Zones: mall | 5 |
| Zones: park | 4 |
| Zones: nightlife | 2 |
| Roads: center | 18 |
| Roads: arterial | 54 |
| Roads: residential | 95 |
| Scooters to move | 109 |
| Mean absolute imbalance (scooters) | 4.36 |
| Maximum absolute imbalance (scooters) | 8 |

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

## Regenerate
```bash
python scripts/generate_benchmarks.py   # deterministic: same seeds, same files
```

## Reference results (our baseline)
See `results/summary.md`. Please cite this repository if you use the benchmark.
