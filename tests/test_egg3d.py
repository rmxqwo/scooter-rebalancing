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


@pytest.mark.parametrize("name", ["easy", "medium", "hard"])
def test_egg_outside_bounds_facing_camera_and_in_frame(tmp_path, name):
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
const THREE = await import(base.replace("view3d.js", "../vendor/three/three.module.min.js"));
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
const head = egg.userData.head;
const normal = new THREE.Vector3(0, 0, 1).applyQuaternion(head.quaternion);
const camPos = new THREE.Vector3(cx, 551, cz + 551);
const R = egg.userData.radius;
const centre = new THREE.Vector3(egg.position.x, R, egg.position.z);
const cos = normal.dot(camPos.clone().sub(centre).normalize());
let vmin = 1e9, vmax = 0;
head.traverse((o) => {
  if (!o.isMesh || o.geometry.type === "SphereGeometry") return;
  const p = o.geometry.attributes.position;
  for (let i = 0; i < p.count; i += 1) {
    const d = Math.hypot(p.getX(i), p.getY(i), p.getZ(i)) / 12;
    vmin = Math.min(vmin, d); vmax = Math.max(vmax, d);
  }
});
const nearest = egg.position.z + R;
const sizes = [[744, 719], [1120, 854]].map(([w, h]) => {
  const c = new THREE.PerspectiveCamera(50, w / h, 1, 5000);
  c.position.copy(camPos); c.lookAt(cx, 0, cz);
  c.updateMatrixWorld(true); c.updateProjectionMatrix();
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  const right = new THREE.Vector3().setFromMatrixColumn(c.matrixWorld, 0);
  const up = new THREE.Vector3().setFromMatrixColumn(c.matrixWorld, 1);
  for (let i = 0; i < 360; i += 1) {
    const a = (i / 360) * 2 * Math.PI;
    const q = centre.clone().addScaledVector(right, R * Math.cos(a)).addScaledVector(up, R * Math.sin(a)).project(c);
    const sx = (q.x + 1) / 2 * w, sy = (1 - q.y) / 2 * h;
    x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
  }
  const sw = [208, 12, 208 + 112, 12 + 40];
  const hitsSwitch = x0 < sw[2] && x1 > sw[0] && y0 < sw[3] && y1 > sw[1];
  return { w, h, top: y0, bottom: h - y1, left: x0, right: w - x1, hitsSwitch };
});
const view = await import(base);
const root = mk("div");
const api = view.mount(root);
api.load(timeline);
const built = city3d.buildCity(timeline, { seed: 1, library: null });
const targets = new Set(built.roadMeshes);
let inRoads = false;
egg.traverse((o) => { if (targets.has(o)) inRoads = true; });
api.dispose();
console.log(JSON.stringify({ meshes, outside, behind, cos, inRoads, vmin, vmax, nearest, minZ: b.minZ, sizes, radiusRatio: R / Math.max(b.maxX - b.minX, b.maxZ - b.minZ) }));
""",
        encoding="utf-8",
    )
    data = ROOT / "web" / "data" / f"{name}_ga.json"
    result = subprocess.run(["node", str(script), str(APP / "view3d.js"), str(data)],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    out = __import__("json").loads(result.stdout.strip().splitlines()[-1])
    assert out["meshes"] >= 7          # ball, two eyes, smile, two cheeks, glint
    assert out["outside"] is True
    assert out["cos"] > 0.999
    assert 0.99 <= out["vmin"] and out["vmax"] <= 1.06   # face parts hug the sphere
    assert out["nearest"] < out["minZ"]                   # ball is clear of every node
    assert out["inRoads"] is False
    assert out["behind"] is True
    assert abs(out["radiusRatio"] - 0.07) < 1e-6
    for size in out["sizes"]:
        assert size["top"] >= 8, size
        assert size["bottom"] > 0 and size["left"] > 0 and size["right"] > 0, size
        assert size["hitsSwitch"] is False, size


def test_view_toggle_sits_right_after_overlay_buttons():
    css = (APP / "app.css").read_text(encoding="utf-8")
    block = css[css.index("#view-toggle {"):].split("}")[0]
    assert "left: 208px" in block
    assert "translateX" not in block
