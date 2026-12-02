import json
from math import dist
from pathlib import Path
from statistics import mean

import pytest

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"


def _benchmark(name):
    return json.loads((BENCHMARKS / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(params=["easy", "medium", "hard"])
def data(request):
    return _benchmark(request.param)


def test_residential_zones_are_farther_from_the_city_center(data):
    coordinates = {node["id"]: (node["x"], node["y"]) for node in data["nodes"]}
    center = tuple((min(axis) + max(axis)) / 2 for axis in zip(*coordinates.values()))
    distances = [
        (zone["type"], dist(coordinates[zone["node"]], center))
        for zone in data["zones"]
    ]
    residential = mean(distance for category, distance in distances if category == "residential")
    central = mean(distance for category, distance in distances
                   if category in {"business", "mall", "nightlife"})
    assert residential > central


def test_center_roads_are_slower_than_arterial_roads(data):
    traffic = data["traffic"][data["slot"]]
    speeds = {
        category: mean(edge["length_km"] / (edge["base_time_min"] * traffic[category])
                       for edge in data["edges"] if edge["category"] == category)
        for category in ("center", "arterial")
    }
    assert speeds["center"] < speeds["arterial"]


def test_morning_targets_favor_hubs_and_universities(data):
    assert data["target_slot"] == "morning"
    zones = [zone for zone in data["zones"] if zone["type"] in {"transport_hub", "university"}]
    assert sum(zone["target"] for zone in zones) >= sum(zone["scooters"] for zone in zones)


def test_zone_imbalances_do_not_exceed_25_scooters(data):
    imbalances = [abs(zone["scooters"] - zone["target"]) for zone in data["zones"]]
    assert max(imbalances) <= 25


def test_hard_benchmark_has_at_least_100_scooters_to_move():
    surplus = sum(max(zone["scooters"] - zone["target"], 0)
                  for zone in _benchmark("hard")["zones"])
    assert surplus >= 100
