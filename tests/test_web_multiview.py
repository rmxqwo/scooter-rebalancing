"""Tests for the multi-view web layout (task 062): main 3D + minimap + per-van chase windows."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "web" / "app"


def _read(name: str) -> str:
    return (APP / name).read_text(encoding="utf-8")


def test_view3d_uses_one_renderer_with_several_viewports():
    js = _read("view3d.js")

    assert js.count("new THREE.WebGLRenderer") == 1
    for call in ("setViewport", "setScissor(", "setScissorTest(true)"):
        assert call in js, f"view3d.js does not use {call}"


def test_view3d_creates_one_chase_camera_per_van_with_pager():
    js = _read("view3d.js")

    assert "chaseCameras.set(id, { camera: new THREE.PerspectiveCamera" in js
    assert "WINDOWS_PER_PAGE = 5" in js
    assert "‹" in js and "›" in js
    assert "CHASE_BACK = 60" in js and "CHASE_UP = 45" in js
    assert "16 / 9" in js


def test_view3d_label_format_and_click_to_follow():
    js = _read("view3d.js")

    assert re.search(r"`Van \$\{van\.id\} · \$\{van\.load\}/\$\{VAN_CAPACITY\} · ", js)
    assert "→ zone" in js
    assert 'addEventListener("click", () => followVan(id))' in js


def test_view3d_exposes_view_interface_plus_minimap_hooks():
    js = _read("view3d.js")

    match = re.search(r"return \{ load, setTime, onRoadClick, resize, dispose,([^}]*)\}", js)
    assert match, "view3d.js must keep the 5 contract methods"
    assert "getCameraInfo" in match.group(1) and "flyTo" in match.group(1)


def test_chase_viewport_uses_css_pixels_and_bottom_origin():
    js = _read("view3d.js")

    assert "export function chaseViewport" in js
    # three.js multiplies viewport/scissor by the pixel ratio itself: device pixels must not leak in
    assert "canvas.height" not in js and "drawingBufferHeight" not in js
    assert "canvasHeight - rect.y - height" in js


def test_chase_cameras_update_their_projection_per_window():
    js = _read("view3d.js")

    assert "entry.camera.updateProjectionMatrix()" in js
    assert "entry.camera.aspect = aspect" in js
    assert "chaseViewport(width, height, entry.rect)" in js
    # a building in front of the chase camera lifts it instead of showing a dark wall
    assert "occluder.intersectObject(city.buildings, true)" in js


def test_minimap_mode_is_explicit_and_fits_the_panel():
    js = _read("view2d.js")
    app = _read("app.js")

    assert "export function mount(container, { minimap = false } = {})" in js
    assert "isMinimapContainer" not in js, "the minimap mode must never be guessed"
    assert "mount2d(els.minimapView, { minimap: true })" in app
    assert "MINIMAP_PADDING" in js and "MINIMAP_DOT" in js
    assert "if (width !== fittedSize.width || height !== fittedSize.height)" in js
    assert "if (meta && !minimap)" in js, "the minimap must not draw current/target labels"
    assert "if (minimap) return;" in js, "the minimap must not zoom"


def test_chase_pose_puts_the_truck_in_the_middle_of_its_window(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")

    script = tmp_path / "pose.mjs"
    script.write_text("""
const THREE = await import(process.env.THREE);
const { chasePose } = await import(process.env.VIEW3D);

function frame(heading) {
  const truck = new THREE.Vector3(300, 0, 420);
  const pose = chasePose(truck, heading);
  // the window is 164x92 CSS px: aspect must follow the rect, not 16/9 blindly
  const camera = new THREE.PerspectiveCamera(55, 164 / 92, 1, 5000);
  camera.position.set(pose.position.x, pose.position.y, pose.position.z);
  camera.lookAt(new THREE.Vector3(pose.look.x, pose.look.y, pose.look.z));
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);          // project() needs the world matrices
  const projected = truck.clone().setY(6).project(camera);
  const back = { x: pose.position.x - truck.x, z: pose.position.z - truck.z };
  const headingDir = { x: Math.cos(heading), z: Math.sin(heading) };
  return {
    ndc: { x: projected.x, y: projected.y, z: projected.z },
    // negative: the camera is behind the truck along its heading
    behind: back.x * headingDir.x + back.z * headingDir.z,
    above: pose.position.y,
    lookAhead: pose.look.x - truck.x !== 0 || pose.look.z - truck.z !== 0,
  };
}

