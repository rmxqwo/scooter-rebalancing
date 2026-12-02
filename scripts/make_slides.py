"""Generate a Marp presentation from benchmark metrics and the project outline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = (
    "City & Data",
    "Pathfinding & Replanning",
    "Optimization",
    "Simulation & Demo",
    "Metrics, Integration & Presentation",
)


def _outline_drafts(outline_path: str | Path) -> tuple[str, str]:
    text = Path(outline_path).read_text(encoding="utf-8")
    _, pros, drafts = text.partition("## Draft: Pros & Cons")
    pros_cons, future, future_work = drafts.partition("## Draft: Future Work")
    if not pros or not future or not pros_cons.strip() or not future_work.strip():
        raise ValueError("the presentation outline needs Pros & Cons and Future Work drafts")
    return pros_cons.strip(), future_work.strip()


def _change(baseline: float, best: float) -> str:
    if baseline == 0:
        return "0%" if best == 0 else "—"
    change = (best - baseline) / baseline
    return "0%" if abs(change) < 0.005 else f"{change:+.0%}"


def _results_slides(metrics: dict) -> list[str]:
    results = [
        "## Benchmark results", "",
        "| Benchmark | Algorithm | Makespan (min) | Distance (km) |",
        "| --- | --- | ---: | ---: |",
    ]
    improvements = [
        "## Change from Greedy", "",
        "| Benchmark | Best algorithm | Makespan | Distance |",
        "| --- | --- | ---: | ---: |",
    ]
    for name, algorithms in metrics["benchmarks"].items():
        best = metrics["best"][name]
        for algorithm, plan in algorithms.items():
            label = f"**{algorithm}**" if algorithm == best else algorithm
            results.append(f"| {name} | {label} | {plan['makespan_min']:.1f} | "
                           f"{plan['total_distance_km']:.1f} |")

        baseline, winner = algorithms["Greedy"], algorithms[best]
        makespan = _change(baseline["makespan_min"], winner["makespan_min"])
        distance = _change(baseline["total_distance_km"], winner["total_distance_km"])
        improvements.append(f"| {name} | {best} | {makespan} | {distance} |")

    search = [
        "## A* vs Dijkstra", "",
        "| Benchmark | Dijkstra expanded | A* expanded | Dijkstra (ms) | A* (ms) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, stats in metrics["astar_vs_dijkstra"].items():
        search.append(f"| {name} | {stats['dijkstra_expanded_avg']:.1f} | "
                      f"{stats['astar_expanded_avg']:.1f} | {stats['dijkstra_ms_avg']:.3f} | "
                      f"{stats['astar_ms_avg']:.3f} |")
    return ["\n".join(slide) for slide in (results, improvements, search)]


def build_slides(metrics: dict, outline_path: str | Path, team: dict | None = None) -> str:
    """Build Markdown slides. Team names are keyed by role number (1–5)."""
    pros_cons, future_work = _outline_drafts(outline_path)
    team = team or {}
    roles = [
        f"- **Role {number} · {role}** — {team.get(number) or team.get(str(number)) or '_TBD_'}"
        for number, role in enumerate(ROLES, 1)
    ]
    slides = [
        "# Smart Scooter Rebalancing\n\nIntroduction to AI hackathon",
        "## Problem & model\n\n"
        "- Move scooters from surplus to deficit zones during the 22:00–07:00 shift.\n"
        "- Model the city as a weighted road graph with traffic multipliers by time slot.\n"
        "- Vans start empty at the depot and carry up to 10 scooters.",
        "\n".join(["## Responsibilities", "", *roles]),
        "## Algorithms\n\n"
        "- Dijkstra and A* find fastest routes. A* uses straight-line distance "
        "divided by the maximum road speed as a lower bound.\n"
        "- Greedy allocation produces an initial feasible plan. Simulated annealing "
        "and a genetic algorithm search for better stop sequences.\n"
        "- The simulator replans affected van routes when a road closes.",
        *_results_slides(metrics),
        "## Live demo\n\n"
        "Run: python scripts/demo.py --bench hard --algo GA\n\n"
        "Click a road on a van's route and show the replan in the log. "
        "Switch between Greedy, SA and GA to compare the plans.",
        f"## Pros & Cons\n\n{pros_cons}",
        f"## Future Work\n\n{future_work}",
        "## Repository\n\n"
        "[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)",
        "## Other teams' work\n\n_TBD_",
    ]
    return "---\nmarp: true\n---\n\n" + "\n\n---\n\n".join(slides) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=ROOT / "results" / "metrics.json")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "slides.md")
    args = parser.parse_args()
    metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
    markdown = build_slides(metrics, ROOT / "docs" / "presentation_outline.md")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()
