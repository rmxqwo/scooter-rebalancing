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
| medium | SA | 89.5 | 93.9 |
| medium | **GA** | 74.8 | 83.5 |
| hard | Greedy | 121.6 | 216.7 |
| hard | SA | 104.8 | 214.6 |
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
| easy | 16.1 | 10.1 | 0.017 | 0.013 |
| medium | 34.7 | 19.6 | 0.036 | 0.027 |
| hard | 51.0 | 30.0 | 0.051 | 0.038 |

---

## Live demo

Run: python scripts/demo.py --bench hard --algo GA

Click a road on a van's route and show the replan in the log. Switch between Greedy, SA and GA to compare the plans.

---

## Pros & Cons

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

---

## Future Work

* Re-optimize the remaining stops (SA warm start) after a block, not only the path.
* Time-dependent traffic inside the slot (edge weights as functions of time) + time-dependent A*.
* Better initial solutions: cluster-first / route-second (k-means on zones), or CSP
  for the assignment.
* Hybrid GA + local search (memetic). Adaptive SA temperature.
* Learn demand from real trip data (Whoosh / Urent open data), stochastic demand.
* Real OSM map for Innopolis / Kazan. Battery-aware rebalancing.
* Multi-objective view: Pareto front distance vs makespan (vary λ).

---

## Repository

[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)

---

## Other teams' work

_TBD_
