# Web app — user guide

Interactive browser demo of the rebalancing pipeline: generate a city, solve it with
any algorithm, watch the simulation, block a road live and see the replanning. No
dependencies beyond Python 3.9+ (stdlib only) and a browser.

Contract of the HTTP API: [`docs/web_api.md`](web_api.md). Roadmap and planned stages:
[`docs/web_architecture.md`](web_architecture.md). Behaviour of the algorithms:
[`docs/algorithms.md`](algorithms.md).

## Run it

```bash
python scripts/serve.py --open          # http://127.0.0.1:8000/app/
python scripts/serve.py --port 9000     # другой порт
python scripts/serve.py --host 0.0.0.0  # показать другим машинам в сети
```

`--open` opens `http://127.0.0.1:<port>/app/` in the default browser. The server
serves the static app from `web/` and the JSON API under `/api/`; nothing else is
needed (no Flask, no npm, no build step).

Static hosting without Python also works — GitHub Pages, as in stage 1: the app then
runs in **demo mode** (see below).

## Screenshots

`docs/img/` is empty: the screenshots were not taken on a machine with a working
browser + WebGL at the time this guide was written. What to expect:

- **2D view** (`view2d.js`): schematic city, roads as thick grey strips (centre
  roads widest), zone pads as discs with a coloured ring (green = surplus,
  red = deficit, grey = balanced), vans as coloured rounded rectangles with their
  remaining path as a dashed line, blocked roads painted red with an orange barrier.
- **3D view** (`view3d.js`, three.js): low-poly city — towers, malls, houses and
  trees sized by their block, coloured trucks with a ground marker and a thin path
  line, pads with scooters and a `current/target` label. Buttons top-left:
  **Overview** (45° bird view) and **Follow van…** (damped chase camera that rises
  above buildings blocking the view).

Related plots from the batch runs (not from the app, but the same data scale):
`results/routes_hard.png`, `results/convergence_hard.png`, `results/astar_vs_dijkstra.png`.
To add real app screenshots, run the server, open `/app/`, press Generate → Solve →
3D, and save both views into `docs/img/2d.png` and `docs/img/3d.png`.

## What the app does

| Control | Effect |
|---|---|
| **rows / cols / zones / vans / scooters / blocks / imbalance / seed** | parameters of `POST /api/generate` (server clamps them, see the limits below) |
| **Generate** | builds a new city and shows the summary (`nodes`, `zones`, `vans`, scooters `to_move`) |
| **Load benchmark ▾** | loads `easy` / `medium` / `hard` from `benchmarks/` instead of generating |
| **Algorithm** | `Greedy`, `SA`, `GA`, `Hybrid` |
| **Seed** (🎲) | seed for the solver; the same seed gives the same plan |
| **Budget** | `fast` (interactive, < 2 s on hard) or `full` (the batch-run quality) |
| **Solve** | plans, shows makespan / distance, then simulates and starts playback |
| **Compare** | runs all four algorithms on the current city and fills the comparison table |
| **Live block** | with `Reoptimize` on: click a road in the view at playback time `t`, the client re-simulates with `extra_events: [{t, type: "block_edge", u, v}]` and continues from `t` |
| **Play / pause, speed, time slider, clock** | playback of the timeline frames |
| **2D / 3D** toggle | switches the view; both implement the same interface (`load`, `setTime`, `onRoadClick`, `resize`, `dispose`) |
| Metrics panel | makespan, distance, replans, balanced |

### Keyboard shortcuts

| Key | Action |
|---|---|
| `Space` | play / pause |
| `→` / `←` | step the playback by 1 minute |
| `1` `2` `3` `4` | pick Greedy / SA / GA / Hybrid |
| `b` | toggle 2D ↔ 3D |

Shortcuts are ignored while the focus is in an input or a select.

## Demo mode

If `/api/health` does not answer (static hosting, or the server is not running), the
app stops pretending to be live: the badge shows **Demo mode** and the app loads the
pre-computed timelines from `web/data/index.json` — the nine runs `easy|medium|hard`
× `Greedy|SA|GA`. Generate / Solve / Compare / live blocks are disabled (they need
the API); playback, both views and the metrics of the loaded run work, so the demo
can be shown from a plain file server or GitHub Pages.

## Limits and budgets

From `docs/web_api.md` (the server clamps and rejects, it never crashes):

- `rows`, `cols` 3–20 each, at most 400 nodes; `zones` 2 … nodes − 1;
  `vans` 1–10; `scooters` 10–2000; `imbalance` 0.0–1.0; `blocks` 0–5; `capacity` 1–50.
- Request bodies up to 2 MB; errors are `{"error", "field"}` with HTTP 400 / 422 / 500.
- **fast** budget: SA 5 000 iterations, GA 30 generations, Hybrid 20 gen + 3 000 SA
  iterations — target < 2 s on `hard`.
- **full** budget: the defaults used for `results/` (SA 50 000, GA 150 gen); refused
  for scenarios over 400 nodes or 2 000 scooters.
- A simulated timeline is returned whole (frames every `dt` minutes, default 0.5), so
  long runs produce big responses; the client asks for one run at a time.

## Live road block

1. Solve a plan (this stores `scenario` + `plan` in the client).
2. Turn **Reoptimize** on if you want the remaining stops reordered after the block.
3. Click a road in the view at the current playback time `t`.
4. The client calls `POST /api/simulate` with the same plan plus
   `extra_events: [{t, type: "block_edge", u, v}]`, receives a new timeline and keeps
   playing from `t`. The road is painted red, a barrier appears on it, and the metrics
   panel shows the number of replans.
5. A block that would disconnect the city graph is refused with **422** — the app
   reports it in the log panel and keeps the old timeline.

The block is exactly the simulation's own event model (`src/rebalance/simulation.py`), so
the replay is deterministic: same scenario, same plan, same events → same timeline.

## How it maps to the roadmap

| Stage in `docs/web_architecture.md` | State in this app |
|---|---|
| **1 — static** | `web/data/` with the nine timelines + `index.json`; demo mode above |
| **2 — API** | real: `scripts/serve.py` + `src/rebalance/service.py` implement the contract in `docs/web_api.md` (`/api/generate`, `/solve`, `/simulate`, `/compare`, `/benchmarks`); the app talks to it through `web/app/api.js` |
| **3 — live** | partially: live road blocks are re-simulated deterministically today; the planned WebSocket session owning one `Simulation` is not built yet |
| **4 — scale & 3D** | 3D is real (three.js, vendored in `web/vendor/three/`, 1200-unit city, follow camera); OSM-scale graphs (10⁴–10⁵ nodes) are still future work |

## Tests

```bash
pytest -q tests/test_web_e2e.py tests/test_web_architecture.py   # этот гайд + e2e
pytest -q tests/test_web_app.py tests/test_web_viewer.py         # app shell, views
```

`tests/test_web_e2e.py` starts the real server on a free port and walks the whole user
flow over HTTP — generate (seed 7, 6×6, 2 vans) → solve with each of the four
algorithms → simulate → live block on the van's road (asserts a replan) → compare —
plus every file the page and its module graph reference, and the demo manifest. A
disconnecting block is asserted to be refused with 422. The headless-browser check is
skipped with an explicit reason when no Chrome/Chromium or Playwright is installed.
