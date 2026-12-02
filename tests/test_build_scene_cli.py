"""CLI-level tests for blender/build_scene.py (no Blender needed)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

import build_scene  # noqa: E402


def test_imports_without_bpy():
    assert "bpy" not in sys.modules


def test_defaults():
    args = build_scene.parse_args(["--input", "a.json", "--out", "b.mp4"])
    assert (args.input, args.out) == ("a.json", "b.mp4")
    assert (args.seconds, args.fps, args.seed) == (24, 24, 0)
    assert args.preview is False and args.still is None


def test_blender_separator_is_ignored():
    argv = ["blender", "-b", "-P", "x.py", "--", "--input", "a.json", "--out", "b.mp4",
            "--preview", "--still", "s.png", "--seconds", "10"]
    args = build_scene.parse_args(argv)
    assert args.input == "a.json" and args.preview and args.still == "s.png"
    assert args.seconds == 10


def test_help_exits_zero():
    try:
        build_scene.parse_args(["--", "--help"])
    except SystemExit as exc:
        assert exc.code == 0
    else:  # pragma: no cover
        raise AssertionError("expected SystemExit")


def test_smoothing_unwraps_angle_jump():
    import math
    out = build_scene.smooth_headings([3.0, -3.0, -3.0, -3.0], rate=1.0)
    assert max(abs(a - b) for a, b in zip(out, out[1:])) < math.pi


def test_intervals():
    assert build_scene.intervals([0, 1, 1, 0, 1]) == [(1, 3), (4, 5)]


def _layout_and_sim(seconds=24, fps=12):
    from city_layout import build_layout
    from scene_plan import load_sim
    sim = load_sim(ROOT / "web" / "data" / "hard_ga.json")
    return build_layout(sim, seconds=seconds, fps=fps), sim


def test_camera_plan_shots_and_trucks():
    layout, sim = _layout_and_sim()
    count = layout["meta"]["frames"]
    plan = build_scene.camera_plan(layout, sim, count, layout["meta"]["fps"])
    assert len(plan["position"]) == len(plan["target"]) == len(plan["shot"]) == count
    # truck A is the van that got the first road block
    assert layout["trucks"][plan["truck_a"]]["id"] == sim["replans"][0]["van"]
    assert plan["truck_b"] != plan["truck_a"]
    fps = layout["meta"]["fps"]
    assert plan["shot"][int(1 * fps)] == "WIDE VIEW" and plan["shot"][int(23 * fps)] == "WIDE VIEW"
    assert plan["shot"][int(8 * fps)].startswith("FOLLOWING TRUCK")
    centre = layout["camera"]["centre"]
    wide = math.dist(plan["position"][int(1 * fps)], centre[:2] + [0.0])
    chase = math.dist(plan["position"][int(8 * fps)], plan["target"][int(8 * fps)])
    assert chase < wide / 3
    # the chase camera stays near the followed truck and above the ground, tilted 35-45 degrees
    i = int(8 * fps)
    tx, ty = layout["trucks"][plan["truck_a"]]["position"][i][:2]
    assert math.dist(plan["target"][i][:2], (tx, ty)) < 0.5 * build_scene.CHASE_DIST
    px, py, pz = plan["position"][i]
    tilt = math.degrees(math.atan2(pz - plan["target"][i][2], math.hypot(px - plan["target"][i][0],
                                                                         py - plan["target"][i][1])))
    assert 30 <= tilt <= 50
    # smooth: shot changes glide, no teleporting between frames
    steps = [math.dist(a, b) for a, b in zip(plan["position"], plan["position"][1:])]
    assert max(steps) < 100


def test_camera_plan_without_replans_picks_busiest_truck():
    layout, sim = _layout_and_sim()
    sim = {**sim, "replans": []}
    a, _ = build_scene.pick_trucks(layout, sim, layout["meta"]["frames"], layout["meta"]["fps"])
    assert len(layout["trucks"][a]["hops"]) == max(len(t["hops"]) for t in layout["trucks"])


def test_wide_shot_trucks_are_long_enough():
    # horizontal px per unit at the wide shot, from the frame width in units
    px_per_unit = build_scene.FULL["width"] / build_scene.WIDE_WIDTH
    truck_len_units = 1.35 * build_scene.TRUCK_SCALE
    assert truck_len_units * px_per_unit * math.sin(math.radians(build_scene.TILT_DEG)) >= 25


def test_final_stats_and_overlay_text():
    layout, _ = _layout_and_sim(seconds=6)
    metrics = {"benchmarks": {"hard": {"GA": {"makespan_min": 86.2349, "total_distance_km": 171.5256}}}}
    final = build_scene.final_stats(layout, metrics)
    assert final["distance_km"] == 171.5256 and final["makespan_min"] == 86.2349
    fallback = build_scene.final_stats(layout, None)
    assert fallback["distance_km"] == layout["overlay"][-1]["distance_km"]
    count, fps = layout["meta"]["frames"], layout["meta"]["fps"]
    rows = layout["overlay"]
    early = build_scene.overlay_lines(rows[10], final, 10, count, fps)
    assert "so far" in early and "Makespan" not in early and "171" not in early
    late = build_scene.overlay_lines(rows[-1], final, count - 1, count, fps)
    assert late.startswith("FINAL") and "171.5 km" in late and "86.2 min" in late
    assert "so far" not in late
    # the final caption appears only in the last FINAL_SECONDS
    first_final = next(i for i in range(count)
                       if build_scene.overlay_lines(rows[i], final, i, count, fps).startswith("FINAL"))
    assert count - first_final == int(build_scene.FINAL_SECONDS * fps)


def test_lowpass_and_smoothstep():
    assert build_scene.smoothstep(-1) == 0 and build_scene.smoothstep(2) == 1
    out = build_scene.lowpass([[0.0]] + [[10.0]] * 30, 0.2, 24)
    assert out[0] == [0.0] and 0 < out[3][0] < out[10][0] < 10