process.stdout.write(JSON.stringify({
  east: frame(0),
  north: frame(Math.PI / 2),
  southWest: frame(-2.4),
}));
""", encoding="utf-8")

    import os
    env = dict(os.environ, THREE=str(APP.parent / "vendor" / "three" / "three.module.min.js"),
               VIEW3D=str(APP / "view3d.js"))
    run = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=120, env=env)
    assert run.returncode == 0, run.stderr
    data = __import__("json").loads(run.stdout)

    for name in ("east", "north", "southWest"):
        view = data[name]
        # the truck is inside the frustum of its own window (that is the whole bug)
        assert abs(view["ndc"]["x"]) <= 1 and abs(view["ndc"]["y"]) <= 1, (name, view["ndc"])
        assert -1 <= view["ndc"]["z"] <= 1, (name, view["ndc"])
        # and the camera is behind it along the heading, above the ground, looking ahead
        assert view["behind"] < 0, (name, view["behind"])
        assert view["above"] > 20
        assert view["lookAhead"] is True


def test_debug_views_flag_outlines_the_viewports():
    js = _read("view3d.js")
    css = _read("app.css")

    assert "export function debugViewsEnabled" in js
    assert 'debugViews === "1"' in js or '"1"' in js
    assert "debugviews" in js.lower()
    assert ".view-debug" in css


def test_multiview_math_on_node(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")

    script = tmp_path / "check.mjs"
    script.write_text("""
const view3d = await import(process.env.VIEW3D);
const view2d = await import(process.env.VIEW2D);

// a window 164x92 at CSS y=12 in a 744x719 canvas -> three.js y from the bottom
const rect = view3d.chaseViewport(744, 719, { x: 570, y: 12, w: 164, h: 92 });
// second window lower down
const second = view3d.chaseViewport(744, 719, { x: 570, y: 112, w: 164, h: 92 });
// never outside the canvas
const clamped = view3d.chaseViewport(744, 719, { x: 700, y: 700, w: 164, h: 92 });

const nodes = [{ id: 0, x: 0, y: 0 }, { id: 1, x: 1, y: 1 }];
const panel = view2d.fitTransform(nodes, 190, 140, 6);

process.stdout.write(JSON.stringify({
  rect, second, clamped,
  debug: view3d.debugViewsEnabled("?debugViews=1"),
  debugOff: view3d.debugViewsEnabled(""),
  panelScale: panel.scale,
  // the fitted city fills the panel: 1 km maps to (140 - 2*6) px at most
  panelSpanPx: panel.scale * 1,
  panelFitsHeight: panel.oy - (1) * panel.scale,
}));
""", encoding="utf-8")

    import os
    env = dict(os.environ, VIEW3D=str(APP / "view3d.js"), VIEW2D=str(APP / "view2d.js"))
    run = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=120, env=env)
    assert run.returncode == 0, run.stderr
    data = __import__("json").loads(run.stdout)

    # bottom-left origin: y = canvasHeight - top - height
    assert data["rect"] == {"x": 570, "y": 719 - 12 - 92, "w": 164, "h": 92}
    assert data["second"]["y"] == 719 - 112 - 92
    # clamped inside the canvas
    assert 0 <= data["clamped"]["x"] <= 744 - data["clamped"]["w"]
    assert 0 <= data["clamped"]["y"] <= 719 - data["clamped"]["h"]

    assert data["debug"] is True and data["debugOff"] is False

    # the minimap fit uses the whole panel height (padding 6 on both sides)
    assert abs(data["panelSpanPx"] - 128) < 1e-6
    assert abs(data["panelFitsHeight"] - 6) < 1e-6


def test_views_are_mounted_once_and_switched_by_display():
    app = _read("app.js")

    # one pane per view, created from app.js: no re-mount on toggle
    assert app.count("mount2d(pane2d)") == 1
    assert app.count("module.mount(pane3d)") == 1
    assert "function showView(kind)" in app
    show = app[app.index("function showView(kind)"):app.index("function switchView(kind)")]
    assert "mount2d(" not in show and "module.mount(" not in show
    assert 'pane2d.style.display = nextKind === "2d"' in show
    assert 'pane3d.style.display = nextKind === "3d"' in show
    # dispose only when the page goes away
    assert 'window.addEventListener("pagehide", disposeViews)' in app
    assert "view.dispose()" not in app, "toggling must not dispose the view"
    # default view is 3D with the minimap
    assert 'showView("3d");                       // default: 3D main view + 2D minimap' in app


def test_panes_are_absolute_so_the_page_never_scrolls():
    css = _read("app.css")

    pane = re.search(r"\.view-pane \{(.*?)\}", css, re.S).group(1)
    assert "position: absolute" in pane and "inset: 0" in pane
    view = re.search(r"#view \{(.*?)\}", css, re.S).group(1)
    assert "overflow: hidden" in view


def test_view3d_dispose_removes_only_its_own_nodes():
    js = _read("view3d.js")

    assert 'container.innerHTML = ""' not in js, "dispose must not wipe the sibling pane"
    assert "node.parentNode === container" in js


def test_view3d_degrades_when_fps_is_low():
    js = _read("view3d.js")

    assert "FPS_LOW = 40" in js
    assert "setPixelRatio(wanted)" in js        # cheaper pixels, never fewer windows
    assert "frameCount" not in js


def test_index_and_app_wire_a_minimap_that_mounts_view2d():
    html = _read("index.html")
    js = _read("app.js")

    assert 'id="minimap"' in html and 'id="minimap-view"' in html
    assert "mount2d(els.minimapView, { minimap: true })" in js
    assert "minimap.onPick" in js and "view.flyTo" in js
    assert "getCameraInfo" in js and "setMarker" in js
    assert 'showView("3d")' in js, "3D with minimap must be the default"


def test_view2d_supports_minimap_marker_and_pick():
    js = _read("view2d.js")

    assert "onPick" in js and "setMarker" in js
    assert "return { load, setTime, onRoadClick, resize, dispose," in js


def test_minimap_css_is_a_translucent_rounded_corner_panel():
    css = _read("app.css")
    block = re.search(r"#minimap \{(.*?)\}", css, re.S).group(1)

    assert "left: 14px" in block and "bottom: 14px" in block
    assert "width: 26%" in block
    assert "rgba(" in block and "border-radius" in block


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("name", ["view3d.js", "view2d.js", "app.js"])
def test_js_parses(name):
    result = subprocess.run(["node", "--check", str(APP / name)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_view3d_mount_executes_without_throwing(tmp_path):
    """Actually run mount() with stub DOM and no WebGL (catches TDZ ReferenceErrors)."""
    script = tmp_path / "smoke.mjs"
    script.write_text(
        """
