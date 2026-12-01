"""City road network: an undirected weighted graph.

Nodes live on a plane (x, y in km). Every edge is a road with a length, a
free-flow travel time and a category. The *effective* travel time of an edge
depends on the current time slot (traffic):

    time(edge, slot) = edge.base_time_min * traffic[slot][edge.category]

A road can be blocked (accident, repair). Blocked edges are skipped by all
path-finding algorithms.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Iterator

SLOTS = ("morning", "daytime", "evening", "night")
CATEGORIES = ("center", "arterial", "residential")

# Traffic multipliers per slot and road category (1.0 = free flow).
DEFAULT_TRAFFIC: dict[str, dict[str, float]] = {
    "morning": {"center": 1.8, "arterial": 1.6, "residential": 1.2},
    "daytime": {"center": 1.5, "arterial": 1.3, "residential": 1.1},
    "evening": {"center": 1.9, "arterial": 1.7, "residential": 1.3},
    "night": {"center": 1.0, "arterial": 1.0, "residential": 1.0},
}


def edge_key(u: int, v: int) -> tuple[int, int]:
    """Canonical key of an undirected edge."""
    return (u, v) if u < v else (v, u)


@dataclass
class Node:
    id: int
    x: float  # km
    y: float  # km


@dataclass
class Edge:
    u: int
    v: int
    length_km: float
    base_time_min: float
    category: str = "residential"
    blocked: bool = False

    @property
    def key(self) -> tuple[int, int]:
        return edge_key(self.u, self.v)


@dataclass
class City:
    """Undirected road graph with slot-dependent traffic and road blocks."""

    nodes: dict[int, Node] = field(default_factory=dict)
    edges: dict[tuple[int, int], Edge] = field(default_factory=dict)
    adj: dict[int, list[int]] = field(default_factory=dict)
    traffic: dict[str, dict[str, float]] = field(
        default_factory=lambda: {s: dict(m) for s, m in DEFAULT_TRAFFIC.items()}
    )
    slot: str = "night"

    # ------------------------------------------------------------------ build
    def add_node(self, node_id: int, x: float, y: float) -> None:
        self.nodes[node_id] = Node(node_id, x, y)
        self.adj.setdefault(node_id, [])

    def add_edge(self, u: int, v: int, length_km: float, base_time_min: float,
                 category: str = "residential") -> Edge:
        if u == v:
            raise ValueError("self-loops are not allowed")
        key = edge_key(u, v)
        e = Edge(key[0], key[1], length_km, base_time_min, category)
        if key not in self.edges:
            self.adj[u].append(v)
            self.adj[v].append(u)
        self.edges[key] = e
        return e

    def remove_edge(self, u: int, v: int) -> None:
        key = edge_key(u, v)
        if key in self.edges:
            del self.edges[key]
            self.adj[u].remove(v)
            self.adj[v].remove(u)

    # ------------------------------------------------------------------ query
    def edge(self, u: int, v: int) -> Edge:
        return self.edges[edge_key(u, v)]

    def has_edge(self, u: int, v: int) -> bool:
        return edge_key(u, v) in self.edges

    def edge_time(self, u: int, v: int, slot: str | None = None) -> float:
        """Travel time (minutes) of edge (u, v) in the given (or current) slot."""
        e = self.edge(u, v)
        return e.base_time_min * self.traffic[slot or self.slot][e.category]

    def neighbors(self, u: int) -> Iterator[tuple[int, Edge]]:
        """Yield (neighbor, edge) for all *open* (not blocked) roads from u."""
        for v in self.adj[u]:
            e = self.edges[edge_key(u, v)]
            if not e.blocked:
                yield v, e

    def euclid_km(self, a: int, b: int) -> float:
        na, nb = self.nodes[a], self.nodes[b]
        return math.hypot(na.x - nb.x, na.y - nb.y)

    def max_speed_km_per_min(self) -> float:
        """Upper bound on speed over all edges and all slots.

        Uses the *smallest* traffic multiplier of each category, so it is valid
        whatever the slot is. Used by the A* heuristic (admissibility).
        """
        best = 1e-9
        for e in self.edges.values():
            min_mult = min(self.traffic[s][e.category] for s in self.traffic)
            best = max(best, e.length_km / (e.base_time_min * min_mult))
        return best

    # ----------------------------------------------------------- road blocks
    def block(self, u: int, v: int) -> None:
        self.edge(u, v).blocked = True

    def unblock(self, u: int, v: int) -> None:
        self.edge(u, v).blocked = False

    def blocked_edges(self) -> list[tuple[int, int]]:
        return [k for k, e in self.edges.items() if e.blocked]

    def set_slot(self, slot: str) -> None:
        if slot not in self.traffic:
            raise ValueError(f"unknown slot {slot}")
        self.slot = slot

    # ------------------------------------------------------------- structure
    def is_connected(self, ignore_blocked: bool = False) -> bool:
        """BFS connectivity check (optionally treating blocked roads as absent)."""
        if not self.nodes:
            return True
        start = next(iter(self.nodes))
        seen = {start}
        q = deque([start])
        while q:
            u = q.popleft()
            for v in self.adj[u]:
                if ignore_blocked and self.edges[edge_key(u, v)].blocked:
                    continue
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return len(seen) == len(self.nodes)

    def copy(self) -> "City":
        c = City(traffic={s: dict(m) for s, m in self.traffic.items()}, slot=self.slot)
        for n in self.nodes.values():
            c.add_node(n.id, n.x, n.y)
        for e in self.edges.values():
            ne = c.add_edge(e.u, e.v, e.length_km, e.base_time_min, e.category)
            ne.blocked = e.blocked
        return c

    # ------------------------------------------------------------ serialise
    def to_dict(self) -> dict:
        return {
            "nodes": [{"id": n.id, "x": round(n.x, 4), "y": round(n.y, 4)}
                      for n in self.nodes.values()],
            "edges": [{"u": e.u, "v": e.v, "length_km": round(e.length_km, 4),
                       "base_time_min": round(e.base_time_min, 4),
                       "category": e.category}
                      for e in self.edges.values()],
            "traffic": self.traffic,
        }

    @classmethod
    def from_dict(cls, d: dict, slot: str = "night") -> "City":
        traffic = d.get("traffic") or DEFAULT_TRAFFIC
        c = cls(traffic={s: dict(m) for s, m in traffic.items()}, slot=slot)
        for n in d["nodes"]:
            c.add_node(int(n["id"]), float(n["x"]), float(n["y"]))
        for e in d["edges"]:
            c.add_edge(int(e["u"]), int(e["v"]), float(e["length_km"]),
                       float(e["base_time_min"]), e.get("category", "residential"))
        return c
