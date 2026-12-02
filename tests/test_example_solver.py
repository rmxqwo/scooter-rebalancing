import json
import subprocess
import sys
from pathlib import Path

import pytest

from rebalance.allocation import greedy_allocate
from rebalance.io import load_benchmark, routes_from_json
from rebalance.metrics import evaluate, validate
from rebalance.pathfinding import scenario_matrix

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "examples" / "solve_greedy_stdlib.py"


@pytest.mark.parametrize("filename", ["easy.json", "medium.json", "hard.json",
                                      "variants/easy_depot.json"])
def test_standalone_solver_matches_repository_baseline(filename, tmp_path):
    benchmark = ROOT / "benchmarks" / filename
    output = tmp_path / "out" / "plan.json"
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(benchmark), "--out", str(output)],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    data = json.loads(output.read_text())
    scenario = load_benchmark(benchmark)
    matrix = scenario_matrix(scenario)
    routes = routes_from_json(data["plan"])
    baseline = greedy_allocate(scenario, matrix)
    assert validate(scenario, routes) == (True, [])
    assert routes == baseline
    expected = evaluate(scenario, baseline, matrix)
    assert data["metrics"]["makespan_min"] == pytest.approx(expected.makespan_min, abs=1e-6)
    assert data["metrics"]["total_distance_km"] == pytest.approx(
        expected.total_distance_km, abs=1e-6)
    assert "makespan_min=" in result.stdout and "total_distance_km=" in result.stdout