import { pathToFileURL } from "node:url";
const mk = (tag) => ({
  tagName: tag, style: {}, children: [], dataset: {}, className: "", classList: { add() {}, remove() {} },
  appendChild(c) { this.children.push(c); return c; }, append(...c) { this.children.push(...c); },
  removeChild() {}, remove() {}, setAttribute() {}, addEventListener() {}, removeEventListener() {},
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600, right: 800, bottom: 600 }),
  setPointerCapture() {}, releasePointerCapture() {},
  clientWidth: 800, clientHeight: 600, innerHTML: "", textContent: "",
});
globalThis.__TEST_NO_GL__ = true;
globalThis.document = { createElement: mk };
globalThis.window = { devicePixelRatio: 1, addEventListener() {}, removeEventListener() {} };
globalThis.requestAnimationFrame = () => 1;
globalThis.cancelAnimationFrame = () => {};
const mod = await import(pathToFileURL(process.argv[2]).href);
const api = mod.mount(mk("div"));
const names = ["load", "setTime", "onRoadClick", "resize", "dispose"];
const missing = names.filter((n) => typeof api[n] !== "function");
if (missing.length) { console.error("missing", missing); process.exit(1); }
api.dispose();
console.log("mount OK");
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        ["node", str(script), str(APP / "view3d.js")], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr
    assert "mount OK" in result.stdout


def test_app_logs_3d_failure_instead_of_silent_fallback():
    js = _read("app.js")

    assert "console.error(" in js and "3D view failed:" in js


def test_strip_overlay_is_gone_and_chase_clip_planes_precede_projection():
    js = _read("view3d.js")

    assert "strip" not in js
    body = js[js.index("function updateChase"):js.index("function trackFps")]
    assert body.index("entry.camera.far = 5000") < body.index("entry.camera.updateProjectionMatrix()")
    assert "color:#1b2230" in js


PRELUDE = """
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const mk = (tag) => ({
  tagName: tag, style: {}, children: [], dataset: {}, className: "", classList: { add() {}, remove() {} },
  handlers: {}, value: "", title: "",
  appendChild(c) { this.children.push(c); return c; }, append(...c) { this.children.push(...c); },
  removeChild() {}, remove() {}, setAttribute() {},
  addEventListener(name, fn) { (this.handlers[name] ||= []).push(fn); }, removeEventListener() {},
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600, right: 800, bottom: 600 }),
  setPointerCapture() {}, releasePointerCapture() {},
  clientWidth: 800, clientHeight: 600, innerHTML: "", textContent: "",
});
const walk = (n, out = []) => { out.push(n); for (const c of n.children) walk(c, out); return out; };
const log = [];
let frame = null;
globalThis.__TEST_NO_GL__ = true;
globalThis.__TEST_GL_LOG__ = log;
const ctx = new Proxy({}, { get: (t, k) => (k in t ? t[k] : () => ({ width: 10 })), set: (t, k, v) => { t[k] = v; return true; } });
globalThis.document = { createElement: (tag) => { const n = mk(tag); n.getContext = () => ctx; return n; } };
globalThis.window = { devicePixelRatio: 1, addEventListener() {}, removeEventListener() {} };
globalThis.requestAnimationFrame = (cb) => { frame = cb; return 1; };
globalThis.cancelAnimationFrame = () => {};
let ts = 0;
const tick = (dt = 16) => { ts += dt; const cb = frame; frame = null; cb(ts); };
const fire = (el, name) => { for (const fn of el.handlers[name] || []) fn({ clientX: 1, clientY: 1 }); };
const mod = await import(pathToFileURL(process.argv[2]).href);
const root = mk("div");
const api = mod.mount(root);
const timeline = JSON.parse(readFileSync(process.argv[3], "utf8"));
api.load(timeline);
api.resize();
"""


