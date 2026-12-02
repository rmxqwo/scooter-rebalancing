# Algorithms (simple explanations for the defense)

The pipeline:

```
benchmark JSON -> City graph + zones
     -> travel matrix (Dijkstra from every key node)
     -> allocation + ordering (Greedy | Simulated Annealing | Genetic Algorithm | Hybrid)
     -> route sheets (A* paths between consecutive stops)
     -> simulation (A* replanning, optional stop reordering)
```

Notation: `V` = graph nodes, `E` = roads, `Z` = zones with imbalance, `K` = vans,
`S` = total stops in a plan.

---

## 1. Dijkstra / Uniform-Cost Search (`pathfinding.dijkstra`, `dijkstra_all`)

**Idea.** Grow a "cloud" of nodes with known shortest time from the start. Always expand
the unexpanded node with the smallest time so far (priority queue).

```
g[start] = 0; PQ = {(0, start)}
while PQ not empty:
    (g_u, u) = pop_min(PQ)
    if u closed: continue
    close u; if u == goal: return path
    for each open road (u, v):
        if g_u + time(u, v) < g[v]: g[v] = ...; parent[v] = u; push(PQ, (g[v], v))
```

* Edge cost = `base_time_min * traffic[slot][category]` (traffic-aware), blocked roads skipped.
* **Complexity:** `O(E log V)`.
* `scenario_matrix` collects the depot, van starts and zones. `build_matrix` runs
  `dijkstra_all` from each of these `k` nodes for `O(k E log V)` search work, then
  reconstructs the stored paths. Allocation looks up travel times in this matrix.
* Pros: optimal, simple. Cons: explores in all directions.

## 2. A* (`pathfinding.astar`)

Same as Dijkstra, but the queue is ordered by `f(n) = g(n) + h(n)`.

**Heuristic:** `h(n) = straight_line_km(n, goal) / v_max`, where
`v_max = max over roads of length_km / (base_time_min * min traffic multiplier)`.

**Why it is admissible (never overestimates):**
1. Any path from `n` to `goal` is at least as long as the straight line
   (generator guarantees `length_km >= euclid(u, v)` for every road, triangle inequality).
2. No road can be driven faster than `v_max`, in any slot (we take the minimum multiplier).
3. So the real time is at least `distance / v_max >= h(n)`.

The bound is both **admissible** and consistent by the triangle inequality,
so this closed-set implementation returns an optimal path. See
[results/summary.md](../results/summary.md) for node counts and cost differences
against Dijkstra.

* Used for: route sheets, simulation legs and **online replanning**.
* Pros: optimal, faster. Cons: the gain depends on how tight `v_max` is. Fast arterials
  make `h` weaker in slow centre areas.

## 3. Greedy baseline (`allocation.greedy_allocate`)

```
while some imbalance is not closed:
    van = the van that becomes free earliest
    if van has space and a surplus zone exists: go to NEAREST surplus, take min(space, surplus)
    elif van has scooters and a deficit exists: go to NEAREST deficit, drop min(load, deficit)
    else: van finished
```

* **Always feasible.** Invariant: `remaining surplus + scooters in vans = remaining deficit`.
* `split_imbalance` separates surplus and deficit amounts. `greedy_extend` makes
  the nearest-zone choices and advances a heap of van availability times.
  The main work is `O(S · (Z + log K))` with the matrix.
* Pros: instant, a valid starting point for SA/GA and a repair operator for GA.
* Cons: myopic. A van fills up before delivering, nearest-first produces zig-zags,
  and the load is not balanced across vans (bad makespan).

## 4. Simulated Annealing (`optimizer.simulated_annealing`)

**State:** a full plan (routes of all vans). **Start:** the greedy plan.
**Objective:** `cost = total_distance_km + λ·makespan_min + 1000·violation`,
where `violation` adds load excursions outside `[0, capacity]` and the
absolute difference between planned and required net flow at each zone.
`objective` returns the score and violation count. Before returning a plan,
`merge_consecutive` combines adjacent same-zone stops with the same sign.

**Neighbourhood (one random move):**
* swap two stops inside a route,
* relocate a stop inside a route,
* move a stop to another van,
* swap stops between two vans,
* 2-opt: reverse a segment of a route.

```
T0 = explicit t_start or initial_temperature(start_plan)
T = T0
repeat N times:
    cand = random_neighbor(cur)
    Δ = cost(cand) - cost(cur)
    if Δ <= 0 or rand() < exp(-Δ / T): cur = cand
    remember best FEASIBLE plan
    T = α · T
    if reheating is enabled, stalled for over N/5 iterations, and T < 0.5 · T0:
        T = max(T, 0.3 · T0)     # at most two reheats
```

* Infeasible plans may be visited (penalty), which helps escape local minima, but only
  feasible plans are returned.
### Automatic initial temperature

`initial_temperature` samples 200 candidate moves by default. It averages only
feasible uphill changes so the capacity and flow penalties do not determine the
temperature.

~~~
deltas = feasible positive cost increases from the starting plan
T0 = mean(deltas) / -ln(p0)           # p0 defaults to 0.5
if deltas is empty: T0 = max(1e-6, 0.01 * starting_cost)
~~~

The explicit `t_start` bypasses calibration. Geometric cooling sets
`α = (t_end / T0)^(1/N)`. Reheating gives a stalled search a chance to escape.
For `M` samples, the sampling and annealing work is
`O((M + N) · (S + Z + K))` with the travel matrix.

