"""Metaheuristics on top of the greedy baseline: Simulated Annealing and GA.

Common objective (smaller is better):

    cost = total_distance_km + lam * makespan_min + PENALTY * violation

`violation` = how far van loads leave [0, capacity] (summed over stops) plus
how far zone flows are from the required imbalance. A feasible plan has
violation == 0. Only feasible plans are ever returned.
"""
from __future__ import annotations

import math
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field

from .allocation import greedy_allocate, greedy_extend, split_imbalance
from .metrics import van_cost
from .pathfinding import TravelMatrix
from .scenario import Scenario, Routes

PENALTY = 1000.0


def merge_consecutive(routes: Routes) -> Routes:
    """Merge consecutive stops at the same zone with the same sign."""
    out: Routes = []
    for r in routes:
        nr: list[tuple[int, int]] = []
        for z, d in r:
            if nr and nr[-1][0] == z and (nr[-1][1] > 0) == (d > 0):
                nr[-1] = (z, nr[-1][1] + d)
            else:
                nr.append((z, d))
        out.append(nr)
    return out


def violation(scenario: Scenario, routes: Routes) -> int:
    v = 0
    flow: dict[int, int] = defaultdict(int)
    for van, r in zip(scenario.vans, routes):
        load = van.initial_load
        for z, d in r:
            load += d
            flow[z] += d
            if load < 0:
                v += -load
            elif load > van.capacity:
                v += load - van.capacity
    for z, d in scenario.imbalance().items():
        v += abs(flow[z] - d)
    return v


def objective(scenario: Scenario, routes: Routes, matrix: TravelMatrix,
              lam: float) -> tuple[float, int]:
    """Return (cost, violation)."""
    ms = 0.0
    dist = 0.0
    for i, r in enumerate(routes):
        t, d = van_cost(scenario, matrix, i, r)
        ms = max(ms, t)
        dist += d
    viol = violation(scenario, routes)
    return dist + lam * ms + PENALTY * viol, viol


@dataclass
class OptResult:
    routes: Routes
    cost: float
    history: list[float] = field(default_factory=list)   # best cost over time
    runtime_ms: float = 0.0
    iterations: int = 0


# =============================================================== Simulated Annealing
def _rand_below(rng: random.Random, n: int) -> int:
    """Index in [0, n) that depends only on `random()`, not on `randrange()`.

    CPython changed the internal consumption of `randrange`/`sample` between 3.9
    and 3.11, which made SA produce different plans for the same seed. Mersenne
    Twister `random()` is stable across versions, so SA now derives every index
    from it and stays reproducible on any supported Python.
    """
    return int(rng.random() * n) if n > 0 else 0


def _pick(rng: random.Random, items: list):
    return items[_rand_below(rng, len(items))]


def _two_distinct(rng: random.Random, n: int) -> tuple[int, int]:
    first = _rand_below(rng, n)
    second = _rand_below(rng, n - 1)
    if second >= first:
        second += 1
    return first, second


def _neighbor(routes: Routes, rng: random.Random) -> Routes:
    """Random move: swap / relocate / move-between-vans / swap-between / 2-opt."""
    new = [list(r) for r in routes]
    non_empty = [i for i, r in enumerate(new) if r]
    if not non_empty:
        return new
    move = rng.random()
    a = _pick(rng, non_empty)
    ra = new[a]
    if move < 0.25 and len(ra) >= 2:                       # swap inside a route
        i, j = _two_distinct(rng, len(ra))
        ra[i], ra[j] = ra[j], ra[i]
    elif move < 0.45 and len(ra) >= 2:                     # relocate inside a route
        s = ra.pop(_rand_below(rng, len(ra)))
        ra.insert(_rand_below(rng, len(ra) + 1), s)
    elif move < 0.65 and len(new) > 1:                     # move stop to another van
        b = _pick(rng, [k for k in range(len(new)) if k != a])
        s = ra.pop(_rand_below(rng, len(ra)))
        new[b].insert(_rand_below(rng, len(new[b]) + 1), s)
    elif move < 0.8 and len(new) > 1:                      # swap stops between vans
        b = _pick(rng, [k for k in range(len(new)) if k != a])
        if new[b]:
            i, j = _rand_below(rng, len(ra)), _rand_below(rng, len(new[b]))
            ra[i], new[b][j] = new[b][j], ra[i]
    elif len(ra) >= 3:                                     # 2-opt: reverse a segment
        i, j = sorted(_two_distinct(rng, len(ra)))
        ra[i:j + 1] = reversed(ra[i:j + 1])
    return new


