---
marp: true
---

# Smart Scooter Rebalancing

Introduction to AI hackathon

---

## Problem & model

- Move scooters from surplus to deficit zones during the 22:00–07:00 shift.
- Model the city as a weighted road graph with traffic multipliers by time slot.
- Vans start empty at the depot and carry up to 10 scooters.

---

## Responsibilities

- **Role 1 · City & Data** — _TBD_
- **Role 2 · Pathfinding & Replanning** — _TBD_
- **Role 3 · Optimization** — _TBD_
- **Role 4 · Simulation & Demo** — _TBD_
- **Role 5 · Metrics, Integration & Presentation** — _TBD_

---

## Algorithms

- Dijkstra and A* find fastest routes. A* uses straight-line distance divided by the maximum road speed as a lower bound.
- Greedy allocation produces an initial feasible plan. Simulated annealing and a genetic algorithm search for better stop sequences.
- The simulator replans affected van routes when a road closes.

---

## Benchmark results

| Benchmark | Algorithm | Makespan (min) | Distance (km) |
| --- | --- | ---: | ---: |
| easy | Greedy | 56.7 | 48.1 |
| easy | **SA** | 49.1 | 36.2 |
| easy | GA | 55.6 | 35.2 |
| medium | Greedy | 96.3 | 108.7 |
| medium | SA | 88.1 | 97.2 |
| medium | **GA** | 74.8 | 83.5 |
| hard | Greedy | 121.6 | 216.7 |
| hard | SA | 98.9 | 196.1 |
| hard | **GA** | 86.2 | 171.5 |

---

## Change from Greedy

| Benchmark | Best algorithm | Makespan | Distance |
| --- | --- | ---: | ---: |
| easy | SA | -13% | -25% |
| medium | GA | -22% | -23% |
| hard | GA | -29% | -21% |

---

## A* vs Dijkstra

| Benchmark | Dijkstra expanded | A* expanded | Dijkstra (ms) | A* (ms) |
| --- | ---: | ---: | ---: | ---: |
| easy | 16.1 | 10.1 | 0.015 | 0.012 |
| medium | 34.7 | 19.6 | 0.033 | 0.024 |
| hard | 51.0 | 30.0 | 0.048 | 0.035 |

---

## Live demo

Run: python scripts/demo.py --bench hard --algo GA

Click a road on a van's route and show the replan in the log. Switch between Greedy, SA and GA to compare the plans.

---

## Pros & Cons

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
* On `easy` SA is the best allocator: makespan 56.7 min → 49.1 min (−13%) and
  distance 48.1 km → 36.2 km (−25%) vs Greedy.
* Deterministic seeded runs and a frozen, documented benchmark format, so
  other teams can reuse our scenarios and compare.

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
  makespan (56.7 min vs 55.6 min) and loses to SA by 12% (49.1 min), while on
  `hard` GA is ahead of SA by 13% (86.2 min vs 98.9 min).
* SA/GA are stochastic and parameter-sensitive (seed, iterations, cooling):
  no optimality guarantee for allocation, and SA needs 1249.6 ms on `hard`
  vs 0.2 ms for Greedy.
* Simulation adds overhead: on `hard` the simulated makespan of the Greedy
  plan is 124.6 min vs 121.6 min planned (4 replans), and SA reaches 103.1 min
  vs 98.9 min planned.
* A van only shuttles between surplus and deficit zones: no partial transfers,
  no hubs, and no min-cost-flow formulation of the assignment step.

---

## Future Work

* Min-cost flow / CVRP formulation for the assignment step, so allocation gets
  a quality bound instead of metaheuristic luck.
* Re-optimize the remaining stops after a road block (SA warm start from the
  current plan): the `reorders` mechanism exists but fired 0 times in our runs.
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

---

## Repository

[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)

---

## Other teams' work

_TBD_
