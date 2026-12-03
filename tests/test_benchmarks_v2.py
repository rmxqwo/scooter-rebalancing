"""Adapter for another team's benchmark set, on a tiny directed city of our own."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("run_v2", ROOT / "scripts/run_benchmarks_v2.py")
v2 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v2)


def city(events=()):
    xy = {"a": (0, 0), "b": (1, 0), "c": (1, 1), "d": (2, 0)}
    weights = {("a", "b"): 1.0, ("b", "a"): 3.0, ("b", "d"): 1.0, ("d", "b"): 1.0,
               ("b", "c"): 2.0, ("c", "b"): 2.0, ("c", "d"): 2.0, ("d", "c"): 2.0}
    return {"id": "easy_test", "period": "night", "deadline_minutes": 540,
            "nodes": [{"id": n, "x_km": x, "y_km": y} for n, (x, y) in xy.items()],
            "edges": [{"id": f"{u}_{w}", "from": u, "to": w, "distance_km": 1.5,
                       "travel_minutes": {"night": t}} for (u, w), t in weights.items()],
            "stations": [{"id": "sa", "node_id": "a", "available": 5, "target": 2},
                         {"id": "sd", "node_id": "d", "available": 0, "target": 3}],
            "trucks": [{"id": "v0", "start_node_id": "a", "capacity": 10, "initial_load": 0}],
            "events": list(events)}


def test_matrix_keeps_the_direction_of_the_roads():
    case = city()
    _, matrix, _ = v2.to_scenario(case, v2.DirectedRoads(case))
    assert matrix.t(0, 3) == 2.0 and matrix.t(3, 0) == 4.0


def solve(case):
    roads = v2.DirectedRoads(case)
    scenario, matrix, station = v2.to_scenario(case, roads)
    plan = v2.to_solution(case, v2.greedy_allocate(scenario, matrix), station)
    return v2.drive(case, roads, plan)


def test_drive_reports_the_real_path():
    solution, replans = solve(city())
    stops = solution["routes"][0]["stops"]
    assert stops[0] == {"station_id": "sa", "pickup": 3, "edge_ids": []}
    assert stops[1] == {"station_id": "sd", "drop": 3, "edge_ids": ["a_b", "b_d"]}
    assert replans == 0


@pytest.mark.parametrize("minute, path, replans", [
    (0.5, ["a_b", "b_c", "c_d"], 1),      # closed while driving a-b: detour from b
    (1.0, ["a_b", "b_c", "c_d"], 1),      # closed exactly on arrival at b
    (1.5, ["a_b", "b_d"], 0),             # already on the road: finishes it
])
def test_closure_is_seen_only_at_its_minute(minute, path, replans):
    solution, count = solve(city([{"at_minute": minute, "edge_ids": ["b_d", "d_b"]}]))
    assert solution["routes"][0]["stops"][1]["edge_ids"] == path
    assert count == replans
