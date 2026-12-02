"""Tests for the browser 3D view (task 059)."""
from __future__ import annotations

import functools
import http.server
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "web" / "app"
VENDOR = ROOT / "web" / "vendor" / "three"

BUILDERS = ("makeCottage", "makeHouse", "makeRowHouses", "makeApartments",
            "makeOfficeTower", "makeMall", "makeUniversity", "makeStation",
            "makeCafe", "makeTruck", "makeScooter", "makeTree", "makeDepot")


def test_vendor_files_are_local():
    three = VENDOR / "three.module.min.js"
    controls = VENDOR / "OrbitControls.js"

    assert three.is_file() and three.stat().st_size > 100_000
    assert controls.is_file() and controls.stat().st_size > 5_000
    assert (VENDOR / "LICENSE").is_file()

    text = three.read_text(encoding="utf-8", errors="ignore")
    assert "REVISION" in text
    assert "160" in text
    controls_text = controls.read_text(encoding="utf-8", errors="ignore")
    assert "from './three.module.min.js'" in controls_text
    assert "from 'three'" not in controls_text


def test_view3d_exports_the_view_interface():
    js = (APP / "view3d.js").read_text(encoding="utf-8")

    assert "export function mount" in js
    for method in ("load", "setTime", "onRoadClick", "resize", "dispose"):
        assert method in js, f"view3d.js has no {method}"
    assert "OrbitControls" in js
    assert "Raycaster" in js
    assert 'from "../vendor/three/three.module.min.js"' in js
    assert 'from "../vendor/three/OrbitControls.js"' in js
    assert "http://" not in js and "https://" not in js


def test_city3d_builders_and_instancing():
    js = (APP / "city3d.js").read_text(encoding="utf-8")

    for builder in BUILDERS:
        assert f"export function {builder}" in js, f"city3d.js has no {builder}()"
    assert "InstancedMesh" in js
    assert "flatShading" in js
    assert "export function buildCity" in js
    assert "http://" not in js and "https://" not in js


