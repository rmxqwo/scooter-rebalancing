"""Tests for stop reordering after a road block (task 003, reworked in 030)."""
from __future__ import annotations

import math
import sys
from itertools import permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.pathfinding import astar, scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402


def _plan(benchmark: str):
    scen = load_benchmark(ROOT / "benchmarks" / f"{benchmark}.json")
    routes = greedy_allocate(scen, scenario_matrix(scen))
    return scen, routes


def _route_time(sim, start: int, stops) -> float:
    total, node = 0.0, start
    for zone, _ in stops:
        found = astar(sim.city, node, zone, sim.v_max)
        if not found.found:
            return math.inf
        total += found.time_min
        node = zone
    return total


def test_default_behaviour_is_unchanged():
    scen, routes = _plan("hard")
    implicit = Simulation(scen, routes).run()
    explicit = Simulation(scen, routes, reoptimize=False).run()

    assert implicit.makespan_min == explicit.makespan_min
    assert implicit.total_distance_km == explicit.total_distance_km
    assert implicit.balanced == explicit.balanced


def test_reoptimize_keeps_the_plan_valid_and_not_worse_on_hard():
    scen, routes = _plan("hard")
    baseline = Simulation(scen, routes).run()

    sim = Simulation(scen, routes, reoptimize=True)
    result = sim.run()

    assert result.all_done and result.balanced
    assert result.makespan_min <= baseline.makespan_min + 1e-6


def test_reoptimize_does_not_break_easy():
    scen, routes = _plan("easy")
    baseline = Simulation(scen, routes).run()
    result = Simulation(scen, routes, reoptimize=True).run()

    assert result.all_done and result.balanced
    assert result.makespan_min <= baseline.makespan_min + 1e-6


def test_block_triggers_a_reorder_that_shortens_the_route():
    """A deliberately bad order + a blocked road on the van's path."""
    scen, routes = _plan("easy")
    sim = Simulation(scen, routes, reoptimize=True)
    agent = sim.vans[0]

    zones = list(scen.zones)[:3]
    agent.load = 10
    agent.stops = [(zone, -1) for zone in zones]
    start = agent.node
    worst = max(permutations(zones), key=lambda order: _route_time(sim, start, [(z, -1) for z in order]))
    agent.stops = [(zone, -1) for zone in worst]
    before = _route_time(sim, start, agent.stops)

    first, second = next(iter(sim.city.adj[start])), None
    for neighbour in sim.city.adj[first]:
        if neighbour != start:
            second = neighbour
            break
    assert second is not None
    agent.path = [start, first, second]
    agent.state = "driving"
    agent.edge_elapsed = 0.0
    agent.target = agent.stops[0][0]

    sim.block_edge(first, second)

    assert any("reordered" in line for line in sim.log)
    after = _route_time(sim, start, agent.stops)
    assert after < before - 1e-9, f"route did not get shorter: {before:.2f} -> {after:.2f}"
