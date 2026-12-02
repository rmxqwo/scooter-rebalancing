"""Solve, check, and simulate scooter benchmark plans."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .allocation import greedy_allocate
from .io import load_benchmark, routes_from_json, routes_to_json, save_json
from .metrics import evaluate, validate
from .optimizer import genetic_algorithm, hybrid, simulated_annealing
from .pathfinding import scenario_matrix
from .routing import format_route_sheet, route_sheets
from .scenario import Routes
from .simulation import Simulation

OPTIMIZERS = {"sa": simulated_annealing, "ga": genetic_algorithm, "hybrid": hybrid}


def _load_plan(path: Path) -> Routes:
    data = json.loads(path.read_text(encoding="utf-8"))
    plan = data.get("plan") if isinstance(data, dict) else data
    if not isinstance(plan, list) or any(not isinstance(route, list) for route in plan):
        raise ValueError("the plan must contain a list of routes")
    for route in plan:
        for stop in route:
            if (not isinstance(stop, dict) or type(stop.get("zone")) is not int
                    or type(stop.get("delta")) is not int):
                raise ValueError("each stop needs integer zone and delta fields")
    return routes_from_json(plan)


def _print_validation(valid: bool, errors: list[str]) -> None:
    print(f"valid={valid}")
    for error in errors:
        print(f"  {error}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    solve = commands.add_parser("solve", help="produce a plan for a benchmark")
    solve.add_argument("benchmark", type=Path)
    solve.add_argument("--algo", choices=("greedy", *OPTIMIZERS), default="greedy")
    solve.add_argument("--seed", type=int, default=0)
    solve.add_argument("--lam", type=float, default=0.5,
                       help="weight of makespan in the SA, GA, and hybrid objective")
    solve.add_argument("--generations", type=int, default=100, help="hybrid GA generations")
    solve.add_argument("--sa-iterations", type=int, default=20000, help="hybrid SA iterations")
    solve.add_argument("--out", type=Path)
    solve.add_argument("--sheets", action="store_true")
    for command, help_text in (
        ("check", "validate and score a plan"),
        ("simulate", "replay a plan with the benchmark's road events"),
    ):
        subcommand = commands.add_parser(command, help=help_text)
        subcommand.add_argument("benchmark", type=Path)
        subcommand.add_argument("plan", type=Path)
        if command == "simulate":
            subcommand.add_argument("--reoptimize", action="store_true",
                                    help="reorder remaining stops after a road block")
    args = parser.parse_args(argv)

    try:
        scenario = load_benchmark(args.benchmark)
        if args.command == "solve":
            matrix = scenario_matrix(scenario)
            if args.algo == "greedy":
                routes = greedy_allocate(scenario, matrix)
            else:
                params = {"seed": args.seed, "lam": args.lam}
                if args.algo == "hybrid":
                    params.update(generations=args.generations, sa_iterations=args.sa_iterations)
                routes = OPTIMIZERS[args.algo](scenario, matrix, **params).routes
        else:
            routes = _load_plan(args.plan)

        valid, errors = validate(scenario, routes)
        if args.command == "simulate":
            if not valid:
                _print_validation(valid, errors)
                return 1
            sim = Simulation(scenario, routes, reoptimize=args.reoptimize)
            result = sim.run()
            summary = (f"makespan_min={result.makespan_min:.2f} replans={len(result.replans)} "
                       f"balanced={result.balanced}")
            if args.reoptimize:
                reorders = sum("reordered" in line for line in sim.log)
                summary += f" reorders={reorders}"
            print(summary)
            return 0 if result.all_done and result.balanced else 1

        _print_validation(valid, errors)
        if not valid:
            return 1
        if args.command == "check":
            matrix = scenario_matrix(scenario)
        metrics = evaluate(scenario, routes, matrix).as_dict()
        print(f"makespan_min={metrics['makespan_min']:.2f} "
              f"total_distance_km={metrics['total_distance_km']:.3f}")

        if args.command == "solve":
            if args.sheets:
                for sheet in route_sheets(scenario, routes):
                    print(format_route_sheet(sheet))
            if args.out is not None:
                save_json({"plan": routes_to_json(routes), "metrics": metrics, "valid": valid},
                          args.out)
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return 1
