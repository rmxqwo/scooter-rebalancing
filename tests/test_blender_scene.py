"""Tests for blender/scene_plan.py (task 021, Bonus 3D part 1)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "blender"))

from export_sim import export  # noqa: E402
from scene_plan import HEIGHT_PER_SCOOTER_M, load_sim, plan_scene  # noqa: E402


def _sim(tmp_path: Path, bench: str, name: str) -> dict:
    out = tmp_path / f"{name}.json"
    export(bench, "Greedy", str(out), dt=0.5)
    return load_sim(out)


def test_frame_count_and_clock(tmp_path):
    sim = _sim(tmp_path, "easy", "easy")
    plan = plan_scene(sim, seconds=4, fps=6)

    assert len(plan["frames"]) == 4 * 6
    assert plan["frames"][0]["clock"].startswith("22:")
    assert plan["frames"][-1]["clock"] > plan["frames"][0]["clock"]


def test_van_positions_stay_inside_the_city(tmp_path):
    sim = _sim(tmp_path, "easy", "easy")
    plan = plan_scene(sim, seconds=4, fps=6)

    xs = [node["x"] * 1000 for node in sim["nodes"]]
    ys = [node["y"] * 1000 for node in sim["nodes"]]
    for frame in plan["frames"]:
        for van in frame["vans"]:
            x, y = van["position"][:2]
            assert min(xs) - 1.0 <= x <= max(xs) + 1.0
            assert min(ys) - 1.0 <= y <= max(ys) + 1.0


def test_last_frame_zone_heights_match_targets(tmp_path):
    sim = _sim(tmp_path, "easy", "easy")
    plan = plan_scene(sim, seconds=4, fps=6)

    last = plan["frames"][-1]["zone_heights"]
    for zone in sim["zones"]:
        assert last[str(zone["node"])] == zone["target"] * HEIGHT_PER_SCOOTER_M


def test_blocked_road_turns_red_after_the_event(tmp_path):
    sim = _sim(tmp_path, "hard", "hard")
    plan = plan_scene(sim, seconds=24, fps=12)

    event = sim["events"][0]
    key = sorted([event["u"], event["v"]])
    before = [f for f in plan["frames"] if f["t"] < event["t"]][-1]
    after = [f for f in plan["frames"] if f["t"] >= event["t"]][0]

    assert key not in before["blocked"]
    assert key in after["blocked"]


def test_plan_does_not_import_bpy():
    assert "bpy" not in sys.modules
    text = Path(ROOT / "blender" / "scene_plan.py").read_text(encoding="utf-8")
    assert "import bpy" not in text
