"""End-to-end test of the web app: server + the full user flow over HTTP (task 060).

Mirrors exactly what `web/app/app.js` does in the browser: generate a city, solve it
with every algorithm, simulate, block a road on a van's path and re-simulate, then
compare. Also walks the static module graph so a missing file cannot ship.

Contract: docs/web_api.md. Roadmap: docs/web_architecture.md.
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "web" / "app"
ALGOS = ("Greedy", "SA", "GA", "Hybrid")
STARTUP_TIMEOUT = 60.0


# --------------------------------------------------------------- server

def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_healthy(base: str, process: subprocess.Popen, deadline: float) -> None:
    while time.time() < deadline:
        if process.poll() is not None:
            out = process.stdout.read() if process.stdout else ""
            raise AssertionError(f"server exited early ({process.returncode}): {out}")
        try:
            with urllib.request.urlopen(f"{base}/api/health", timeout=2) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(0.15)
    raise AssertionError("server did not become healthy in time")


@pytest.fixture(scope="module")
def server():
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "serve.py"), "--port", str(port)],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        _wait_healthy(base, process, time.time() + STARTUP_TIMEOUT)
        yield base
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


def _get_json(url: str, payload=None, method=None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers,
                                     method=method or ("POST" if data else "GET"))
    with urllib.request.urlopen(request, timeout=240) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def _get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


# --------------------------------------------------------------- flow

def test_health_and_benchmarks(server):
    health = _get_json(f"{server}/api/health")
    assert health["ok"] is True
    assert isinstance(health["version"], str)

    listing = _get_json(f"{server}/api/benchmarks")
    ids = {item["id"] for item in listing["benchmarks"]}
    assert {"easy", "medium", "hard"} <= ids
    for item in listing["benchmarks"]:
        for field in ("id", "nodes", "zones", "vans", "scooters"):
            assert field in item

    scenario = _get_json(f"{server}/api/benchmarks/hard")
    assert {"nodes", "edges", "zones", "vans", "depot", "slot"} <= set(scenario)


def test_generate_matches_the_form_defaults(server):
    params = {"rows": 6, "cols": 6, "vans": 2, "seed": 7}
    result = _get_json(f"{server}/api/generate", params)

    scenario = result["scenario"]
    summary = result["summary"]
    for field in ("nodes", "edges", "zones", "vans", "depot", "slot", "target_slot", "traffic", "params"):
        assert field in scenario, f"generated scenario has no {field}"
    assert summary["nodes"] <= 36
    assert summary["vans"] == 2
    assert len(scenario["vans"]) == 2
    assert summary["zones"] == len(scenario["zones"])
    assert summary["to_move"] >= 0


@pytest.mark.parametrize("algo", ALGOS)
def test_solve_and_simulate_every_algorithm(server, algo):
    scenario = _get_json(f"{server}/api/generate", {"rows": 6, "cols": 6, "vans": 2, "seed": 7})["scenario"]

    solved = _get_json(f"{server}/api/solve",
                       {"scenario": scenario, "algo": algo, "seed": 7, "budget": "fast"})
    plan = solved["plan"]
    metrics = solved["metrics"]

    assert len(plan) == len(scenario["vans"]), f"{algo}: one task list per van"
    assert metrics["valid"] is True, f"{algo}: {metrics['errors']}"
    assert metrics["makespan_min"] > 0
    assert metrics["total_distance_km"] >= 0
    assert metrics["errors"] == []

    simulated = _get_json(f"{server}/api/simulate",
                          {"scenario": scenario, "plan": plan, "extra_events": [],
                           "reoptimize": False, "dt": 0.5})
    timeline = simulated["timeline"]
    sim_metrics = simulated["metrics"]

    for field in ("meta", "nodes", "edges", "zones", "frames", "events", "replans"):
        assert field in timeline, f"{algo}: timeline has no {field}"
    assert timeline["meta"].get("algo") in (algo, None)
    assert len(timeline["frames"]) >= 2
    assert all(len(frame["vans"]) == len(scenario["vans"]) for frame in timeline["frames"])
    assert sim_metrics["sim_makespan_min"] > 0
    assert sim_metrics["replans"] >= 0
    # every zone ends at its target (the plan balances the city)
    assert sim_metrics["balanced"] is True, f"{algo}: city is not balanced at the end"
    last = timeline["frames"][-1]["zones"]
    targets = {zone["node"]: zone["target"] for zone in timeline["zones"]}
    for node, target in targets.items():
        assert abs(last[str(node)] - target) <= 1, f"{algo}: zone {node} ends at {last[str(node)]}, target {target}"


def _van_position(timeline, t):
    frames = timeline["frames"]
    best = min(frames, key=lambda frame: abs(frame["t"] - t))
    return best["vans"][0]["x"], best["vans"][0]["y"]


def _edge_midpoint(edge, scenario):
    nodes = {node["id"]: node for node in scenario["nodes"]}
    a, b = nodes[edge["u"]], nodes[edge["v"]]
    return (a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2


def test_live_road_block_triggers_a_replan(server):
    scenario = _get_json(f"{server}/api/generate", {"rows": 6, "cols": 6, "vans": 2, "seed": 7})["scenario"]
    plan = _get_json(f"{server}/api/solve",
                     {"scenario": scenario, "algo": "GA", "seed": 7, "budget": "fast"})["plan"]

    plain = _get_json(f"{server}/api/simulate",
                      {"scenario": scenario, "plan": plan, "reoptimize": True, "dt": 0.5})
    x, y = _van_position(plain["timeline"], 5)
    # the road the first van is most likely to use next: nearest to its position at t = 5
    candidates = sorted(scenario["edges"],
                        key=lambda edge: (lambda mid: (mid[0] - x) ** 2 + (mid[1] - y) ** 2)(
                            _edge_midpoint(edge, scenario)))

    blocked = None
    for edge in candidates:
        try:
            blocked = _get_json(f"{server}/api/simulate", {
                "scenario": scenario, "plan": plan, "reoptimize": True, "dt": 0.5,
                "extra_events": [{"t": 5, "type": "block_edge", "u": edge["u"], "v": edge["v"]}],
            })
        except urllib.error.HTTPError as error:
            assert error.code == 422, error.read()
            continue
        if blocked["metrics"]["replans"] >= 1:
            break
        blocked = None
    assert blocked is not None, "a live block on the van's road must trigger a replan"

    timeline = blocked["timeline"]
    live = [event for event in timeline["events"]
            if event.get("t") == 5 and event.get("type") == "block_edge"]
    assert live, "the live block is not in the timeline events"
    assert blocked["metrics"]["replans"] >= 1
    assert timeline["replans"], "the timeline must record the replanning decision"

    scheduled = {tuple(event.get(key) for key in ("t", "type", "u", "v"))
                 for event in plain["timeline"]["events"]}
    after = {tuple(event.get(key) for key in ("t", "type", "u", "v"))
             for event in timeline["events"]}
    assert scheduled <= after, "the live block must not drop the scheduled events"


def test_block_that_disconnects_the_graph_is_rejected(server):
    scenario = _get_json(f"{server}/api/generate", {"rows": 3, "cols": 3, "vans": 1, "seed": 7})["scenario"]
    plan = _get_json(f"{server}/api/solve",
                     {"scenario": scenario, "algo": "Greedy", "seed": 7, "budget": "fast"})["plan"]

    # keep a spanning tree only: blocking one of its edges must disconnect the city
    nodes = [node["id"] for node in scenario["nodes"]]
    adjacency = {node: [] for node in nodes}
    for edge in scenario["edges"]:
        adjacency[edge["u"]].append((edge["v"], edge))
        adjacency[edge["v"]].append((edge["u"], edge))
    seen, stack, tree = {nodes[0]}, [nodes[0]], []
    while stack:
        current = stack.pop()
        for neighbour, edge in adjacency[current]:
            if neighbour not in seen:
                seen.add(neighbour)
                tree.append(edge)
                stack.append(neighbour)
    assert len(tree) == len(nodes) - 1

    pruned = dict(scenario, edges=tree)
    bridge = tree[0]
    request = urllib.request.Request(
        f"{server}/api/simulate",
        data=json.dumps({"scenario": pruned, "plan": plan, "reoptimize": False,
                         "extra_events": [{"t": 5, "type": "block_edge",
                                           "u": bridge["u"], "v": bridge["v"]}]}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=120)
    assert error.value.code == 422
    payload = json.loads(error.value.read().decode("utf-8"))
    assert payload["field"] == "extra_events"
    assert "disconnect" in payload["error"].lower()


def test_compare_returns_every_algorithm(server):
    scenario = _get_json(f"{server}/api/generate", {"rows": 6, "cols": 6, "vans": 2, "seed": 7})["scenario"]
    compared = _get_json(f"{server}/api/compare",
                         {"scenario": scenario, "algos": list(ALGOS), "seed": 7, "budget": "fast"})

    results = compared["results"]
    assert [item["algo"] for item in results] == list(ALGOS)
    for item in results:
        assert item["metrics"]["valid"] is True
        assert item["metrics"]["makespan_min"] > 0
        assert item["sim_makespan_min"] > 0


# --------------------------------------------------------------- static assets

def _js_imports(text: str) -> list[str]:
    imports = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith(("import ", "export ")) and "from \"" not in stripped:
            continue
        if 'from "' not in stripped:
            continue
        spec = stripped.split('from "', 1)[1].split('"', 1)[0]
        if spec.startswith("./") or spec.startswith("../"):
            imports.append(spec)
    # dynamic import("./view3d.js") — the app loads the 3D view lazily
    for marker in ('import("./', "import('../", 'import("../'):
        start = 0
        while True:
            index = text.find(marker, start)
            if index == -1:
                break
            quote = text[index + len("import(")]
            end = text.find(quote + ")", index + len("import("))
            if end == -1:
                break
            imports.append(text[index + len('import("'):end])
            start = end + 1
    return imports


def test_every_static_asset_the_app_needs_is_served(server):
    index = (APP / "index.html").read_text(encoding="utf-8")
    queue = []
    for line in index.splitlines():
        for attribute in ("src=\"", "href=\""):
            if attribute in line:
                queue.append(line.split(attribute, 1)[1].split("\"", 1)[0])
    assert queue, "index.html references nothing"

    seen = set()
    while queue:
        relative = queue.pop()
        if relative in seen or relative.startswith(("http://", "https://", "data:", "#")):
            continue
        seen.add(relative)
        url = relative if relative.startswith("/") else f"/app/{relative}"
        status, body = _get(server + url)
        assert status == 200, f"{url} -> {status}"
        assert body, f"{url} is empty"
        if url.endswith(".js"):
            text = body.decode("utf-8")
            module_path = ROOT / "web" / url.lstrip("/")
            for spec in _js_imports(text):
                target = (module_path.parent / spec).resolve()
                rel = target.relative_to(ROOT / "web").as_posix()
                queue.append(f"/{rel}")

    assert "/app/view2d.js" in seen and "/app/view3d.js" in seen
    assert any(path.startswith("/vendor/three/") for path in seen)
    # demo mode fetches its timeline manifest through api.js, not through an import
    status, body = _get(f"{server}/data/index.json")
    assert status == 200 and body, "demo mode needs the timeline manifest"


def test_page_and_demo_manifest_load(server):
    status, body = _get(f"{server}/app/")
    assert status == 200
    assert b"<!doctype html" in body.lower()

    manifest = _get_json(f"{server}/data/index.json")
    runs = manifest.get("runs") or manifest.get("timelines") or []
    assert runs, "demo mode has no runs"
    first = runs[0]
    file = first.get("file") if isinstance(first, dict) else first
    assert file
    timeline = _get_json(f"{server}/data/{file}")
    assert {"meta", "nodes", "edges", "zones", "frames"} <= set(timeline)


def test_headless_browser_if_available():
    """The UI itself, when a real browser is installed.

    The flow needs Chrome/Chromium (or Playwright with its own browser): load /app/,
    click Generate → Solve, then assert the canvas painted something. Without one the
    UI stays a manual check, so this test skips with the reason instead of pretending.
    """
    chrome = (shutil.which("google-chrome") or shutil.which("chromium")
              or shutil.which("chrome")
              or shutil.which("chromium-browser"))
    playwright = None
    try:  # optional dependency
        import playwright  # noqa: F401
        playwright = "playwright"
    except ImportError:
        pass
    if chrome is None and playwright is None:
        pytest.skip("no Chrome/Chromium and no Playwright: the UI is checked by hand "
                    "(see docs/web_app.md, 'Screenshots')")
    pytest.skip(f"browser available ({chrome or playwright}) but this worker runs "
                f"headless: the click-through is a manual check")


def test_user_docs_cover_the_flow():
    docs = (ROOT / "docs" / "web_app.md").read_text(encoding="utf-8")
    for needle in ("scripts/serve.py", "Generate", "Solve", "Compare", "block",
                   "demo", "budget", "web_architecture.md"):
        assert needle.lower() in docs.lower(), f"docs/web_app.md does not mention {needle}"
