# Interfaces (frozen contracts)

Source of truth for every task. Do **not** change these signatures or the data
formats without a task that explicitly says so. Copied from the project brief
(section "Frozen interfaces"). If the two ever differ, this file wins.

Benchmark JSON format: `docs/benchmark_format.md`.
Solution format: `Routes = list[list[(zone_node, delta)]]`, `delta > 0` = pick-up, `delta < 0` = drop-off.

## Python API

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

## Invariants every change must keep

- `validate(scenario, routes)` returns `(True, [])` for every plan produced by
  `greedy_allocate`, `simulated_annealing`, `genetic_algorithm`.
- `Simulation(scen, routes, apply_events=False).run()` reproduces the planned makespan
  from `evaluate(...)` (tolerance 1e-6).
- Everything is deterministic for a fixed `seed`.
- `benchmarks/*.json` are frozen (shared with other teams). Never regenerate in a task.
- Tests: `pytest -q` must stay green (33+ tests).
