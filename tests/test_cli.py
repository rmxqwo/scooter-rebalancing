"""Tests for the `python -m rebalance` CLI (task 007, Role 5)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.cli import main  # noqa: E402

EASY = str(ROOT / "benchmarks" / "easy.json")


def test_solve_writes_a_valid_plan(tmp_path):
    out = tmp_path / "plan.json"
    code = main(["solve", EASY, "--algo", "greedy", "--out", str(out)])

    assert code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["valid"] is True
    assert "plan" in data and "metrics" in data
    assert data["metrics"]["makespan_min"] > 0


def test_check_accepts_own_plan_and_rejects_a_broken_one(tmp_path):
    out = tmp_path / "plan.json"
    assert main(["solve", EASY, "--algo", "greedy", "--out", str(out)]) == 0
    assert main(["check", EASY, str(out)]) == 0

    data = json.loads(out.read_text(encoding="utf-8"))
    first = next(route for route in data["plan"] if route)
    first[0]["delta"] = -first[0]["delta"]        # break pick-up/drop-off semantics
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(data), encoding="utf-8")

    assert main(["check", EASY, str(broken)]) == 1


def test_simulate_runs_the_plan(tmp_path):
    out = tmp_path / "plan.json"
    assert main(["solve", EASY, "--algo", "greedy", "--out", str(out)]) == 0
    assert main(["simulate", EASY, str(out)]) == 0


def test_module_entry_point(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    result = subprocess.run(
        [sys.executable, "-m", "rebalance", "solve", EASY, "--algo", "greedy"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )

    assert result.returncode == 0, result.stderr
    assert "valid: yes" in result.stdout
    assert "makespan_min:" in result.stdout
