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
9. **Repository link** — GitLab (private until the deadline, then public).
10. **Other teams' work we used** — e.g. "we evaluated on team X's benchmark" or "none".

---

## Draft: Pros & Cons

**Pros**
* Works end-to-end on all 3 benchmarks. Every plan passes a strict validator
  (capacity, no over-pick, all imbalances closed).
* Only course algorithms: Dijkstra/A*, SA, GA, implemented from scratch with no
  OR-Tools or networkx.
* A* is provably optimal (admissible heuristic). It expands ~40% fewer nodes than
  Dijkstra, and replanning takes < 0.1 ms.
* GA reduces makespan by ~29% and distance by ~21% vs greedy on `hard`. All plans
  finish far inside the 9-hour night window.
* Deterministic (seeded), shareable benchmark format with docs, so other teams can use it.

**Cons**
* Synthetic grid city, not a real map. Demand weights are hand-made, not learned from data.
* Traffic is constant within a slot. The model ignores the transition at 7:00.
* Replanning changes only the path, not the order or assignment of the remaining stops.
* SA/GA are stochastic and parameter-sensitive. No optimality guarantee for allocation.
* A van drives only between surplus and deficit zones (no partial transfers / hubs).

## Draft: Future Work
* Re-optimize the remaining stops (SA warm start) after a block, not only the path.
* Time-dependent traffic inside the slot (edge weights as functions of time) + time-dependent A*.
* Better initial solutions: cluster-first / route-second (k-means on zones), or CSP
  for the assignment.
* Hybrid GA + local search (memetic). Adaptive SA temperature.
* Learn demand from real trip data (Whoosh / Urent open data), stochastic demand.
* Real OSM map for Innopolis / Kazan. Battery-aware rebalancing.
* Multi-objective view: Pareto front distance vs makespan (vary λ).
