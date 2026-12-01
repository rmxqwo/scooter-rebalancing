"""Run Greedy / SA / GA on every benchmark, simulate with road blocks, save results.

    python scripts/run_benchmarks.py            # all benchmarks
    python scripts/run_benchmarks.py --fast     # fewer iterations (quick check)

Outputs (in results/):
    <bench>_<algo>.json      plan, route sheets, metrics, simulation log
    summary.md               markdown tables (go straight to the slides)
    convergence_<bench>.png  best cost vs. iteration for SA and GA
    routes_<bench>.png       map with the best plan
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark, routes_to_json, save_json  # noqa: E402
from rebalance.metrics import evaluate, validate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, simulated_annealing  # noqa: E402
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--no-plots", action="store_true")
    ap.add_argument("--lam", type=float, default=0.5)
    args = ap.parse_args()

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    rows, ad_rows = [], []
    all_valid = True
    for name in BENCHMARKS:
        scen = load_benchmark(ROOT / "benchmarks" / f"{name}.json")
        t0 = time.perf_counter()
        matrix = scenario_matrix(scen)
        matrix_ms = (time.perf_counter() - t0) * 1000
        histories, best = {}, None
        for algo, routes, runtime_ms, history in run_algorithms(scen, matrix, args.fast):
            ok, errors = validate(scen, routes)
            all_valid &= ok
            m = evaluate(scen, routes, matrix)
            sim = Simulation(scen, routes).run()
            all_valid &= sim.balanced
            sheets = route_sheets(scen, routes)
            cost = m.total_distance_km + args.lam * m.makespan_min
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
            }, out / f"{name}_{algo.lower()}.json")
            rows.append((name, algo, m.makespan_min, m.total_distance_km, runtime_ms, ok,
                         sim.makespan_min, len(sim.replans), sim.balanced,
                         m.makespan_min <= scen.slot_window_min))
            print(f"{name:7s} {algo:6s} makespan={m.makespan_min:7.2f} "
                  f"distance={m.total_distance_km:7.2f} runtime={runtime_ms:8.1f}ms valid={ok} "
                  f"| sim+blocks makespan={sim.makespan_min:7.2f} replans={len(sim.replans)} "
                  f"balanced={sim.balanced}")
        ad = astar_vs_dijkstra(scen)
        ad_rows.append((name, ad))
        if not args.no_plots:
            plot_convergence(name, histories, out / f"convergence_{name}.png")
            plot_routes(scen, best[2], f"{name}: best plan ({best[1]})", out / f"routes_{name}.png")

    lines = ["# Benchmark results", "",
             f"Objective for SA/GA: `distance_km + {args.lam} * makespan_min`. "
             "Plan metrics come from the travel-time matrix (no road blocks); "
             "the *sim* columns replay the plan in the simulator with the benchmark's "
             "road-block events and online A* replanning.", "",
             "| benchmark | algorithm | makespan (min) | distance (km) | runtime (ms) | valid "
             "| sim makespan w/ blocks (min) | replans | balanced after sim | fits slot |",
             "|---|---|---:|---:|---:|---|---:|---:|---|---|"]
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]} | {r[2]:.1f} | {r[3]:.1f} | {r[4]:.0f} | "
                     f"{'yes' if r[5] else 'NO'} | {r[6]:.1f} | {r[7]} | "
                     f"{'yes' if r[8] else 'NO'} | {'yes' if r[9] else 'NO'} |")
    lines += ["", "## A* vs Dijkstra (200 random node pairs per benchmark)", "",
              "| benchmark | Dijkstra expanded (avg) | A* expanded (avg) | saved | "
              "Dijkstra ms | A* ms | max cost diff |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for name, ad in ad_rows:
        saved = 1 - ad["astar_expanded_avg"] / ad["dijkstra_expanded_avg"]
        lines.append(f"| {name} | {ad['dijkstra_expanded_avg']:.1f} | "
                     f"{ad['astar_expanded_avg']:.1f} | {saved:.0%} | "
                     f"{ad['dijkstra_ms_avg']:.3f} | {ad['astar_ms_avg']:.3f} | "
                     f"{ad['max_cost_diff']:.2e} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nAll plans valid and balanced: {all_valid}")
    sys.exit(0 if all_valid else 1)


if __name__ == "__main__":
    main()
