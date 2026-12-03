"""Shortest paths on the city graph: Dijkstra and A*.

Cost of a path = sum of edge travel times in the city's current slot.
Blocked edges are ignored.

A* heuristic
------------
    h(n) = euclid_km(n, goal) / v_max

where v_max = max over edges of length_km / (base_time_min * min traffic
multiplier). No edge can be traversed faster than v_max and every road is at
least as long as the straight line between its ends, so h(n) never
over-estimates the true remaining time -> the heuristic is *admissible* and
A* returns optimal paths (same cost as Dijkstra).
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

from .city import City


@dataclass
class PathResult:
    path: list[int]            # node sequence, empty if no path
    time_min: float            # total travel time (inf if no path)
    length_km: float           # total length
    expanded: int              # number of nodes popped from the priority queue
    found: bool = True


def _reconstruct(parent: dict[int, int], src: int, dst: int) -> list[int]:
    path = [dst]
    while path[-1] != src:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def _path_length(city: City, path: list[int]) -> float:
    return math.fsum(city.edge(a, b).length_km for a, b in zip(path, path[1:]))


def _search(city: City, src: int, dst: int, h) -> PathResult:
    """Generic best-first search (Dijkstra when h == 0, A* otherwise)."""
    g = {src: 0.0}
    parent: dict[int, int] = {}
    closed: set[int] = set()
    pq = [(h(src), 0.0, src)]
    expanded = 0
    while pq:
        f, gu, u = heapq.heappop(pq)
        if u in closed:
            continue
        closed.add(u)
        expanded += 1
        if u == dst:
            path = _reconstruct(parent, src, dst)
            return PathResult(path, gu, _path_length(city, path), expanded)
        for v, e in city.neighbors(u):
            if v in closed:
                continue
            nv = gu + e.base_time_min * city.traffic[city.slot][e.category]
            if nv < g.get(v, math.inf):
                g[v] = nv
                parent[v] = u
                heapq.heappush(pq, (nv + h(v), nv, v))
    return PathResult([], math.inf, math.inf, expanded, found=False)


def dijkstra(city: City, src: int, dst: int) -> PathResult:
    """Uniform-cost search from src to dst."""
    return _search(city, src, dst, lambda n: 0.0)


def astar(city: City, src: int, dst: int, v_max: float | None = None) -> PathResult:
    """A* with the admissible straight-line / max-speed heuristic."""
    v_max = v_max or city.max_speed_km_per_min()
    goal = city.nodes[dst]

    def h(n: int) -> float:
        node = city.nodes[n]
        return math.hypot(node.x - goal.x, node.y - goal.y) / v_max

    return _search(city, src, dst, h)


def dijkstra_all(city: City, src: int) -> tuple[dict[int, float], dict[int, int]]:
    """One-to-all Dijkstra: (time to every reachable node, parent pointers)."""
    dist = {src: 0.0}
    parent: dict[int, int] = {}
    pq = [(0.0, src)]
    done: set[int] = set()
    while pq:
        d, u = heapq.heappop(pq)
        if u in done:
            continue
        done.add(u)
        for v, e in city.neighbors(u):
            nd = d + e.base_time_min * city.traffic[city.slot][e.category]
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd, v))
    return dist, parent


@dataclass
class TravelMatrix:
    """Pairwise travel time / distance / path between a set of key nodes."""
    nodes: list[int]
    time: dict[int, dict[int, float]] = field(default_factory=dict)
    dist: dict[int, dict[int, float]] = field(default_factory=dict)
    paths: dict[int, dict[int, list[int]]] = field(default_factory=dict)

    def t(self, a: int, b: int) -> float:
        return self.time[a][b]

    def d(self, a: int, b: int) -> float:
        return self.dist[a][b]

    def path(self, a: int, b: int) -> list[int]:
        return self.paths[a][b]


def build_matrix(city: City, nodes: list[int]) -> TravelMatrix:
    """Time/distance matrix between `nodes` (depot, van starts, zones).

    Runs one-to-all Dijkstra from every key node: O(k * E log V).
    Distance is the length (km) of the fastest path. Unreachable = inf.
    """
    nodes = list(dict.fromkeys(nodes))
    m = TravelMatrix(nodes)
    for a in nodes:
        dist, parent = dijkstra_all(city, a)
        m.time[a], m.dist[a], m.paths[a] = {}, {}, {}
        for b in nodes:
            if b in dist:
                p = _reconstruct(parent, a, b) if b != a else [a]
                m.time[a][b] = dist[b]
                m.dist[a][b] = _path_length(city, p)
                m.paths[a][b] = p
            else:
                m.time[a][b] = m.dist[a][b] = math.inf
                m.paths[a][b] = []
    return m


def scenario_matrix(scenario) -> TravelMatrix:
    """Matrix over depot, van start nodes and all zones of a scenario."""
    key = [scenario.depot] + [v.start_node for v in scenario.vans] + list(scenario.zones)
    return build_matrix(scenario.city, key)
