# Web architecture: exported 2D replay to live simulation

This is a delivery roadmap. Stage 1 is the current increment; stages 2–4 are
proposals, with no API service or live deployment claimed. Preserve the frozen
functions in `docs/interfaces.md` and the timeline in `docs/sim_json_format.md`.
Change transport and presentation around the existing model.

```mermaid
flowchart LR
    Export[Python export scripts] --> JSON[Versioned static JSON]
    JSON --> Canvas[Browser 2D replay]
    Browser[Browser client] --> API[Stateless HTTP API - planned]
    API --> Cache[Versioned result cache]
    API --> Jobs[Bounded CPU job workers - planned]
    Browser <--> Gateway[WebSocket gateway - planned]
    Gateway <--> Owner[One Simulation process per session - planned]
    Owner --> Frames[Timeline-compatible frames]
    Frames --> Canvas
    Frames --> View3D[three.js adapter - planned]
```

## Stage 1 — static (now)

Serve `web/` and its generated `web/data/` on GitHub Pages. The manifest
`web/data/index.json` selects runs; `web/data/hard_ga.json` is one timeline.
`scripts/export_web_data.py` builds these files using `scripts/export_sim.py`.
The Canvas client is delivered separately by task 047: `web/index.html` (planned),
`web/viewer.js` (planned), and `web/style.css` (planned). These labels describe
their pending merge into this checkout, rather than a new backend dependency.

The timeline is the renderer contract: meta, nodes, edges, zones, frames, events
and replans. The manifest routes the user to a timeline without changing it.
Manifest makespan and distance are static **plan metrics**; timeline finish time
includes the scheduled closures. Show the two meanings explicitly. Keep loading,
interpolation and drawing separate, so a future transport adapter can retain the
same renderer. Unknown metadata must remain unknown rather than inferred from
van positions; additions such as explicit depot/capacity metadata need a versioned
contract review.

For an offline rehearsal, run this from the repository root:

```console
python -m http.server --bind 127.0.0.1 -d web 8000
```

