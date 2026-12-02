import random
from pathlib import Path
from statistics import mean

import pytest

from rebalance.io import load_benchmark
from rebalance.landmarks import alt_astar, choose_landmarks
from rebalance.pathfinding import astar, dijkstra

HARD = Path(__file__).resolve().parents[1] / "benchmarks" / "hard.json"


def test_alt_is_optimal_before_and_after_closures():
    scenario = load_benchmark(HARD)
    city = scenario.city
    table = choose_landmarks(city)
    nodes = sorted(city.nodes)
    rng = random.Random(0)
    pairs = [rng.sample(nodes, 2) for _ in range(200)]
    alt_expanded = []
    straight_expanded = []
    assert len(table) == 4

    for source, target in pairs:
        alt = alt_astar(city, source, target, table)
        assert alt.time_min == pytest.approx(dijkstra(city, source, target).time_min, abs=1e-9)
        alt_expanded.append(alt.expanded)
        straight_expanded.append(astar(city, source, target).expanded)
    assert mean(alt_expanded) < mean(straight_expanded)

    for event in scenario.events:
        city.block(event.u, event.v)
    for source, target in pairs:
        alt = alt_astar(city, source, target, table)
        assert alt.time_min == pytest.approx(dijkstra(city, source, target).time_min, abs=1e-9)


def test_landmarks_on_disconnected_and_empty_graphs(easy):
    scenario, _ = easy
    city = scenario.city
    isolated = max(city.nodes)
    for neighbor in list(city.adj[isolated]):
        city.block(isolated, neighbor)
    table = choose_landmarks(city, k=2)
    assert isolated in table
    source = min(city.nodes)
    assert not alt_astar(city, source, isolated, table).found
    assert alt_astar(city, source, source, table).path == [source]
    assert choose_landmarks(type(city)()) == {}
    assert choose_landmarks(city, k=0) == {}