* Pros: calibrated to the starting plan and retains the best feasible plan.
* Cons: depends on the sampled neighborhood and objective weights. The move
  operators preserve the quantities of individual stops during the search.

## 5. Genetic Algorithm (`optimizer.genetic_algorithm`)

**Tasks:** `make_tasks` splits each imbalance into chunks bounded by the
smallest van capacity, for example `+17 -> (+10, +7)` for capacity 10.
**Chromosome:** `(permutation of tasks, task -> van assignment)`.

**Decoder (`decode`):** every van goes through its tasks in
permutation order, picking up or dropping as much as its load allows. Whatever cannot be
done (e.g. a drop with an empty van) is passed to the greedy algorithm, which finishes it
from the vans' final positions. So every chromosome is a valid plan.

```
population = [greedy-like chromosome] + random chromosomes
repeat G generations:
    sort by cost; keep 2 elites
    while new population not full:
        p1, p2 = tournament(k=3), tournament(k=3)
        child.perm   = OX(p1.perm, p2.perm)          # order crossover
        child.assign = uniform(p1.assign, p2.assign)
        mutate: swap two tasks / reassign one task (p = 0.3)
```

* Complexity is dominated by `G · P` decodes and cost evaluations. Each decode
  walks the chromosome and uses the greedy repair when some flow remains.
* Pros: explores assignment and order at the same time.
* Cons: many parameters and higher runtime. The repair step can mask poor
  chromosomes. See [results/summary.md](../results/summary.md) for timings
  and plan metrics.

## 6. Simulation and real-time replanning (`simulation.Simulation`)

* Time-stepped: `step(dt)` moves every van along its path. Inside a step the motion is
  exact (no rounding), so a run without blocks reproduces the planned makespan exactly.
* Each leg (stop to next stop) is planned with **A*** at the moment the van leaves.
* **Road block event `block_edge(u, v)`:** for every driving van whose *remaining* path
  uses `(u, v)`, the van finishes the road it is on (drives to the nearest node ahead)
  and A* computes a new path from there. The simulator logs elapsed time and
  expanded nodes for each replan.
* If no path exists, the van waits (`stuck`) until a road is reopened.
* By default, replanning changes the path to the current stop. Each affected van
  performs an A* search with worst-case time `O(E log V)`.

### Optional stop reordering

`Simulation(reoptimize=True)` also optimizes the order of the affected van's
remaining stops on the current road graph. It fixes the current target and any
final depot return and keeps the van's assignment.

~~~
order = remaining movable stops
repeat up to 100 passes:
    try each relocate and swap
    reject orders that violate capacity or use unreachable legs
    accept the best strict improvement, or stop when none exists
~~~

For `R` movable stops, each pass checks `O(R²)` orders and scores each in
`O(R)` time with cached leg times. Filling the cache takes up to `O(R²)` A*
searches for distinct pairs. Reordering can shorten a detour, but it costs
more than path-only replanning and does not guarantee a globally optimal order.

## 7. GA + SA hybrid (`optimizer.hybrid`)

The hybrid uses GA to explore assignments, then uses SA to refine the best GA
plan with the same objective and random seed.

~~~
ga = genetic_algorithm(generations=G, seed=seed, lam=λ)
sa = simulated_annealing(initial=ga.routes, iterations=N, seed=seed, lam=λ)
return lower_cost(ga, sa), with the two histories concatenated
~~~

Its time cost is the sum of the two stages. The returned plan preserves the
better feasible candidate and reports the total elapsed time. The extra stage
can improve GA's plan, with additional compute and no optimality guarantee.

## 8. Search and replanning report

`scripts/pathfinding_report.py` samples node pairs to compare A* with Dijkstra
and runs a greedy plan through the recorded block events to measure detours.
It records mean expanded nodes and search times, maximum cost difference, and
replan counts and latency. Each successful detour compares the new path time
with the former remaining path time before the closure.

~~~
for each sampled pair: run Dijkstra and A*, compare times and expansion counts
simulate each greedy plan: aggregate replan times and successful detours
~~~

For `Q` pairs, search measurement costs `O(Q E log V)` per benchmark plus the
simulation and its replans. The comparison separates search effort from wall
time. Reported latencies depend on the machine, and detours measured on greedy
routes need not generalize to SA or GA routes. See
[results/summary.md](../results/summary.md) for the recorded comparison.

## 9. ALT landmark heuristic

The optional implementation in `task/018-alt-heuristic` precomputes shortest
times from farthest-point landmarks. The triangle inequality on undirected
roads gives a stronger admissible bound for many source and target pairs.

~~~
landmarks = choose_landmarks(city)
h(node) = max over landmarks L of abs(d(L, goal) - d(L, node))
return alt_astar(city, source, goal, landmarks)
~~~

With `L` landmarks, preprocessing costs `O(L E log V)` time and `O(L V)`
storage. Computing a heuristic value costs `O(L)` per evaluation. The search
can expand fewer nodes at the cost of preprocessing and extra table lookups.
A table computed before closures stays admissible when roads are removed.
Recompute it if a speed change or reopened road makes travel faster than the
network used to build the table.

## Model simplifications

* One traffic slot (night) during rebalancing; multipliers exist for all slots.
* Distance metric = length of the *fastest* path (not the shortest in km).
* Pick-ups only at surplus zones and drops only at deficit zones (no transfers via
  intermediate zones).
