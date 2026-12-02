"""Generate a Marp presentation from benchmark metrics and the project outline."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = (
    "City & Data",
    "Pathfinding & Replanning",
    "Optimization",
    "Simulation & Demo",
    "Metrics, Integration & Presentation",
)

PROJECT = "Smart Scooter Rebalancing"
SUBTITLE = "Night-time rebalancing of e-scooters with A*, SA and GA"
COURSE = "Introduction to AI hackathon · IU"
DATE = "03.12.2026"
REPO = "[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)"

# result images referenced by the deck; skipped silently when missing
SINGLE_IMAGES = (
    ("routes", "routes_hard.png"),
    ("convergence", "convergence_hard.png"),
    ("astar", "astar_vs_dijkstra.png"),
)
DEMO_IMAGES = ("step3_blocked.png", "step4_after_replan.png")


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


def _collect_images(results_dir: str | Path, base_dir: str | Path) -> dict:
    """Map slide keys to image paths relative to `base_dir` (the docs folder)."""
    results = Path(results_dir)
    base = Path(base_dir).resolve()

    def rel(path: Path) -> str:
        return Path(os.path.relpath(path.resolve(), base)).as_posix()

    images: dict = {}
    for key, name in SINGLE_IMAGES:
        path = results / name
        if path.exists():
            images[key] = rel(path)
    demo = [rel(results / "demo_scenario" / name) for name in DEMO_IMAGES
            if (results / "demo_scenario" / name).exists()]
    if demo:
        images["demo"] = demo
    return images


def _notes(*lines: str) -> str:
    return "<!-- notes\n" + "\n".join(f"- {line}" for line in lines) + "\n-->"


def _results_slides(metrics: dict, images: dict) -> list[str]:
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
    if "astar" in images:
        search += ["", f"![A* expands fewer nodes]({images['astar']})"]
    return ["\n".join(slide) for slide in (results, improvements, search)]


def build_slides(metrics: dict, outline_path: str | Path, team: dict | None = None,
                 results_dir: str | Path | None = None,
                 base_dir: str | Path | None = None) -> str:
    """Build Markdown slides. Team names are keyed by role number (1–5)."""
    pros_cons, future_work = _outline_drafts(outline_path)
    team = team or {}
    results_dir = Path(results_dir) if results_dir is not None else ROOT / "results"
    base_dir = Path(base_dir) if base_dir is not None else ROOT / "docs"
    images = _collect_images(results_dir, base_dir)

    names = [team.get(number) or team.get(str(number)) for number in range(1, len(ROLES) + 1)]
    team_line = " · ".join(name for name in names if name) if any(names) else "_TBD_"
    roles = [
        f"- **Role {number} · {role}** — {team.get(number) or team.get(str(number)) or '_TBD_'}"
        for number, role in enumerate(ROLES, 1)
    ]

    model_image = f"\n\n![Routes on the hard benchmark]({images['routes']})" \
        if "routes" in images else ""
    algo_image = f"\n\n![SA and GA convergence on the hard benchmark]({images['convergence']})" \
        if "convergence" in images else ""
    demo_images = "".join(f"\n![Demo]({path})" for path in images.get("demo", []))

    slides = [
        "\n\n".join([
            f"# {PROJECT}",
            f"**{SUBTITLE}**",
            f"{COURSE} · {DATE}",
            f"**Team:** {team_line}",
            REPO,
            _notes("Greet the examiners and introduce the team by role.",
                   "One sentence: we rebalance e-scooters overnight between slots."),
        ]),
        "## Problem & model\n\n"
        "- Move scooters from surplus to deficit zones during the 22:00–07:00 shift.\n"
        "- City = weighted road graph with traffic multipliers per time slot.\n"
        "- Vans start empty at the depot and carry up to 10 scooters."
        + model_image + "\n\n" + _notes(
            "100-node city, 4 time slots; the night slot is the main rebalancing window.",
            "Imbalance = current scooters − target per zone and sums to zero.",
            "In the picture green zones are surplus, red zones are deficit."),
        "\n".join(["## Responsibilities", "", *roles]),
        "## Algorithms\n\n"
        "- Dijkstra and A* find fastest routes; A* uses a straight-line lower bound.\n"
        "- Greedy gives a feasible baseline; SA and GA improve the stop sequences.\n"
        "- The simulator replans affected van routes when a road closes."
        + algo_image + "\n\n" + _notes(
            "Heuristic: straight-line distance / max road speed — admissible, so A* stays optimal.",
            "A* expands 38–44% fewer nodes than Dijkstra at identical route cost.",
            "SA: moves + cooling; GA: chromosome + decoder + ordered crossover."),
        *_results_slides(metrics, images),
        "## Live demo\n\n"
        "- Run: `python scripts/demo.py --bench hard --algo GA`\n"
        "- Click a road on a van's route — the replan shows up in the log.\n"
        "- Switch Greedy / SA / GA to compare the plans." + demo_images
        + "\n\n" + _notes(
            "Backup if the laptop fails: results/demo.gif and the step screenshots.",
            "Block one road on a van's route and point at the replanned path."),
        f"## Pros & Cons\n\n{pros_cons}",
        f"## Future Work\n\n{future_work}",
        "## Repository\n\n"
        f"{REPO}\n\n" + _notes("The repository is private until the deadline, then public."),
        "## Other teams' work\n\n_TBD_",
    ]
    return "---\nmarp: true\n---\n\n" + "\n\n---\n\n".join(slides) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=ROOT / "results" / "metrics.json")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "slides.md")
    parser.add_argument("--team", type=Path, default=None,
                        help="optional team.json with role-number keys")
    args = parser.parse_args()
    metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
    team = json.loads(args.team.read_text(encoding="utf-8")) if args.team else None
    markdown = build_slides(metrics, ROOT / "docs" / "presentation_outline.md", team=team)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()
