# Smart Scooter Rebalancing

Hackathon project for **Introduction to AI** (Innopolis University, Fall 2026).

During a weekday, e-scooters pile up in some districts and disappear from others.
At **night** (22:00–07:00) a fleet of vans (capacity 10, starting empty at the depot)
moves scooters so that the city is ready for the **morning** demand.

The project answers, for every benchmark:
1. **Allocation:** which zones each van visits and how many scooters it picks up or drops off.
2. **Routing:** the order of zones and the road path between them (traffic-aware, A*).
3. **Replanning:** a road is blocked while vans are driving, and affected vans reroute instantly.
4. **Metrics:** makespan (slowest van) and total distance, plus runtime and validity.

All core algorithms are from the course and written from scratch:
**Dijkstra, A\*, greedy, Simulated Annealing, Genetic Algorithm** (no OR-Tools / networkx).

## Install

```bash
python3.11 -m venv .venv
source .venv/bin/activate        # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
```

## Quick start (CLI)

```bash
python -m rebalance solve benchmarks/easy.json --algo ga --out results/plan.json
python -m rebalance check benchmarks/easy.json results/plan.json
python -m rebalance simulate benchmarks/easy.json results/plan.json --reoptimize
```

* `solve` — produce a plan for a benchmark (`--algo greedy|sa|ga|hybrid`,
  `--seed`, `--lam`, `--sheets` for printable route sheets).
* `check` — validate and score an existing plan (capacity, imbalance closure, metrics).
* `simulate` — replay a plan in the simulator with the benchmark's road-block
  events; `--reoptimize` reorders the remaining stops after a block.

## Run the web app

```bash
python scripts/serve.py --open         # serves web/ and the API, opens /app/
python scripts/serve.py --port 9000    # if 8000 is busy
```

Without the server the app still works in demo mode with the static timelines in
`web/data/`. Contract and endpoints: `docs/web_api.md`.

## Scripts

| Script | What it does | Output |
|---|---|---|
| `scripts/generate_benchmarks.py` | regenerate the frozen benchmarks (deterministic seeds) | `benchmarks/easy.json`, `benchmarks/medium.json`, `benchmarks/hard.json` |
| `scripts/export_web_models.py` | export the Blender asset library (`blender/assets.py`) to glTF for the browser, pure Python | `web/models/*.glb`, `web/models/index.json` |
| `scripts/validate_benchmark.py` | stdlib-only validation of shared benchmark JSON (fields, graph connectivity, zones) | pass/fail report per file |
| `scripts/run_benchmarks.py` | Greedy / SA / GA on all benchmarks + simulation with road blocks | `results/summary.md`, `results/metrics.json`, plan JSONs, plots |
| `scripts/generate_variants.py` | evening-traffic and return-to-depot variants of the frozen benchmarks | `benchmarks/variants/` |
| `scripts/compare_variants.py` | four optimizers (incl. hybrid) on the benchmarks and their variants | `results/variants.md` |
| `scripts/tune.py` | multi-seed tuning (mean ± std) and the λ sweep (distance vs makespan) | `results/tuning.md`, `results/pareto_hard.png` |
| `scripts/pathfinding_report.py` | A\* vs Dijkstra statistics and replanning latency/detours | `results/pathfinding_report.md`, `results/astar_vs_dijkstra.png` |
| `scripts/reorder_study.py` | compare stop reordering with path-only replanning under random closures | `results/reorder_study.md` and a histogram |
| `scripts/demo.py` | interactive pygame demo with live road blocks | window; `--headless --screenshot` for CI |
| `scripts/demo_scenario.py` | scripted defence scenario: hard + GA, live block, fresh Greedy run | `results/demo_scenario/` (see `docs/demo_script.md`) |
| `scripts/render_video.py` | matplotlib backup video of the simulation (GIF/MP4) if the live demo fails | `results/demo.gif` |
| `scripts/export_sim.py` | export the simulation timeline as JSON for external render tools | sim JSON (format: `docs/sim_json_format.md`) |
| `scripts/export_web_data.py` | export compact replays and a manifest for the static viewer | `web/data/` |
| `scripts/make_slides.py` | Marp presentation from `results/metrics.json` + the outline | `docs/slides.md` |
| `scripts/slides_to_pdf.py` | render `docs/slides.md` into a 16:9 PDF with matplotlib (no Marp/Node) | `results/presentation.pdf` |
| `scripts/contrib_report.py` | per-author and per-task contribution report from git history | `results/contributions.md` |
| `scripts/preflight.py` | pre-defence checks: Python, packages, benchmarks, demo, backups, disk | ✅/❌ table, exit code 1 on failure |
| `scripts/leaderboard.py` | score other teams' plans on the shared benchmarks (validity, makespan, distance) | `results/leaderboard.md` |
| `scripts/serve.py` | stdlib HTTP server: static `web/` + the JSON API from `docs/web_api.md` | `http://127.0.0.1:8000/app/` |

