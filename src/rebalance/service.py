"""Python service layer for the web app (contract: docs/web_api.md).

Pure, JSON-serialisable functions used by the HTTP server (task 057) and tested
without a server: list benchmarks, generate a city, solve a plan, simulate a
timeline, compare algorithms.

Nothing here keeps global state or touches the filesystem; every call is
deterministic for its seed.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

from .allocation import greedy_allocate
from .generator import generate_scenario
from .io import routes_from_json, routes_to_json
from .metrics import evaluate, validate
from .optimizer import genetic_algorithm, hybrid, simulated_annealing
from .pathfinding import scenario_matrix
from .scenario import RoadEvent, Scenario
from .simulation import Simulation

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_IDS = ("easy", "medium", "hard")
ALGORITHMS = ("Greedy", "SA", "GA", "Hybrid")
BUDGETS = ("fast", "full")

OPTIMIZERS = {"SA": simulated_annealing, "GA": genetic_algorithm, "Hybrid": hybrid}
FAST = {"SA": {"iterations": 5_000}, "GA": {"generations": 30},
        "Hybrid": {"generations": 20, "sa_iterations": 3_000}}
FULL = {"SA": {"iterations": 50_000}, "GA": {"generations": 150}, "Hybrid": {}}


class ServiceError(ValueError):
    """Bad input; `field` names the offending request field (HTTP 400/422)."""

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.field = field


# ------------------------------------------------------------------- helpers


def _benchmark_path(bench_id: str) -> Path:
    return ROOT / "benchmarks" / f"{bench_id}.json"


def _as_scenario(data: dict) -> Scenario:
    if not isinstance(data, dict):
        raise ServiceError("scenario must be an object", "scenario")
    try:
        return Scenario.from_dict(data)
    except (KeyError, TypeError, ValueError) as exc:
        raise ServiceError(f"invalid scenario: {exc}", "scenario") from exc


def _as_plan(plan) -> list:
    if not isinstance(plan, list):
        raise ServiceError("plan must be a list of routes", "plan")
    try:
        return routes_from_json(plan)
    except (KeyError, TypeError, ValueError) as exc:
        raise ServiceError(f"invalid plan: {exc}", "plan") from exc


def _check_algo(algo: str) -> None:
    if algo not in ALGORITHMS:
        raise ServiceError(f"unknown algorithm {algo!r}", "algo")


def _check_budget(budget: str) -> None:
    if budget not in BUDGETS:
        raise ServiceError(f"unknown budget {budget!r}", "budget")


def _clamp_int(params: dict, key: str, default: int, low: int, high: int) -> int:
    value = params.get(key, default)
    try:
        value = int(value)
    except (TypeError, ValueError) as exc:
        raise ServiceError(f"{key} must be an integer", key) from exc
    return max(low, min(high, value))


def _clamp_float(params: dict, key: str, default: float, low: float, high: float) -> float:
    value = params.get(key, default)
    try:
        value = float(value)
    except (TypeError, ValueError) as exc:
        raise ServiceError(f"{key} must be a number", key) from exc
    if not math.isfinite(value):
        raise ServiceError(f"{key} must be finite", key)
    return max(low, min(high, value))


def _metrics(scen: Scenario, routes: list, matrix, runtime_ms: float) -> dict:
    ok, errors = validate(scen, routes)
    metrics = evaluate(scen, routes, matrix)
    return {
        "makespan_min": round(metrics.makespan_min, 2),
        "total_distance_km": round(metrics.total_distance_km, 2),
        "total_time_min": round(metrics.total_time_min, 2),
        "runtime_ms": round(runtime_ms, 2),
        "valid": bool(ok),
        "errors": list(errors),
    }


def _frame(sim: Simulation) -> dict:
    vans = []
    for agent in sim.vans:
        x, y = sim.van_position(agent)
        vans.append({"id": sim.scenario.vans[agent.idx].id, "x": x, "y": y,
                     "load": agent.load, "state": agent.state})
    return {
        "t": sim.t,
        "vans": vans,
        "zones": {str(zone.node): zone.scooters for zone in sim.zones.values()},
        "blocked": [list(edge) for edge in sorted(sim.city.blocked_edges())],
    }


# ------------------------------------------------------------------ the API


def list_benchmarks() -> list[dict]:
    """The three frozen benchmarks with the counts the UI shows."""
    benchmarks = []
    for bench_id in BENCHMARK_IDS:
        data = json.loads(_benchmark_path(bench_id).read_text(encoding="utf-8"))
        benchmarks.append({
            "id": bench_id,
            "nodes": len(data["nodes"]),
            "zones": len(data["zones"]),
            "vans": len(data["vans"]),
            "scooters": sum(int(zone["scooters"]) for zone in data["zones"]),
        })
    return benchmarks


def load_benchmark_dict(bench_id: str) -> dict:
    """Raw benchmark JSON, exactly the format of docs/benchmark_format.md."""
    if bench_id not in BENCHMARK_IDS:
        raise ServiceError(f"unknown benchmark {bench_id!r}", "benchmark")
    return json.loads(_benchmark_path(bench_id).read_text(encoding="utf-8"))


def generate(params: dict) -> dict:
    """Generate a city and return {"scenario", "summary"} (inputs clamped)."""
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise ServiceError("params must be an object", "params")

    rows = _clamp_int(params, "rows", 8, 3, 20)
    cols = _clamp_int(params, "cols", 8, 3, 20)
    nodes = rows * cols
    zones = _clamp_int(params, "zones", 30, 2, max(2, nodes - 1))
    vans = _clamp_int(params, "vans", 3, 1, 10)
    scooters = _clamp_int(params, "scooters", 175, 10, 2_000)
    blocks = _clamp_int(params, "blocks", 1, 0, 5)
    capacity = _clamp_int(params, "capacity", 10, 1, 50)
    imbalance = _clamp_float(params, "imbalance", 0.7, 0.0, 1.0)
    try:
        seed = int(params.get("seed", 0))
    except (TypeError, ValueError) as exc:
        raise ServiceError("seed must be an integer", "seed") from exc

    scenario = generate_scenario(
        name="generated", rows=rows, cols=cols, n_zones=zones, n_vans=vans,
        n_scooters=scooters, seed=seed, imbalance_level=imbalance,
        n_block_events=blocks, van_capacity=capacity,
    )
    data = scenario.to_dict()
    summary = {
        "nodes": len(scenario.city.nodes),
        "edges": len(scenario.city.edges),
        "zones": len(scenario.zones),
        "vans": len(scenario.vans),
        "scooters": sum(zone.scooters for zone in scenario.zones.values()),
        "to_move": sum(abs(value) for value in scenario.imbalance().values()) // 2,
        "blocks": len(scenario.events),
    }
    return {"scenario": data, "summary": summary}


def solve(scenario: dict, algo: str, seed: int = 0, budget: str = "fast") -> dict:
    """Build a plan and its metrics; `budget` fast/full follows docs/web_api.md."""
    _check_algo(algo)
    _check_budget(budget)
    scen = _as_scenario(scenario)

    if budget == "full" and (len(scen.city.nodes) > 400
                             or sum(zone.scooters for zone in scen.zones.values()) > 2_000):
        raise ServiceError("full budget is not allowed for large scenarios", "budget")

    started = time.perf_counter()
    matrix = scenario_matrix(scen)
    if algo == "Greedy":
        routes = greedy_allocate(scen, matrix)
    else:
        params = dict(FULL[algo] if budget == "full" else FAST[algo])
        routes = OPTIMIZERS[algo](scen, matrix, seed=int(seed), **params).routes
    runtime_ms = (time.perf_counter() - started) * 1000.0

    return {"plan": routes_to_json(routes),
            "metrics": _metrics(scen, routes, matrix, runtime_ms)}


def _merge_events(scen: Scenario, extra_events: list | None) -> list[RoadEvent]:
    merged = list(scen.events)
    for index, event in enumerate(extra_events or []):
        if not isinstance(event, dict):
            raise ServiceError(f"extra_events[{index}] must be an object", "extra_events")
        try:
            t = float(event["t"])
            u = int(event["u"])
            v = int(event["v"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ServiceError(f"extra_events[{index}] needs t, u, v", "extra_events") from exc
        kind = event.get("type", "block_edge")
        if kind not in ("block_edge", "unblock_edge"):
            raise ServiceError(f"extra_events[{index}].type is unknown", "extra_events")
        if not math.isfinite(t) or t < 0:
            raise ServiceError(f"extra_events[{index}].t must be >= 0", "extra_events")
        if u not in scen.city.nodes or v not in scen.city.nodes or not scen.city.has_edge(u, v):
            raise ServiceError(f"extra_events[{index}] is not a road", "extra_events")
        merged.append(RoadEvent(t, u, v, kind))
    return sorted(merged, key=lambda road_event: road_event.time_min)


def _assert_connected(scen: Scenario, events: list[RoadEvent]) -> None:
    city = scen.city.copy()
    for event in events:
        if event.type == "block_edge":
            city.block(event.u, event.v)
        else:
            city.unblock(event.u, event.v)
    if not city.is_connected(ignore_blocked=True):
        raise ServiceError("these blocks would disconnect the city graph", "extra_events")


def simulate(scenario: dict, plan: list, extra_events: list | None = None,
             reoptimize: bool = False, dt: float = 0.5) -> dict:
    """Replay the plan with road-block events and return the sim.json timeline."""
    scen = _as_scenario(scenario)
    routes = _as_plan(plan)
    try:
        dt = float(dt)
    except (TypeError, ValueError) as exc:
        raise ServiceError("dt must be a number of minutes", "dt") from exc
    if not math.isfinite(dt) or dt <= 0:
        raise ServiceError("dt must be a positive finite number", "dt")

    events = _merge_events(scen, extra_events)
    _assert_connected(scen, events)
    scen.events = events

    sim = Simulation(scen, routes, reoptimize=bool(reoptimize))
    frames = [_frame(sim)]
    while not sim.done:
        if sim.t >= 10_000:
            raise ServiceError("simulation did not finish within 10,000 minutes", "scenario")
        sim.step(dt)
        frames.append(_frame(sim))

    result = sim.result()
    frames[-1]["t"] = result.makespan_min
    static = scen.to_dict()
    timeline = {
        "meta": {
            "bench": scen.name,
            "algo": None,
            "seed": static.get("seed"),
            "reoptimize": bool(reoptimize),
            "dt": dt,
            "makespan_min": result.makespan_min,
            "balanced": result.balanced,
            "frames": len(frames),
        },
        "nodes": static["nodes"],
        "edges": static["edges"],
        "zones": static["zones"],
        "frames": frames,
        "events": [{"t": event.time_min, "type": event.type, "u": event.u, "v": event.v}
                   for event in events],
        "replans": [{"t": record.time_min, "van": scen.vans[record.van].id,
                     "edge": list(record.edge), "old_path": record.old_path,
                     "new_path": record.new_path, "ms": round(record.ms, 3),
                     "expanded": record.expanded, "ok": record.ok}
                    for record in sim.replans],
    }
    return {
        "timeline": timeline,
        "metrics": {
            "sim_makespan_min": round(result.makespan_min, 6),
            "replans": len(sim.replans),
            "balanced": bool(result.balanced),
        },
    }


def compare(scenario: dict, algos: list[str], seed: int = 0,
            budget: str = "fast") -> dict:
    """Solve with several algorithms and report plan + simulated makespan."""
    if not isinstance(algos, list) or not algos:
        raise ServiceError("algos must be a non-empty list", "algos")
    for algo in algos:
        _check_algo(algo)
    _check_budget(budget)

    scen = _as_scenario(scenario)
    results = []
    for algo in algos:
        solved = solve(scenario, algo, seed=seed, budget=budget)
        routes = routes_from_json(solved["plan"])
        simulated = Simulation(scen, routes).run()
        results.append({
            "algo": algo,
            "metrics": solved["metrics"],
            "sim_makespan_min": round(simulated.makespan_min, 2),
        })
    return {"results": results}
