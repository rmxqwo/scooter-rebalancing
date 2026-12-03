"""Multi-seed tuning and the lambda trade-off for the slides.

For every benchmark and algorithm it runs several seeds, reports mean +- std of
makespan / distance / runtime, and sweeps lambda (distance vs makespan weight)
to draw the Pareto picture for the hard benchmark.

Outputs (default `results/`):
    tuning.md          benchmark x algorithm table, mean +- std over 10 seeds (official budgets)
    multi_seed.json    the same statistics with every single run
    pareto_hard.png    total distance vs makespan for the lambda sweep

Usage:
    python scripts/tune.py [--out-dir results] [--fast]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import evaluate, validate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402

BENCHMARKS = ("easy", "medium", "hard")
ALGORITHMS = ("SA", "GA", "Hybrid")
LAMBDAS = (0.0, 0.25, 0.5, 1.0, 2.0)


def _optimizer(algo: str):
    key = algo.upper()
    if key == "SA":
        return simulated_annealing
    if key == "GA":
        return genetic_algorithm
    if key == "HYBRID":
        return hybrid
    raise ValueError(f"unknown algorithm {algo!r}, expected SA, GA or Hybrid")


def _run(scen, matrix, algo: str, seed: int, **params):
    return _optimizer(algo)(scen, matrix, seed=seed, **params)


def _mean_std(values: list[float]) -> tuple[float, float]:
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return mean, math.sqrt(variance)


def multi_seed(scen, matrix, algo: str, seeds, **params) -> dict:
    """Run one algorithm over several seeds and aggregate its metrics."""
    seeds = list(seeds)
    if not seeds:
        raise ValueError("seeds must contain at least one seed")
    runs = []
    for seed in seeds:
        result = _run(scen, matrix, algo, seed, **params)
        metrics = evaluate(scen, result.routes, matrix)
        ok, _ = validate(scen, result.routes)
        runs.append({
            "seed": seed,
            "makespan_min": metrics.makespan_min,
            "total_distance_km": metrics.total_distance_km,
            "runtime_ms": result.runtime_ms,
            "valid": ok,
            "cost": result.cost,
        })

    makespan_mean, makespan_std = _mean_std([r["makespan_min"] for r in runs])
    distance_mean, distance_std = _mean_std([r["total_distance_km"] for r in runs])
    runtime_mean, runtime_std = _mean_std([r["runtime_ms"] for r in runs])
    cost_mean, cost_std = _mean_std([r["cost"] for r in runs])
    return {
        "algo": algo.upper(),
        "seeds": seeds,
        "runs": runs,
        "makespan_mean": makespan_mean,
        "makespan_std": makespan_std,
        "distance_mean": distance_mean,
        "distance_std": distance_std,
        "cost_mean": cost_mean,
        "cost_std": cost_std,
        "makespan_best": min(r["makespan_min"] for r in runs),
        "runtime_mean": runtime_mean,
        "runtime_std": runtime_std,
        "all_valid": all(r["valid"] for r in runs),
    }


def lambda_sweep(scen, matrix, lams=LAMBDAS, algo: str = "GA", seed: int = 0,
                 **params) -> list[dict]:
    """One plan per lambda: trade total distance against makespan."""
    points = []
    for lam in lams:
        result = _run(scen, matrix, algo, seed, lam=lam, **params)
        metrics = evaluate(scen, result.routes, matrix)
        ok, _ = validate(scen, result.routes)
        points.append({
            "lam": lam,
            "makespan_min": metrics.makespan_min,
            "total_distance_km": metrics.total_distance_km,
            "runtime_ms": result.runtime_ms,
            "valid": ok,
        })
    return points


def _markdown_table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join("---:" if i else "---" for i in range(len(header))) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def _write_markdown(path: Path, rows: list[list[str]]) -> None:
    table = _markdown_table(
        ["benchmark", "algo", "makespan (min)", "distance (km)", "cost", "runtime (ms)", "valid"],
        rows,
    )
    text = "\n".join([
        "# Multi-seed tuning",
        "",
        "Mean ± std over several seeds (0–9 in the full run). The budgets are those of the "
        "official run: SA 50 000 iterations, GA 150 generations, Hybrid 100 generations + "
        "20 000 SA iterations.",
        "",
        table,
        "",
        "Compare both makespan and distance: lambda weights makespan in "
        "`distance_km + lambda * makespan_min`. Standard deviations describe "
        "the variation across seeds; runtime depends on the host machine.",
        "",
    ])
    path.write_text(text, encoding="utf-8")


def _write_pareto(path: Path, points: list[dict]) -> None:
    distances = [p["total_distance_km"] for p in points]
    makespans = [p["makespan_min"] for p in points]

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.plot(distances, makespans, "o-", color="#264653")
    for point in points:
        ax.annotate(f"λ={point['lam']:g}",
                    (point["total_distance_km"], point["makespan_min"]),
                    textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.set_xlabel("total distance (km)")
    ax.set_ylabel("makespan (min)")
    ax.set_title("GA on hard: distance vs makespan for different λ")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(out_dir: str | Path = "results", fast: bool = False) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    sa_params = {"iterations": 2_000} if fast else {"iterations": 50_000}
    ga_params = ({"generations": 10, "pop_size": 20} if fast
                 else {"generations": 150})
    hybrid_params = ({"generations": 5, "sa_iterations": 500} if fast
                     else {"generations": 100, "sa_iterations": 20_000})
    all_params = {"SA": sa_params, "GA": ga_params, "Hybrid": hybrid_params}
    seeds = range(3 if fast else 10)

    rows: list[list[str]] = []
    summary: dict = {}
    for name in BENCHMARKS:
        scen = load_benchmark(ROOT / "benchmarks" / f"{name}.json")
        matrix = scenario_matrix(scen)
        for algo in ALGORITHMS:
            params = all_params[algo]
            stats = multi_seed(scen, matrix, algo, seeds, **params)
            summary[f"{name}/{algo}"] = stats
            rows.append([
                name, algo,
                f"{stats['makespan_mean']:.2f} ± {stats['makespan_std']:.2f}",
                f"{stats['distance_mean']:.2f} ± {stats['distance_std']:.2f}",
                f"{stats['cost_mean']:.2f} ± {stats['cost_std']:.2f}",
                f"{stats['runtime_mean']:.1f} ± {stats['runtime_std']:.1f}",
                "yes" if stats["all_valid"] else "NO",
            ])

    _write_markdown(out / "tuning.md", rows)
    (out / "multi_seed.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    hard = load_benchmark(ROOT / "benchmarks" / "hard.json")
    sweep = lambda_sweep(hard, scenario_matrix(hard), algo="GA", seed=0, **ga_params)
    _write_pareto(out / "pareto_hard.png", sweep)
    summary["lambda_sweep_hard"] = sweep
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "results"))
    parser.add_argument("--fast", action="store_true")
    args = parser.parse_args()
    data = main(args.out_dir, fast=args.fast)
    for key, value in data.items():
        if key == "lambda_sweep_hard":
            print(f"lambda sweep: {len(value)} points")
        else:
            print(f"{key}: makespan {value['makespan_mean']:.2f} ± {value['makespan_std']:.2f}")
