"""Web 3D models 3/3 (task 063): glTF library in the browser, fallback, dt-based damping."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
APP = WEB / "app"
VENDOR = WEB / "vendor" / "three"
MODELS = WEB / "models"
NODE = shutil.which("node")


def _manifest():
    return json.loads((MODELS / "index.json").read_text(encoding="utf-8"))


def test_vendored_loader_files_use_relative_imports_only():
    for name in ("GLTFLoader.js", "BufferGeometryUtils.js"):
        text = (VENDOR / name).read_text(encoding="utf-8")
        assert len(text) > 10_000, name
        imports = re.findall(r"^\s*(?:import|export)[^;]*?from\s+['\"]([^'\"]+)['\"]", text, re.M | re.S)
        assert imports, f"{name} imports nothing?"
        for target in imports:
            assert target.startswith("./"), f"{name} imports {target!r}: must be a relative file"
            assert (VENDOR / target).is_file(), f"{name}: {target} is not vendored"
        assert "from 'three'" not in text and 'from "three"' not in text


def test_models3d_reads_manifest_instances_and_recolours_truck():
    js = (APP / "models3d.js").read_text(encoding="utf-8")

    assert "export async function loadModels" in js or "export function loadModels" in js
    assert "index.json" in js
    assert "InstancedMesh" in js
    assert "instancedMesh(" in js and "instance(" in js and "scale(" in js
    assert "scales" in js
    assert "truck_body" in js and "recolor" in js
    assert "http://" not in js and "https://" not in js
    assert 'from "../vendor/three/GLTFLoader.js"' in js


def test_city3d_has_library_and_fallback_paths():
    js = (APP / "city3d.js").read_text(encoding="utf-8")
    view = (APP / "view3d.js").read_text(encoding="utf-8")

    assert "library" in js and "InstancedMesh" in js
    assert "export function makeTruck" in js and "export function makeScooter" in js   # fallback builders
    assert "POLYGON_OFFSET" in js and "placeBuilding" in js
    assert "console.warn" in view and "loadModels" in view and ".catch(" in view
    assert "Loading models" in view
    assert not re.search(r"^import .*models3d", js, re.M), "city3d.js must stay importable without the loader (block-math test)"


def test_every_model_name_used_in_js_exists_in_the_manifest():
    names = set(_manifest()["models"])
    js = (APP / "city3d.js").read_text(encoding="utf-8") + (APP / "view3d.js").read_text(encoding="utf-8")
    used = set(re.findall(r'(?:instance|instancedMesh|has|empty|partBounds|bounds)\(\s*"([a-z_]+)"', js))
    used |= set(re.findall(r'FILLER_(?:HOUSES|TREES)\s*=\s*\[([^\]]*)\]', js) and
                re.findall(r'"([a-z_]+)"', " ".join(re.findall(r'FILLER_(?:HOUSES|TREES)\s*=\s*\[([^\]]*)\]', js))))
    zone_block = re.search(r"const ZONE_ASSET = \{(.*?)\};", js, re.S).group(1)
    used |= set(re.findall(r':\s*"([a-z_]+)"', zone_block)) - {"park"}
    assert {"truck", "scooter", "depot", "zone_pad", "cottage", "tree_pine", "apartments"} <= used
    assert used <= names, f"unknown models: {sorted(used - names)}"


def test_zone_mapping_matches_blender_layout():
    sys_path = str(ROOT / "blender")
    import sys
    sys.path.insert(0, sys_path)
    from city_layout import ZONE_BUILDING  # noqa: E402

    js = (APP / "city3d.js").read_text(encoding="utf-8")
    block = re.search(r"const ZONE_ASSET = \{(.*?)\};", js, re.S).group(1)
    web = dict(re.findall(r'(\w+):\s*"(\w+)"', block))
    assert web == ZONE_BUILDING


# ------------------------------------------------------------------ node runs

pytestmark_node = pytest.mark.skipif(NODE is None, reason="node is not installed")


def _run(tmp_path, body):
    script = tmp_path / "run.mjs"
    script.write_text(f'''
import fs from "node:fs";
import {{ pathToFileURL }} from "node:url";
const APP = {json.dumps(str(APP))};
const MODELS = {json.dumps(str(MODELS) + "/")};
const fakeFetch = async (url) => {{
  const path = MODELS + url.split("/models/")[1];
  if (!fs.existsSync(path)) return {{ ok: false, status: 404 }};
  const bytes = fs.readFileSync(path);
  return {{ ok: true, json: async () => JSON.parse(bytes),
           arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) }};
}};
const models = await import(pathToFileURL(APP + "/models3d.js").href);
const city = await import(pathToFileURL(APP + "/city3d.js").href);
const view = await import(pathToFileURL(APP + "/view3d.js").href);
{body}
''', encoding="utf-8")
    result = subprocess.run([NODE, str(script)], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


TIMELINE = """{
  meta: { seed: 3 },
  nodes: [0, 1, 2, 3].map((id) => ({ id, x: (id % 2) * 2, y: Math.floor(id / 2) * 2 })),
  edges: [{ u: 0, v: 1, category: "arterial" }, { u: 1, v: 3, category: "residential" },
          { u: 3, v: 2, category: "center" }, { u: 2, v: 0, category: "residential" }],
  zones: [{ node: 0, type: "residential", target: 3 }, { node: 3, type: "business", target: 2 }],
  depot: 1,
  frames: [{ t: 0, vans: [{ id: 0, x: 0, y: 0, load: 4 }, { id: 1, x: 2, y: 0, load: 0 }], zones: { 0: 5, 3: 1 } }],
}"""


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_library_loads_all_manifest_models_and_builds_a_city(tmp_path):
    out = _run(tmp_path, f'''
const lib = await models.loadModels("http://x/models/", {{ fetch: fakeFetch }});
const timeline = {TIMELINE};
const built = city.buildCity(timeline, {{ seed: 3, library: lib }});
const [truck, other] = built.trucks;
const colors = [];
truck.traverse((o) => {{ if (o.isMesh && o.material.name === "truck_body") colors.push(o.material.color.getHexString()); }});
const otherColors = [];
other.traverse((o) => {{ if (o.isMesh && o.material.name === "truck_body") otherColors.push(o.material.color.getHexString()); }});
city.setCargoLoad(truck, 7);
const counts = truck.userData.cargo.children.map((m) => m.count);
city.setCargoLoad(truck, 99);
const capped = truck.userData.cargo.children.map((m) => m.count);
const pad = [...built.pads.values()][0];
const changed = city.updatePadScooters(built, pad, 4);
const same = city.updatePadScooters(built, pad, 4);
const instanced = []; built.root.traverse((o) => {{ if (o.isInstancedMesh) instanced.push(o.parent.name); }});
const shared = lib.instance("truck").children.find((c) => c.isMesh).material.color.getHexString();
console.log(JSON.stringify({{
  names: lib.names.length, scales: [lib.scale("truck"), lib.scale("scooter")],
  cargo: lib.empty("truck", "cargo"), colors, otherColors, shared, counts, capped,
  changed, same, instanced, vanColor: truck.userData.color,
  buildings: built.buildings.children.length,
}}));
''')
    manifest = _manifest()
    assert out["names"] == len(manifest["models"]) == 20
    assert out["scales"] == [manifest["scales"]["truck"], manifest["scales"]["scooter"]]
    assert out["cargo"]["y"] == pytest.approx(manifest["models"]["truck"]["empties"]["cargo"][1])
    assert out["colors"] == [manifest["van_colors"][0].lstrip("#").lower()]       # body recoloured
    assert out["otherColors"] == [manifest["van_colors"][1].lstrip("#").lower()]
    # the library's own material keeps the glb colour although the 2nd truck was recoloured after it
    assert out["shared"] != out["otherColors"][0]
    assert out["counts"] == [7, 7] and out["capped"] == [10, 10]                  # up to 10 scooters
    assert out["changed"] is True and out["same"] is False
    assert "scooter_instances" in out["instanced"] and "apartments_instances" in out["instanced"]
    assert out["buildings"] >= 2


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_city_falls_back_to_primitives_without_a_library(tmp_path):
    out = _run(tmp_path, f'''
let failure = null;
try {{ await models.loadModels("http://x/models/", {{ fetch: async () => ({{ ok: false, status: 500 }}) }}); }}
catch (error) {{ failure = String(error.message); }}
const built = city.buildCity({TIMELINE}, {{ seed: 3 }});
city.setCargoLoad(built.trucks[0], 3);
const visible = built.trucks[0].userData.cargo.children.filter((c) => c.visible).length;
console.log(JSON.stringify({{ failure, trucks: built.trucks.length, visible, pool: built.scooterPool }}));
''')
    assert "HTTP 500" in out["failure"]
    assert out["trucks"] == 2 and out["visible"] == 3 and out["pool"] is None


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_damping_depends_on_dt_not_on_frame_count(tmp_path):
    out = _run(tmp_path, '''
import * as THREE from "''' + (VENDOR / "three.module.min.js").as_uri() + '''";
const alpha = (dt) => view.dampingAlpha(dt);
const reach = (fps, seconds) => {
  const camera = new THREE.Vector3(0, 0, 0);
  const target = new THREE.Vector3(30, 0, 0);          // inside the snap distance
  for (let i = 0; i < Math.round(fps * seconds); i += 1) view.dampedStep(camera, target, 1 / fps);
  return camera.x;
};
const far = new THREE.Vector3(0, 0, 0);
const snapped = view.dampedStep(far, new THREE.Vector3(500, 0, 0), 0.016);
console.log(JSON.stringify({
  a60: alpha(1 / 60), a2: alpha(0.5), a0: alpha(0), aHuge: alpha(10),
  r60: reach(60, 1), r10: reach(10, 1), r2: reach(2, 1),
  snapped, farX: far.x,
}));
''')
    assert out["a60"] < out["a2"] < 1 and out["a0"] == 0 and out["aHuge"] == pytest.approx(1, abs=1e-6)
    assert out["a60"] == pytest.approx(1 - 2.718281828 ** (-(1 / 60) / 0.25), rel=1e-3)
    # same wall-clock time -> same progress at any frame rate (a per-frame lerp would give 1.0 vs 0.1^n)
    assert out["r60"] == pytest.approx(out["r10"], rel=0.01) == pytest.approx(out["r2"], rel=0.01)
    assert out["snapped"] is True and out["farX"] == 500


def test_chase_cameras_use_time_based_damping_and_snap():
    js = (APP / "view3d.js").read_text(encoding="utf-8")
    assert "CHASE_LERP" not in js, "per-frame lerp constant must be gone"
    assert "1 - Math.exp(-dt / tau)" in js
    assert "dampedStep(entry.camera.position" in js
    assert "SNAP_FACTOR * CHASE_BACK" in js


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_trucks_are_big_and_depot_is_drawn_without_a_depot_key(tmp_path):
    out = _run(tmp_path, f'''
import * as THREE from "''' + (VENDOR / "three.module.min.js").as_uri() + f'''";
const lib = await models.loadModels("http://x/models/", {{ fetch: fakeFetch }});
const timeline = {TIMELINE};
delete timeline.depot;
const nodes = new Map(timeline.nodes.map((n) => [n.id, n]));
const median = city.medianEdgeLength(timeline.edges, nodes, "residential");
const lengthOf = (built) => {{
  built.trucks[0].updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(built.trucks[0].children[0]);
  const size = box.getSize(new THREE.Vector3());
  return Math.max(size.x, size.z);
}};
const withLib = city.buildCity(timeline, {{ seed: 3, library: lib }});
const plain = city.buildCity(timeline, {{ seed: 3 }});
const depotAt = (built) => built.root.children.some((o) => o.position.x === 0 && o.position.z === 0
  && Math.abs(o.position.y - 0.4) < 2 && !o.isMesh && o !== built.buildings && o.type === "Group" && o.children.length);
console.log(JSON.stringify({{ median, lib: lengthOf(withLib), plain: plain.trucks[0].scale.x * 21,
  depotLib: depotAt(withLib), depotPlain: depotAt(plain) }}));
''')
    assert out["median"] > 0
    assert out["lib"] >= out["median"] / 3 * 0.99 and out["lib"] >= 29
    assert out["plain"] >= out["median"] / 3 * 0.99
    assert out["depotLib"] and out["depotPlain"]


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_follow_lag_at_x64_stays_within_one_chase_back(tmp_path):
    out = _run(tmp_path, '''
import * as THREE from "''' + (VENDOR / "three.module.min.js").as_uri() + '''";
const lag = (speed, fps = 30) => {
  const dt = 1 / fps;
  const target = new THREE.Vector3(0, 0, 0), camera = new THREE.Vector3(0, 0, 0);
  let worst = 0;
  for (let i = 0; i < fps * 20; i += 1) {
    target.x += speed * dt;
    view.dampedStep(camera, target, dt, 3 * 60, view.chaseTau(speed));
    if (i > fps * 10) worst = Math.max(worst, target.distanceTo(camera));
  }
  return worst;
};
const base = 15;                         // units/s at x1
console.log(JSON.stringify({ x1: lag(base), x16: lag(base * 16), x64: lag(base * 64), untuned: (() => { const c = new THREE.Vector3(), t = new THREE.Vector3(); let w = 0; for (let i = 0; i < 600; i += 1) { t.x += base * 64 / 30; view.dampedStep(c, t, 1 / 30, 1e9); if (i > 300) w = Math.max(w, t.x - c.x); } return w; })(),
  tau1: view.chaseTau(base), tau64: view.chaseTau(base * 64), tau0: view.chaseTau(0) }));
''')
    assert out["x64"] <= 60 and out["x16"] <= 60 and out["x1"] <= 60
    assert out["untuned"] > 60 and out["tau64"] < out["tau1"] and out["tau0"] == pytest.approx(0.25)
