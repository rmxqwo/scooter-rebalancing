"""Tests for blender/city_layout.py (task 052, pure Python, no bpy)."""
from __future__ import annotations

import math
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

import city_layout as cl  # noqa: E402
from scene_plan import load_sim, plan_scene  # noqa: E402

SECONDS, FPS = 8, 12
NAMES = ["easy_greedy", "hard_ga"]


@pytest.fixture(scope="module", params=NAMES)
def case(request):
    sim = load_sim(ROOT / "web" / "data" / f"{request.param}.json")
    return sim, plan_scene(sim, SECONDS, FPS), cl.build_layout(sim, SECONDS, FPS)


def test_no_bpy_import():
    assert "bpy" not in sys.modules


def test_road_widths_and_lane_marks(case):
    sim, _, layout = case
    assert len(layout["roads"]) == len(sim["edges"])
    for road in layout["roads"]:
        assert road["width"] == cl.ROAD_WIDTH[road["category"]]
        assert road["draw_width"] == pytest.approx(road["width"] * cl.ROAD_SCALE)
        lead = road["draw_width"] / 2 + 1.0
        assert bool(road["lane_marks"]) == (road["category"] == "arterial"
                                            and road["length"] >= 2 * lead + cl.LANE_DASH)


def test_buildings_clear_of_roads_and_each_other(case):
    _, _, layout = case
    items = layout["buildings"] + layout["trees"]
    rects = [(b["position"][0], b["position"][1], b["half_size"], b["half_size"]) for b in items]
    for rect in rects:
        for road in layout["roads"]:
            d = cl.rect_segment_distance(*rect, *road["a"][:2], *road["b"][:2])
            assert d >= road["draw_width"] / 2
    for pad in layout["pads"]:
        rects.append((pad["position"][0], pad["position"][1], *pad["half_size"]))
    depot = layout["depot"]  # sits on its road node on purpose, so only the overlap check applies
    rects.append((*depot["position"][:2], depot["half_size"], depot["half_size"]))
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert not cl.rects_overlap(a, b)


def test_building_rotation_is_quarter_turn(case):
    _, _, layout = case
    for b in layout["buildings"]:
        assert abs(b["rotation"] / (math.pi / 2) - round(b["rotation"] / (math.pi / 2))) < 1e-9


def test_zones_have_mapped_building_and_pad(case):
    sim, _, layout = case
    by_node = {b["zone_node"]: b for b in layout["buildings"] if b["zone_node"] is not None}
    pads = {p["zone_node"]: p for p in layout["pads"]}
    for zone in sim["zones"]:
        assert by_node[zone["node"]]["type"] == cl.ZONE_BUILDING[zone["type"]]
        assert 0 < len(pads[zone["node"]]["slots"]) <= 15
    assert len(pads) == len(sim["zones"])


def test_visible_scooters_match_targets_at_last_frame(case):
    sim, _, layout = case
    for pad in layout["pads"]:
        final = sim["frames"][-1]["zones"][str(pad["zone_node"])]
        assert pad["visible_scooters"][-1] == min(final, 15)
        assert pad["overflow"][-1] == max(0, final - 15)
        assert pad["visible_scooters"][-1] == min(pad["target"], 15)
        assert pad["ring"][-1] == "balanced"


def test_pad_ring_states_follow_counts(case):
    _, _, layout = case
    seen = set()
    for pad in layout["pads"]:
        for count, ring in zip(pad["count"], pad["ring"]):
            expected = "surplus" if count > pad["target"] else "deficit" if count < pad["target"] else "balanced"
            assert ring == expected
            seen.add(ring)
    assert {"surplus", "deficit"} <= seen


def test_truck_cargo_and_headings(case):
    sim, plan, layout = case
    count = SECONDS * FPS
    times = [f["t"] for f in sim["frames"]]
    for track in layout["trucks"]:
        assert len(track["cargo"]) == len(track["heading"]) == len(track["position"]) == count
        assert all(0 <= c <= 10 for c in track["cargo"])
        assert all(math.isfinite(h) for h in track["heading"])
        j = [v["id"] for v in sim["frames"][0]["vans"]].index(track["id"])
        for i in range(0, count, 7):
            t = times[-1] * i / (count - 1)
            k = max(k for k, tk in enumerate(times) if tk <= t + 1e-9)
            assert track["cargo"][i] == sim["frames"][k]["vans"][j]["load"]
        for hop in track["hops"]:
            assert 1 <= abs(hop["n"]) <= 3
            assert track["cargo"][hop["frame"]] != track["cargo"][hop["frame"] - 1]
    assert sum(len(t["hops"]) for t in layout["trucks"]) > 0


def test_heading_kept_when_standing(case):
    _, _, layout = case
    for track in layout["trucks"]:
        pos, head = track["position"], track["heading"]
        for i in range(1, len(pos)):
            if math.dist(pos[i][:2], pos[i - 1][:2]) < 1e-6:
                assert head[i] == head[i - 1]