def initial_temperature(scenario: Scenario, matrix: TravelMatrix, plan: Routes,
                        lam: float, rng: random.Random, samples: int = 200,
                        p0: float = 0.5) -> float:
    """T0 from the acceptance-rate rule: T0 = -mean(positive delta) / ln(p0).

    Only feasible neighbours are sampled: an infeasible one carries the 1000-point
    penalty and would inflate T0 by orders of magnitude.
    """
    if not 0.0 < p0 < 1.0:
        raise ValueError("p0 must be in (0, 1)")
    base, _ = objective(scenario, plan, matrix, lam)
    deltas: list[float] = []
    for _ in range(max(1, samples)):
        candidate = _neighbor(plan, rng)
        cost, viol = objective(scenario, candidate, matrix, lam)
        if viol == 0 and cost > base:
            deltas.append(cost - base)
    if not deltas:
        return max(1e-6, 0.01 * base)
    mean_delta = math.fsum(deltas) / len(deltas)
    # Safety cap: never hotter than 5% of the plan cost (the pre-tuning default).
    # The sampled mean is noisy on heavy-tailed neighbourhoods and a too-hot start
    # turns SA into a random walk (hard cost 274 vs 240 at the capped temperature).
    return max(1e-6, min(mean_delta / -math.log(p0), 0.05 * base))


