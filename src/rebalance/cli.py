"""Command line interface: solve a benchmark, check any plan, simulate it.

    python -m rebalance solve benchmarks/easy.json --algo greedy --out plan.json
    python -m rebalance check benchmarks/easy.json plan.json
    python -m rebalance simulate benchmarks/easy.json plan.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .allocation import greedy_allocate
from .io import load_benchmark, routes_from_json, routes_to_json, save_json
from .metrics import evaluate, validate
from .optimizer import genetic_algorithm, simulated_annealing
from .pathfinding import scenario_matrix
from .routing import format_route_sheet, route_sheets
from .simulation import Simulation

ALGORITHMS = {
    "greedy": None,
    "sa": simulated_annealing,
    "ga": genetic_algorithm,
}


def _solve(scen, algo: str, seed: int):
    matrix = scenario_matrix(scen)
    if algo == "greedy":
        return greedy_allocate(scen, matrix), matrix
    return ALGORITHMS[algo](scen, matrix, seed=seed).routes, matrix


def _load_plan(path: str):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("plan", data.get("routes"))
        if data is None:
            raise ValueError("plan file has no 'plan' key")
    return routes_from_json(data)


def _report(scen, routes, matrix) -> tuple[bool, dict]:
    ok, errors = validate(scen, routes)
    metrics = evaluate(scen, routes, matrix).as_dict()
    print(f"makespan_min: {metrics['makespan_min']}")
    print(f"total_distance_km: {metrics['total_distance_km']}")
    print(f"valid: {'yes' if ok else 'no'}")
    for error in errors:
        print(f"  - {error}")
    return ok, metrics


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rebalance", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    solve = sub.add_parser("solve", help="build a plan and print its metrics")
    solve.add_argument("benchmark")
    solve.add_argument("--algo", choices=sorted(ALGORITHMS), default="greedy")
    solve.add_argument("--seed", type=int, default=0)
    solve.add_argument("--out", help="write {plan, metrics, valid} to this JSON file")
    solve.add_argument("--sheets", action="store_true", help="print text route sheets")

    check = sub.add_parser("check", help="validate a plan produced by anyone")
    check.add_argument("benchmark")
    check.add_argument("plan")

    simulate = sub.add_parser("simulate", help="run the plan through road-block events")
    simulate.add_argument("benchmark")
    simulate.add_argument("plan")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        scen = load_benchmark(args.benchmark)

        if args.command == "solve":
            routes, matrix = _solve(scen, args.algo, args.seed)
            ok, metrics = _report(scen, routes, matrix)
            if args.sheets:
                for sheet in route_sheets(scen, routes):
                    print()
                    print(format_route_sheet(sheet))
            if args.out:
                save_json({"plan": routes_to_json(routes), "metrics": metrics, "valid": ok},
                          args.out)
                print(f"plan written to {args.out}")
            return 0

        routes = _load_plan(args.plan)
        ok, _ = _report(scen, routes, scenario_matrix(scen))

        if args.command == "check":
            return 0 if ok else 1

        result = Simulation(scen, routes).run()
        print(f"sim_makespan_min: {result.makespan_min:.2f}")
        print(f"replans: {len(result.replans)}")
        print(f"balanced: {'yes' if result.balanced else 'no'}")
        return 0

    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
