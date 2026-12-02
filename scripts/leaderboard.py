"""Leaderboard for the shared benchmarks: score other teams' plans fairly.

Layout:
    submissions/<team>/<benchmark>.json   plan in the documented format
    submissions/<team>/team.txt           one line: team name, algorithm

    python scripts/leaderboard.py --out results/leaderboard.md

Metrics are exactly the ones from `docs/benchmark_format.md`: plan makespan and
distance from the travel-time matrix, plus the makespan after replaying the
benchmark's road-block events in the simulator. Invalid plans are listed at the
bottom of each table with their first error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.io import load_benchmark, routes_from_json  # noqa: E402
from rebalance.metrics import evaluate, validate  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

BENCHMARKS = ("easy", "medium", "hard")


def score(bench_path: str | Path, plan_path: str | Path) -> dict:
    """Score one plan file against one benchmark."""
    scen = load_benchmark(bench_path)
    matrix = scenario_matrix(scen)
    data = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    plan = data.get("plan") if isinstance(data, dict) else data
    if plan is None:
        raise ValueError("plan file has no 'plan' key")

    routes = routes_from_json(plan)
    ok, errors = validate(scen, routes)
    metrics = evaluate(scen, routes, matrix)
    sim = Simulation(scen, routes).run()
    return {
        "benchmark": Path(bench_path).stem,
        "valid": ok,
        "errors": errors,
        "makespan_min": metrics.makespan_min,
        "total_distance_km": metrics.total_distance_km,
        "sim_makespan_min": sim.makespan_min,
        "balanced": sim.balanced,
    }


def _team_label(team_dir: Path) -> str:
    meta = team_dir / "team.txt"
    if meta.exists():
        first = meta.read_text(encoding="utf-8").strip().splitlines()
        if first and first[0].strip():
            return first[0].strip()
    return team_dir.name


def build(submissions_dir: str | Path, benchmarks_dir: str | Path) -> list[dict]:
    """Score every submission file; malformed files become invalid rows, not crashes."""
    submissions = Path(submissions_dir)
    benchmarks = Path(benchmarks_dir)
    rows: list[dict] = []
    if not submissions.is_dir():
        return rows

    for team_dir in sorted(path for path in submissions.iterdir() if path.is_dir()):
        label = _team_label(team_dir)
        for name in BENCHMARKS:
            plan_path = team_dir / f"{name}.json"
            bench_path = benchmarks / f"{name}.json"
            if not plan_path.exists() or not bench_path.exists():
                continue
            try:
                row = score(bench_path, plan_path)
            except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
                row = {"benchmark": name, "valid": False, "errors": [str(exc)],
                       "makespan_min": float("inf"), "total_distance_km": float("inf"),
                       "sim_makespan_min": float("inf"), "balanced": False}
            row["team"] = label
            row["team_dir"] = team_dir.name
            rows.append(row)
    return rows


def to_markdown(rows: list[dict]) -> str:
    """One table per benchmark, sorted by makespan then distance."""
    lines = ["# Shared benchmark leaderboard", ""]
    for name in BENCHMARKS:
        group = [row for row in rows if row["benchmark"] == name]
        valid = [row for row in group if row["valid"]]
        invalid = [row for row in group if not row["valid"]]
        valid.sort(key=lambda row: (round(row["makespan_min"], 6),
                                    round(row["total_distance_km"], 6), row["team"]))
        lines.append(f"## {name}")
        lines.append("")
        if valid:
            lines.append("| rank | team | makespan (min) | distance (km) | sim makespan | balanced |")
            lines.append("|---:|---|---:|---:|---:|---|")
            for rank, row in enumerate(valid, 1):
                lines.append(
                    f"| {rank} | {row['team']} | {row['makespan_min']:.2f} | "
                    f"{row['total_distance_km']:.2f} | {row['sim_makespan_min']:.2f} | "
                    f"{'yes' if row['balanced'] else 'NO'} |"
                )
        else:
            lines.append("_No valid plans yet._")
        if invalid:
            lines += ["", "**Invalid plans**", "",
                      "| team | first error |", "|---|---|"]
            for row in invalid:
                first_error = (row["errors"] or ["unknown error"])[0]
                lines.append(f"| {row['team']} | {first_error} |")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submissions", default=str(ROOT / "submissions"))
    parser.add_argument("--benchmarks", default=str(ROOT / "benchmarks"))
    parser.add_argument("--out", default=str(ROOT / "results" / "leaderboard.md"))
    args = parser.parse_args()

    rows = build(args.submissions, args.benchmarks)
    markdown = to_markdown(rows)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(markdown + "\n", encoding="utf-8")
    valid = sum(1 for row in rows if row["valid"])
    print(f"teams: {len({row['team'] for row in rows})}  plans: {len(rows)}  valid: {valid}")
    print(f"leaderboard: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
