"""Tests for the memetic GA -> SA hybrid (task 015, Role 3)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import validate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402


def _bench(name: str):
    scen = load_benchmark(ROOT / "benchmarks" / f"{name}.json")
    return scen, scenario_matrix(scen)


def _check_not_worse(name: str, generations: int) -> None:
    scen, matrix = _bench(name)
    ga = genetic_algorithm(scen, matrix, seed=0, generations=generations)
    combined = hybrid(scen, matrix, seed=0, generations=generations, sa_iterations=3_000)

    assert validate(scen, combined.routes)[0]
    assert combined.cost <= ga.cost + 1e-9, (
        f"{name}: hybrid {combined.cost:.2f} worse than GA {ga.cost:.2f}"
    )
    assert combined.history[:len(ga.history)] == ga.history


def test_hybrid_is_not_worse_than_ga_on_medium():
    _check_not_worse("medium", generations=30)


def test_hybrid_is_not_worse_than_ga_on_hard():
    _check_not_worse("hard", generations=25)


def test_hybrid_is_deterministic():
    scen, matrix = _bench("easy")
    first = hybrid(scen, matrix, seed=11, generations=15, sa_iterations=1_500)
    second = hybrid(scen, matrix, seed=11, generations=15, sa_iterations=1_500)

    assert first.routes == second.routes
    assert first.cost == second.cost


def test_history_is_non_increasing():
    scen, matrix = _bench("easy")
    result = hybrid(scen, matrix, seed=3, generations=15, sa_iterations=1_500)

    assert result.history
    assert all(later <= earlier + 1e-9
               for earlier, later in zip(result.history, result.history[1:]))
