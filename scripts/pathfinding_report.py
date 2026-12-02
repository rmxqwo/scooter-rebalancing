"""Report for the slides: Dijkstra, A*, ALT, and replanning statistics.

Produces, for every benchmark (easy/medium/hard, greedy plan):
  * average search time and node expansions for Dijkstra, A*, and ALT,
  * maximum deviation from Dijkstra and ALT preprocessing time,
  * the effect of landmark count on ALT expansions for the hard benchmark,
  * number of replans after road blocks, their latency, and the detour each
    replan added compared to the old path with the road still open.

Outputs:
    results/pathfinding_report.md   search, replanning, and landmark tables
    results/astar_vs_dijkstra.png   grouped bar chart

Usage:
    python scripts/pathfinding_report.py [--out-dir results] [--pairs 200]
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: tests and CI must not open a window
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.landmarks import alt_astar, choose_landmarks  # noqa: E402
from rebalance.pathfinding import astar, dijkstra, scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

BENCHMARKS = ("easy", "medium", "hard")


def _sample_pairs(city, pairs: int, seed: int):
    nodes = list(city.nodes)
    rng = random.Random(seed)
    return [rng.sample(nodes, 2) for _ in range(max(1, pairs))]


def compare_search(scen, pairs: int = 200, seed: int = 0) -> dict:
    """Compare Dijkstra, A*, and ALT on identical random node pairs."""
    city = scen.city
    started = time.perf_counter()
    landmarks = choose_landmarks(city)
    preprocess_ms = (time.perf_counter() - started) * 1000

    a_expanded = d_expanded = alt_expanded = 0
    a_ms = d_ms = alt_ms = 0.0
    max_diff = alt_max_diff = 0.0
    used = 0

    for src, dst in _sample_pairs(city, pairs, seed):

        started = time.perf_counter()
        d = dijkstra(city, src, dst)
        d_ms += (time.perf_counter() - started) * 1000.0

        started = time.perf_counter()
        a = astar(city, src, dst)
        a_ms += (time.perf_counter() - started) * 1000.0

        started = time.perf_counter()
        alt = alt_astar(city, src, dst, landmarks)
        alt_ms += (time.perf_counter() - started) * 1000.0

        if not (d.found and a.found and alt.found):
            continue
        used += 1
        d_expanded += d.expanded
        a_expanded += a.expanded
        alt_expanded += alt.expanded
        max_diff = max(max_diff, abs(a.time_min - d.time_min))
        alt_max_diff = max(alt_max_diff, abs(alt.time_min - d.time_min))

    denominator = max(1, used)
    return {
        "pairs": used,
        "astar_expanded": a_expanded / denominator,
        "dijkstra_expanded": d_expanded / denominator,
        "astar_ms": a_ms / max(1, pairs),
        "dijkstra_ms": d_ms / max(1, pairs),
        "max_cost_diff": max_diff,
        "alt_expanded": alt_expanded / denominator,
        "alt_ms": alt_ms / max(1, pairs),
        "alt_max_cost_diff": alt_max_diff,
        "alt_preprocess_ms": preprocess_ms,
    }


def landmark_sweep(scen, pairs: int = 200, seed: int = 0) -> dict[int, float]:
    """Measure expansions with 1, 2, 4, and 8 landmarks on the same pairs."""
    city = scen.city
    sample = _sample_pairs(city, pairs, seed)
    landmarks = list(choose_landmarks(city, k=8).items())
    averages = {}
    for count in (1, 2, 4, 8):
        table = dict(landmarks[:count])
        averages[count] = sum(
            alt_astar(city, src, dst, table).expanded for src, dst in sample
        ) / len(sample)
    return averages


def _path_time(city, path: list[int]) -> float:
    """Travel time of a path in the current slot (blocked roads are ignored)."""
    return sum(city.edge_time(u, v) for u, v in zip(path, path[1:]))


def replan_stats(scen, routes) -> dict:
    """Run the simulation with road blocks and summarise the replanning events.

    detour_min[i] = time(new path) - time(old path with the road still open).
    Replans that found no path are counted but excluded from the detour list.
    """
    sim = Simulation(scen, routes)
    sim.run()

    detours: list[float] = []
    for record in sim.replans:
        if not record.ok:
            continue
        old = _path_time(sim.city, record.old_path)
        new = _path_time(sim.city, record.new_path)
        detours.append(new - old)

    latencies = [r.ms for r in sim.replans]
    return {
        "count": len(latencies),
        "mean_ms": sum(latencies) / len(latencies) if latencies else 0.0,
        "max_ms": max(latencies) if latencies else 0.0,
        "detour_min": detours,
        "mean_detour_min": sum(detours) / len(detours) if detours else 0.0,
    }


def _markdown_table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join("---:" if i else "---" for i in range(len(header))) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def _write_markdown(path: Path, search_rows, replan_rows, sweep) -> None:
    search_table = _markdown_table(
        ["benchmark", "pairs", "Dijkstra expanded", "A* expanded", "ALT expanded",
         "Dijkstra ms", "A* ms", "ALT ms", "ALT preprocessing ms",
         "A* max cost diff", "ALT max cost diff"],
        [[name, str(s["pairs"]), f"{s['dijkstra_expanded']:.1f}", f"{s['astar_expanded']:.1f}",
          f"{s['alt_expanded']:.1f}", f"{s['dijkstra_ms']:.3f}", f"{s['astar_ms']:.3f}",
          f"{s['alt_ms']:.3f}", f"{s['alt_preprocess_ms']:.3f}", f"{s['max_cost_diff']:.2e}",
          f"{s['alt_max_cost_diff']:.2e}"]
         for name, s in search_rows],
    )
    sweep_table = _markdown_table(
        ["landmarks", "average expanded nodes"],
        [[str(count), f"{expanded:.1f}"] for count, expanded in sweep.items()],
    )
    replan_table = _markdown_table(
        ["benchmark", "replans", "mean ms", "max ms", "min detour (min)", "mean detour (min)"],
        [[name, str(r["count"]), f"{r['mean_ms']:.2f}", f"{r['max_ms']:.2f}",
          f"{min(r['detour_min']):.2f}" if r["detour_min"] else "—",
          f"{r['mean_detour_min']:.2f}" if r["detour_min"] else "—"]
         for name, r in replan_rows],
    )
    saving = [
        f"- {name}: A* expands {s['dijkstra_expanded'] - s['astar_expanded']:.1f} nodes fewer "
        f"({(1 - s['astar_expanded'] / max(1e-9, s['dijkstra_expanded'])) * 100:.0f}%), "
        f"same cost (max diff {s['max_cost_diff']:.2e})"
        for name, s in search_rows
    ]
    text = "\n".join([
        "# Pathfinding and replanning report",
        "",
        "Generated by `scripts/pathfinding_report.py` (greedy plan, seed 0).",
        "",
        "## A* vs Dijkstra and ALT",
        "",
        search_table,
        "",
        "ALT uses four landmarks in this comparison. Preprocessing is measured separately.",
        "",
        "## ALT landmark sweep on hard",
        "",
        sweep_table,
        "",
        "## Replanning after road blocks",
        "",
        replan_table,
        "",
        "## What to say on the slide",
        "",
        *saving,
        "- Compare per-search latency separately from the one-time ALT table build.",
        "- The replanning table separates compute latency from estimated van detour time.",
        "",
    ])
    path.write_text(text, encoding="utf-8")


def _write_plot(path: Path, search_rows) -> None:
    names = [name for name, _ in search_rows]
    x = range(len(names))
    width = 0.24
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    series = (
        ("Dijkstra", "dijkstra_expanded", "#e76f51"),
        ("A*", "astar_expanded", "#2a9d8f"),
        ("ALT", "alt_expanded", "#435fa8"),
    )
    for offset, (label, key, color) in enumerate(series, start=-1):
        bars = ax.bar([i + offset * width for i in x],
                      [stats[key] for _, stats in search_rows], width,
                      label=label, color=color)
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f"{height:.0f}", (bar.get_x() + bar.get_width() / 2, height),
                        ha="center", va="bottom", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(names)
    ax.set_ylabel("average expanded nodes per search")
    ax.set_title("Dijkstra, A*, and ALT: node expansions")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(out_dir: str | Path = "results", pairs: int = 200) -> dict:
    """Build both artefacts for every benchmark and return the raw numbers."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    search_rows, replan_rows = [], []
    sweep = {}
    for name in BENCHMARKS:
        scen = load_benchmark(ROOT / "benchmarks" / f"{name}.json")
        routes = greedy_allocate(scen, scenario_matrix(scen))
        search_rows.append((name, compare_search(scen, pairs=pairs)))
        replan_rows.append((name, replan_stats(scen, routes)))
        if name == "hard":
            sweep = landmark_sweep(scen, pairs=pairs)

    _write_markdown(out / "pathfinding_report.md", search_rows, replan_rows, sweep)
    _write_plot(out / "astar_vs_dijkstra.png", search_rows)
    return {name: {"search": s, "replan": r}
            for (name, s), (_, r) in zip(search_rows, replan_rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "results"))
    parser.add_argument("--pairs", type=int, default=200)
    args = parser.parse_args()
    data = main(args.out_dir, args.pairs)
    for benchmark, values in data.items():
        print(f"{benchmark}: {values['search']['pairs']} pairs, "
              f"replans={values['replan']['count']}")
