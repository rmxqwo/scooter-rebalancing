"""Backup demo video rendered from the simulation with matplotlib only.

The live pygame demo is the primary artefact; this script produces a 20-30 s
GIF/MP4 for the slides in case the demo laptop fails during the defence.

    python scripts/render_video.py --bench hard --algo GA --out results/demo.gif

Every frame advances the simulation by `night_duration / frames`, so the whole
night fits into `seconds`. Roads, zones (current/target), vans (load/capacity),
remaining paths and a wall clock are drawn; `extra_block_at` blocks a road on a
driving van's path to show replanning on camera.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter, FuncAnimation, PillowWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.optimizer import genetic_algorithm, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

GREY = "#b0bec5"
BLOCKED = "#e63946"
SURPLUS = "#2a9d8f"
DEFICIT = "#e76f51"
BALANCED = "#90a4ae"
VAN_COLORS = ("#264653", "#8e44ad", "#f4a261", "#1d3557", "#6a994e")


def _plan(scen, matrix, algo: str):
    key = algo.lower()
    if key == "greedy":
        return greedy_allocate(scen, matrix)
    if key == "sa":
        return simulated_annealing(scen, matrix, seed=0, iterations=3_000).routes
    if key == "ga":
        return genetic_algorithm(scen, matrix, seed=0, generations=20, pop_size=30).routes
    raise ValueError(f"unknown algo {algo!r}, expected greedy/SA/GA")


def _clock(minutes: float) -> str:
    total = 22 * 60 + int(minutes)
    return f"{total // 60 % 24:02d}:{total % 60:02d}"


def _writer(out: Path, fps: int):
    """FFMpegWriter for .mp4 when ffmpeg exists, PillowWriter otherwise."""
    if out.suffix.lower() == ".mp4":
        if shutil.which("ffmpeg"):
            return FFMpegWriter(fps=fps), out
        fallback = out.with_suffix(".gif")
        print(f"ffmpeg not found, writing {fallback}")
        return PillowWriter(fps=fps), fallback
    return PillowWriter(fps=fps), out


def render(bench: str = "hard", algo: str = "GA", out: str = "results/demo.gif",
           fps: int = 15, seconds: int = 24, extra_block_at: float | None = None) -> dict:
    scen = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
    matrix = scenario_matrix(scen)
    routes = _plan(scen, matrix, algo)

    probe = Simulation(scen, routes)
    probe.run(dt=0.5)
    night_minutes = max(1.0, probe.t)

    frames = max(1, int(fps * seconds))
    dt = night_minutes / frames

    sim = Simulation(scen, routes)
    city = sim.city
    nodes = city.nodes
    state = {"blocked": extra_block_at is None}

    def try_extra_block() -> None:
        if state["blocked"] or extra_block_at is None or sim.t < extra_block_at:
            return
        for agent in sim.vans:
            if agent.state == "driving" and len(agent.path) >= 3:
                u, v = agent.path[-2], agent.path[-1]
                sim.block_edge(u, v)
                state["blocked"] = True
                return

    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    writer, out_path = _writer(out_path, fps)

    fig, ax = plt.subplots(figsize=(9, 6.5))
    top_zones = sorted(sim.zones.values(), key=lambda z: -abs(z.scooters - z.target))[:10]

    def draw() -> None:
        ax.clear()
        ax.set_aspect("equal")
        ax.axis("off")

        for (u, v), edge in city.edges.items():
            xs = [nodes[u].x, nodes[v].x]
            ys = [nodes[u].y, nodes[v].y]
            ax.plot(xs, ys, color=BLOCKED if edge.blocked else GREY,
                    linewidth=2.4 if edge.blocked else 0.8, zorder=1)

        for zone in sim.zones.values():
            imbalance = zone.scooters - zone.target
            color = SURPLUS if imbalance > 0 else DEFICIT if imbalance < 0 else BALANCED
            node = nodes[zone.node]
            ax.scatter([node.x], [node.y], s=55, color=color, edgecolor="white",
                       linewidth=0.6, zorder=3)
        for zone in top_zones:
            node = nodes[zone.node]
            ax.annotate(f"{zone.scooters}/{zone.target}", (node.x, node.y),
                        fontsize=6, ha="center", va="bottom", zorder=4)

        for i, agent in enumerate(sim.vans):
            color = VAN_COLORS[i % len(VAN_COLORS)]
            if len(agent.path) >= 2:
                xs = [nodes[n].x for n in agent.path]
                ys = [nodes[n].y for n in agent.path]
                ax.plot(xs, ys, color=color, linewidth=1.6, alpha=0.8, zorder=2)
            x, y = sim.van_position(agent)
            ax.scatter([x], [y], marker="s", s=90, color=color, edgecolor="black", zorder=5)
            capacity = scen.vans[i].capacity
            ax.annotate(f"{agent.load}/{capacity}", (x, y), fontsize=7,
                        textcoords="offset points", xytext=(5, -10), zorder=6)

        last_log = sim.log[-1] if sim.log else ""
        ax.set_title(f"{_clock(sim.t)}   {bench} / {algo}   "
                     f"replans: {len(sim.replans)}\n{last_log[:70]}", fontsize=10)

    def update(_frame: int):
        try_extra_block()
        sim.step(dt)
        draw()

    draw()
    animation = FuncAnimation(fig, update, frames=frames, interval=1000 / fps, repeat=False)
    animation.save(str(out_path), writer=writer, dpi=90)
    plt.close(fig)

    return {
        "out": str(out_path),
        "frames": frames,
        "fps": fps,
        "seconds": seconds,
        "night_minutes": night_minutes,
        "replans": len(sim.replans),
        "balanced": sim.result().balanced,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", default="hard", choices=("easy", "medium", "hard"))
    parser.add_argument("--algo", default="GA", choices=("greedy", "SA", "GA"))
    parser.add_argument("--out", default=str(ROOT / "results" / "demo.gif"))
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--seconds", type=int, default=24)
    parser.add_argument("--extra-block-at", type=float, default=None)
    args = parser.parse_args()

    info = render(args.bench, args.algo, args.out, args.fps, args.seconds, args.extra_block_at)
    for key, value in info.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
