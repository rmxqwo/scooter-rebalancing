"""Tests for the adaptive SA temperature (task 004, Role 3)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import validate  # noqa: E402
from rebalance.optimizer import objective, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402


def _bench(name: str):
    scen = load_benchmark(ROOT / "benchmarks" / f"{name}.json")
    return scen, scenario_matrix(scen)


def test_sa_beats_greedy_on_hard():
    scen, matrix = _bench("hard")
    greedy = greedy_allocate(scen, matrix)
    greedy_cost, _ = objective(scen, greedy, matrix, 0.5)

    result = simulated_annealing(scen, matrix, seed=0)

    assert result.cost <= 0.97 * greedy_cost, (
        f"tuned SA {result.cost:.2f} vs greedy {greedy_cost:.2f}"
    )


def test_plans_are_valid_on_all_benchmarks():
    for name in ("easy", "medium", "hard"):
        scen, matrix = _bench(name)
        routes = simulated_annealing(scen, matrix, seed=0, iterations=3000).routes
        ok, errors = validate(scen, routes)
        assert ok, (name, errors)


def test_seeds_beat_greedy_on_medium():
    scen, matrix = _bench("medium")
    greedy_cost, _ = objective(scen, greedy_allocate(scen, matrix), matrix, 0.5)
    costs = [simulated_annealing(scen, matrix, seed=seed, iterations=10_000).cost
             for seed in range(3)]

    assert sum(costs) / len(costs) < greedy_cost, f"{costs} vs greedy {greedy_cost:.2f}"


def test_same_seed_gives_identical_routes():
    scen, matrix = _bench("easy")
    first = simulated_annealing(scen, matrix, seed=7, iterations=2_000)
    second = simulated_annealing(scen, matrix, seed=7, iterations=2_000)

    assert first.routes == second.routes
    assert first.cost == second.cost