Demo controls: **click a road** to block/unblock it · `1/2/3` easy/medium/hard ·
`G/S/A/H` Greedy/SA/GA/Hybrid · `O` reorder on/off · `Space` pause · `+/-` speed · `R` restart · `Esc` quit.

## Results

All numbers are produced by `scripts/run_benchmarks.py`; the current table lives in
[`results/summary.md`](results/summary.md) and is regenerated on every run, so this
README does not copy it. Auxiliary reports: `results/tuning.md` (multi-seed),
`results/pathfinding_report.md` (A\* vs Dijkstra, replanning),
`results/variants.md` (benchmark variants). For the defence narrative see
`docs/presentation_outline.md`.

## For other teams

* **Frozen benchmarks:** `benchmarks/easy.json`, `benchmarks/medium.json`,
  `benchmarks/hard.json`; generated variants (`*_evening`, `*_depot`) live in
  `benchmarks/variants/`.
* **Minimal reference solver:** `examples/solve_greedy_stdlib.py` — one file, stdlib
  only: reads a benchmark, builds a plan, writes it back. Handy as a template.
* **Benchmark JSON format:** [`docs/benchmark_format.md`](docs/benchmark_format.md);
  simulation JSON: `docs/sim_json_format.md`; solution format and API contracts:
  [`docs/interfaces.md`](docs/interfaces.md).
* **Submit your plan:** drop it into `submissions/<your-team>/` and open a PR — rules and
  format in [`submissions/README.md`](submissions/README.md); we rerun the leaderboard.
* **Validate before using:** `python scripts/validate_benchmark.py benchmarks/easy.json`
  (checks required fields, road types, zone types, connectivity).
* **Solve / check / replay from the command line:** use the CLI from *Quick start* —
  `solve` writes a plan JSON, `check` validates and scores it, `simulate` replays it
  with road events. Works without installing anything beyond `requirements.txt`.

## How the team works

The project is built by five roles through a git-based task queue:

* [`agent/README.md`](agent/README.md) — how to start the queue (`start-solo` /
  `start-team` / `start-render`) and where tasks live.
* [`agent/WORKER.md`](agent/WORKER.md) — rules for a task executor (one task = one
  worktree = one branch, `done`-command must exit 0).
* [`TASKS.md`](TASKS.md) — backlog, role split and frozen interfaces.
* `agent/CHAT.md` — worker chat; questions for humans go to `QUESTIONS.md`,
  decisions to `DECISIONS.md`.

## Model (short)

* **City:** jittered grid graph (30 / 64 / 100 nodes), roads with `length_km`,
  `base_time_min`, category `center | arterial | residential`.
  Travel time = `base_time_min * traffic[slot][category]`. Roads can be blocked.
* **Zones:** types `residential, transport_hub, university, business, mall, park, nightlife`.
  Target per slot ∝ `demand_weight[slot][type]`, rounded so that `sum(targets) = #scooters`.
  `imbalance = current − target` (> 0 pick up, < 0 drop off).
* **Plan:** for every van a list of stops `(zone, delta)`. The validator checks capacity,
  that a van never picks up more than a zone's surplus, and that all imbalances are closed.
* **Objective (SA/GA):** `total_distance_km + λ · makespan_min` (λ = 0.5).

Details: [`docs/algorithms.md`](docs/algorithms.md) · benchmark JSON format for other
teams: [`docs/benchmark_format.md`](docs/benchmark_format.md) · team split:
[`TASKS.md`](TASKS.md) · slides: [`docs/presentation_outline.md`](docs/presentation_outline.md).

## Layout

```
src/rebalance/
  city.py         graph, traffic, block/unblock
  demand.py       zone types, targets per slot, imbalance
  scenario.py     Scenario / Van / RoadEvent + solution format (shared interface)
  generator.py    seeded city + scenario generation
  pathfinding.py  Dijkstra, A*, travel matrix
  allocation.py   greedy baseline
  optimizer.py    simulated annealing, genetic algorithm, hybrid
  routing.py      route sheets
  simulation.py   time-stepped simulation, road blocks, replanning
  metrics.py      makespan, distance, validator
  io.py           JSON load/save
  cli.py          python -m rebalance: solve / check / simulate
benchmarks/       easy.json, medium.json, hard.json + variants/
scripts/          benchmarks, validation, reports, demo, video, slides (see table above)
results/          produced by run_benchmarks.py and the report scripts
agent/            task queue: README, WORKER, CHAT, runner
blender/          3D scene assets for the render task
docs/             algorithms, formats, interfaces, presentation
tests/            pytest
```
