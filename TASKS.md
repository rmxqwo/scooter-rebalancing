# TASKS: 5 roles

Deadline: **presentation PDF by 03.12.2026 08:50**, defense from 11:00.
Suggested timeline: mandatory tasks by **~22:00**, merge freeze **02:00**,
slides final **07:30**.

Rules
* Branches: `role/1-city`, `role/2-pathfinding`, `role/3-optimization`, `role/4-demo`,
  `role/5-integration`. Merge into `main` via MR/PR. Role 5 reviews and merges.
* Before every MR: `pytest` is green and `python scripts/run_benchmarks.py --fast` passes.
* Edit only files you own. If you need a change in someone else's file or in a
  **frozen interface** (below), ask in the chat first.
* Do **not** regenerate `benchmarks/*.json` after **20:00** unless the team agrees:
  other teams may already use them, and the results table depends on them.

---

## Frozen interfaces (change only after agreement)

```python
# scenario.py  (owner: Role 1, shared by everyone)
Stop   = tuple[int, int]            # (zone_node, delta); delta>0 pick-up, <0 drop-off
Routes = list[list[Stop]]           # routes[i] belongs to scenario.vans[i]
class Scenario:  name, city, zones: dict[int, Zone], depot, vans: list[Van], slot,
                 target_slot, service_time_per_scooter_min, return_to_depot,
                 slot_window_min, events: list[RoadEvent]
    def imbalance(self) -> dict[int, int]; def copy(self) -> Scenario
    def to_dict(self) -> dict; @classmethod from_dict(d) -> Scenario
class Van:       id, start_node, capacity=10, initial_load=0
class RoadEvent: time_min, u, v, type="block_edge" | "unblock_edge"

# city.py  (Role 1)
class City:
    nodes: dict[int, Node]; edges: dict[tuple[int,int], Edge]; adj; traffic; slot
    def neighbors(u) -> Iterator[(v, Edge)]   # skips blocked roads
    def edge(u, v) -> Edge; def edge_time(u, v, slot=None) -> float
    def block(u, v); def unblock(u, v); def is_connected(ignore_blocked=False) -> bool
    def euclid_km(a, b) -> float; def max_speed_km_per_min() -> float; def copy() -> City
# demand.py (Role 1)
class Zone: node, type, scooters, target; imbalance property
def compute_targets(zones, slot, total=None, weights=None) -> list[int]

# pathfinding.py  (Role 2)
class PathResult: path, time_min, length_km, expanded, found
def dijkstra(city, src, dst) -> PathResult
def astar(city, src, dst, v_max=None) -> PathResult
def build_matrix(city, nodes) -> TravelMatrix   # .t(a,b) .d(a,b) .path(a,b)
def scenario_matrix(scenario) -> TravelMatrix

# allocation.py / optimizer.py  (Role 3)
def greedy_allocate(scenario, matrix) -> Routes
def simulated_annealing(scenario, matrix, *, seed=0, iterations=..., lam=0.5, ...) -> OptResult
def genetic_algorithm(scenario, matrix, *, seed=0, pop_size=..., generations=..., lam=0.5, ...) -> OptResult
class OptResult: routes, cost, history, runtime_ms, iterations

# simulation.py  (Role 4 engine, Role 2 replanning methods)
class Simulation(scenario, routes, apply_events=True):
    t; vans: list[VanAgent]; city; zones; log: list[str]; replans: list[ReplanRecord]
    def step(dt); def run(dt=0.5) -> SimResult; done: bool
    def block_edge(u, v) -> list[ReplanRecord]; def unblock_edge(u, v)
    def van_position(agent) -> (x, y); def remaining_imbalance() -> dict

# metrics.py / routing.py / io.py  (Role 5)
def validate(scenario, routes) -> (bool, list[str])
def evaluate(scenario, routes, matrix) -> Metrics   # makespan_min, total_distance_km, ...
def route_sheets(scenario, routes) -> list[dict]
def load_benchmark(path) -> Scenario; def save_benchmark(scenario, path)
```

