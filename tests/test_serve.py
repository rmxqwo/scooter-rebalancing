"""Tests for the stdlib web server (task 057)."""
from __future__ import annotations

import importlib.util
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("serve", ROOT / "scripts" / "serve.py")
serve = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(serve)

sys.path.insert(0, str(ROOT / "src"))
from rebalance import service  # noqa: E402
from rebalance.io import routes_from_json  # noqa: E402
from rebalance.scenario import Scenario  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

SERVER = serve.build_server("127.0.0.1", 0)
PORT = SERVER.server_address[1]
BASE = f"http://127.0.0.1:{PORT}"


@pytest.fixture(scope="module", autouse=True)
def running_server():
    thread = threading.Thread(target=SERVER.serve_forever, daemon=True)
    thread.start()
    yield
    SERVER.shutdown()
    SERVER.server_close()
    thread.join(timeout=5)


def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=60) as response:
            return response.status, response.headers.get("Content-Type", ""), response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("Content-Type", ""), error.read()


def post(path, payload=None, raw=None):
    data = raw if raw is not None else json.dumps(payload).encode()
    request = urllib.request.Request(BASE + path, data=data,
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        body = error.read()
        try:
            return error.code, json.loads(body)
        except json.JSONDecodeError:
            return error.code, {}


def _small_scenario():
    status, payload = post("/api/generate", {"rows": 8, "cols": 8, "zones": 12, "vans": 2,
                                             "scooters": 60, "blocks": 0, "seed": 3})
    assert status == 200, payload
    return payload["scenario"]


def test_health_and_benchmarks():
    status, _, body = get("/api/health")
    assert status == 200
    assert json.loads(body) == {"ok": True, "version": "1"}

    status, _, body = get("/api/benchmarks")
    assert status == 200
    ids = {bench["id"] for bench in json.loads(body)["benchmarks"]}
    assert {"easy", "medium", "hard"} <= ids

    status, _, body = get("/api/benchmarks/hard")
    assert status == 200
    assert len(json.loads(body)["nodes"]) == 100


def test_generate_solve_simulate_compare():
    scenario = _small_scenario()

    status, solved = post("/api/solve", {"scenario": scenario, "algo": "Greedy", "budget": "fast"})
    assert status == 200
    assert solved["metrics"]["valid"] is True

    status, solved_ga = post("/api/solve", {"scenario": scenario, "algo": "GA", "seed": 0, "budget": "fast"})
    assert status == 200
    assert solved_ga["metrics"]["valid"] is True

    status, simulated = post("/api/simulate", {"scenario": scenario, "plan": solved["plan"]})
    assert status == 200
    assert simulated["metrics"]["balanced"] is True
    assert simulated["timeline"]["frames"]

    status, compared = post("/api/compare", {"scenario": scenario, "algos": ["Greedy", "SA"],
                                             "budget": "fast"})
    assert status == 200
    assert [row["algo"] for row in compared["results"]] == ["Greedy", "SA"]


def test_extra_block_replans_through_the_api():
    scenario = _small_scenario()
    _, solved = post("/api/solve", {"scenario": scenario, "algo": "Greedy", "budget": "fast"})

    probe = Simulation(Scenario.from_dict(scenario), routes_from_json(solved["plan"]))
    while probe.t < 5 and not probe.done:
        probe.step(0.5)
    driving = [van for van in probe.vans if van.state == "driving" and len(van.path) >= 3]
    assert driving
    u, v = driving[0].path[-2], driving[0].path[-1]

    status, simulated = post("/api/simulate", {
        "scenario": scenario, "plan": solved["plan"],
        "extra_events": [{"t": 5, "type": "block_edge", "u": u, "v": v}],
    })
    assert status == 200
    assert simulated["metrics"]["replans"] >= 1


def test_bad_json_is_400_and_disconnect_is_422():
    status, payload = post("/api/solve", raw=b"{not json")
    assert status == 400
    assert "error" in payload

    scenario = _small_scenario()
    _, solved = post("/api/solve", {"scenario": scenario, "algo": "Greedy", "budget": "fast"})

    scen = Scenario.from_dict(scenario)
    bridge = None
    for edge in list(scen.city.edges):
        probe = scen.city.copy()
        probe.block(*edge)
        if not probe.is_connected(ignore_blocked=True):
            bridge = edge
            break
    assert bridge is not None

    status, payload = post("/api/simulate", {
        "scenario": scenario, "plan": solved["plan"],
        "extra_events": [{"t": 1, "type": "block_edge", "u": bridge[0], "v": bridge[1]}],
    })
    assert status == 422
    assert payload["field"] == "extra_events"


def test_static_files_and_mime_types():
    status, content_type, body = get("/app/index.html")
    assert status == 200
    assert "text/html" in content_type
    assert b"<html" in body.lower()

    status, content_type, body = get("/app/app.js")
    assert status == 200
    assert "text/javascript" in content_type
    assert body

    with urllib.request.urlopen(BASE + "/", timeout=30) as response:
        assert response.status == 200
        assert response.geturl().endswith("/app/")

    status, _, _ = get("/../src/rebalance/service.py")
    assert status == 404


def _headers(path, extra=None):
    request = urllib.request.Request(BASE + path, headers=extra or {})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.headers
    except urllib.error.HTTPError as error:
        return error.code, error.headers


def test_cache_control_headers():
    _, headers = _headers("/app/app.js")
    assert "no-cache" in headers["Cache-Control"] or "no-store" in headers["Cache-Control"]

    _, headers = _headers("/vendor/three/three.module.min.js")
    assert "max-age" in headers["Cache-Control"]

    _, headers = _headers("/api/health")
    assert "no-store" in headers["Cache-Control"]

    status, headers = _headers("/app/app.js")
    assert status == 200
    status, _ = _headers("/app/app.js", {"If-Modified-Since": headers["Last-Modified"]})
    assert status in (200, 304)
