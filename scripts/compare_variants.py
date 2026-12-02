"""Compare four optimizers on the frozen benchmarks and their variants."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import evaluate, validate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402

BENCHMARKS = ("easy", "medium", "hard")
MODES = ("evening", "depot")


def compare(paths, fast: bool = False) -> list[dict]:
    """Solve each benchmark and return one result row per algorithm."""
    solvers = (
        ("Greedy", greedy_allocate, {}),
        ("SA", simulated_annealing, {"seed": 0, "iterations": 5000} if fast else {"seed": 0}),
        ("GA", genetic_algorithm, {"seed": 0, "generations": 30} if fast else {"seed": 0}),
        ("Hybrid", hybrid, {"seed": 0, "generations": 20, "sa_iterations": 2000}
         if fast else {"seed": 0}),
    )
    rows = []
    for path in map(Path, paths):
        scenario = load_benchmark(path)
        matrix = scenario_matrix(scenario)
        for name, solve, params in solvers:
            start = time.perf_counter()
            result = solve(scenario, matrix, **params)
            runtime_ms = (time.perf_counter() - start) * 1000
            routes = result if name == "Greedy" else result.routes
            metrics = evaluate(scenario, routes, matrix)
            valid, _ = validate(scenario, routes)
            rows.append({
                "variant": path.stem,
                "algo": name,
                "makespan_min": metrics.makespan_min,
                "total_distance_km": metrics.total_distance_km,
                "runtime_ms": runtime_ms,
                "valid": valid,
            })
    return rows


def main(out_dir: str | Path = "results", fast: bool = False) -> None:
    benchmarks = ROOT / "benchmarks"
    baseline_paths = [benchmarks / f"{name}.json" for name in BENCHMARKS]
    variant_paths = [benchmarks / "variants" / f"{name}_{mode}.json"
                     for name in BENCHMARKS for mode in MODES]
    rows = compare([*baseline_paths, *variant_paths], fast)
    lines = [
        "# Benchmark variant comparison",
        "",
        "Plan metrics use each scenario's traffic and depot settings.",
        "",
        "| Benchmark | Algorithm | Makespan (min) | Distance (km) | Runtime (ms) | Valid |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['variant']} | {row['algo']} | {row['makespan_min']:.2f} | "
            f"{row['total_distance_km']:.2f} | {row['runtime_ms']:.2f} | "
            f"{'yes' if row['valid'] else 'no'} |"
        )

    greedy = {row["variant"]: row["makespan_min"] for row in rows if row["algo"] == "Greedy"}
    changes = {
        mode: mean(greedy[f"{name}_{mode}"] / greedy[name] - 1 for name in BENCHMARKS)
        for mode in MODES
    }
    variants = [row for row in rows if row["variant"] not in BENCHMARKS]
    valid_count = sum(row["valid"] for row in variants)
    lines.extend((
        "",
        "## Conclusions",
        "",
        f"- Evening traffic changes Greedy makespan by {changes['evening']:+.1%} on average.",
        f"- Returning to the depot changes Greedy makespan by {changes['depot']:+.1%} on average.",
        f"- {valid_count} of {len(variants)} variant plans pass validation.",
    ))
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "variants.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results")
    parser.add_argument("--fast", action="store_true", help="use smaller optimizer budgets")
    args = parser.parse_args()
    main(args.out_dir, args.fast)
