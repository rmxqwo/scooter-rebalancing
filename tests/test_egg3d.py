"""Easter egg (task 063c): a smooth smiley ball outside the city, never picked."""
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
const THREE0 = await import(base.replace("view3d.js", "../vendor/three/three.module.min.js"));
const head = egg.userData.head;
const normal = new THREE0.Vector3(0, 0, 1).applyQuaternion(head.quaternion);
const camPos = new THREE0.Vector3(cx, 551, cz + 551);
const toCam = camPos.clone().sub(new THREE0.Vector3(egg.position.x, egg.userData.radius, egg.position.z)).normalize();
const cos = normal.dot(toCam);
const R = 12;
let vmin = 1e9, vmax = 0;
head.traverse((o) => {
  if (!o.isMesh || o.geometry.type === "SphereGeometry") return;
  const p = o.geometry.attributes.position;
  for (let i = 0; i < p.count; i += 1) {
    const d = Math.hypot(p.getX(i), p.getY(i), p.getZ(i)) / R;
    vmin = Math.min(vmin, d); vmax = Math.max(vmax, d);
  }
});
const ballCentreY = egg.position.y + head.position.y * egg.scale.y;
const nearest = egg.position.z + egg.userData.radius;   // nearest ball point to the city (z)
const frustum = [[744, 719], [1120, 854]].map(([w, h]) => {
  const c = new THREE0.PerspectiveCamera(50, w / h, 1, 5000);
  c.position.set(cx, 551, cz + 551); c.lookAt(cx, 0, cz);
  c.updateMatrixWorld(true); c.updateProjectionMatrix();
  const n = new THREE0.Vector3(egg.position.x, ballCentreY, egg.position.z).project(c);
  return Math.abs(n.x) < 1 && Math.abs(n.y) < 1 && n.z < 1;
});

const THREE = THREE0;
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
console.log(JSON.stringify({ meshes, outside, behind, cos, inRoads, vmin, vmax, nearest, minZ: b.minZ, frustum, ndcX: ndc.x, ndcY: ndc.y, ndcZ: ndc.z, radiusRatio }));
""",
        encoding="utf-8",
    )
    data = ROOT / "web" / "data" / "easy_ga.json"
    result = subprocess.run(["node", str(script), str(APP / "view3d.js"), str(data)],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    out = __import__("json").loads(result.stdout.strip().splitlines()[-1])
    assert out["meshes"] >= 7          # ball, two eyes, smile, two cheeks, glint
    assert out["outside"] is True
    assert out["cos"] > 0.97
    assert 0.99 <= out["vmin"] and out["vmax"] <= 1.06   # face parts hug the sphere
    assert out["nearest"] < out["minZ"]                   # ball is clear of every node
    assert all(out["frustum"])
    assert out["inRoads"] is False
    assert out["behind"] is True
    assert 0.08 < out["radiusRatio"] < 0.10
    assert abs(out["ndcX"]) < 0.5       # not under the van windows
    assert abs(out["ndcY"]) < 0.75      # not under the 2D/3D switch
    assert abs(out["ndcZ"]) < 1         # inside the frustum