def simulated_annealing(scenario: Scenario, matrix: TravelMatrix, *, seed: int = 0,
                        iterations: int = 50000, t_start: float | None = None,
                        t_end: float = 0.01, lam: float = 0.5,
                        initial: Routes | None = None,
                        p0: float = 0.5, reheat: bool = True) -> OptResult:
    """SA starting from the greedy plan, geometric cooling T_k = T0 * a^k.

    T0 is chosen from the sampled neighbourhood (see `initial_temperature`) unless
    `t_start` is given. With `reheat=True` the temperature is raised to 30% of T0
    (at most twice) after 20% of the iterations without a new best plan.
    """
    t0 = time.perf_counter()
    rng = random.Random(seed)
    cur = initial or greedy_allocate(scenario, matrix)
    cur_cost, _ = objective(scenario, cur, matrix, lam)
    best, best_cost = cur, cur_cost
    if t_start is not None:
        T0 = t_start
    else:
        # Separate stream for the calibration samples: the annealing stream must not
        # depend on how many samples were drawn (that made seeds non-comparable).
        calibration = random.Random((seed << 1) ^ 0x5EED)
        T0 = initial_temperature(scenario, matrix, cur, lam, calibration, p0=p0)
    T = T0
    alpha = (t_end / T) ** (1.0 / max(1, iterations))
    stall_limit = max(1, iterations // 5)
    reheats_left = 2 if reheat else 0
    last_improvement = 0
    history = [best_cost]
    for it in range(iterations):
        cand = _neighbor(cur, rng)
        c_cost, viol = objective(scenario, cand, matrix, lam)
        if c_cost <= cur_cost or rng.random() < math.exp((cur_cost - c_cost) / T):
            cur, cur_cost = cand, c_cost
            if viol == 0 and c_cost < best_cost:
                best, best_cost = cand, c_cost
                last_improvement = it
        T *= alpha
        if reheats_left > 0 and it - last_improvement > stall_limit and T < 0.5 * T0:
            T = max(T, 0.3 * T0)   # gentle restart, not a full reheat
            last_improvement = it
            reheats_left -= 1
        if it % 200 == 0:
            history.append(best_cost)
    best = merge_consecutive(best)
    best_cost, _ = objective(scenario, best, matrix, lam)
    history.append(best_cost)
    return OptResult(best, best_cost, history, (time.perf_counter() - t0) * 1000, iterations)


def hybrid(scenario: Scenario, matrix: TravelMatrix, *, seed: int = 0,
           generations: int = 100, sa_iterations: int = 20000,
           lam: float = 0.5) -> OptResult:
    """Memetic search: GA first, then SA started from the GA plan.

    Returns the better of the two feasible plans. `history` is the GA history
    followed by the SA history; `runtime_ms` is the wall time of both stages.
    """
    started = time.perf_counter()
    ga = genetic_algorithm(scenario, matrix, seed=seed, generations=generations, lam=lam)
    sa = simulated_annealing(scenario, matrix, seed=seed, iterations=sa_iterations,
                             lam=lam, initial=ga.routes)
    best = ga if ga.cost <= sa.cost else sa
    history = list(ga.history) + list(sa.history)
    return OptResult(best.routes, best.cost, history,
                     (time.perf_counter() - started) * 1000,
                     generations + sa_iterations)


# =============================================================== Genetic Algorithm
def make_tasks(scenario: Scenario) -> list[tuple[int, int]]:
    """Split every imbalance into chunks of size <= capacity: (zone, +/-amount)."""
    cap = min(v.capacity for v in scenario.vans)
    tasks = []
    for z, d in sorted(scenario.imbalance().items()):
        sign = 1 if d > 0 else -1
        left = abs(d)
        while left > 0:
            q = min(cap, left)
            tasks.append((z, sign * q))
            left -= q
    return tasks


def decode(scenario: Scenario, matrix: TravelMatrix, tasks, perm: list[int],
           assign: list[int]) -> Routes:
    """Chromosome -> feasible Routes.

    Each van performs its tasks in permutation order, taking/dropping as much
    as its load allows. Whatever is left (partial pick-ups/drops) is repaired
    by the greedy procedure, so the result is always feasible.
    """
    n_vans = len(scenario.vans)
    routes: Routes = [[] for _ in range(n_vans)]
    loads = [v.initial_load for v in scenario.vans]
    surplus: dict[int, int] = defaultdict(int)
    deficit: dict[int, int] = defaultdict(int)
    for g in perm:
        z, amt = tasks[g]
        i = assign[g]
        cap = scenario.vans[i].capacity
        if amt > 0:
            q = min(amt, cap - loads[i])
            if q < amt:
                surplus[z] += amt - q
        else:
            q = -min(-amt, loads[i])
            if q > amt:
                deficit[z] += q - amt
        if q != 0:
            routes[i].append((z, q))
            loads[i] += q
    surplus = {z: q for z, q in surplus.items() if q > 0}
    deficit = {z: q for z, q in deficit.items() if q > 0}
    if surplus or deficit:
        svc = scenario.service_time_per_scooter_min
        states = []
        for i, r in enumerate(routes):
            node, t = scenario.vans[i].start_node, 0.0
            for z, d in r:
                t += matrix.t(node, z) + svc * abs(d)
                node = z
            states.append((t, node, loads[i]))
        greedy_extend(scenario, matrix, routes, states, surplus, deficit)
    return merge_consecutive(routes)


def _ox(p1: list[int], p2: list[int], rng: random.Random) -> list[int]:
    """Order crossover (OX1)."""
    n = len(p1)
    a, b = sorted(rng.sample(range(n), 2)) if n >= 2 else (0, n)
    child = [None] * n
    child[a:b] = p1[a:b]
    taken = set(p1[a:b])
    fill = [g for g in p2 if g not in taken]
    k = 0
    for i in range(n):
        if child[i] is None:
            child[i] = fill[k]
            k += 1
    return child


def _seed_from_routes(routes: Routes, tasks) -> tuple[list[int], list[int]]:
    """Approximate chromosome that mimics a given plan (used to seed GA)."""
    first: dict[int, tuple[int, int]] = {}
    for i, r in enumerate(routes):
        for pos, (z, _) in enumerate(r):
            first.setdefault(z, (pos, i))
    order = sorted(range(len(tasks)), key=lambda g: first.get(tasks[g][0], (1e9, 0)))
    assign = [first.get(tasks[g][0], (0, 0))[1] for g in range(len(tasks))]
    return order, assign


def genetic_algorithm(scenario: Scenario, matrix: TravelMatrix, *, seed: int = 0,
                      pop_size: int = 60, generations: int = 150,
                      p_mut: float = 0.3, tournament_k: int = 3, elite: int = 2,
                      lam: float = 0.5) -> OptResult:
    """GA over (task permutation, task->van assignment) chromosomes."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    tasks = make_tasks(scenario)
    n, n_vans = len(tasks), len(scenario.vans)
    if n == 0:
        return OptResult([[] for _ in scenario.vans], 0.0, [0.0], 0.0, 0)

    def fitness(ch):
        routes = decode(scenario, matrix, tasks, ch[0], ch[1])
        return objective(scenario, routes, matrix, lam)[0], routes

    pop = [_seed_from_routes(greedy_allocate(scenario, matrix), tasks)]
    while len(pop) < pop_size:
        perm = list(range(n))
        rng.shuffle(perm)
        pop.append((perm, [rng.randrange(n_vans) for _ in range(n)]))
    scored = [(fitness(ch), ch) for ch in pop]
    history = []
    for _ in range(generations):
        scored.sort(key=lambda x: x[0][0])
        history.append(scored[0][0][0])
        new = [ch for _, ch in scored[:elite]]

        def pick():
            return min(rng.sample(scored, tournament_k), key=lambda x: x[0][0])[1]

        while len(new) < pop_size:
            p1, p2 = pick(), pick()
            perm = _ox(p1[0], p2[0], rng)
            assign = [p1[1][g] if rng.random() < 0.5 else p2[1][g] for g in range(n)]
            if rng.random() < p_mut and n >= 2:            # swap mutation
                i, j = rng.sample(range(n), 2)
                perm[i], perm[j] = perm[j], perm[i]
            if rng.random() < p_mut:                       # re-assign mutation
                assign[rng.randrange(n)] = rng.randrange(n_vans)
            new.append((perm, assign))
        scored = [(fitness(ch), ch) for ch in new]
    scored.sort(key=lambda x: x[0][0])
    (best_cost, best_routes), _ = scored[0]
    history.append(best_cost)
    return OptResult(best_routes, best_cost, history, (time.perf_counter() - t0) * 1000,
                     generations)