def _run_node(tmp_path, body):
    script = tmp_path / "case.mjs"
    script.write_text(PRELUDE + body, encoding="utf-8")
    data = ROOT / "web" / "data" / "easy_ga.json"
    result = subprocess.run(["node", str(script), str(APP / "view3d.js"), str(data)],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_follow_van_window_click_and_overview_do_not_throw(tmp_path):
    out = _run_node(tmp_path, """
const all = walk(root);
const select = all.find((n) => n.tagName === "select");
const overview = all.find((n) => n.tagName === "button" && n.textContent === "Overview");
const windows = all.filter((n) => n.className === "van-window");
if (!select || !overview || windows.length < 2) throw new Error("ui missing");
api.setTime(5);
for (let i = 0; i < 3; i += 1) tick();
select.value = String(timeline.frames[0].vans[0].id);
fire(select, "change");
for (let i = 0; i < 10; i += 1) { api.setTime(5 + i); tick(); }
fire(windows[1], "click");
for (let i = 0; i < 5; i += 1) tick();
fire(overview, "click");
for (let i = 0; i < 5; i += 1) tick();
select.value = "";
fire(select, "change");
tick();
api.dispose();
console.log("OK");
""")
    assert out == "OK"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_low_fps_always_draws_full_width_main_view_and_every_window(tmp_path):
    out = _run_node(tmp_path, """
const nVans = timeline.frames[0].vans.length;
for (let i = 0; i < 120; i += 1) tick(100);          // ~10 fps: drops under FPS_LOW
if (api.getFps() >= 40) throw new Error("fps not low " + api.getFps());
const frames = [];
for (let i = 0; i < 6; i += 1) {
  log.length = 0;
  tick(100);
  frames.push({
    scissors: log.filter((c) => c.name === "setScissor").map((c) => c.args),
    clears: log.filter((c) => c.name === "clear").length,
    renders: log.filter((c) => c.name === "render").length,
  });
}
api.dispose();
console.log(JSON.stringify({ frames, nVans }));
""")
    data = __import__("json").loads(out)
    expected = 1 + min(data["nVans"], 3)
    assert data["nVans"] >= 2
    for f in data["frames"]:
        assert f["scissors"][0][0] == 0 and f["scissors"][0][2] == 800    # full-width main view
        assert f["renders"] == expected                                    # main + every window, every frame
        assert f["clears"] == 0                                            # no column clear


def test_low_fps_has_no_column_painting_left():
    js = _read("view3d.js")
    for gone in ("skipSmall", "columnDirty", "COLUMN_BG", "mainWidth"):
        assert gone not in js


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_window_label_colour_equals_truck_and_view2d_colour(tmp_path):
    import re
    view2d = _read("view2d.js")
    expected = re.search(r"VAN_COLORS = \[(.*?)\]", view2d).group(1)
    expected = [c.strip().strip('"').lower() for c in expected.split(",")]
    out = _run_node(tmp_path, """
const all = walk(root);
const windows = all.filter((n) => n.className === "van-window");
const labels = windows.map((w) => w.style.cssText.match(/border:2px solid (#[0-9a-f]{6})/i)[1].toLowerCase());
const city = await import(pathToFileURL(process.argv[2]).href.replace("view3d.js", "city3d.js"));
const built = city.buildCity(timeline, { seed: 1, library: null });
const trucks = built.trucks.map((t) => [t.userData.vanId, t.userData.color.toLowerCase()]);
console.log(JSON.stringify({ labels, trucks, palette: city.PALETTE.vanColors }));
api.dispose();
""")
    data = __import__("json").loads(out)
    assert [c.lower() for c in data["palette"]] == expected
    ids = [t[0] for t in data["trucks"]]
    for index, (vid, color) in enumerate(data["trucks"]):
        assert color == expected[vid % len(expected)]
        assert data["labels"][ids.index(vid)] == color
