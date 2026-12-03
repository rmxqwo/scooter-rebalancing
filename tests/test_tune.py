"""Tests for multi-seed tuning and the two-sided lambda trade-off."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from rebalance.io import load_benchmark  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from tune import lambda_sweep, main, multi_seed  # noqa: E402


def _easy():
    scen = load_benchmark(ROOT / "benchmarks" / "easy.json")
    return scen, scenario_matrix(scen)


def test_multi_seed_returns_finite_stats():
    scen, matrix = _easy()
    stats = multi_seed(scen, matrix, "SA", [0, 1], iterations=300)

    assert stats["all_valid"] is True
    assert stats["makespan_std"] >= 0.0
    assert stats["distance_std"] >= 0.0
    assert stats["runtime_std"] >= 0.0
    assert 0.0 < stats["makespan_mean"] < float("inf")
    assert len(stats["runs"]) == 2
    for prefix, metric in (("makespan", "makespan_min"),
                           ("distance", "total_distance_km"),
                           ("runtime", "runtime_ms")):
        values = [run[metric] for run in stats["runs"]]
        mean = sum(values) / len(values)
        std = math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))
        assert math.isfinite(stats[f"{prefix}_mean"])
        assert stats[f"{prefix}_mean"] == pytest.approx(mean)
        assert stats[f"{prefix}_std"] == pytest.approx(std)


def test_multi_seed_single_seed_and_empty_input():
    scen, matrix = _easy()
    stats = multi_seed(scen, matrix, "SA", iter([7]), iterations=100)
    assert stats["seeds"] == [7]
    assert stats["all_valid"]
    assert stats["makespan_std"] == stats["distance_std"] == stats["runtime_std"] == 0.0
    with pytest.raises(ValueError, match="at least one seed"):
        multi_seed(scen, matrix, "SA", [])


def test_unknown_algorithm_is_rejected():
    scen, matrix = _easy()
    with pytest.raises(ValueError, match="unknown algorithm"):
        multi_seed(scen, matrix, "unknown", [0])


def test_lambda_sweep_has_one_point_per_lambda():
    scen, matrix = _easy()
    lams = (0.0, 0.5, 2.0)
    points = lambda_sweep(scen, matrix, lams=lams, algo="SA", seed=0, iterations=2_000)

    assert [p["lam"] for p in points] == list(lams)
    assert all(p["valid"] for p in points)


def test_lambda_trade_off_on_medium_best_of_three_seeds():
    """Select real plans by their objective, then check both reported metrics.

    GA is deterministic for a seed. A 5% tolerance covers heuristic search error;
    lambda is not a guarantee of a globally optimal or monotone solution.
    """
    scen = load_benchmark(ROOT / "benchmarks" / "medium.json")
    matrix = scenario_matrix(scen)
    points = [point for seed in range(3)
              for point in lambda_sweep(scen, matrix, lams=(0.0, 2.0), algo="GA",
                                        seed=seed, pop_size=40, generations=60)]
    assert all(point["valid"] for point in points)
    low = min((p for p in points if p["lam"] == 0.0),
              key=lambda p: p["total_distance_km"])
    high = min((p for p in points if p["lam"] == 2.0),
               key=lambda p: p["total_distance_km"] + 2.0 * p["makespan_min"])
    details = f"lam=0: {low}; lam=2: {high}"
    assert high["makespan_min"] <= low["makespan_min"] * 1.05, details
    assert low["total_distance_km"] <= high["total_distance_km"] * 1.05, details


def test_main_writes_both_artefacts(tmp_path):
    summary = main(out_dir=tmp_path, fast=True)

    report = tmp_path / "tuning.md"
    pareto = tmp_path / "pareto_hard.png"

    assert report.exists() and report.stat().st_size > 0
    assert pareto.exists() and pareto.stat().st_size > 0
    text = report.read_text(encoding="utf-8")
    assert "Multi-seed tuning" in text
    assert "±" in text
    for benchmark in ("easy", "medium", "hard"):
        for algo in ("SA", "GA", "Hybrid"):
            assert f"| {benchmark} | {algo} |" in text
            assert len(summary[f"{benchmark}/{algo}"]["runs"]) == 3
            assert summary[f"{benchmark}/{algo}"]["all_valid"]
    assert len(summary["lambda_sweep_hard"]) == 5
