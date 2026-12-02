"""ALT landmark bounds for shortest-time routing on undirected roads."""

from __future__ import annotations

import math

from .city import City
from .pathfinding import PathResult, _search, dijkstra_all

LandmarkTable = dict[int, dict[int, float]]


def choose_landmarks(city: City, k: int = 4) -> LandmarkTable:
    """Precompute distances from k landmarks chosen farthest from the current set."""
    nearest = dict.fromkeys(sorted(city.nodes), math.inf)
    table: LandmarkTable = {}
    for _ in range(min(k, len(nearest))):
        landmark = max(nearest, key=nearest.__getitem__)
        distances, _ = dijkstra_all(city, landmark)
        table[landmark] = distances
        del nearest[landmark]
        for node in nearest:
            nearest[node] = min(nearest[node], distances.get(node, math.inf))
    return table


def alt_astar(city: City, src: int, dst: int, landmarks_table: LandmarkTable) -> PathResult:
    """Search with the maximum absolute difference in landmark distances.

    A table computed before road closures remains admissible and consistent:
    closures remove connections and can only increase travel times. Rebuild the
    table before searching roads that became faster or reopened after table
    construction.
    """
    goal_distances = [
        (distances, distances[dst])
        for distances in landmarks_table.values()
        if dst in distances
    ]

    def h(node: int) -> float:
        return max(
            (abs(goal - distances[node]) for distances, goal in goal_distances
             if node in distances),
            default=0.0,
        )

    return _search(city, src, dst, h)
