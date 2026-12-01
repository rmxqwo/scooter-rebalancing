"""Seeded generator of cities and rebalancing scenarios.

City: a jittered grid (rows x cols, spacing ~1 km). Some grid roads are removed
(only if the graph stays connected) and some diagonals are added.
Road category:
    center      - both ends close to the city centre (slow, 20 km/h)
    arterial    - every 3rd row / column (fast, 45 km/h)
    residential - everything else (30 km/h)
Road length = straight-line distance * (1..1.25), so length >= straight line
(this keeps the A* heuristic admissible).

Scenario: random zones with types depending on the distance to the centre.
Current scooters are spread like the *evening* demand (plus noise), the target
is the *next* slot demand (morning). `imbalance_level` (0..1) mixes the two:
0 -> almost balanced, 1 -> fully evening distribution.
"""
from __future__ import annotations

import math
import random

from .city import City
from .demand import Zone, DEMAND_WEIGHTS, largest_remainder, compute_targets
from .scenario import Scenario, Van, RoadEvent

SPEED_KMH = {"center": 20.0, "arterial": 45.0, "residential": 30.0}


def generate_city(rows: int, cols: int, seed: int, spacing_km: float = 1.0,
                  p_remove: float = 0.12, p_diag: float = 0.15) -> City:
    rng = random.Random(seed)
    city = City()
    nid = lambda r, c: r * cols + c  # noqa: E731
    for r in range(rows):
        for c in range(cols):
            jx, jy = rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2)
            city.add_node(nid(r, c), (c + jx) * spacing_km, (r + jy) * spacing_km)

    cx, cy = (cols - 1) * spacing_km / 2, (rows - 1) * spacing_km / 2
    radius = math.hypot(cx, cy)

    def category(u: int, v: int, ru: int, cu: int, rv: int, cv: int) -> str:
        nu, nv = city.nodes[u], city.nodes[v]
        mx, my = (nu.x + nv.x) / 2, (nu.y + nv.y) / 2
        if math.hypot(mx - cx, my - cy) < 0.28 * radius:
            return "center"
        if (ru == rv and ru % 3 == 0) or (cu == cv and cu % 3 == 0):
            return "arterial"
        return "residential"

    def add(r1: int, c1: int, r2: int, c2: int) -> None:
        u, v = nid(r1, c1), nid(r2, c2)
        cat = category(u, v, r1, c1, r2, c2)
        length = city.euclid_km(u, v) * rng.uniform(1.0, 1.25)
        city.add_edge(u, v, length, length / SPEED_KMH[cat] * 60.0, cat)

    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols:
                add(r, c, r, c + 1)
            if r + 1 < rows:
                add(r, c, r + 1, c)
            if r + 1 < rows and c + 1 < cols and rng.random() < p_diag:
                if rng.random() < 0.5:
                    add(r, c, r + 1, c + 1)
                else:
                    add(r, c + 1, r + 1, c)

    # Remove random roads while keeping the graph connected.
    keys = sorted(city.edges)
    rng.shuffle(keys)
    for k in keys[: int(len(keys) * p_remove)]:
        e = city.edges[k]
        city.remove_edge(e.u, e.v)
        if not city.is_connected():
            city.add_edge(e.u, e.v, e.length_km, e.base_time_min, e.category)
    assert city.is_connected()
    return city


def _zone_type(rng: random.Random, r_norm: float) -> str:
    if r_norm < 0.3:
        pool = ["business"] * 3 + ["mall"] * 2 + ["nightlife"] * 2 + ["transport_hub", "park"]
    elif r_norm < 0.6:
        pool = ["residential"] * 2 + ["university"] * 2 + ["park", "mall", "nightlife",
                                                          "transport_hub", "business"]
    else:
        pool = ["residential"] * 6 + ["university", "transport_hub", "park"]
    return rng.choice(pool)