Local serving uses the standard library. Public static hosting requires no Python
service. Record the data/code revision and keep the GIF backup available. The
local server is a rehearsal tool: Python documents only basic security checks
and advises against production use. [Python HTTP server documentation](https://docs.python.org/3.11/library/http.server.html)

## Stage 2 — API

Add a thin service in `src/rebalance/api.py` (planned), keeping transport out of
the algorithm modules. Reuse the CLI's loading, validation and error handling
from `src/rebalance/cli.py`; do not execute client-supplied shell commands.

| Proposed endpoint | Input and output | Existing implementation to wrap |
|---|---|---|
| `GET /benchmarks` | Versioned catalogue and allowed benchmark IDs | `src/rebalance/io.py` and `benchmarks/` |
| `POST /solve` | Benchmark ID/content, algorithm, seed, budgets and lambda; validated plan plus metrics | `src/rebalance/allocation.py`, `src/rebalance/optimizer.py`, `src/rebalance/metrics.py` |
| `POST /simulate` | Benchmark, validated plan, frame interval, event/reorder flags; existing timeline JSON | `src/rebalance/simulation.py` and the serialization pattern in `scripts/export_sim.py` |

Keep HTTP workers stateless. Cache results by a hash of canonical benchmark
content, algorithm and seed, also including optimiser parameters, graph/traffic
version, simulator flags, frame interval, code revision and reference Python
version. Namespace private cache entries by tenant. Store provenance beside the
existing timeline, so stage-1 consumers remain compatible. Invalidate on content
changes, not just a benchmark filename.

For a disposable local endpoint prototype, a custom standard-library handler is
possible. For the actual service, the proposal is FastAPI with Uvicorn: typed
request models, generated API documentation and a WebSocket path in the same
application. [FastAPI features](https://fastapi.tiangolo.com/features/)

Put CPU-heavy solving in bounded worker processes; async request
handling alone does not remove solver compute cost. FastAPI's deployment guide
explains process replication and separate worker memory. [FastAPI deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/)

**Proposed new dependencies:** FastAPI, Uvicorn (optionally its standard extras),
Pydantic for request models, and a WebSocket implementation such as websockets.
FastAPI/Starlette provide the application layer; these are future dependencies,
not additions to the current requirements. At first, use a bounded local process
pool and disk result cache. Add Redis plus its Python client only when shared
queue/routing requirements justify a separate service.

## Stage 3 — live

A WebSocket session owns one `Simulation` in a dedicated process. The client
sends validated commands such as `block_edge` with endpoint IDs and a command
sequence number. The owner serialises commands, calls `Simulation.block_edge`
and `Simulation.step`, then streams frames using the existing timeline fields.
Include session ID, sequence and graph revision in a transport envelope. Preserve
event ordering; acknowledge duplicate commands without applying them twice.

Use a gateway behind a load balancer with session affinity. A routing registry
maps the session to its owning process; reconnecting clients resume from a
checkpoint and last acknowledged command. Horizontal scaling adds session-owner
capacity on more hosts, while ordinary solve workers remain stateless. Bound
the number of sessions per host, their lifetime and their output queues. Slow
clients receive a recent snapshot instead of an unbounded backlog.

An in-memory session dictionary is sufficient for a single-process experiment.
Multiple API workers need explicit routing and recovery, because process memory
is not shared. FastAPI's WebSocket example explicitly limits its in-memory
connection list to a single running process. [FastAPI WebSocket documentation](https://fastapi.tiangolo.com/advanced/websockets/)

**Latency budget:** the current `results/pathfinding_report.md` reports hard
replanning at 0.02 ms mean and 0.04 ms maximum in its small local sample, below
0.1 ms. That is inner search time, excluding network, scheduling, serialization,
optional stop reordering and browser drawing. A proposed initial target is
100 ms p95 from an accepted command to a displayed updated frame; measure it
under concurrent sessions before making a service guarantee.

## Stage 4 — scale & 3D

For OSM road graphs with 10^4–10^5 nodes, profile graph loading and travel-matrix
construction before choosing fleet/session limits. `src/rebalance/landmarks.py`
already supplies ALT bounds; precompute landmark tables per graph/traffic
version. Precompute distance matrices for active depots, zones and van starts,
with explicit memory limits. Use spatial tiles for browser geometry and indexed
lookup of roads near a click. Cache invalidation must account for faster roads:
closures preserve an existing lower bound, whereas cost decreases can require
rebuilding it.

Use a job queue for SA/GA/Hybrid with budgets, cancellation, deadlines and stored
seeds. Separate batch optimisation capacity from interactive session capacity.
Partition data and quotas by city/tenant; allow operators to mutate only their
own simulation. Add authenticated operator access, authorization checks, HTTPS,
audit records and tenant-scoped result storage when this becomes an online tool.

A three.js view can consume the renderer-independent objects, frames and camera
from `blender/scene_plan.py` via a new `web/viewer3d.js` (planned). Keep metres in
the scene plan distinct from the timeline's kilometre coordinates. Reuse the
same event/time semantics while replacing the draw adapter. Blender remains an
offline video path, separate from the browser runtime.

## Risks, costs and measurements

| Risk or cost | Design response | Measurement before expanding |
|---|---|---|
| Replays grow with frame count, vans and zones | Compact exports, capped run size, interpolation; later chunked transport | Total transfer bytes, load time and browser memory |
| SA/GA monopolises request capacity | Bounded CPU workers and queue admission; cache repeated requests | Queue wait, solve p50/p95, CPU time and cancellation delay |
| Per-session processes duplicate graph memory | Bounded sessions; immutable shared datasets where practical | Resident memory per worker/session and host capacity |
| A worker dies or a socket reconnects | Checkpoints, sequence numbers and explicit owner routing | Recovery time, lost/duplicate command rate |
| Traffic changes invalidate cached paths/bounds | Graph/traffic keys and validation after cost decreases | Cache hit rate, rebuild time, route-cost agreement with Dijkstra |
| Tenants interfere or submit excessive jobs | Scoped authorization, quotas and input/iteration limits | Isolation tests and resource use per tenant |
| 2D/3D replay changes meaning or frame ordering | Shared JSON fixtures and adapters around the same contract | Matched positions, zone balance, closures and finish time |

Start with static hosting and local generation. The later costs are CPU for
solvers, RAM for graphs/session copies, storage for replays, transfer volume and
operating a gateway/cache. No hosting price or deployment capacity is claimed;
derive a budget from measured workload and retention requirements.

## Mapping to the repository

| Boundary | Reuse now | Future work |
|---|---|---|
| Data and feasibility | `src/rebalance/io.py`, `src/rebalance/metrics.py`, `docs/benchmark_format.md` | Validated API request models |
| Plans | `src/rebalance/optimizer.py`, `src/rebalance/allocation.py` | Bounded solve jobs and result provenance |
| Routing | `src/rebalance/pathfinding.py`, `src/rebalance/landmarks.py` | Large-graph caches and rebuild policies |
| Simulation and replay | `src/rebalance/simulation.py`, `scripts/export_sim.py`, `scripts/export_web_data.py` | Session owner, transport envelope and checkpoints |
| 3D representation | `blender/scene_plan.py` | Browser draw adapter |
| Shared comparisons | `scripts/leaderboard.py`, `submissions/README.md` | Validated submission API with tenant scopes |

Acceptance gates follow the stages: first replay exported runs offline; then
verify API results against the CLI; then inject closures, disconnects and worker
failures in live sessions; finally benchmark large graphs and 3D rendering.
Public function changes require a separate agreed task.
