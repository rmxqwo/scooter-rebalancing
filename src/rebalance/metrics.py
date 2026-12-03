"""Solution metrics and the feasibility validator.

Metrics (computed from the travel matrix, i.e. the plan, not the simulation):
    makespan_min      - time of the slowest van (Metric 1)
    total_distance_km - sum of distances of all vans (Metric 2)
    total_time_min    - sum of working times of all vans
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

from .pathfinding import TravelMatrix
from .scenario import Scenario, Routes


@dataclass
class Metrics:
    makespan_min: float
    total_distance_km: float
    total_time_min: float
    van_time_min: list[float] = field(default_factory=list)
    van_distance_km: list[float] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"makespan_min": round(self.makespan_min, 2),
                "total_distance_km": round(self.total_distance_km, 3),
                "total_time_min": round(self.total_time_min, 2),
                "van_time_min": [round(x, 2) for x in self.van_time_min],
                "van_distance_km": [round(x, 3) for x in self.van_distance_km]}


def van_cost(scenario: Scenario, matrix: TravelMatrix, van_idx: int,
             route) -> tuple[float, float]:
    """(time_min, distance_km) of one van following `route`."""
    svc = scenario.service_time_per_scooter_min
    node = scenario.vans[van_idx].start_node
    t = d = 0.0
    for z, delta in route:
        t += matrix.t(node, z) + svc * abs(delta)
        d += matrix.d(node, z)
        node = z
    if scenario.return_to_depot and route:
        t += matrix.t(node, scenario.depot)
        d += matrix.d(node, scenario.depot)
    return t, d


def evaluate(scenario: Scenario, routes: Routes, matrix: TravelMatrix) -> Metrics:
    times, dists = [], []
    for i, r in enumerate(routes):
        t, d = van_cost(scenario, matrix, i, r)
        times.append(t)
        dists.append(d)
    return Metrics(max(times, default=0.0), math.fsum(dists), math.fsum(times), times, dists)


def validate(scenario: Scenario, routes: Routes) -> tuple[bool, list[str]]:
    """Check feasibility of a plan. Returns (ok, list_of_errors).

    Rules:
      * one route per van;
      * stops only at existing zones, delta != 0;
      * pick-ups only at surplus zones, drop-offs only at deficit zones
        (so a van can never take more scooters than a zone has);
      * van load stays within [0, capacity] after every stop;
      * at the end every zone imbalance is exactly 0.
    """
    errors: list[str] = []
    if len(routes) != len(scenario.vans):
        errors.append(f"expected {len(scenario.vans)} routes, got {len(routes)}")
        return False, errors
    imb = {z.node: z.imbalance for z in scenario.zones.values()}
    moved: dict[int, int] = defaultdict(int)
    for i, (van, route) in enumerate(zip(scenario.vans, routes)):
        load = van.initial_load
        for k, (z, delta) in enumerate(route):
            if z not in scenario.zones:
                errors.append(f"van {i} stop {k}: node {z} is not a zone")
                continue
            if delta == 0:
                errors.append(f"van {i} stop {k}: zero delta")
            if delta > 0 and imb[z] <= 0:
                errors.append(f"van {i} stop {k}: pick-up at non-surplus zone {z}")
            if delta < 0 and imb[z] >= 0:
                errors.append(f"van {i} stop {k}: drop-off at non-deficit zone {z}")
            load += delta
            moved[z] += delta
            if not 0 <= load <= van.capacity:
                errors.append(f"van {i} stop {k}: load {load} out of [0, {van.capacity}]")
            if delta > 0 and moved[z] > scenario.zones[z].scooters:
                errors.append(f"zone {z}: picked more than available")
    for z, d in imb.items():
        if moved[z] != d:
            errors.append(f"zone {z}: imbalance {d}, moved {moved[z]} (left {d - moved[z]})")
    return not errors, errors