def test_http_server_serves_the_3d_files():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "web"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        for path in ("app/view3d.js", "app/city3d.js", "vendor/three/three.module.min.js"):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/{path}", timeout=10) as response:
                assert response.status == 200
                assert response.read()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_javascript_parses(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")

    for name in ("view3d.js", "city3d.js"):
        copy = tmp_path / f"{Path(name).stem}.mjs"
        copy.write_text((APP / name).read_text(encoding="utf-8"), encoding="utf-8")
        result = subprocess.run([node, "--check", str(copy)], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"{name}: {result.stderr}"


# --------------------------------------------------- readability (task 059b)


def test_city3d_sizes_buildings_by_their_block():
    js = (APP / "city3d.js").read_text(encoding="utf-8")

    # footprint/overlap logic exists and is driven by the road strips
    for name in ("roadStrips", "stripBoxes", "distanceToStrip", "awayFromRoads",
                 "nearestRoadEdge", "bestSlotDirection", "blockFootprint", "placeBuilding",
                 "boxesOverlap", "fitBuilding"):
        assert f"export function {name}" in js, f"city3d.js has no {name}()"
    assert "FOOTPRINT_USE = 0.7" in js, "footprint must use at most 70 % of the free block"
    assert "HEIGHT_TO_FOOTPRINT = 2.5" in js, "tower height must be capped by 2.5x footprint"
    assert "TALL_ZONES" in js
    # an overlap test guards both roads and already-placed buildings
    assert "would sit on a road" in js
    assert "would hide another building" in js


def test_ground_surfaces_are_layered_and_offset():
    js = (APP / "city3d.js").read_text(encoding="utf-8")

    assert "POLYGON_OFFSET" in js
    assert "polygonOffset: true" in js
    assert "polygonOffsetFactor" in js
    assert "GROUND_LEVELS" in js
    for level in ("ground", "pavement", "road", "lane", "pad", "ring"):
        assert level in js, f"GROUND_LEVELS has no {level}"
    # roads, lane marks and pads all go through the offset ground material
    assert js.count("groundMaterial(") >= 4


def test_trucks_pads_and_paths_are_readable():
    js = (APP / "city3d.js").read_text(encoding="utf-8")

    assert "export function makeTruckMarker" in js, "trucks need a ground marker"
    assert "export function makePathLine" in js, "each van needs a remaining-path line"
    assert "export function makeLabelSprite" in js and "export function setLabelText" in js
    assert "Math.min(15" in js, "a pad shows at most 15 scooters"
    assert "truckScale" in js, "truck scale must be derived from the block size"
    assert "userData.pathLine" in js


def test_view3d_follow_camera_uses_heading_and_occlusion():
    js = (APP / "view3d.js").read_text(encoding="utf-8")

    assert "userData.heading" in js, "follow camera needs the truck heading"
    assert "FOLLOW_BACK" in js and "FOLLOW_UP" in js
    assert "FOLLOW_LERP = 0.08" in js, "follow camera must be damped (lerp 0.08)"
    assert "camera.position.lerp" in js
    assert "intersectObject(city.buildings" in js, "buildings blocking the view must be tested"
    assert "camera.lookAt" in js, "the follow camera always looks at the truck"
    assert "OVERVIEW_TILT" in js and "Math.PI / 4" in js, "overview is a 45° view"
    assert "updatePath" in js and "setLabelText" in js


def test_block_math_on_node(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")

    source = (APP / "city3d.js").read_text(encoding="utf-8")
    stub = source.replace(
        'import * as THREE from "../vendor/three/three.module.min.js";',
        "const THREE = {};")
    assert "const THREE = {};" in stub
    (tmp_path / "city3d.mjs").write_text(stub, encoding="utf-8")
    (tmp_path / "check.mjs").write_text("""
import { blockFootprint, boxesOverlap, distanceToStrip, awayFromRoads,
         placeBuilding, stripBoxes } from "./city3d.mjs";

const strips = [{ ax: 0, az: 0, bx: 200, bz: 0, width: 10, category: "residential" }];
const boxes = stripBoxes(strips);
const result = {
  edgeDistance: distanceToStrip(0, 40, strips[0]),          // 40 - width/2 = 35
  insideRoad: distanceToStrip(100, 0, strips[0]),           // -5
  cappedFootprint: blockFootprint(0, 40, strips),           // 2*35*0.7 = 49 -> 34
  smallFootprint: Number(blockFootprint(0, 12, strips).toFixed(3)),  // 2*7*0.7 = 9.8
  away: awayFromRoads(0, 40, strips),
  overlapSame: boxesOverlap({ x: 0, z: 0, w: 10, d: 10 }, { x: 0, z: 0, w: 10, d: 10 }),
  overlapFar: boxesOverlap({ x: 0, z: 0, w: 10, d: 10 }, { x: 40, z: 0, w: 10, d: 10 }),
  boxW: boxes[0].w,
  boxD: boxes[0].d,
  slot: placeBuilding(0, 40, strips, []),
  onRoadNode: placeBuilding(100, 0, strips, []),
  blockedSlot: placeBuilding(0, 40, strips, [{ x: 0, z: 81, w: 34, d: 34 }]),
};
process.stdout.write(JSON.stringify(result));
""", encoding="utf-8")

    run = subprocess.run([node, str(tmp_path / "check.mjs")], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr
    data = __import__("json").loads(run.stdout)

    assert data["edgeDistance"] == pytest.approx(35)
    assert data["insideRoad"] == pytest.approx(-5)
    assert data["cappedFootprint"] == pytest.approx(34)          # capped at max
    assert data["smallFootprint"] == pytest.approx(9.8, abs=0.01)
    assert data["away"]["z"] == pytest.approx(1, abs=0.001)      # away from the road
    assert abs(data["away"]["x"]) < 0.001
    assert data["overlapSame"] is True
    assert data["overlapFar"] is False
    assert data["boxW"] == pytest.approx(210)                    # 200 long + width
    assert data["boxD"] == pytest.approx(10)                     # road width only

    slot = data["slot"]
    assert slot is not None, "a zone next to a road must still get a building"
    assert slot["w"] <= 34
    # the chosen slot never lies on a road strip
    assert abs(slot["z"]) > (slot["d"] + 10) / 2

    on_road = data["onRoadNode"]
    assert on_road is not None
    assert abs(on_road["z"]) > (on_road["d"] + 10) / 2, "building placed on the road"
    assert data["blockedSlot"] is None, "a slot that hides a placed building must be refused"