def generate_scenario(name: str, rows: int, cols: int, n_zones: int, n_vans: int,
                      n_scooters: int, seed: int, imbalance_level: float = 0.6,
                      n_block_events: int = 0, van_capacity: int = 10,
                      service_time_per_scooter_min: float = 0.5,
                      return_to_depot: bool = False, description: str = "") -> Scenario:
    rng = random.Random(seed * 7919 + 1)
    city = generate_city(rows, cols, seed)
    city.set_slot("night")

    xs = [n.x for n in city.nodes.values()]
    ys = [n.y for n in city.nodes.values()]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    radius = max(math.hypot(n.x - cx, n.y - cy) for n in city.nodes.values())

    # Depot: node closest to a point on the west side of the centre.
    depot = min(city.nodes, key=lambda i: math.hypot(city.nodes[i].x - (cx - radius * 0.35),
                                                     city.nodes[i].y - cy))
    candidates = [i for i in city.nodes if i != depot]
    zone_nodes = sorted(rng.sample(candidates, n_zones))
    zones_list = []
    for node in zone_nodes:
        n = city.nodes[node]
        r_norm = math.hypot(n.x - cx, n.y - cy) / radius
        zones_list.append(Zone(node, _zone_type(rng, r_norm), 0, 0))
    # Make sure the important types exist at least once.
    for i, t in enumerate(("transport_hub", "university", "residential", "business")):
        if not any(z.type == t for z in zones_list):
            zones_list[(i * 5) % n_zones].type = t

    # Current = mix of evening demand (where rides ended) and the morning target.
    total = n_scooters
    ev = [DEMAND_WEIGHTS["evening"][z.type] for z in zones_list]
    mo = [DEMAND_WEIGHTS["morning"][z.type] for z in zones_list]
    sev, smo = sum(ev), sum(mo)
    mix = [(imbalance_level * e / sev + (1 - imbalance_level) * m / smo)
           * rng.uniform(1 - 0.5 * imbalance_level, 1 + 0.5 * imbalance_level)
           for e, m in zip(ev, mo)]
    current = largest_remainder(mix, total)
    for z, c in zip(zones_list, current):
        z.scooters = c
    for z, t in zip(zones_list, compute_targets(zones_list, "morning", total)):
        z.target = t

    zones = {z.node: z for z in zones_list}
    vans = [Van(i, depot, van_capacity, 0) for i in range(n_vans)]
    scen = Scenario(name=name, city=city, zones=zones, depot=depot, vans=vans,
                    slot="night", target_slot="morning",
                    service_time_per_scooter_min=service_time_per_scooter_min,
                    return_to_depot=return_to_depot, description=description, seed=seed)
    scen.events = _make_block_events(scen, n_block_events, rng)
    return scen


def _make_block_events(scen: Scenario, k: int, rng: random.Random) -> list[RoadEvent]:
    """Create k road blocks that hit vans *while they drive* (baseline plan).

    We simulate the greedy baseline and, at k moments spread over its makespan,
    block a road that lies 2+ edges ahead of a driving van. So the greedy plan
    is guaranteed to replan k times; other plans may or may not be affected.
    The city stays connected with all blocks applied.
    """
    if k <= 0:
        return []
    from .allocation import greedy_allocate          # local imports: avoid cycles
    from .pathfinding import scenario_matrix
    from .simulation import Simulation
    from .metrics import evaluate
    matrix = scenario_matrix(scen)
    routes = greedy_allocate(scen, matrix)
    horizon = evaluate(scen, routes, matrix).makespan_min
    sim = Simulation(scen, routes, apply_events=False)
    events: list[RoadEvent] = []
    moments = [horizon * (j + 1) / (k + 1) for j in range(k)]
    for when in moments:
        while sim.t < when and not sim.done:
            sim.step(0.25)
        for _ in range(400):                         # look for a suitable van
            cands = [a for a in sim.vans if a.state == "driving" and len(a.path) >= 4]
            rng.shuffle(cands)
            hit = None
            for a in cands:
                i = rng.randrange(2, len(a.path) - 1)
                u, v = a.path[i - 1], a.path[i]
                sim.city.block(u, v)
                if sim.city.is_connected(ignore_blocked=True):
                    hit = (u, v)
                    break
                sim.city.unblock(u, v)
            if hit:
                sim.city.unblock(*hit)
                sim.block_edge(*hit)
                events.append(RoadEvent(round(sim.t, 2), hit[0], hit[1]))
                break
            sim.step(0.25)
    return events
