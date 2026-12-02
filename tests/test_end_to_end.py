"""End-to-end smoke tests (task 038): every user-facing command runs as a subprocess.

Each test launches the real command exactly as a user would:
``subprocess.run([sys.executable, ...])`` with ``PYTHONPATH=src``,
``SDL_VIDEODRIVER=dummy`` (pygame), ``MPLBACKEND=Agg`` (matplotlib),
the smallest arguments (easy benchmark, fast flags, tiny fps/seconds)
and every output redirected into ``tmp_path`` so the repo's ``results/``
is never touched. Assertions: exit code 0 plus the expected artefact or
a key metric on stdout.
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EASY = str(ROOT / "benchmarks" / "easy.json")
PY = sys.executable


def base_env() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["SDL_VIDEODRIVER"] = "dummy"
    env["SDL_AUDIODRIVER"] = "dummy"
    env["MPLBACKEND"] = "Agg"
    return env


def run(args, cwd=ROOT, timeout=170):
    return subprocess.run(
        [PY, *args], cwd=cwd, env=base_env(),
        capture_output=True, text=True, timeout=timeout,
    )


# ---------------------------------------------------------------------------
# python -m rebalance solve | check | simulate — one chained flow
# ---------------------------------------------------------------------------

def test_cli_solve_check_simulate_chain(tmp_path):
    plan = tmp_path / "plan.json"

    solved = run(["-m", "rebalance", "solve", EASY, "--algo", "ga",
                  "--out", str(plan)])
    assert solved.returncode == 0, solved.stderr
    assert "valid=True" in solved.stdout
    data = json.loads(plan.read_text(encoding="utf-8"))
    assert data["valid"] is True and data["plan"]
    assert data["metrics"]["makespan_min"] > 0

    checked = run(["-m", "rebalance", "check", EASY, str(plan)])
    assert checked.returncode == 0, checked.stderr
    assert "total_distance_km=" in checked.stdout

    simulated = run(["-m", "rebalance", "simulate", EASY, str(plan),
                     "--reoptimize"])
    assert simulated.returncode == 0, simulated.stderr
    assert "replans=" in simulated.stdout and "balanced=True" in simulated.stdout


# ---------------------------------------------------------------------------
# scripts/
# ---------------------------------------------------------------------------

def test_validate_benchmark(tmp_path):
    result = run(["scripts/validate_benchmark.py", EASY])
    assert result.returncode == 0, result.stdout + result.stderr
    assert "OK" in result.stdout


def test_run_benchmarks_redirects_all_outputs(tmp_path):
    official_metrics = ROOT / "results" / "metrics.json"
    before = hashlib.sha256(official_metrics.read_bytes()).digest()

    result = run(["scripts/run_benchmarks.py", "--fast", "--no-plots",
                  "--out-dir", str(tmp_path)])

    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "metrics.json").is_file()
    assert (tmp_path / "summary.md").is_file()
    assert hashlib.sha256(official_metrics.read_bytes()).digest() == before


def test_pathfinding_report(tmp_path):
    result = run(["scripts/pathfinding_report.py",
                  "--out-dir", str(tmp_path), "--pairs", "20"])
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "pathfinding_report.md").exists()
    assert (tmp_path / "astar_vs_dijkstra.png").exists()
    assert "easy:" in result.stdout


def test_render_video(tmp_path):
    out = tmp_path / "demo.gif"
    result = run(["scripts/render_video.py", "--bench", "easy",
                  "--algo", "greedy", "--out", str(out),
                  "--fps", "4", "--seconds", "3"])
    assert result.returncode == 0, result.stderr
    assert out.exists() and out.stat().st_size > 10_000


def test_export_sim(tmp_path):
    out = tmp_path / "sim.json"
    result = run(["scripts/export_sim.py", "--bench", "easy",
                  "--algo", "GA", "--out", str(out)])
    assert result.returncode == 0, result.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data["frames"]) > 1 and "vans" in data["frames"][0]


def test_compare_variants(tmp_path):
    result = run(["scripts/compare_variants.py", "--fast",
                  "--out-dir", str(tmp_path)])
    assert result.returncode == 0, result.stderr
    report = (tmp_path / "variants.md").read_text(encoding="utf-8")
    assert "| Benchmark | Algorithm | Makespan (min) |" in report


def test_contrib_report(tmp_path):
    out = tmp_path / "contributions.md"
    result = run(["scripts/contrib_report.py", "--repo", str(ROOT),
                  "--out", str(out)])
    assert result.returncode == 0, result.stderr
    assert out.exists() and out.stat().st_size > 0


def test_make_slides(tmp_path):
    out = tmp_path / "slides.md"
    result = run(["scripts/make_slides.py",
                  "--metrics", str(ROOT / "results" / "metrics.json"),
                  "--out", str(out)])
    assert result.returncode == 0, result.stderr
    slides = out.read_text(encoding="utf-8")
    assert slides.startswith("---\nmarp: true\n---\n")


def test_demo_headless(tmp_path):
    screenshot = tmp_path / "demo.png"
    result = run(["scripts/demo.py", "--bench", "easy", "--algo", "Greedy",
                  "--headless", "--frames", "30",
                  "--screenshot", str(screenshot)])
    assert result.returncode == 0, result.stderr
    assert screenshot.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_demo_scenario(tmp_path):
    out_dir = tmp_path / "demo_scenario"
    result = run(["scripts/demo_scenario.py", "--headless",
                  "--out-dir", str(out_dir)])
    assert result.returncode == 0, result.stderr
    # pygame prints its banner to stdout before the script's JSON payload.
    payload = json.loads(result.stdout[result.stdout.index("{"):])
    assert payload["bench"] == "hard" and payload["steps"]["step6_finished"]
    assert (out_dir / "step6_finished.png").exists()


# ---------------------------------------------------------------------------
# examples/ and blender/
# ---------------------------------------------------------------------------

def test_example_solve_greedy_stdlib(tmp_path):
    out = tmp_path / "stdlib_plan.json"
    result = run(["examples/solve_greedy_stdlib.py", EASY, "--out", str(out)])
    assert result.returncode == 0, result.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["plan"]


def test_blender_scene_plan(tmp_path):
    sim = tmp_path / "sim.json"
    exported = run(["scripts/export_sim.py", "--bench", "easy",
                    "--algo", "GA", "--out", str(sim)])
    assert exported.returncode == 0, exported.stderr

    result = run(["blender/scene_plan.py", str(sim),
                  "--seconds", "4", "--fps", "4"])
    assert result.returncode == 0, result.stderr
    assert "frames:" in result.stdout and "roads:" in result.stdout
