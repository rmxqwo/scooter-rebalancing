"""Tests for the web app shell and the 2D view (task 058)."""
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
FILES = ("index.html", "app.css", "app.js", "api.js", "view2d.js")
ENDPOINTS = ("/health", "/benchmarks", "/generate", "/solve", "/simulate", "/compare")


def test_all_files_exist():
    for name in FILES:
        assert (APP / name).is_file(), f"web/app/{name} is missing"


def test_index_uses_relative_modules_only():
    html = (APP / "index.html").read_text(encoding="utf-8")

    assert 'src="app.js"' in html
    assert 'href="app.css"' in html
    assert 'src="http' not in html and 'href="http' not in html
    assert "http://" not in html and "https://" not in html


def test_api_covers_the_contract_and_demo_mode():
    js = (APP / "api.js").read_text(encoding="utf-8")

    for endpoint in ENDPOINTS:
        assert f'"{endpoint}"' in js, f"api.js never calls {endpoint}"
    assert "data/index.json" in js
    for operation in ("generate", "solve", "simulate", "compare", "benchmarks"):
        assert f"export function {operation}" in js, f"api.js has no {operation}()"


def test_view2d_exports_the_view_interface():
    js = (APP / "view2d.js").read_text(encoding="utf-8")

    assert "export function mount" in js
    for method in ("load", "setTime", "onRoadClick", "resize", "dispose"):
        assert method in js, f"view2d.js has no {method}"
    assert "nearestEdge" in js or "HIT_PX" in js
    assert "roundRect" in js


def test_http_server_serves_the_app():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "web"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        for path in ("app/index.html", "app/app.js", "app/view2d.js", "app/api.js"):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/{path}", timeout=5) as response:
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

    for name in ("app.js", "api.js", "view2d.js"):
        copy = tmp_path / f"{Path(name).stem}.mjs"
        copy.write_text((APP / name).read_text(encoding="utf-8"), encoding="utf-8")
        result = subprocess.run([node, "--check", str(copy)], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"{name}: {result.stderr}"
