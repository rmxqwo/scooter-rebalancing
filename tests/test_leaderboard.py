"""Tests for scripts/leaderboard.py (task 042, shared-benchmark bonus)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from leaderboard import build, score, to_markdown  # noqa: E402

BENCHMARKS = ("easy", "medium", "hard")


def _ours():
    return build(ROOT / "submissions", ROOT / "benchmarks")


def test_our_team_plans_are_valid_and_balanced():
    rows = [row for row in _ours() if row["team_dir"] == "our-team"]

    assert {row["benchmark"] for row in rows} == set(BENCHMARKS)
    for row in rows:
        assert row["valid"], row["errors"]
        assert row["balanced"]
        assert row["makespan_min"] > 0


def test_corrupted_plan_is_invalid_with_an_error(tmp_path):
    source = json.loads((ROOT / "submissions" / "our-team" / "easy.json").read_text(encoding="utf-8"))
    plan = source["plan"]
    plan[0][0]["delta"] = 11            # one stop moves 11 scooters: capacity is 10
    bad_dir = tmp_path / "submissions" / "broken"
    bad_dir.mkdir(parents=True)
    (bad_dir / "easy.json").write_text(json.dumps({"plan": plan}), encoding="utf-8")

    rows = build(tmp_path / "submissions", ROOT / "benchmarks")
    broken = next(row for row in rows if row["team_dir"] == "broken")

    assert broken["valid"] is False
    assert broken["errors"]
    markdown = to_markdown(rows)
    assert "Invalid plans" in markdown
    assert broken["errors"][0] in markdown


def test_sorting_is_by_makespan_then_distance():
    rows = _ours()
    for name in BENCHMARKS:
        valid = [row for row in rows if row["benchmark"] == name and row["valid"]]
        keys = [(round(row["makespan_min"], 6), round(row["total_distance_km"], 6))
                for row in valid]
        assert keys == sorted(keys), name


def test_markdown_has_a_table_per_benchmark_and_is_deterministic():
    rows = _ours()
    first = to_markdown(rows)
    second = to_markdown(rows)

    assert first == second
    for name in BENCHMARKS:
        assert f"## {name}" in first
    assert "| rank | team |" in first


def test_score_reports_simulation_makespan():
    result = score(ROOT / "benchmarks" / "medium.json",
                   ROOT / "submissions" / "our-team" / "medium.json")

    assert result["benchmark"] == "medium"
    assert result["sim_makespan_min"] >= result["makespan_min"] - 1e-6