---

## Role 1: City & Data (branch `role/1-city`)

**Owns:** `src/rebalance/city.py`, `demand.py`, `generator.py`, `scenario.py`,
`benchmarks/`, `scripts/generate_benchmarks.py`, `docs/benchmark_format.md`,
`tests/test_city_and_benchmarks.py`.

**Goal:** a believable city and demand, and a clean shared benchmark (**+1% bonus**).

Mandatory
- [ ] Review the demand weights (`DEMAND_WEIGHTS`) and traffic table (`DEFAULT_TRAFFIC`) and justify every number in 1 line (sources: common sense, Whoosh/Urent articles).
- [ ] Check the 3 benchmarks visually (`results/routes_*.png`): realistic zone placement (residential at the edges, business/nightlife in the centre). Adjust the generator if needed **before 20:00**.
- [ ] Polish `docs/benchmark_format.md`; add a tiny "solve in 10 lines" example in a language other than Python, or as pseudo-code.
- [ ] Publish the benchmark to other teams (course chat / GitLab link) and collect who uses it (needed for slide 10 + bonus).
- [ ] Add a `validate_benchmark.py` check (connected, sums, events keep connectivity) that other teams can run.

If time remains
- [ ] Rush-hour slots: optional benchmark variants `*_evening.json` (rebalancing during the day with heavier traffic).
- [ ] Clustered "districts" instead of a pure grid (rivers or bridges = bottleneck roads).
- [ ] Time-dependent traffic inside a slot (piecewise multipliers).

**DoD:** 3 benchmarks frozen, documented, tests green, link sent to other teams.
**Defense:** slide 2 (problem and model) and the benchmark/bonus part. Explain graph, slots, targets (largest remainder), imbalance.
**Depends on:** nothing (lowest layer). Changing JSON fields breaks everyone: discuss first.

---

## Role 2: Pathfinding & Replanning (branch `role/2-pathfinding`)

**Owns:** `src/rebalance/pathfinding.py`; in `simulation.py` the methods
`block_edge`, `unblock_edge`, `_plan_leg`; `tests/test_pathfinding.py`.

**Goal:** show that search is correct and fast, and that replanning is instant and sensible.

Mandatory
- [ ] Write the admissibility proof of the A* heuristic for the slide (3–4 lines, see `docs/algorithms.md`) + consistency argument.
- [ ] Extend the A* vs Dijkstra comparison: expanded nodes **and** time, on all benchmarks; add a small bar chart (`results/astar_vs_dijkstra.png`).
- [ ] Replanning statistics on `hard`: number of replans, mean/max ms, detour cost (time after block − time before).
- [ ] Re-optimize the **order** of a van's remaining stops after a block (e.g. small SA or nearest-feasible reorder, keeping load feasibility). Option flag `reoptimize=True`.

If time remains
- [ ] Bidirectional A* or a landmark heuristic (ALT) and compare expansions.
- [ ] When a block makes a stop unreachable, give that stop to another van.
- [ ] Incremental replanning (reuse the old search tree, e.g. D* Lite idea), as a "future work" slide if not done.

**DoD:** tests green (A* == Dijkstra cost, heuristic admissible, blocked road avoided); table/plot in `results/`.
**Defense:** A* slide + replanning slide. Explain the heuristic and why it is admissible; show the replan log during the demo.
**Depends on:** `City.neighbors / edge / euclid_km / max_speed_km_per_min` (Role 1), `Simulation` internals (Role 4).

---

## Role 3: Optimization (branch `role/3-optimization`)

**Owns:** `src/rebalance/allocation.py`, `src/rebalance/optimizer.py`,
`tests/test_allocation_and_validator.py` (optimizer parts).

**Goal:** the best plans; a fair comparison Greedy vs SA vs GA.

