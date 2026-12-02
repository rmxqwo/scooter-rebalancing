"""Tests for the static 2D web viewer (task 047, web stage 1)."""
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
WEB = ROOT / "web"
REQUIRED_KEYS = ("meta", "nodes", "edges", "zones", "frames", "events")
FUNCTIONS = ("loadManifest", "loadRun", "fitTransform", "drawFrame", "interpolate")


def test_files_exist():
    for name in ("index.html", "viewer.js", "style.css"):
        assert (WEB / name).is_file(), f"web/{name} is missing"


def test_index_is_self_contained():
    html = (WEB / "index.html").read_text(encoding="utf-8")

    assert 'src="viewer.js"' in html
    assert 'href="style.css"' in html
    assert 'src="http' not in html
    assert 'href="http' not in html
    assert "http.server" in html, "index.html must document how to serve it"


def test_viewer_js_follows_the_data_contract():
    js = (WEB / "viewer.js").read_text(encoding="utf-8")

    for key in REQUIRED_KEYS:
        assert f'"{key}"' in js, f"viewer.js never reads sim.{key}"
    for function in FUNCTIONS:
        assert f"function {function}" in js, f"viewer.js has no {function}()"
    assert "data/index.json" in js
    assert "sim_json_format" in js


def test_http_server_serves_the_viewer():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        for name in ("index.html", "viewer.js", "style.css"):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/{name}", timeout=5) as response:
                assert response.status == 200
                assert response.read()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_viewer_parses_as_javascript():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")

    result = subprocess.run([node, "--check", str(WEB / "viewer.js")],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
