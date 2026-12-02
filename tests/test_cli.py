import json
import os
import subprocess
import sys
from pathlib import Path

from rebalance.cli import main

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = str(ROOT / "benchmarks" / "easy.json")


def test_solve_check_and_simulate(tmp_path, capsys):
    plan = tmp_path / "plan.json"
    assert main(["solve", BENCHMARK, "--algo", "greedy", "--out", str(plan), "--sheets"]) == 0
    output = capsys.readouterr().out
    assert "valid=True" in output and "Van " in output
    data = json.loads(plan.read_text())
    assert data["valid"] is True
    assert data["metrics"]["makespan_min"] > 0
    assert data["plan"]

    assert main(["check", BENCHMARK, str(plan)]) == 0
    assert "total_distance_km=" in capsys.readouterr().out
    assert main(["simulate", BENCHMARK, str(plan)]) == 0
    assert "replans=0 balanced=True" in capsys.readouterr().out

    data["plan"][0][0]["delta"] = 100
    plan.write_text(json.dumps(data))
    assert main(["check", BENCHMARK, str(plan)]) == 1
    assert "valid=False" in capsys.readouterr().out


def test_rejects_malformed_stop(tmp_path, capsys):
    plan = tmp_path / "invalid.json"
    plan.write_text(json.dumps({"plan": [[{"zone": 1, "delta": 1.5}]]}))
    assert main(["check", BENCHMARK, str(plan)]) == 1
    assert "integer zone and delta" in capsys.readouterr().err


def test_python_module_entry_point(tmp_path):
    plan = tmp_path / "plan.json"
    result = subprocess.run(
        [sys.executable, "-m", "rebalance", "solve", BENCHMARK, "--out", str(plan)],
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "valid=True" in result.stdout
    assert json.loads(plan.read_text())["valid"]


def test_hybrid_solve_writes_valid_plan(tmp_path):
    plan = tmp_path / "hybrid.json"
    assert main(["solve", BENCHMARK, "--algo", "hybrid", "--out", str(plan)]) == 0
    assert main(["check", BENCHMARK, str(plan)]) == 0


def test_hybrid_options_keep_plan_valid(tmp_path):
    plan = tmp_path / "hybrid.json"
    assert main(["solve", BENCHMARK, "--algo", "hybrid", "--lam", "2",
                 "--generations", "5", "--sa-iterations", "300", "--out", str(plan)]) == 0
    assert main(["check", BENCHMARK, str(plan)]) == 0


def test_simulate_reports_stop_reorders(tmp_path, capsys):
    bench = str(ROOT / "benchmarks" / "hard.json")
    plan = tmp_path / "greedy.json"
    assert main(["solve", bench, "--algo", "greedy", "--out", str(plan)]) == 0
    capsys.readouterr()
    assert main(["simulate", bench, str(plan), "--reoptimize"]) == 0
    output = capsys.readouterr().out
    assert "balanced=True" in output and "reorders=" in output
