"""Realism checks for the frozen benchmarks (task 010, Role 1).

The checks read `benchmarks/*.json` directly: no generator, no city model, no
regeneration. They are inequalities, not exact numbers, so the file stays a
guard rail rather than a snapshot.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = ("easy", "medium", "hard")
COMMERCIAL = ("business", "mall", "nightlife")
HUBS = ("transport_hub", "university")


def load(name: str) -> dict:
    return json.loads((ROOT / "benchmarks" / f"{name}.json").read_text(encoding="utf-8"))


def centre(bench: dict) -> tuple[float, float]:
    xs = [node["x"] for node in bench["nodes"]]
    ys = [node["y"] for node in bench["nodes"]]
    return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0


def distance_to_centre(bench: dict, node_id: int) -> float:
    node = next(node for node in bench["nodes"] if node["id"] == node_id)
    cx, cy = centre(bench)
    return ((node["x"] - cx) ** 2 + (node["y"] - cy) ** 2) ** 0.5


def zone_distances(bench: dict, types) -> list[float]:
    return [distance_to_centre(bench, zone["node"])
            for zone in bench["zones"] if zone["type"] in types]


def mean(values: list[float]) -> float:
    return sum(values) / len(values)


@pytest.mark.parametrize("name", BENCHMARKS)
def test_residential_zones_are_farther_from_the_centre(name):
    bench = load(name)
    residential = zone_distances(bench, ("residential",))
    commercial = zone_distances(bench, COMMERCIAL)

    assert residential and commercial, "benchmark has no residential or commercial zones"
    assert mean(residential) > mean(commercial), (
        f"{name}: residential at {mean(residential):.2f} km, "
        f"commercial at {mean(commercial):.2f} km"
    )


@pytest.mark.parametrize("name", BENCHMARKS)
def test_centre_roads_are_slower_than_arterials(name):
    bench = load(name)
    speeds: dict[str, list[float]] = {}
    for edge in bench["edges"]:
        speeds.setdefault(edge["category"], []).append(edge["length_km"] / edge["base_time_min"])

    assert speeds.get("center") and speeds.get("arterial")
    assert mean(speeds["center"]) < mean(speeds["arterial"]), (
        f"{name}: centre {mean(speeds['center']):.2f} km/min, "
        f"arterial {mean(speeds['arterial']):.2f} km/min"
    )


@pytest.mark.parametrize("name", BENCHMARKS)
def test_morning_targets_favour_hubs_and_universities(name):
    bench = load(name)
    hubs = [zone for zone in bench["zones"] if zone["type"] in HUBS]

    assert hubs, "benchmark has no hubs"
    assert sum(zone["target"] for zone in hubs) >= sum(zone["scooters"] for zone in hubs)


@pytest.mark.parametrize("name", BENCHMARKS)
def test_no_single_zone_carries_an_absurd_imbalance(name):
    bench = load(name)
    worst = max(abs(zone["scooters"] - zone["target"]) for zone in bench["zones"])

    assert worst <= 25, f"{name}: one zone has imbalance {worst}"


def test_hard_has_a_large_total_surplus():
    bench = load("hard")
    surplus = sum(zone["scooters"] - zone["target"]
                  for zone in bench["zones"] if zone["scooters"] > zone["target"])

    assert surplus >= 100, f"hard is supposed to move >= 100 scooters, got {surplus}"


@pytest.mark.parametrize("name", BENCHMARKS)
def test_imbalances_sum_to_zero(name):
    bench = load(name)
    imbalances = [zone["scooters"] - zone["target"] for zone in bench["zones"]]

    assert sum(imbalances) == 0
    assert all(zone["scooters"] >= 0 and zone["target"] >= 0 for zone in bench["zones"])
