import importlib.util
import json
from pathlib import Path

import pytest

from rebalance.allocation import greedy_allocate
from rebalance.io import load_benchmark
from rebalance.metrics import evaluate
from rebalance.pathfinding import scenario_matrix

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "export_web_data.py"
SPEC = importlib.util.spec_from_file_location("export_web_data", SCRIPT)
web_data = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(web_data)


def test_manifest_and_playback_match_easy_plan(tmp_path):
    manifest = web_data.export_all(tmp_path, benches=("easy",), algos=("SA", "Greedy", "GA"))
    assert set(manifest) == {"version", "runs"} and manifest["version"] == 1
    assert manifest == json.loads((tmp_path / "index.json").read_text())
    assert [run["algo"] for run in manifest["runs"]] == ["GA", "Greedy", "SA"]
    scenario = load_benchmark(ROOT / "benchmarks" / "easy.json")
    matrix = scenario_matrix(scenario)

    for run in manifest["runs"]:
        assert set(run) == {"id", "bench", "algo", "file", "makespan_min", "total_distance_km"}
        timeline = json.loads((tmp_path / run["file"]).read_text())
        assert timeline["meta"]["bench"] == run["bench"] == "easy"
        assert timeline["meta"]["algo"] == run["algo"]
        assert timeline["frames"][-1]["t"] == timeline["meta"]["sim_makespan_min"]
        if run["algo"] == "Greedy":
            routes = greedy_allocate(scenario, matrix)
        else:
            routes = web_data.export_sim.OPTIMIZERS[run["algo"]](scenario, matrix, seed=0).routes
        expected = evaluate(scenario, routes, matrix)
        assert run["makespan_min"] == pytest.approx(expected.makespan_min, abs=0.01)
        assert run["total_distance_km"] == pytest.approx(expected.total_distance_km, abs=0.01)
        for frame in timeline["frames"]:
            assert frame["t"] == round(frame["t"], 2)
            assert all(van["x"] == round(van["x"], 3) and van["y"] == round(van["y"], 3)
                       for van in frame["vans"])


def test_hard_replay_and_manifest_are_byte_reproducible(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    for directory in (first, second):
        manifest = web_data.export_all(directory, benches=("hard",), algos=("Greedy",))
        assert manifest["runs"][0]["file"] == "hard_greedy.json"
    files = ("index.json", "hard_greedy.json")
    assert all((first / name).read_bytes() == (second / name).read_bytes() for name in files)
    assert sum((first / name).stat().st_size for name in files) < 15_000_000
    timeline = json.loads((first / "hard_greedy.json").read_text())
    assert timeline["replans"]
    assert all("ms" not in replan for replan in timeline["replans"])
    assert timeline["meta"]["sim_makespan_min"] > manifest["runs"][0]["makespan_min"]
