import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_slides.py"
OUTLINE = ROOT / "docs" / "presentation_outline.md"
SPEC = importlib.util.spec_from_file_location("make_slides", SCRIPT)
slides = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(slides)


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
