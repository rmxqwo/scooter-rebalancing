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
