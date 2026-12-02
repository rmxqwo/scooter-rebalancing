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

## Run

```bash
pytest                                   # all tests
python scripts/generate_benchmarks.py    # regenerate benchmarks/ (deterministic)
python scripts/run_benchmarks.py         # Greedy/SA/GA on all benchmarks -> results/
python scripts/demo.py                   # interactive demo (pygame)
python scripts/demo.py --headless --frames 300 --screenshot results/demo.png
```

Demo controls: **click a road** to block/unblock it · `1/2/3` easy/medium/hard ·
`G/S/A` Greedy/SA/GA · `Space` pause · `+/-` speed · `R` restart · `Esc` quit.

## Results (`results/summary.md`)

| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid | sim makespan w/ blocks | replans |
|---|---|---:|---:|---:|---|---:|---:|
| easy | Greedy | 56.7 | 48.1 | 0 | yes | 56.7 | 0 |
| easy | SA | 49.7 | 35.8 | 358 | yes | 49.7 | 0 |
| easy | GA | 55.6 | 35.2 | 179 | yes | 55.6 | 0 |
| medium | Greedy | 96.3 | 108.7 | 0 | yes | 96.3 | 1 |
| medium | SA | 91.7 | 102.7 | 645 | yes | 91.7 | 0 |
| medium | GA | 74.8 | 83.5 | 475 | yes | 74.8 | 0 |
| hard | Greedy | 121.6 | 216.7 | 0 | yes | 124.6 | 4 |
| hard | SA | 109.3 | 203.1 | 1134 | yes | 111.9 | 2 |
| hard | GA | 86.2 | 171.5 | 527 | yes | 86.2 | 1 |

A* expands ~40% fewer nodes than Dijkstra with identical path costs. Replanning takes
< 0.1 ms. All plans fit easily into the 540-minute night window.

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
  optimizer.py    simulated annealing, genetic algorithm
  routing.py      route sheets
  simulation.py   time-stepped simulation, road blocks, replanning
  metrics.py      makespan, distance, validator
  io.py           JSON load/save
benchmarks/       easy.json, medium.json, hard.json
scripts/          generate_benchmarks.py, run_benchmarks.py, demo.py
results/          produced by run_benchmarks.py
docs/             algorithms, benchmark format, presentation outline
tests/            pytest
```
