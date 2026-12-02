"""Easter egg (task 063c): a plain low-poly ball outside the city, never picked."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "web" / "app"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def test_egg_module_has_no_textures_or_external_assets():
    js = (APP / "egg3d.js").read_text(encoding="utf-8")
    assert "export function makeEgg" in js
    for banned in ("http://", "https://", "TextureLoader", "GLTFLoader", ".png", ".jpg"):
        assert banned not in js


def test_egg_outside_bounds_facing_centre_and_not_pickable(tmp_path):
    script = tmp_path / "egg.mjs"
    script.write_text(
        """
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const mk = (tag) => ({
  tagName: tag, style: {}, children: [], dataset: {}, className: "", classList: { add() {}, remove() {} },
  appendChild(c) { this.children.push(c); return c; }, append(...c) { this.children.push(...c); },
  removeChild() {}, remove() {}, setAttribute() {}, addEventListener() {}, removeEventListener() {},
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600 }),
  clientWidth: 800, clientHeight: 600, innerHTML: "", textContent: "",
});
globalThis.__TEST_NO_GL__ = true;
const ctx = new Proxy({}, { get: (t, k) => (k in t ? t[k] : () => ({ width: 10 })), set: (t, k, v) => { t[k] = v; return true; } });
globalThis.document = { createElement: (tag) => { const n = mk(tag); n.getContext = () => ctx; return n; } };
globalThis.window = { devicePixelRatio: 1, addEventListener() {}, removeEventListener() {} };
globalThis.requestAnimationFrame = () => 1;
const base = pathToFileURL(process.argv[2]).href;
const egg3d = await import(base.replace("view3d.js", "egg3d.js"));
const city3d = await import(base.replace("view3d.js", "city3d.js"));
const timeline = JSON.parse(readFileSync(process.argv[3], "utf8"));

const egg = egg3d.makeEgg();
let meshes = 0;
egg.traverse((o) => { if (o.isMesh) meshes += 1; });
const xs = timeline.nodes.map((n) => n.x * city3d.KM), zs = timeline.nodes.map((n) => n.y * city3d.KM);
const b = { minX: Math.min(...xs), maxX: Math.max(...xs), minZ: Math.min(...zs), maxZ: Math.max(...zs) };
egg3d.placeEgg(egg, b);
const outside = egg.position.x < b.minX || egg.position.x > b.maxX || egg.position.z < b.minZ || egg.position.z > b.maxZ;
const behind = egg.position.z < b.minZ;
const cx = (b.minX + b.maxX) / 2, cz = (b.minZ + b.maxZ) / 2;
const face = [Math.sin(egg.rotation.y), Math.cos(egg.rotation.y)];
const to = [cx - egg.position.x, cz - egg.position.z];
const cos = (face[0] * to[0] + face[1] * to[1]) / Math.hypot(...to);

const THREE = await import(base.replace("view3d.js", "../vendor/three/three.module.min.js"));
const cam = new THREE.PerspectiveCamera(50, 744 / 719, 1, 5000);
cam.position.set(cx, 780 * Math.sin(Math.PI / 4), cz + 780 * Math.cos(Math.PI / 4));
cam.lookAt(cx, 0, cz);
cam.updateMatrixWorld(true);
cam.updateProjectionMatrix();
const ndc = new THREE.Vector3(egg.position.x, egg.userData.radius, egg.position.z).project(cam);
const radiusRatio = egg.userData.radius / Math.max(b.maxX - b.minX, b.maxZ - b.minZ);

const view = await import(base);
const root = mk("div");
const api = view.mount(root);
api.load(timeline);
const built = city3d.buildCity(timeline, { seed: 1, library: null });
const targets = new Set(built.roadMeshes);
let inRoads = false;
egg.traverse((o) => { if (targets.has(o)) inRoads = true; });
api.dispose();
console.log(JSON.stringify({ meshes, outside, behind, cos, inRoads, ndcX: ndc.x, ndcY: ndc.y, ndcZ: ndc.z, radiusRatio }));
""",
        encoding="utf-8",
    )
    data = ROOT / "web" / "data" / "easy_ga.json"
    result = subprocess.run(["node", str(script), str(APP / "view3d.js"), str(data)],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    out = __import__("json").loads(result.stdout.strip().splitlines()[-1])
    assert out["meshes"] >= 4          # ball, two eyes, smile
    assert out["outside"] is True
    assert out["cos"] > 0.99
    assert out["inRoads"] is False
    assert out["behind"] is True
    assert 0.04 < out["radiusRatio"] < 0.06
    assert abs(out["ndcX"]) < 0.5       # not under the van windows
    assert abs(out["ndcY"]) < 0.75      # not under the 2D/3D switch
    assert abs(out["ndcZ"]) < 1         # inside the frustum
