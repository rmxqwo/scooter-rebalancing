"""Tests for scripts/pathfinding_report.py (task 002, Role 2)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from pathfinding_report import compare_search, landmark_sweep, main, replan_stats  # noqa: E402
from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402


def test_astar_expands_no_more_than_dijkstra_on_easy():
    scen = load_benchmark(ROOT / "benchmarks" / "easy.json")
    stats = compare_search(scen, pairs=50)

    assert stats["pairs"] > 0, "no reachable pairs found"
    assert stats["astar_expanded"] <= stats["dijkstra_expanded"]
    assert stats["max_cost_diff"] < 1e-9, "A* must return the same optimal cost"
    assert stats["alt_max_cost_diff"] < 1e-9
    assert stats["alt_preprocess_ms"] >= 0


def test_replan_stats_on_hard():
    scen = load_benchmark(ROOT / "benchmarks" / "hard.json")
    routes = greedy_allocate(scen, scenario_matrix(scen))
    stats = replan_stats(scen, routes)

    assert stats["count"] >= 3, f"expected at least 3 replans, got {stats['count']}"
    assert all(d >= -1e-9 for d in stats["detour_min"]), \
        f"a replan made the route shorter, which is impossible: {stats['detour_min']}"
    assert stats["max_ms"] >= stats["mean_ms"] >= 0.0


def test_main_writes_both_artefacts(tmp_path):
    main(out_dir=tmp_path, pairs=10)

    report = tmp_path / "pathfinding_report.md"
    chart = tmp_path / "astar_vs_dijkstra.png"

    assert report.exists() and report.stat().st_size > 0
    assert chart.exists() and chart.stat().st_size > 0
    markdown = report.read_text(encoding="utf-8")
    assert "A* vs Dijkstra and ALT" in markdown
    assert "ALT preprocessing ms" in markdown
    assert "ALT landmark sweep on hard" in markdown


def test_alt_expands_fewer_nodes_and_benefits_from_more_landmarks():
    scen = load_benchmark(ROOT / "benchmarks" / "hard.json")
    stats = compare_search(scen)
    assert stats["alt_expanded"] <= stats["astar_expanded"]
    assert stats["alt_max_cost_diff"] < 1e-9

    sweep = landmark_sweep(scen)
    assert list(sweep) == [1, 2, 4, 8]
    averages = list(sweep.values())
    assert all(after <= before * 1.1 for before, after in zip(averages, averages[1:]))
