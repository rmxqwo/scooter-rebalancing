import importlib.util
from pathlib import Path
import time

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/demo_scenario.py"
SPEC = importlib.util.spec_from_file_location("demo_scenario", SCRIPT)
scenario = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scenario)


@pytest.fixture
def rehearsal(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    start = time.perf_counter()
    result = scenario.run_scenario(tmp_path)
    assert time.perf_counter() - start < 90
    return result


def test_headless_rehearsal_replans_and_finishes_balanced(rehearsal):
    steps = rehearsal["steps"]
    assert len(steps) == 6
    for name, step in steps.items():
        image = Path(step["screenshot"])
        assert image.name == f"{name}.png"
        assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        assert step["makespan_min"] >= 0
    assert steps["step1_start"]["algo"] == "GA"
    assert steps["step1_start"]["t_min"] == 0
    assert 25 <= steps["step2_before_block"]["t_min"] <= 30
    block = rehearsal["manual_block"]
    assert block["replans_added"] >= 1
    assert block["old_path"] != block["new_path"]
    assert steps["step3_blocked"]["highlights"] >= 1
    assert steps["step3_blocked"]["replans"] > steps["step2_before_block"]["replans"]
    assert steps["step4_after_replan"]["t_min"] == pytest.approx(block["t_min"] + 6.0)
    assert steps["step5_greedy"]["algo"] == "Greedy"
    assert steps["step5_greedy"]["t_min"] == 0
    assert steps["step6_finished"]["done"]
    assert steps["step6_finished"]["balanced"]
    assert rehearsal["greedy_result"]["all_done"]
    assert rehearsal["greedy_result"]["balanced"]


def test_rehearsal_can_repeat_in_the_same_directory(rehearsal):
    out = Path(rehearsal["steps"]["step1_start"]["screenshot"]).parent
    again = scenario.run_scenario(out)
    assert again["manual_block"] == rehearsal["manual_block"]
    for name, step in rehearsal["steps"].items():
        for key in ("algo", "t_min", "makespan_min", "replans", "balanced", "done"):
            assert again["steps"][name][key] == step[key]
    assert len(list(out.glob("step*.png"))) == 6


def test_output_path_must_be_a_directory(tmp_path):
    destination = tmp_path / "occupied"
    destination.write_text("keep this file", encoding="utf-8")
    with pytest.raises(FileExistsError):
        scenario.run_scenario(destination)
    assert destination.read_text(encoding="utf-8") == "keep this file"
