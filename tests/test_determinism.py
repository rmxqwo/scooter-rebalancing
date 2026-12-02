"""Cross-version determinism: golden fingerprints for hard, seed 0.

SA used to draw indices with ``randrange``/``sample``, whose internal stream changed
between CPython 3.9 and 3.11, so the same seed produced different plans. Every SA
index is now derived from ``random()`` (a stable Mersenne Twister draw), which makes
the plan reproducible on any supported Python (>= 3.11).

If a golden hash below changes, the plan changed: regenerate ``results/`` and the
slides before merging.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.optimizer import genetic_algorithm, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402

GOLDEN = {
    "Greedy": "5ea69a8d07acd02ad6d0eeefefd5d2b5118fd79f",
    "SA": "14d43aea4ecf11939a88187122986e846e7fab88",
    "GA": "5054ace5250ebe99207da6473d70fcbab3044adb",
}


def _fingerprint(routes) -> str:
    return hashlib.sha1(json.dumps(routes).encode()).hexdigest()


def _hard():
    scen = load_benchmark(ROOT / "benchmarks" / "hard.json")
    return scen, scenario_matrix(scen)


def test_golden_plans_on_hard_seed_0():
    scen, matrix = _hard()
    plans = {
        "Greedy": greedy_allocate(scen, matrix),
        "SA": simulated_annealing(scen, matrix, seed=0).routes,
        "GA": genetic_algorithm(scen, matrix, seed=0).routes,
    }

    for name, routes in plans.items():
        assert _fingerprint(routes) == GOLDEN[name], (
            f"{name} changed: {_fingerprint(routes)} != {GOLDEN[name]}; "
            "regenerate results/ and slides if this is intentional"
        )


def test_sa_is_repeatable_in_one_process():
    scen, matrix = _hard()
    first = simulated_annealing(scen, matrix, seed=7, iterations=3_000)
    second = simulated_annealing(scen, matrix, seed=7, iterations=3_000)

    assert first.routes == second.routes
    assert first.cost == second.cost
