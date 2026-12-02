"""Tests for the web app shell and the 2D view (task 058)."""
from __future__ import annotations

import functools
import json
import re
import http.server
import shutil
import subprocess
import threading
import urllib.parse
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
    assert "../data/" in js
    assert "import.meta.url" in js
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

    for name in ("app.js", "api.js", "view2d.js", "view3d.js", "city3d.js"):
        copy = tmp_path / f"{Path(name).stem}.mjs"
        copy.write_text((APP / name).read_text(encoding="utf-8"), encoding="utf-8")
        result = subprocess.run([node, "--check", str(copy)], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"{name}: {result.stderr}"


def _serve_web():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "web"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _stop(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_demo_data_urls_resolve_like_the_browser():
    js = (APP / "api.js").read_text(encoding="utf-8")
    assert "DATA_ROOT" in js
    root_expr = re.search(r'DATA_ROOT\s*=\s*new URL\("([^"]+)",\s*import\.meta\.url\)', js)
    assert root_expr, "api.js must build DATA_ROOT from import.meta.url"
    index_expr = re.search(r'new URL\("([^"]*index\.json)",\s*DATA_ROOT\)', js)
    assert index_expr, "api.js must load index.json relative to DATA_ROOT"

    server, thread = _serve_web()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        module_url = f"{base}/app/api.js"
        data_root = urllib.parse.urljoin(module_url, root_expr.group(1))
        index_url = urllib.parse.urljoin(data_root, index_expr.group(1))

        with urllib.request.urlopen(index_url, timeout=5) as response:
            assert response.status == 200
            manifest = json.loads(response.read())
        assert manifest["runs"], "demo manifest is empty"
        for run in manifest["runs"]:
            with urllib.request.urlopen(urllib.parse.urljoin(data_root, run["file"]), timeout=5) as response:
                assert response.status == 200, run["file"]
                assert json.loads(response.read())
    finally:
        _stop(server, thread)


def test_app_hides_3d_toggle_and_hints_in_demo_mode():
    js = (APP / "app.js").read_text(encoding="utf-8")

    assert "viewToggle.hidden = true" in js
    assert 'import("./view3d.js")' in js
    assert "python scripts/serve.py" in js


def test_fit_transform_keeps_city_inside_canvas(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")

    (tmp_path / "view2d.mjs").write_text((APP / "view2d.js").read_text(encoding="utf-8"), encoding="utf-8")
    script = tmp_path / "check.mjs"
    script.write_text(
        """
import fs from "node:fs";
import { fitTransform } from "./view2d.mjs";
const data = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const pad = 24;
for (const [w, h] of [[1120, 851], [800, 600]]) {
  const t = fitTransform(data.nodes, w, h, pad);
  const eps = 1e-6;
  for (const n of data.nodes) {
    const x = n.x * t.scale + t.ox, y = t.oy - n.y * t.scale;
    if (x < pad - eps || x > w - pad + eps || y < pad - eps || y > h - pad + eps) {
      console.error(`node ${n.id} off canvas ${w}x${h}: ${x},${y}`);
      process.exit(1);
    }
  }
}
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(script), str(ROOT / "web" / "data" / "hard_ga.json")],
        capture_output=True, text=True, timeout=60, cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr


def _css_block(css: str, selector: str) -> str:
    match = re.search(re.escape(selector) + r"\s*\{(.*?)\}", css, re.S)
    assert match, f"{selector} rule missing"
    return match.group(1)


def test_view_toggle_is_above_panes_windows_and_minimap():
    css = (APP / "app.css").read_text(encoding="utf-8")

    def z(selector: str) -> int:
        found = re.search(r"z-index:\s*(\d+)", _css_block(css, selector))
        return int(found.group(1)) if found else 0

    toggle = z("#view-toggle")
    assert toggle > z(".view-pane-3d") and toggle > z(".view-pane-2d")
    assert toggle > z("#minimap") and toggle > z("#playback")
    assert toggle > 2, "must also beat the in-pane van windows (z-index 2/3)"
    assert "top: 12px" in _css_block(css, "#view-toggle")


def test_sidebar_never_scrolls_sideways():
    css = (APP / "app.css").read_text(encoding="utf-8")

    assert "overflow-x: hidden" in _css_block(css, "#sidebar")
    assert "min-width: 0" in _css_block(css, "input, select, button")
    assert "min-width: 0" in _css_block(css, "label input, label select")


def test_html_keeps_every_id_and_new_controls():
    html = (APP / "index.html").read_text(encoding="utf-8")
    js = (APP / "app.js").read_text(encoding="utf-8")

    ids = ("status rows cols zones vans scooters blocks imbalance imbalance-value seed dice generate "
           "load-select algo budget solve compare play speed reoptimize time clock time-text "
           "m-makespan m-distance m-replans m-balanced compare-table log view view-toggle "
           "minimap minimap-view minimap-expand stage playback").split()
    for name in ids:
        assert f'id="{name}"' in html, f"#{name} missing"
    assert '<span class="sr-only" id="play-label">Play</span>' in html
    assert "<svg" in html
    for name in ("Generate", "Solve", "Compare all"):
        assert f">{name}</button>" in html
    assert 'class="primary"' in html and 'class="secondary"' in html
    assert "minimapExpand" in js and 'switchView("2d")' in js


def test_generate_resets_the_timeline_and_hints_solve():
    js = (APP / "app.js").read_text(encoding="utf-8")
    html = (APP / "index.html").read_text(encoding="utf-8")

    reset = re.search(r"function resetRun\(\) \{(.*?)\n\}", js, re.S).group(1)
    assert "state.timeline = null" in reset and "state.playing = false" in reset
    assert "compareTable.innerHTML" in reset
    generate = re.search(r"async function onGenerate\(\) \{(.*?)\n\}", js, re.S).group(1)
    assert "resetRun()" in generate
    assert "Press Solve" in html and "playbackHint" in js


def test_playback_bar_sits_right_of_the_minimap():
    css = (APP / "app.css").read_text(encoding="utf-8")

    assert "bottom: 14px" in _css_block(css, "#playback")
    assert "calc(26% + 28px)" in css
    assert "border-radius: 50%" in _css_block(css, "#play")
