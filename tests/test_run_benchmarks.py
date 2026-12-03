import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_benchmarks.py"
SPEC = importlib.util.spec_from_file_location("run_benchmarks", SCRIPT)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def test_run_all_exports_slide_metrics(tmp_path):
    out_dir = tmp_path / "benchmarks" / "results"
    lam = 0.5
    reported = runner.run_all(out_dir, fast=True, plots=False, lam=lam)
    exported = json.loads((out_dir / "metrics.json").read_text())
    assert reported == exported
    assert exported["lam"] == lam
    assert datetime.fromisoformat(exported["generated_at"]).tzinfo is not None
    assert set(exported["benchmarks"]) == {"easy", "medium", "hard"}
    assert exported["astar_vs_dijkstra"].keys() == exported["benchmarks"].keys()
    assert exported["best"].keys() == exported["benchmarks"].keys()

    for name, algorithms in exported["benchmarks"].items():
        assert set(algorithms) == {"Greedy", "SA", "GA", "Hybrid"}
        costs = {}
        for algorithm, metrics in algorithms.items():
            assert set(metrics) == {
                "makespan_min", "total_distance_km", "runtime_ms", "valid",
                "sim_makespan_min", "sim_reopt_makespan_min", "reorders",
                "replans", "balanced", "fits_slot",
            }
            assert metrics["valid"] and metrics["balanced"]
            costs[algorithm] = metrics["total_distance_km"] + lam * metrics["makespan_min"]
            assert (out_dir / f"{name}_{algorithm.lower()}.json").is_file()
        assert costs[exported["best"][name]] == min(costs.values())
        assert exported["astar_vs_dijkstra"][name]["max_cost_diff"] < 1e-9

    greedy_hard = exported["benchmarks"]["hard"]["Greedy"]
    assert greedy_hard["sim_reopt_makespan_min"] <= greedy_hard["sim_makespan_min"] + 1e-6
    assert greedy_hard["reorders"] >= 0

    summary = (out_dir / "summary.md").read_text()
    assert "A* vs Dijkstra" in summary
    assert not list(out_dir.glob("*.png"))


def test_cli_passes_output_directory_and_keeps_default(tmp_path, monkeypatch):
    calls = []

    def fake_run_all(out_dir, fast, plots, lam):
        calls.append((out_dir, fast, plots, lam))
        return {"benchmarks": {"easy": {"Greedy": {"valid": True, "balanced": True}}}}

    monkeypatch.setattr(runner, "run_all", fake_run_all)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT)])
    assert runner.main() == 0

    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--fast", "--no-plots", "--lam", "2",
                                     "--out-dir", str(tmp_path)])
    assert runner.main() == 0
    assert calls == [(runner.ROOT / "results", False, True, 0.5), (tmp_path, True, False, 2.0)]
