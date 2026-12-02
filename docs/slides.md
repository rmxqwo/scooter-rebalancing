---
marp: true
---

# Smart Scooter Rebalancing

**Night-time rebalancing of e-scooters with A*, SA and GA**

Introduction to AI hackathon · IU · 03.12.2026

**Team:** n.ionov@innopolis.university · p.iakovleva@innopolis.university · m.gerasimov@innopolis.university · ma.akhmadullin@innopolis.university · e.bayazitov@innopolis.university

[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)

<!-- notes
- Greet the examiners and introduce the team by role.
- One sentence: we rebalance e-scooters overnight between slots.
-->

---

## Problem & model

- Move scooters from surplus to deficit zones during the 22:00–07:00 shift.
- City = weighted road graph with traffic multipliers per time slot.
- Vans start empty at the depot and carry up to 10 scooters.

![Routes on the hard benchmark](../results/routes_hard.png)

<!-- notes
- 100-node city, 4 time slots; the night slot is the main rebalancing window.
- Imbalance = current scooters − target per zone and sums to zero.
- In the picture green zones are surplus, red zones are deficit.
-->

---

## Responsibilities

- **Role 1 · City & Data**
- **Role 2 · Pathfinding & Replanning**
- **Role 3 · Optimization**
- **Role 4 · Simulation & Demo**
- **Role 5 · Metrics, Integration & Presentation**
- **Members:** n.ionov@innopolis.university, p.iakovleva@innopolis.university, m.gerasimov@innopolis.university, ma.akhmadullin@innopolis.university, e.bayazitov@innopolis.university

---

## Algorithms

- Dijkstra and A* find fastest routes; A* uses a straight-line lower bound.
- Greedy gives a feasible baseline; SA and GA improve the stop sequences.
- The simulator replans affected van routes when a road closes.

![SA and GA convergence on the hard benchmark](../results/convergence_hard.png)

<!-- notes
- Heuristic: straight-line distance / max road speed — admissible, so A* stays optimal.
- A* expands 38–44% fewer nodes than Dijkstra at identical route cost.
- SA: moves + cooling; GA: chromosome + decoder + ordered crossover.
-->

---

## Benchmark results

| Benchmark | Algorithm | Makespan (min) | Distance (km) |
| --- | --- | ---: | ---: |
| easy | Greedy | 56.7 | 48.1 |
| easy | **SA** | 48.4 | 35.8 |
| easy | GA | 55.6 | 35.2 |
| medium | Greedy | 96.3 | 108.7 |
| medium | SA | 79.5 | 85.3 |
| medium | **GA** | 74.8 | 83.5 |
| hard | Greedy | 121.6 | 216.7 |
| hard | SA | 99.2 | 190.0 |
| hard | **GA** | 86.2 | 171.5 |

---

## Change from Greedy

| Benchmark | Best algorithm | Makespan | Distance |
| --- | --- | ---: | ---: |
| easy | SA | -15% | -26% |
| medium | GA | -22% | -23% |
| hard | GA | -29% | -21% |

---

## A* vs Dijkstra

| Benchmark | Dijkstra expanded | A* expanded | Dijkstra (ms) | A* (ms) |
| --- | ---: | ---: | ---: | ---: |
| easy | 16.1 | 10.1 | 0.011 | 0.009 |
| medium | 34.7 | 19.6 | 0.025 | 0.018 |
| hard | 51.0 | 30.0 | 0.036 | 0.026 |

![A* expands fewer nodes](../results/astar_vs_dijkstra.png)

---

## Live demo

- Run: `python scripts/demo.py --bench hard --algo GA`
- Click a road on a van's route — the replan shows up in the log.
- Switch Greedy / SA / GA to compare the plans.
![Demo](../results/demo_scenario/step3_blocked.png)
![Demo](../results/demo_scenario/step4_after_replan.png)

<!-- notes
- Backup if the laptop fails: results/demo.gif and the step screenshots.
- Block one road on a van's route and point at the replanned path.
-->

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

---

## Future Work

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

---

## Repository

[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)

<!-- notes
- The repository is private until the deadline, then public.
-->

---

## Other teams' work

_TBD_
