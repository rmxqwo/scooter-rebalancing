# sim.json format (v1)

One simulation exported for a renderer that knows nothing about our Python code
(Blender, three.js, Unreal — anything that reads JSON). Produced by
`scripts/export_sim.py`, consumed by the 3D scene.

```bash
python scripts/export_sim.py --bench hard --algo GA --out results/sim.json
```

## Top level

| field | type | meaning |
|---|---|---|
| `meta` | object | what was simulated and how |
| `nodes` | list | city graph vertices |
| `edges` | list | city roads |
| `zones` | list | zones with their **initial** scooter counts |
| `frames` | list | state of the world every `meta.dt` minutes |
| `events` | list | road-block events from the benchmark |
| `replans` | list | every online replan that happened |

## `meta`

| field | meaning |
|---|---|
| `bench` | `easy` / `medium` / `hard` |
| `algo` | `greedy` / `SA` / `GA` |
| `dt` | minutes between frames |
| `makespan_min` | time of the slowest van |
| `balanced` | every zone reached its target |
| `frames` | number of frames |
| `schema` | format version, currently `1` |

## `nodes`, `edges`, `zones`

```json
{"id": 0, "x": -0.019, "y": 0.0239}
{"u": 0, "v": 1, "length_km": 1.2152, "base_time_min": 1.6203, "category": "arterial"}
{"node": 0, "type": "university", "scooters": 13, "target": 17}
```

Coordinates are kilometres on a plane, same as in the benchmark. Roads are
undirected. Zone `scooters` in `zones` is the **initial** state; live counts are
in `frames[].zones`.

## `frames`

```json
{
  "t": 0.0,
  "vans": [{"id": 0, "x": 0.9999, "y": 3.065, "load": 0, "state": "driving"}],
  "zones": {"0": 13, "1": 13},
  "blocked": []
}
```

* `t` — minutes since 22:00 (`22:00 + t` is the wall clock).
* `vans[].state` — `driving`, `servicing`, `stuck` or `done`.
* `zones` — live scooter count per zone; **keys are strings** because JSON.
* `blocked` — list of `[u, v]` roads that are closed at this frame.

The first frame is `t = 0`, the last one is the end of the night
(`t >= makespan_min`). Frames are strictly increasing.

## `events` and `replans`

```json
{"t": 30.5, "type": "block_edge", "u": 7, "v": 8}
{"t": 30.5, "van": 2, "edge": [7, 8], "old_path": [3, 7, 8], "new_path": [3, 9, 8],
 "ms": 0.02, "expanded": 14, "ok": true}
```

`replans` is useful for the "road blocked → instant reroute" caption:
the renderer can highlight the van whose `id` equals `van` at time `t`.

## Size

With `dt = 0.5` the export is about 36 KB for easy and under 5 MB for hard;
`frames` dominates. Use `dt = 1.0` if the renderer needs fewer, larger steps.

## Determinism

`greedy` exports are byte-identical between runs. `SA`/`GA` use a fixed seed
(`seed=0`) in the script, so their exports are deterministic too.
