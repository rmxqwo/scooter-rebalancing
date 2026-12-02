import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_slides.py"
OUTLINE = ROOT / "docs" / "presentation_outline.md"
SPEC = importlib.util.spec_from_file_location("make_slides", SCRIPT)
slides = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(slides)

SUBTITLE = "Night-time rebalancing of e-scooters with A*, SA and GA"
REPO_LINK = "[rmxqwo/scooter-rebalancing](https://github.com/rmxqwo/scooter-rebalancing)"


@pytest.fixture
def metrics():
    return {
        "benchmarks": {
            "easy": {
                "Greedy": {"makespan_min": 100, "total_distance_km": 50},
                "GA": {"makespan_min": 80, "total_distance_km": 55},
            }
        },
        "best": {"easy": "GA"},
        "astar_vs_dijkstra": {
            "easy": {"dijkstra_expanded_avg": 15, "astar_expanded_avg": 9,
                     "dijkstra_ms_avg": 1.25, "astar_ms_avg": 0.75}
        },
    }


@pytest.fixture
def results_dir(tmp_path):
    """Fake results folder with every image the deck can reference."""
    folder = tmp_path / "results"
    (folder / "demo_scenario").mkdir(parents=True)
    for name in ("routes_hard.png", "convergence_hard.png", "astar_vs_dijkstra.png"):
        plt.figure(figsize=(1, 1))
        plt.plot([0, 1], [0, 1])
        plt.savefig(folder / name, dpi=40)
        plt.close()
    for name in ("step3_blocked.png", "step4_after_replan.png"):
        plt.figure(figsize=(1, 1))
        plt.plot([1, 0], [0, 1])
        plt.savefig(folder / "demo_scenario" / name, dpi=40)
        plt.close()
    return folder


def test_build_slides_uses_results_and_outline(metrics):
    markdown = slides.build_slides(metrics, OUTLINE)
    assert markdown.startswith("---\nmarp: true\n---\n")
    sections = markdown.split("\n\n---\n\n")
    assert len(sections) >= 10
    assert "| easy | **GA** | 80.0 | 55.0 |" in markdown
    assert "| easy | GA | -20% | +10% |" in markdown
    assert "| easy | 15.0 | 9.0 | 1.250 | 0.750 |" in markdown
    assert markdown.count("**Role ") == 5
    assert "_TBD_" in markdown
    pros_cons = next(section for section in sections if section.startswith("## Pros & Cons"))
    assert "**Pros**" in pros_cons and "**Cons**" in pros_cons
    assert "Only course algorithms" in pros_cons


def test_team_names_and_zero_baseline(metrics):
    metrics["benchmarks"]["easy"]["Greedy"]["total_distance_km"] = 0
    markdown = slides.build_slides(metrics, OUTLINE, team={1: "Ari", "2": "Lina"})
    assert "**Role 1 · City & Data** — Ari" in markdown
    assert "**Role 2 · Pathfinding & Replanning** — Lina" in markdown
    assert "| easy | GA | -20% | — |" in markdown


def test_title_slide_has_subtitle_course_team_and_repo(metrics):
    body = slides.build_slides(metrics, OUTLINE)
    assert body.startswith("---\nmarp: true\n---\n")
    markdown = body[len("---\nmarp: true\n---\n"):].strip().split("\n\n---\n\n")[0]
    assert markdown.startswith("# Smart Scooter Rebalancing")
    assert SUBTITLE in markdown
    assert "03.12.2026" in markdown
    assert "**Team:** _TBD_" in markdown
    assert REPO_LINK in markdown

    team_markdown = slides.build_slides(metrics, OUTLINE, team={"1": "Ari", "2": "Lina"})
    team_title = team_markdown.split("\n\n---\n\n")[0]
    assert "**Team:** Ari · Lina" in team_title
    assert "_TBD_" not in team_title


def test_deck_references_existing_images_and_skips_missing(metrics, tmp_path):
    """Images are embedded relative to docs/; a missing file is skipped silently."""
    folder = tmp_path / "results"
    folder.mkdir()
    plt.figure(figsize=(1, 1))
    plt.plot([0, 1], [0, 1])
    plt.savefig(folder / "routes_hard.png", dpi=40)
    plt.close()

    markdown = slides.build_slides(metrics, OUTLINE, results_dir=folder)
    assert "![Routes on the hard benchmark](../" in markdown or \
        "routes_hard.png" in markdown
    assert "routes_hard.png" in markdown
    # missing files never appear
    assert "convergence_hard.png" not in markdown
    assert "astar_vs_dijkstra.png" not in markdown
    assert "step3_blocked.png" not in markdown


def test_all_images_when_results_complete(metrics, results_dir):
    markdown = slides.build_slides(metrics, OUTLINE, results_dir=results_dir)
    assert "routes_hard.png" in markdown
    assert "convergence_hard.png" in markdown
    assert "astar_vs_dijkstra.png" in markdown
    assert "step3_blocked.png" in markdown
    assert "step4_after_replan.png" in markdown
    # two demo screenshots on the demo slide
    demo = next(section for section in markdown.split("\n\n---\n\n")
                if section.startswith("## Live demo"))
    assert "step3_blocked.png" in demo and "step4_after_replan.png" in demo
    # paths are relative to docs/
    assert "../" in markdown
    # at most ~6 authored bullets per slide
    model = next(section for section in markdown.split("\n\n---\n\n")
                 if section.startswith("## Problem & model"))
    assert sum(1 for line in model.splitlines() if line.startswith("- ")) <= 6


def test_speaker_notes_are_present_and_explained(metrics, results_dir):
    markdown = slides.build_slides(metrics, OUTLINE, results_dir=results_dir)
    assert markdown.count("<!-- notes") >= 4
    assert "-->" in markdown


def test_cli_writes_markdown(metrics, tmp_path):
    metrics_file = tmp_path / "metrics.json"
    metrics_file.write_text(json.dumps(metrics))
    destination = tmp_path / "deck" / "slides.md"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--metrics", str(metrics_file), "--out", str(destination)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert destination.read_text() == slides.build_slides(metrics, OUTLINE)


def test_cli_with_team_file(metrics, tmp_path):
    metrics_file = tmp_path / "metrics.json"
    metrics_file.write_text(json.dumps(metrics))
    team_file = tmp_path / "team.json"
    team_file.write_text(json.dumps({"1": "Ari", "2": "Lina", "3": "Sam",
                                     "4": "Kim", "5": "Ada"}))
    destination = tmp_path / "deck" / "slides.md"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--metrics", str(metrics_file),
         "--team", str(team_file), "--out", str(destination)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    markdown = destination.read_text()
    assert "**Role 5 · Metrics, Integration & Presentation** — Ada" in markdown
    assert "**Team:** Ari · Lina · Sam · Kim · Ada" in markdown