Mandatory
- [ ] Tune SA: initial temperature (now `0.05·cost`, too hot, see `results/convergence_hard.png`), cooling α, iterations; choose move probabilities. Report the best settings.
- [ ] Tune GA: population, generations, mutation rate, tournament size, elitism.
- [ ] Run each with **5 seeds**, report mean ± std of makespan / distance / runtime (script `scripts/tune.py`, owned by you).
- [ ] Study λ (distance vs makespan trade-off): plot a small Pareto curve for `hard` (λ = 0, 0.25, 0.5, 1, 2).
- [ ] Improve greedy (e.g. "deliver when the nearest deficit is closer than the next surplus") and keep it always valid.

If time remains
- [ ] Hybrid: GA, then SA on the best individual (memetic).
- [ ] SA moves that split or merge stops (change the amount, not only the order).
- [ ] CSP formulation of the assignment (which van serves which zone) with backtracking + forward checking on `easy`.

**DoD:** every algorithm always returns valid plans (tests), the table in `results/summary.md` updated with the tuned version, one tuning plot.
**Defense:** Greedy / SA / GA slides. Explain moves, temperature, chromosome, decoder, crossover; show convergence plot.
**Depends on:** `TravelMatrix.t/d` (Role 2), `Scenario` (Role 1), `validate/evaluate` (Role 5).

---

## Role 4: Simulation & Demo (branch `role/4-demo`)

**Owns:** `src/rebalance/simulation.py` (engine: `step`, `_advance`, states, `van_position`, `result`), `scripts/demo.py`, `tests/test_simulation.py`.

**Goal:** a reliable, nice-looking live demo; the demo is **3%** of the grade.

Mandatory
- [ ] Run the demo on the presentation laptop (`python scripts/demo.py`), check fonts, window size and speed.
- [ ] Write a **demo script** (what to click, in which order, ≤ 2 min): hard + GA → block a road on a van's path → show the log → switch to Greedy to compare.
- [ ] Record a **backup video** (screen recording) in case of problems.
- [ ] Highlight the replanned path for 2–3 seconds (e.g. old path dashed) and show a clock (22:00 + sim time).
- [ ] Show the scheduled benchmark events (a small timeline) so blocks do not look random.

If time remains
- [ ] Slot switch: if the sim crosses 07:00, switch traffic to "morning" (`city.set_slot`).
- [ ] Mini-chart of remaining imbalance over time in the side panel.
- [ ] Hover a zone, show type/current/target in a tooltip.

**DoD:** demo runs 10 times in a row without crashing; video recorded; `--headless` check still passes.
**Defense:** slide 6 (live demo). You drive the laptop and explain what happens.
**Depends on:** `Simulation` public API (frozen above), `load_benchmark`, optimizers (Role 3).

---

## Role 5: Metrics, Integration & Presentation (branch `role/5-integration`)

**Owns:** `src/rebalance/metrics.py`, `routing.py`, `io.py`, `scripts/run_benchmarks.py`,
`tests/` (shared fixtures), `README.md`, `docs/algorithms.md`,
`docs/presentation_outline.md`, the slides.

**Goal:** everything fits together, the numbers are trustworthy, slides ready by 08:50.

Mandatory
- [ ] Merge the MRs of the other roles; keep `main` green (pytest + run_benchmarks).
- [ ] Final run of `run_benchmarks.py` after the merge freeze, then copy the tables into the slides.
- [ ] Build the slides from `docs/presentation_outline.md`: responsibilities slide (5 names, mark anyone who did not participate), Pros & Cons, Future Work, repo link, other teams' features used.
- [ ] Add a "route sheet" example to the slides (`format_route_sheet` output for one van on `hard`).
- [ ] Create the GitLab repo (private), add the teacher/TA if required, make it public after the deadline.

If time remains
- [ ] Export route sheets as CSV/Markdown per van.
- [ ] Add a CLI `python -m rebalance solve benchmarks/hard.json --algo GA` for other teams.
- [ ] Rehearse the talk with a timer (≤ 10 min) with everyone.

**DoD:** PDF uploaded before 08:50; `main` green; README results up to date.
**Defense:** slide 5 (results) + intro/outro; coordinates Q&A.
**Depends on:** everyone's public functions (frozen interfaces above).
