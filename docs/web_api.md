# Web app API contract (v1)

Shared contract for the web app tasks 056–060. **Do not change field names or shapes without a task that says
so.** Server: `python scripts/serve.py [--port 8000]` (stdlib only), serves the static app from `web/` and the
JSON API under `/api/`. All bodies are JSON (`Content-Type: application/json`), UTF-8.

## Data types

- **Scenario** = exactly the benchmark JSON (`docs/benchmark_format.md`): `nodes`, `edges`, `zones`, `vans`,
  `depot`, `slot`, `target_slot`, `traffic`, `params`, `events`, `name`, …
- **Plan** = `[[{"zone": int, "delta": int}, ...], ...]` — one list per van (same as `routes_to_json`).
- **Timeline** = exactly the sim.json format (`docs/sim_json_format.md`): `meta`, `nodes`, `edges`, `zones`,
  `frames`, `events`, `replans`. `meta` additionally carries `algo`, `seed`, `reoptimize`.
- **Metrics** = `{"makespan_min", "total_distance_km", "total_time_min", "runtime_ms", "valid": bool,
  "errors": [str]}` (rounded to 2 decimals).
- **Error** = HTTP 400 / 422 / 500 with `{"error": "<message>", "field": "<name or null>"}`.

## Endpoints

| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/api/health` | — | `{"ok": true, "version": "1"}` |
| GET | `/api/benchmarks` | — | `{"benchmarks": [{"id": "easy", "nodes": 30, "zones": 15, "vans": 2, "scooters": 150}, ...]}` |
| GET | `/api/benchmarks/<id>` | — | Scenario |
| POST | `/api/generate` | `GenerateParams` | `{"scenario": Scenario, "summary": {...}}` |
| POST | `/api/solve` | `{"scenario": Scenario, "algo": "Greedy"\|"SA"\|"GA"\|"Hybrid", "seed": 0, "budget": "fast"\|"full"}` | `{"plan": Plan, "metrics": Metrics}` |
| POST | `/api/simulate` | `{"scenario": Scenario, "plan": Plan, "extra_events": [{"t", "type", "u", "v"}], "reoptimize": false, "dt": 0.5}` | `{"timeline": Timeline, "metrics": {"sim_makespan_min", "replans", "balanced"}}` |
| POST | `/api/compare` | `{"scenario": Scenario, "algos": [...], "seed": 0, "budget": "fast"}` | `{"results": [{"algo", "metrics", "sim_makespan_min"}]}` |

### GenerateParams (all optional, defaults in brackets, server clamps to limits)

| Field | Default | Limits |
|---|---|---|
| `rows`, `cols` | 8, 8 | 3–20 each (≤ 400 nodes) |
| `zones` | 30 | 2 … nodes − 1 |
| `vans` | 3 | 1–10 |
| `scooters` | 175 | 10–2000 |
| `imbalance` | 0.7 | 0.0–1.0 |
| `blocks` | 1 | 0–5 (scheduled road blocks) |
| `seed` | 0 | int |
| `capacity` | 10 | 1–50 |

### Budgets (keep the UI responsive)
- `fast`: SA 5 000 iterations, GA 30 generations, Hybrid 20 gen + 3 000 SA iterations — target < 2 s on hard.
- `full`: the defaults used for `results/` (SA 50 000, GA 150 gen). The server refuses `full` for
  scenarios > 400 nodes or > 2000 scooters.

### Live road block (UI behaviour, no extra endpoint)
The user clicks a road at playback time `t` → the client calls `/api/simulate` with the same plan and
`extra_events` + `{"t": t, "type": "block_edge", "u", "v"}` → the simulation replays deterministically from
0 with the block and the client continues playing from `t`. Blocks that would disconnect the graph are
rejected with 422.

## Python service layer (task 056) — `src/rebalance/service.py`

```python
def list_benchmarks() -> list[dict]
def load_benchmark_dict(bench_id: str) -> dict
def generate(params: dict) -> dict                    # {"scenario", "summary"}
def solve(scenario: dict, algo: str, seed: int = 0, budget: str = "fast") -> dict   # {"plan", "metrics"}
def simulate(scenario: dict, plan: list, extra_events: list | None = None,
             reoptimize: bool = False, dt: float = 0.5) -> dict  # {"timeline", "metrics"}
def compare(scenario: dict, algos: list[str], seed: int = 0, budget: str = "fast") -> dict
class ServiceError(ValueError): field: str | None     # → HTTP 400/422
```

## Front-end modules (tasks 058, 059)

- `web/app/api.js` — `api.generate(params)`, `api.solve(...)`, `api.simulate(...)`, `api.compare(...)`,
  `api.benchmarks()`; when the server is unreachable falls back to **demo mode**: loads `web/data/index.json`
  timelines (no generation).
- 2D view (`web/app/view2d.js`) and 3D view (`web/app/view3d.js`) implement the same interface:

```js
export function mount(container) -> {
  load(timeline),            // full Timeline object
  setTime(tMinutes),         // render state at time t (interpolated)
  onRoadClick(callback),     // callback({u, v, t}) when the user clicks a road
  resize(),
  dispose()
}
```

The app shell (`web/app/index.html` + `app.js`) owns playback (play/pause/speed/slider), panels and the
2D/3D toggle and calls `setTime` on the active view each animation frame.
