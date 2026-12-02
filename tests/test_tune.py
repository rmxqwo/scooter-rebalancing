"""Tests for scripts/tune.py (task 005, Role 3)."""
from __future__ import annotations

import sys
from pathlib import Path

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
    assert 0.0 < stats["makespan_mean"] < float("inf")
    assert len(stats["runs"]) == 2


def test_lambda_sweep_has_one_point_per_lambda():
    scen, matrix = _easy()
    lams = (0.0, 0.5, 2.0)
    points = lambda_sweep(scen, matrix, lams=lams, algo="SA", seed=0, iterations=2_000)

    assert [p["lam"] for p in points] == list(lams)
    assert all(p["valid"] for p in points)


def test_larger_lambda_does_not_increase_makespan():
    """lambda weights makespan; best of three seeds, SA noise on easy is ~0.03 min."""
    scen, matrix = _easy()
    low = min(lambda_sweep(scen, matrix, lams=(0.0,), algo="SA", seed=s, iterations=3_000)[0]
              ["makespan_min"] for s in (0, 1, 2))
    high = min(lambda_sweep(scen, matrix, lams=(2.0,), algo="SA", seed=s, iterations=3_000)[0]
               ["makespan_min"] for s in (0, 1, 2))

    assert high <= low + 0.1, f"lam=2 gives {high:.2f}, lam=0 gives {low:.2f}"


def test_main_writes_both_artefacts(tmp_path):
    main(out_dir=tmp_path, fast=True)

    report = tmp_path / "tuning.md"
    pareto = tmp_path / "pareto_hard.png"

    assert report.exists() and report.stat().st_size > 0
    assert pareto.exists() and pareto.stat().st_size > 0
    assert "Multi-seed tuning" in report.read_text(encoding="utf-8")