def test_overlay(case):
    sim, plan, layout = case
    rows = layout["overlay"]
    assert len(rows) == SECONDS * FPS
    assert rows[0]["algo"] == sim["meta"]["algo"] and rows[0]["bench"] == sim["meta"]["bench"]
    assert rows[0]["clock"] == "22:00" and rows[0]["moved"] == 0 and rows[0]["distance_km"] == 0
    assert [r["clock"] for r in rows] == [f["clock"] for f in plan["frames"]]
    moved = [r["moved"] for r in rows]
    dist = [r["distance_km"] for r in rows]
    assert moved == sorted(moved) and dist == sorted(dist)
    assert moved[-1] > 0 and dist[-1] > 0
    assert rows[-1]["makespan_min"] == sim["meta"]["makespan_min"]


def test_layout_has_camera_and_blocked(case):
    sim, plan, layout = case
    assert len(layout["blocked"]) == SECONDS * FPS
    assert layout["camera"]["radius"] == pytest.approx(plan["camera"]["radius"] / 10)
    assert bool(sim["events"]) == any(layout["blocked"])


def test_deterministic_and_seed_changes_layout():
    sim = load_sim(ROOT / "web" / "data" / "hard_ga.json")
    assert cl.building_lots(sim, seed=3) == cl.building_lots(sim, seed=3)
    assert cl.building_lots(sim, seed=3) != cl.building_lots(sim, seed=4)


def test_hard_size_and_speed():
    sim = load_sim(ROOT / "web" / "data" / "hard_ga.json")
    start = time.perf_counter()
    layout = cl.build_layout(sim)
    assert time.perf_counter() - start < 5
    assert len(layout["buildings"]) >= 200
    centre = layout["camera"]["centre"]
    towers = [b for b in layout["buildings"] if b["zone_node"] is None and b["type"] == "office_tower"]
    cottages = [b for b in layout["buildings"] if b["type"] == "cottage"]
    mean = lambda items: sum(math.dist(b["position"][:2], centre[:2]) for b in items) / len(items)  # noqa: E731
    assert mean(towers) < mean(cottages)


def test_cli_prints_counts():
    out = subprocess.run([sys.executable, str(ROOT / "blender" / "city_layout.py"),
                          str(ROOT / "web" / "data" / "easy_greedy.json"), "--seconds", "2", "--fps", "6"],
                         capture_output=True, text=True, check=True).stdout
    assert "buildings:" in out and "frames: 12" in out


def test_stylised_scale_is_shared_with_the_renderer(case):
    _, _, layout = case
    assert layout["scale"] == {"road": cl.ROAD_SCALE, "building": cl.BUILDING_SCALE, "tree": cl.TREE_SCALE,
                               "depot": cl.DEPOT_SCALE, "truck": cl.TRUCK_SCALE, "scooter": cl.SCOOTER_SCALE}
    assert 4 <= cl.BUILDING_SCALE <= 6 and cl.TREE_SCALE >= 4 and cl.DEPOT_SCALE >= 4
    assert cl.TRUCK_SCALE >= 8 and cl.SCOOTER_SCALE >= 8
    from assets import ASSET_SPECS
    for name in ("cottage", "apartments", "mall"):
        assert cl.HALF_SIZE[name] == pytest.approx(max(ASSET_SPECS[name]["footprint"]) / 2
                                                   * cl.BUILDING_SCALE, abs=0.01)


def test_pad_slots_lie_inside_the_pad(case):
    _, _, layout = case
    for pad in layout["pads"]:
        (px, py, _), (hx, hy) = pad["position"], pad["half_size"]
        for sx, sy, _ in pad["slots"]:
            assert abs(sx - px) < hx and abs(sy - py) < hy
        xs = sorted({round(s[0], 6) for s in pad["slots"]})
        assert min(b - a for a, b in zip(xs, xs[1:])) >= cl.PAD_SPACING[0] - 1e-6


def test_blocks_are_dense_and_free_of_bare_pavement():
    sim = load_sim(ROOT / "web" / "data" / "hard_ga.json")
    layout = cl.build_layout(sim, SECONDS, FPS)
    fillers = [b for b in layout["buildings"] if b["zone_node"] is None]
    assert len(fillers) >= 150 and len(layout["trees"]) >= 300
    assert any(b["type"] == "park" for b in fillers)
    # every grid cell inside the city has a building (or tree) within about two cell steps
    xs = [r["a"][0] for r in layout["roads"]]
    ys = [r["a"][1] for r in layout["roads"]]
    items = [b["position"][:2] for b in layout["buildings"]]
    far, total = 0, 0
    for gx in range(int(min(xs)), int(max(xs)), 60):
        for gy in range(int(min(ys)), int(max(ys)), 60):
            total += 1
            far += min(math.dist((gx, gy), p) for p in items) > 2.2 * cl.CELL_STEP
    assert far / total < 0.05
    # buildings are big: at least the cottage footprint at the chosen scale
    assert min(b["half_size"] for b in layout["buildings"]) >= cl.HALF_SIZE["cottage"] - 1e-9


def test_depot_is_reserved():
    sim = load_sim(ROOT / "web" / "data" / "hard_ga.json")
    layout = cl.build_layout(sim, SECONDS, FPS)
    depot = layout["depot"]
    rect = (*depot["position"][:2], depot["half_size"], depot["half_size"])
    assert depot["half_size"] == cl.DEPOT_HALF
    for b in layout["buildings"]:
        assert not cl.rects_overlap(rect, (b["position"][0], b["position"][1], b["half_size"], b["half_size"]))
