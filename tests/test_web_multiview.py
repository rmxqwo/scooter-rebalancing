"""Tests for the multi-view web layout (task 062): main 3D + minimap + per-van chase windows."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "web" / "app"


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


def test_view3d_degrades_when_fps_is_low():
    js = _read("view3d.js")

    assert "FPS_LOW = 40" in js
    assert "frameCount % 2" in js


def test_index_and_app_wire_a_minimap_that_mounts_view2d():
    html = _read("index.html")
    js = _read("app.js")

    assert 'id="minimap"' in html and 'id="minimap-view"' in html
    assert "mount2d(els.minimapView)" in js
    assert "minimap.onPick" in js and "view.flyTo" in js
    assert "getCameraInfo" in js and "setMarker" in js
    assert 'switchView("3d")' in js, "3D with minimap must be the default"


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
