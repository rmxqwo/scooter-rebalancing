"""Greedy baseline allocation.

Algorithm (always produces a feasible plan):

    repeat until every imbalance is closed:
        van <- the van that becomes free earliest
        if van has free space and some zone still has surplus:
            go to the NEAREST surplus zone, pick up min(space, surplus)
        elif van carries scooters and some zone still has a deficit:
            go to the NEAREST deficit zone, drop min(load, deficit)
        else:
            van is finished

Why it always terminates with all imbalances closed:
    remaining_surplus + scooters_in_vans == remaining_deficit  (invariant)
so while a deficit is left, either a surplus is left (some van with space
picks it) or some van carries scooters (it delivers them).
"""
from __future__ import annotations

import heapq

from .pathfinding import TravelMatrix
from .scenario import Scenario, Routes


def greedy_extend(scenario: Scenario, matrix: TravelMatrix, routes: Routes,
                  van_states: list[tuple[float, int, int]],
                  surplus: dict[int, int], deficit: dict[int, int]) -> Routes:
    """Continue `routes` greedily until surplus/deficit are empty.

    van_states[i] = (time_free_min, current_node, load) of van i.
    `surplus` / `deficit` hold remaining positive amounts and are modified.
    Also used by the GA decoder to repair partial solutions.
    """
    svc = scenario.service_time_per_scooter_min
    heap = [(t, i) for i, (t, _, _) in enumerate(van_states)]
    heapq.heapify(heap)
    state = [list(s) for s in van_states]
    while heap and (surplus or deficit):
        _, i = heapq.heappop(heap)
        t, node, load = state[i]
        cap = scenario.vans[i].capacity
        if load < cap and surplus:
            z = min(surplus, key=lambda n: (matrix.t(node, n), n))
            q = min(cap - load, surplus[z])
            surplus[z] -= q
            if surplus[z] == 0:
                del surplus[z]
            delta = q
        elif load > 0 and deficit:
            z = min(deficit, key=lambda n: (matrix.t(node, n), n))
            q = min(load, deficit[z])
            deficit[z] -= q
            if deficit[z] == 0:
                del deficit[z]
            delta = -q
        else:
            continue  # this van is done
        routes[i].append((z, delta))
        state[i] = [t + matrix.t(node, z) + svc * abs(delta), z, load + delta]
        heapq.heappush(heap, (state[i][0], i))
    return routes


def split_imbalance(scenario: Scenario) -> tuple[dict[int, int], dict[int, int]]:
    """Return (surplus, deficit) dicts with positive amounts."""
    imb = scenario.imbalance()
    surplus = {z: d for z, d in imb.items() if d > 0}
    deficit = {z: -d for z, d in imb.items() if d < 0}
    return surplus, deficit


def greedy_allocate(scenario: Scenario, matrix: TravelMatrix) -> Routes:
    """Greedy nearest-zone baseline. Returns Routes (one list per van)."""
    surplus, deficit = split_imbalance(scenario)
    routes: Routes = [[] for _ in scenario.vans]
    states = [(0.0, v.start_node, v.initial_load) for v in scenario.vans]
    return greedy_extend(scenario, matrix, routes, states, surplus, deficit)
