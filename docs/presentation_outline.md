# Presentation outline (≤ 10 min, PDF due 03.12.2026 08:50)

Tip: export PNGs from `results/` (`routes_hard.png`, `convergence_hard.png`) and copy
the tables from `results/summary.md`.

1. **Title & team** — "Smart Scooter Rebalancing", team name, 5 names.
2. **Problem & model** (Role 1)
   * City = weighted graph (100 nodes), weight = travel time, traffic multipliers per slot.
   * 4 slots, the night slot is the main rebalancing window. Zone types and demand weights per slot.
   * Imbalance = current − target (sum = 0). Vans: capacity 10, start empty at the depot.
   * Picture: `routes_hard.png` (green = surplus, red = deficit).
3. **Who did what** (one line each; if someone did not participate, say so explicitly)
   * Role 1 City & Data — _name_
   * Role 2 Pathfinding & Replanning — _name_
   * Role 3 Optimization — _name_
   * Role 4 Simulation & Demo — _name_
   * Role 5 Metrics, Integration & Presentation — _name_
4. **Algorithms** (1 slide each or 2 per slide)
   * A* + admissible heuristic (proof in 3 lines), A* vs Dijkstra table (Role 2)
   * Greedy baseline → SA (moves, cooling) → GA (chromosome, decoder, OX) (Role 3)
   * Replanning on road block (Role 2 / 4)
5. **Benchmark results** — main table from `results/summary.md` + convergence plot (Role 5)
6. **Live demo** (Role 4) — `python scripts/demo.py --bench hard --algo GA`:
   show vans, click a road on a van's path → instant replan in the log; switch G/S/A.
   Backup: screenshot / video if the laptop fails.
7. **Pros & Cons**
8. **Future Work**
9. **Repository link** — GitHub (private until the deadline, then public).
10. **Other teams' work we used** — e.g. "we evaluated on team X's benchmark" or "none".

---

## Draft: Pros & Cons

**Pros**

* End-to-end pipeline on all 3 benchmarks: in `results/metrics.json` every run
  reports `valid: true`, `balanced: true` and `fits_slot: true` for Greedy, SA
  and GA alike.
* Only course algorithms, implemented from scratch: Dijkstra, A*, Greedy, SA,
  GA — no OR-Tools, no networkx, no external solvers.
* A* is provably optimal (admissible heuristic) and expands 38% fewer nodes
  than Dijkstra on `easy`, 44% on `medium` and 41% on `hard`, with identical
  route cost (`max_cost_diff` is 0.0 on every benchmark).
* GA on `hard` cuts the makespan by 29% (121.6 min → 86.2 min) and the total
  distance by 21% (216.7 km → 171.5 km) vs Greedy; on `medium` by 22% makespan
  (96.3 min → 74.8 min) and 23% distance (108.7 km → 83.5 km).
* On `easy` SA is the best allocator: makespan 56.7 min → 48.4 min (−15%) and
  distance 48.1 km → 35.8 km (−26%) vs Greedy.
* Deterministic seeded runs and a frozen, documented benchmark format, so
  other teams can reuse our scenarios and compare. The official run is seed 0;
  `results/tuning.md` reports the spread over several seeds.
* The web viewer replays exported simulation frames (`web/index.html`), and the
  recorded demo GIF backs up the live demo if the laptop fails.

**Cons**

* Synthetic grid city with hand-made demand weights: no real OSM map and no
  trip data behind the demand, so absolute minutes and kilometers are not
  field-realistic.
* Traffic is constant within a slot: one travel-time matrix per run ignores
  the transition between slots (e.g. the 7:00 morning jump).
* Replanning only re-routes around a block by default. Stop reordering
  (`reorders`) fires 0 times in all 9 official runs: these plans already have a
  locally optimal visit order, so a block changes the path but never the order.
* The SA vs GA gap is inconsistent: on `easy` GA beats Greedy by only 2% on
  makespan (56.7 min vs 55.6 min) and loses to SA by 13% (48.4 min), while on
  `hard` GA is ahead of SA by 13% (86.2 min vs 99.2 min).
* SA/GA are stochastic and parameter-sensitive (seed, iterations, cooling); no
  optimality bound, and SA is thousands of times slower than Greedy.
* Simulation adds overhead: on `hard` the simulated makespan of the Greedy
  plan is 124.6 min vs 121.6 min planned (4 replans), and the GA plan loses
  one detour as well (1 replan, 86.2 min), while the SA plan replays unchanged
  at 99.2 min planned with 0 replans.
* A van only shuttles between surplus and deficit zones: no partial transfers,
  no hubs, and no min-cost-flow formulation of the assignment step.

## Draft: Future Work

* Min-cost flow / CVRP formulation for the assignment step, so allocation gets
  a quality bound instead of metaheuristic luck.
* Re-optimize the remaining stops after a road block (SA warm start from the
  current plan): the `reorders` mechanism exists but fired 0 times in the
  official runs; `results/reorder_study.md` measures it under random closures.
* Time-dependent A*: edge weights as functions of time, so a slot boundary
  (e.g. 7:00) changes the path itself, not only the plan.
* Real OSM map for Innopolis / Kazan instead of the synthetic grid, plus
  battery-aware rebalancing (state of charge per scooter).
* Learn demand from real trip data (Whoosh / Urent open data) with a forecast
  model, replacing hand-made per-slot weights.
* Hybrid GA + local search (memetic), adaptive SA temperature and automatic
  parameter tuning to close the gap on `easy`.
* Pareto view over λ (makespan vs distance fronts) and a live 3D dashboard
  with a demand-forecast overlay for the demo.
