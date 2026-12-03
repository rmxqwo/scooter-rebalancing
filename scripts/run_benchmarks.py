"""Run Greedy / SA / GA / Hybrid on every benchmark, simulate with road blocks, save results.

    python scripts/run_benchmarks.py            # all benchmarks
    python scripts/run_benchmarks.py --fast     # fewer iterations (quick check)

Outputs (in results/):
    <bench>_<algo>.json      plan, route sheets, metrics, simulation log
    summary.md               markdown tables (go straight to the slides)
    metrics.json             aggregate metrics for slide generation
    convergence_<bench>.png  best cost vs. iteration for SA and GA
    routes_<bench>.png       map with the best plan
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark, routes_to_json, save_json  # noqa: E402
from rebalance.metrics import evaluate, validate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid, simulated_annealing  # noqa: E402
from rebalance.pathfinding import astar, dijkstra, scenario_matrix  # noqa: E402
from rebalance.routing import route_sheets  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

BENCHMARKS = ["easy", "medium", "hard"]


def run_algorithms(scen, matrix, fast: bool):
    """Yield (name, routes, runtime_ms, history)."""
    t0 = time.perf_counter()
    g = greedy_allocate(scen, matrix)
    yield "Greedy", g, (time.perf_counter() - t0) * 1000, []
    sa = simulated_annealing(scen, matrix, seed=0, iterations=5000 if fast else 50000)
    yield "SA", sa.routes, sa.runtime_ms, sa.history
    ga = genetic_algorithm(scen, matrix, seed=0, generations=30 if fast else 150)
    yield "GA", ga.routes, ga.runtime_ms, ga.history
    hy = hybrid(scen, matrix, seed=0, generations=20 if fast else 100,
                sa_iterations=3000 if fast else 20000)
    yield "Hybrid", hy.routes, hy.runtime_ms, hy.history


def astar_vs_dijkstra(scen, pairs: int = 200, seed: int = 0) -> dict:
    rng = random.Random(seed)
    nodes = list(scen.city.nodes)
    v_max = scen.city.max_speed_km_per_min()
    exp_a = exp_d = 0
    t_a = t_d = 0.0
    max_diff = 0.0
    for _ in range(pairs):
        s, t = rng.sample(nodes, 2)
        t0 = time.perf_counter()
        rd = dijkstra(scen.city, s, t)
        t_d += time.perf_counter() - t0
        t0 = time.perf_counter()
        ra = astar(scen.city, s, t, v_max)
        t_a += time.perf_counter() - t0
        exp_a += ra.expanded
        exp_d += rd.expanded
        max_diff = max(max_diff, abs(ra.time_min - rd.time_min))
    return {"pairs": pairs, "dijkstra_expanded_avg": exp_d / pairs,
            "astar_expanded_avg": exp_a / pairs, "dijkstra_ms_avg": t_d * 1000 / pairs,
            "astar_ms_avg": t_a * 1000 / pairs, "max_cost_diff": max_diff}


def plot_convergence(name, histories, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
    for ax, (algo, h, xlabel) in zip(axes, [("SA", histories["SA"], "iteration / 200"),
                                            ("GA", histories["GA"], "generation")]):
        ax.plot(h)
        ax.axhline(histories["Greedy_cost"], color="gray", ls="--", label="Greedy")
        ax.set_title(f"{name}: {algo} best cost")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("distance + λ·makespan")
        ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def plot_routes(scen, sheets, title, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from rebalance.city import edge_key
    city = scen.city
    fig, ax = plt.subplots(figsize=(7, 7))
    for e in city.edges.values():
        a, b = city.nodes[e.u], city.nodes[e.v]
        blocked = any(edge_key(ev.u, ev.v) == e.key for ev in scen.events)
        ax.plot([a.x, b.x], [a.y, b.y], color="red" if blocked else "#cccccc",
                lw=3 if blocked else 1, zorder=5 if blocked else 1)
    colors = plt.cm.tab10.colors
    for k, sh in enumerate(sheets):
        xs, ys = [], []
        for leg in sh["legs"]:
            for n in leg["path"]:
                xs.append(city.nodes[n].x)
                ys.append(city.nodes[n].y)
        ax.plot(xs, ys, color=colors[k % 10], lw=2, alpha=0.7, label=f"van {sh['van']}", zorder=2)
    for z in scen.zones.values():
        n = city.nodes[z.node]
        c = "tab:green" if z.imbalance > 0 else ("tab:red" if z.imbalance < 0 else "tab:gray")
        ax.scatter(n.x, n.y, s=40 + 8 * abs(z.imbalance), color=c, zorder=3, edgecolor="k")
        ax.annotate(f"{z.imbalance:+d}", (n.x, n.y), fontsize=7, xytext=(4, 4),
                    textcoords="offset points")
    d = city.nodes[scen.depot]
    ax.scatter(d.x, d.y, marker="s", s=120, color="black", zorder=4, label="depot")
    ax.set_title(title + "  (green = surplus, red = deficit, red road = blocked)")
    ax.legend(fontsize=8, loc="upper right")
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def run_all(out_dir: Path, fast: bool, plots: bool, lam: float) -> dict:
    """Run the benchmarks and return the aggregate data written to metrics.json."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "lam": lam,
        "benchmarks": {},
        "astar_vs_dijkstra": {},
        "best": {},
    }
    for name in BENCHMARKS:
        scen = load_benchmark(ROOT / "benchmarks" / f"{name}.json")
        t0 = time.perf_counter()
        matrix = scenario_matrix(scen)
        matrix_ms = (time.perf_counter() - t0) * 1000
        histories, best = {}, None
        benchmark_results = results["benchmarks"][name] = {}
        for algo, routes, runtime_ms, history in run_algorithms(scen, matrix, fast):
            ok, errors = validate(scen, routes)
            m = evaluate(scen, routes, matrix)
            sim_runner = Simulation(scen, routes)
            sim = sim_runner.run()
            reopt_runner = Simulation(scen, routes, reoptimize=True)
            sim_reopt = reopt_runner.run()
            reorders = sum(1 for line in reopt_runner.log if "reordered" in line)
            sheets = route_sheets(scen, routes)
            cost = m.total_distance_km + lam * m.makespan_min
            histories[algo] = history
            if algo == "Greedy":
                histories["Greedy_cost"] = cost
            if best is None or cost < best[0]:
                best = (cost, algo, sheets)
            save_json({
                "benchmark": name, "algorithm": algo, "valid": ok, "errors": errors,
                "metrics": m.as_dict(), "runtime_ms": round(runtime_ms, 2),
                "matrix_ms": round(matrix_ms, 2),
                "plan": routes_to_json(routes), "route_sheets": sheets,
                "simulation_with_blocks": sim.as_dict(),
            }, out_dir / f"{name}_{algo.lower()}.json")
            benchmark_results[algo] = {
                "makespan_min": m.makespan_min,
                "total_distance_km": m.total_distance_km,
                "runtime_ms": runtime_ms,
                "valid": ok,
                "sim_makespan_min": sim.makespan_min,
                "sim_reopt_makespan_min": sim_reopt.makespan_min,
                "reorders": reorders,
                "replans": len(sim.replans),
                "balanced": sim.balanced,
                "fits_slot": m.makespan_min <= scen.slot_window_min,
            }
            print(f"{name:7s} {algo:6s} makespan={m.makespan_min:7.2f} "
                  f"distance={m.total_distance_km:7.2f} runtime={runtime_ms:8.1f}ms valid={ok} "
                  f"| sim+blocks makespan={sim.makespan_min:7.2f} "
                  f"reopt={sim_reopt.makespan_min:7.2f} reorders={reorders} replans={len(sim.replans)} "
                  f"balanced={sim.balanced}")
        results["astar_vs_dijkstra"][name] = astar_vs_dijkstra(scen)
        _, best_algo, best_sheets = best
        results["best"][name] = best_algo
        if plots:
            plot_convergence(name, histories, out_dir / f"convergence_{name}.png")
            plot_routes(scen, best_sheets, f"{name}: best plan ({best_algo})",
                        out_dir / f"routes_{name}.png")

    lines = ["# Benchmark results", "",
             f"Objective for SA/GA/Hybrid: `distance_km + {lam} * makespan_min`. "
             "Plan metrics come from the travel-time matrix (no road blocks); "
             "the *sim* columns replay the plan in the simulator with the benchmark's "
             "road-block events and online A* replanning.", "",
             "| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid "
             "| sim makespan w/ blocks (min) | sim+reopt makespan (min) | reorders | replans "
             "| balanced after sim | fits slot |",
             "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|"]
    for name, algorithms in results["benchmarks"].items():
        for algo, metrics in algorithms.items():
            lines.append(
                f"| {name} | {algo} | {metrics['makespan_min']:.1f} | "
                f"{metrics['total_distance_km']:.1f} | {metrics['runtime_ms']:.0f} | "
                f"{'yes' if metrics['valid'] else 'NO'} | {metrics['sim_makespan_min']:.1f} | "
                f"{metrics['sim_reopt_makespan_min']:.1f} | {metrics['reorders']} | "
                f"{metrics['replans']} | {'yes' if metrics['balanced'] else 'NO'} | "
                f"{'yes' if metrics['fits_slot'] else 'NO'} |"
            )
    lines += ["", "## A* vs Dijkstra (200 random node pairs per benchmark)", "",
              "| benchmark | Dijkstra expanded (avg) | A* expanded (avg) | saved | "
              "Dijkstra ms | A* ms | max cost diff |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for name, ad in results["astar_vs_dijkstra"].items():
        saved = 1 - ad["astar_expanded_avg"] / ad["dijkstra_expanded_avg"]
        lines.append(f"| {name} | {ad['dijkstra_expanded_avg']:.1f} | "
                     f"{ad['astar_expanded_avg']:.1f} | {saved:.0%} | "
                     f"{ad['dijkstra_ms_avg']:.3f} | {ad['astar_ms_avg']:.3f} | "
                     f"{ad['max_cost_diff']:.2e} |")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    save_json(results, out_dir / "metrics.json")
    print("\n".join(lines))
    return results


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--no-plots", action="store_true")
    ap.add_argument("--lam", type=float, default=0.5)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results")
    args = ap.parse_args()

    results = run_all(args.out_dir, args.fast, not args.no_plots, args.lam)
    all_valid = all(
        metrics["valid"] and metrics["balanced"]
        for algorithms in results["benchmarks"].values()
        for metrics in algorithms.values()
    )
    print(f"\nAll plans valid and balanced: {all_valid}")
    return 0 if all_valid else 1


if __name__ == "__main__":
    sys.exit(main())
