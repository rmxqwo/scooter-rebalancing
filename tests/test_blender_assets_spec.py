"""Spec tests for blender/assets.py (task 051); run without Blender."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

import assets  # noqa: E402

HOUSES = {"cottage", "two_storey", "row_houses", "apartments", "office_tower", "mall",
          "university", "station"}
# triangle limits per asset from agent/BLENDER_WORKER.md section 4
LIMITS = {**{h: 400 for h in HOUSES}, "cafe": 300, "tree_pine": 80, "tree_round": 80,
          "depot": 300, "truck": 500, "scooter": 80, "road_segment": 60, "crossing": 60,
          "lane_mark": 60, "barrier": 60, "cone": 60, "zone_pad": 64}


def _brief_palette_hexes() -> set[str]:
    text = (ROOT / "agent" / "BLENDER_WORKER.md").read_text(encoding="utf-8")
    section = text.split("## 3.", 1)[1].split("## 4.", 1)[0]
    return {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", section)}


def test_imports_without_bpy():
    code = ("import sys; sys.modules['bpy'] = None; sys.path.insert(0, sys.argv[1]); "
            "import assets; assert assets.bpy is None; assert assets.ASSET_SPECS")
    res = subprocess.run([sys.executable, "-I", "-c", code, str(ROOT / "blender")],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


def test_palette_matches_brief():
    for key, value in assets.PALETTE.items():
        assert re.fullmatch(r"#[0-9A-F]{6}", value), (key, value)
    assert {v.upper() for v in assets.PALETTE.values()} == _brief_palette_hexes()


def test_eight_house_types_present():
    assert HOUSES <= set(assets.ASSET_SPECS)
    assert set(assets.HOUSES) == HOUSES


def test_all_required_assets_have_specs_and_builders():
    assert set(assets.ASSET_SPECS) == set(LIMITS)
    for name in LIMITS:
        assert callable(getattr(assets, f"make_{name}"))
        assert name in assets.GEOMETRY


@pytest.mark.parametrize("name", sorted(LIMITS))
def test_spec_is_sane(name):
    spec = assets.ASSET_SPECS[name]
    assert 0 < spec["budget"] <= LIMITS[name]
    w, d = spec["footprint"]
    lo, hi = spec["height"]
    assert w > 0 and d > 0 and 0 < lo <= hi
    assert spec["variants"] >= 1
    assert spec["materials"]
    for mat in spec["materials"]:
        assert mat in assets.PALETTE or mat == "van_color", mat


@pytest.mark.parametrize("name", sorted(LIMITS))
def test_geometry_within_budget_and_spec(name):
    spec = assets.ASSET_SPECS[name]
    model = assets.build_model(name, seed=0)
    assert 0 < model.tris() <= spec["budget"]
    lo, hi = model.bounds()
    # origin at ground centre, footprint and height as promised (small tolerance)
    assert lo[2] >= -1e-9
    assert hi[0] - lo[0] <= spec["footprint"][0] + 0.02
    assert hi[1] - lo[1] <= spec["footprint"][1] + 0.02
    assert spec["height"][0] - 0.02 <= hi[2] <= spec["height"][1] + 0.02
    assert abs(lo[0] + hi[0]) < 0.3 * spec["footprint"][0] + 0.05
    # every used material is declared in the spec
    for key in model.materials():
        assert key.startswith("hex:") or key in spec["materials"], key


@pytest.mark.parametrize("name", sorted(LIMITS))
@pytest.mark.parametrize("seed", range(8))
def test_all_seeds_stay_within_budget_and_are_deterministic(name, seed):
    a = assets.build_model(name, seed)
    b = assets.build_model(name, seed)
    assert a.tris() <= assets.ASSET_SPECS[name]["budget"]
    assert [p.mesh.verts for p in a.parts] == [p.mesh.verts for p in b.parts]
    assert [p.mesh.faces for p in a.parts] == [p.mesh.faces for p in b.parts]


def test_seed_changes_houses_but_not_street_kit():
    assert assets.build_model("cottage", 0).parts[0].mesh.face_mat != \
        assets.build_model("cottage", 1).parts[0].mesh.face_mat
    assert assets.build_model("cottage", 0).parts[0].mesh.verts != \
        assets.build_model("cottage", 3).parts[0].mesh.verts
    assert assets.build_model("road_segment", 0).parts[0].mesh.verts == \
        assets.build_model("road_segment", 5).parts[0].mesh.verts


def test_truck_has_cargo_empty_four_wheels_and_custom_colour():
    truck = assets.build_model("truck", 0, color="#112233")
    assert [e[0] for e in truck.empties] == ["cargo"]
    wheels = [p for p in truck.parts[1:] if p.role.startswith("wheel_")]
    assert len(wheels) == 4
    assert all(any(s for s in w.mesh.face_smooth) for w in wheels)
    assert "hex:#112233" in truck.materials()
    # cargo empty sits inside the bed, above the floor
    (_, loc, _), (lo, hi) = truck.empties[0], truck.bounds()
    assert lo[0] < loc[0] < hi[0] and lo[1] < loc[1] < hi[1] and 0 < loc[2] < hi[2]


def test_buildings_are_flat_shaded():
    for name in HOUSES | {"cafe", "depot"}:
        assert not any(assets.build_model(name, 0).parts[0].mesh.face_smooth)


def test_hex_to_rgba_boundaries():
    assert assets.hex_to_rgba("#000000") == (0.0, 0.0, 0.0, 1.0)
    assert assets.hex_to_rgba("#FFFFFF") == pytest.approx((1.0, 1.0, 1.0, 1.0))
