"""Tests for optional stop reordering after a road block (task 003, Role 2)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.pathfinding import astar, scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation, VanAgent  # noqa: E402


class LoadChecked(Simulation):
    """Simulation that fails on any capacity violation after a service."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.load_trace: list[tuple[int, int]] = []

    def _finish_service(self, agent):  # noqa: D102 - test hook
        super()._finish_service(agent)
        capacity = self.scenario.vans[agent.idx].capacity
        assert 0 <= agent.load <= capacity, (
            f"van {agent.idx}: load {agent.load} outside [0, {capacity}]"
        )
        self.load_trace.append((agent.idx, agent.load))


def _plan(benchmark: str):
    scen = load_benchmark(ROOT / "benchmarks" / f"{benchmark}.json")
    routes = greedy_allocate(scen, scenario_matrix(scen))
    return scen, routes


def test_default_behaviour_is_unchanged():
    scen, routes = _plan("hard")
    implicit = Simulation(scen, routes).run()
    explicit = Simulation(scen, routes, reoptimize=False).run()

    assert implicit.makespan_min == explicit.makespan_min
    assert implicit.total_distance_km == explicit.total_distance_km
    assert implicit.balanced == explicit.balanced


def test_reoptimize_keeps_plan_valid_and_not_worse_on_hard():
    scen, routes = _plan("hard")
    baseline = Simulation(scen, routes).run()

    sim = LoadChecked(scen, routes, reoptimize=True)
    result = sim.run()

    assert result.all_done and result.balanced
    assert result.makespan_min <= baseline.makespan_min + 1e-6
    assert sim.load_trace, "no stop was serviced, the check proves nothing"


def test_reoptimize_does_not_break_easy():
    scen, routes = _plan("easy")
    baseline = Simulation(scen, routes).run()
    result = LoadChecked(scen, routes, reoptimize=True).run()

    assert result.all_done and result.balanced
    assert result.makespan_min <= baseline.makespan_min + 1e-6


def test_reorder_improves_a_deliberately_bad_order():
    """The benchmarks' greedy order is already optimal, so prove the mechanism separately."""
    from itertools import permutations

    scen, routes = _plan("easy")
    sim = Simulation(scen, routes, reoptimize=True)
    nodes = list(scen.zones)[:4]
    target, rest = nodes[0], nodes[1:]

    def travel(u: int, v: int) -> float:
        found = astar(sim.city, u, v, sim.v_max)
        return found.time_min if found.found else float("inf")

    def cost(order) -> float:
        total, node = 0.0, target
        for zone in order:
            total += travel(node, zone)
            node = zone
        return total

    worst = max(permutations(rest), key=cost)
    agent = VanAgent(0, [(target, -1)] + [(zone, -1) for zone in worst], target, 10)
    sim.vans[0] = agent

    before = cost(worst)
    sim._reorder_remaining(agent)
    after = cost([zone for zone, _ in agent.stops[1:]])

    assert after < before - 1e-6, f"reorder did not improve {before:.2f} -> {after:.2f}"
