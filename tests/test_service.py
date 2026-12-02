"""Tests for the web service layer (task 056, contract docs/web_api.md)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance import service  # noqa: E402
from rebalance.io import routes_from_json  # noqa: E402
from rebalance.metrics import evaluate  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.scenario import Scenario  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402


def _validator():
    path = ROOT / "scripts" / "validate_benchmark.py"
    spec = importlib.util.spec_from_file_location("validate_benchmark", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _small(**overrides):
    params = {"rows": 4, "cols": 4, "zones": 8, "vans": 2,
              "scooters": 40, "blocks": 0, "seed": 3}
    params.update(overrides)
    return service.generate(params)["scenario"]


def test_list_benchmarks_has_the_three_ids():
    ids = {bench["id"] for bench in service.list_benchmarks()}
    assert {"easy", "medium", "hard"} <= ids
    assert all(bench["nodes"] > 0 and bench["vans"] > 0 for bench in service.list_benchmarks())


def test_generate_defaults_are_valid():
    result = service.generate({})
    errors = _validator().check_benchmark(result["scenario"])
    assert errors == []
    summary = result["summary"]
    assert summary["nodes"] == len(result["scenario"]["nodes"])
    assert summary["zones"] == len(result["scenario"]["zones"])
    assert summary["vans"] == len(result["scenario"]["vans"])
    assert summary["to_move"] > 0


def test_generate_clamps_out_of_range_input():
    result = service.generate({"rows": 99, "cols": 1, "zones": 9999, "vans": 99,
                               "scooters": 99999, "imbalance": 9, "blocks": 99,
                               "capacity": 999, "seed": 1})
    scenario = result["scenario"]
    summary = result["summary"]

    assert summary["nodes"] == 60            # rows 20 × cols 3
    assert summary["zones"] <= 59
    assert summary["vans"] == 10
    assert summary["scooters"] == 2000
    assert summary["blocks"] <= 5
    assert scenario["params"]["return_to_depot"] is False
    assert all(van["capacity"] <= 50 for van in scenario["vans"])
    assert _validator().check_benchmark(scenario) == []


def test_solve_all_algorithms_fast():
    scenario = _small()
    for algo in ("Greedy", "SA", "GA", "Hybrid"):
        result = service.solve(scenario, algo, seed=0, budget="fast")
        metrics = result["metrics"]
        assert metrics["valid"], (algo, metrics["errors"])
        assert metrics["runtime_ms"] < 3000, (algo, metrics["runtime_ms"])
        routes = routes_from_json(result["plan"])
        assert routes and any(routes)


def test_solve_rejects_unknown_algo_and_budget():
    scenario = _small()
    with pytest.raises(service.ServiceError) as exc:
        service.solve(scenario, "Banana")
    assert exc.value.field == "algo"

    with pytest.raises(service.ServiceError) as exc:
        service.solve(scenario, "Greedy", budget="turbo")
    assert exc.value.field == "budget"


def test_simulate_reproduces_plan_metrics_without_blocks():
    scenario = _small()
    plan = service.solve(scenario, "Greedy", budget="fast")["plan"]

    result = service.simulate(scenario, plan)
    scen = Scenario.from_dict(scenario)
    expected = evaluate(scen, routes_from_json(plan), scenario_matrix(scen)).makespan_min

    assert abs(result["metrics"]["sim_makespan_min"] - expected) < 1e-6
    assert result["metrics"]["balanced"] is True
    assert len(result["timeline"]["frames"]) > 1


def test_extra_block_at_five_minutes_replans():
    scenario = _small(rows=8, cols=8, zones=12, vans=2, scooters=60)
    plan = service.solve(scenario, "Greedy", budget="fast")["plan"]

    probe = Simulation(Scenario.from_dict(scenario), routes_from_json(plan))
    while probe.t < 5 and not probe.done:
        probe.step(0.5)
    driving = [van for van in probe.vans if van.state == "driving" and len(van.path) >= 3]
    assert driving, "no van is driving at t=5"
    u, v = driving[0].path[-2], driving[0].path[-1]

    result = service.simulate(scenario, plan, extra_events=[
        {"t": 5, "type": "block_edge", "u": u, "v": v},
    ])

    assert result["metrics"]["replans"] >= 1
    assert result["metrics"]["balanced"] is True


def test_disconnecting_block_is_rejected():
    scenario = _small()
    plan = service.solve(scenario, "Greedy", budget="fast")["plan"]
    scen = Scenario.from_dict(scenario)

    bridge = None
    for edge in list(scen.city.edges):
        probe = scen.city.copy()
        probe.block(*edge)
        if not probe.is_connected(ignore_blocked=True):
            bridge = edge
            break
    assert bridge is not None, "the city has no bridge edge to test"

    with pytest.raises(service.ServiceError) as exc:
        service.simulate(scenario, plan, extra_events=[
            {"t": 1, "type": "block_edge", "u": bridge[0], "v": bridge[1]},
        ])
    assert exc.value.field == "extra_events"


def test_outputs_are_json_serialisable():
    scenario = _small()
    plan = service.solve(scenario, "Greedy", budget="fast")["plan"]
    for payload in (service.generate({}), service.solve(scenario, "Greedy"),
                    service.simulate(scenario, plan),
                    service.compare(scenario, ["Greedy", "SA"])):
        assert json.loads(json.dumps(payload)) == payload


def test_compare_runs_several_algorithms():
    scenario = _small()
    result = service.compare(scenario, ["Greedy", "SA"], seed=0, budget="fast")

    assert [entry["algo"] for entry in result["results"]] == ["Greedy", "SA"]
    for entry in result["results"]:
        assert entry["metrics"]["valid"], entry["metrics"]["errors"]
        assert entry["sim_makespan_min"] > 0
