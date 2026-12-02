# Simulation timeline JSON

Generate a timeline for a Blender or browser renderer with the following command.

~~~shell
python scripts/export_sim.py --bench hard --algo GA --out results/sim.json
~~~

Times are simulated minutes after 22:00. Coordinates are in km, on the same
plane used by the benchmark. The exporter applies the benchmark's scheduled
road events while playing back a plan.

| Top-level key | Contents |
| --- | --- |
| `meta` | Benchmark and algorithm names (`bench`, `algo`), requested interval `dt`, and actual finish time `makespan_min`. |
| `nodes` | Node records with integer `id` and `x`, `y` coordinates. |
| `edges` | Undirected road records with endpoint IDs `u`, `v`, `length_km`, `base_time_min`, and `category`. |
| `zones` | Initial zone records with `node`, `type`, `scooters`, and `target`. |
| `frames` | Ordered snapshots starting at `t = 0` and ending at `meta.makespan_min`. The last interval can be shorter than `dt`. |
| `events` | Scheduled road changes in chronological order with `t`, `type` (`block_edge` or `unblock_edge`), and `u`, `v`. |
| `replans` | Replan records with `t`, van ID `van`, undirected road `edge`, `old_path`, `new_path`, runtime `ms`, number of `expanded` nodes, and outcome `ok`. |

Each frame contains the following fields.

- `t` gives the simulated snapshot time.
- `vans` contains each van's benchmark `id`, position `x`, `y`, integer `load`,
  and `state` (`driving`, `servicing`, `stuck`, or `done`).
- `zones` maps string node IDs to the current scooter count.
- `blocked` lists active road closures as sorted endpoint pairs `[u, v]`.

Road events and replans carry their exact simulation time. A frame reflects
a closure only while the road is blocked at that snapshot.
