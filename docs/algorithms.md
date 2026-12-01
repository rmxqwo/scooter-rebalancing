# Algorithms (simple explanations for the defense)

The pipeline:

```
benchmark JSON -> City graph + zones
     -> travel matrix (Dijkstra from every key node)
     -> allocation + ordering (Greedy | Simulated Annealing | Genetic Algorithm)
     -> route sheets (A* paths between consecutive stops)
     -> simulation (vans drive, roads get blocked, A* replanning)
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
* Used one-to-all from depot and every zone to build the **travel matrix**
  (`k` runs, `O(k E log V)`), which the allocation algorithms read.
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

An admissible heuristic means A* returns an **optimal** path. The tests check this
(`A* cost == Dijkstra cost` for all pairs) and `results/summary.md` shows
A* expands **~40% fewer nodes** than Dijkstra with identical costs.
(The heuristic is also consistent, because of the triangle inequality.)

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
* Complexity `O(S · Z)` with the matrix. Runtime < 1 ms.
* Pros: instant, a valid starting point for SA/GA and a repair operator for GA.
* Cons: myopic. A van fills up before delivering, nearest-first produces zig-zags,
  and the load is not balanced across vans (bad makespan).

## 4. Simulated Annealing (`optimizer.simulated_annealing`)

**State:** a full plan (routes of all vans). **Start:** the greedy plan.
**Objective:** `cost = total_distance_km + λ·makespan_min + 1000·violation`,
where `violation` = how far loads leave `[0, capacity]`.

**Neighbourhood (one random move):**
* swap two stops inside a route,
* relocate a stop inside a route,
* move a stop to another van,
* swap stops between two vans,
* 2-opt: reverse a segment of a route.

```
T = T0
repeat N times:
    cand = random_neighbor(cur)
    Δ = cost(cand) - cost(cur)
    if Δ <= 0 or rand() < exp(-Δ / T): cur = cand
    remember best FEASIBLE plan
    T = α · T          # geometric cooling
```

* Infeasible plans may be visited (penalty), which helps escape local minima, but only
  feasible plans are returned.
* Complexity: `O(N · S)`. With N = 50 000, about 0.4–1.1 s.
* Pros: simple, always at least as good as greedy. Cons: needs tuning (`T0`, `α`, `λ`).
  The cost grows slowly at the start (see `results/convergence_*.png`). Moves keep the
  greedy "chunks", so it cannot split or merge pick-ups.

## 5. Genetic Algorithm (`optimizer.genetic_algorithm`)

**Tasks:** every imbalance is cut into chunks of at most 10 scooters,
e.g. `+17 -> (+10, +7)`.
**Chromosome:** `(permutation of tasks, task -> van assignment)`.

**Decoder (chromosome -> always-feasible plan):** every van goes through its tasks in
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

* Complexity: `O(G · P · S · Z)`. With P = 60, G = 150, about 0.2–0.5 s.
* Pros: explores assignment and order at the same time. Currently the **best** on medium
  and hard (makespan −29%, distance −21% vs greedy on `hard`).
* Cons: many parameters, stochastic. The repair step can hide bad chromosomes.

## 6. Simulation and real-time replanning (`simulation.Simulation`)

* Time-stepped: `step(dt)` moves every van along its path. Inside a step the motion is
  exact (no rounding), so a run without blocks reproduces the planned makespan exactly.
* Each leg (stop to next stop) is planned with **A*** at the moment the van leaves.
* **Road block event `block_edge(u, v)`:** for every driving van whose *remaining* path
  uses `(u, v)`, the van finishes the road it is on (drives to the nearest node ahead)
  and A* computes a new path from there. Time in ms and expanded nodes are logged
  (about 0.01–0.1 ms on our graphs).
* If no path exists, the van waits (`stuck`) until a road is reopened.
* Pros: fast, local, uses an optimal search. Cons: only the *path* is replanned, the
  *order* of the remaining stops is kept (future work: re-run SA on the remaining stops).

## Model simplifications

* One traffic slot (night) during rebalancing; multipliers exist for all slots.
* Distance metric = length of the *fastest* path (not the shortest in km).
* Pick-ups only at surplus zones and drops only at deficit zones (no transfers via
  intermediate zones).
