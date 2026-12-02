"""Validate shared scooter benchmark JSON files with the Python standard library."""

import argparse
import json
import math
from collections import deque
from pathlib import Path

REQUIRED_FIELDS = ("nodes", "edges", "zones", "vans", "depot", "slot", "traffic", "params", "events")
ROAD_TYPES = {"center", "arterial", "residential"}
ZONE_TYPES = {"residential", "transport_hub", "university", "business", "mall", "park", "nightlife"}


def _is_number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _connected(adjacency, blocked):
    if not adjacency:
        return False
    start = next(iter(adjacency))
    visited = {start}
    pending = deque([start])
    while pending:
        node = pending.popleft()
        for neighbor in adjacency[node]:
            road = (min(node, neighbor), max(node, neighbor))
            if neighbor not in visited and road not in blocked:
                visited.add(neighbor)
                pending.append(neighbor)
    return len(visited) == len(adjacency)


def check_benchmark(data: dict) -> list[str]:
    """Return human-readable validation errors for a decoded benchmark."""
    if not isinstance(data, dict):
        return ["benchmark must be an object"]
    errors = [f"missing field: {field}" for field in REQUIRED_FIELDS if field not in data]
    for field in ("nodes", "edges", "zones", "vans", "events"):
        if field in data and (
            not isinstance(data[field], list)
            or any(not isinstance(item, dict) for item in data[field])
        ):
            errors.append(f"{field} must be a list of objects")
    if errors:
        return errors

    coordinates = {}
    for index, node in enumerate(data["nodes"]):
        node_id = node.get("id")
        x, y = node.get("x"), node.get("y")
        if type(node_id) is not int:
            errors.append(f"node {index}: id must be an integer")
        elif node_id in coordinates:
            errors.append(f"node {index}: duplicate id {node_id}")
        else:
            valid_coordinates = _is_number(x) and _is_number(y)
            if not valid_coordinates:
                errors.append(f"node {node_id}: x and y must be finite numbers")
            coordinates[node_id] = (x, y) if valid_coordinates else None

    adjacency = {node: set() for node in coordinates}
    roads = set()
    for index, edge in enumerate(data["edges"]):
        u, v = edge.get("u"), edge.get("v")
        if type(u) is not int or type(v) is not int or u not in coordinates or v not in coordinates:
            errors.append(f"edge {index}: unknown endpoint")
        elif u == v:
            errors.append(f"edge {index}: self-loop at {u}")
        else:
            road = (min(u, v), max(u, v))
            if road in roads:
                errors.append(f"edge {index}: duplicate undirected edge {road}")
            roads.add(road)
            adjacency[u].add(v)
            adjacency[v].add(u)
            length = edge.get("length_km")
            if not _is_number(length) or length < 0:
                errors.append(f"edge {index}: length_km must be a non-negative number")
            elif coordinates[u] is not None and coordinates[v] is not None:
                if length < math.dist(coordinates[u], coordinates[v]) - 1e-3:
                    errors.append(f"edge {index}: length_km is below Euclidean distance")
        base_time = edge.get("base_time_min")
        if not _is_number(base_time) or base_time <= 0:
            errors.append(f"edge {index}: base_time_min must be positive")
        category = edge.get("category")
        if not isinstance(category, str) or category not in ROAD_TYPES:
            errors.append(f"edge {index}: invalid category")

    blocked = set()
    for index, event in enumerate(data["events"]):
        u, v = event.get("u"), event.get("v")
        road = (min(u, v), max(u, v)) if type(u) is int and type(v) is int else None
        if road not in roads:
            errors.append(f"event {index}: unknown edge")
        else:
            blocked.add(road)
        time = event.get("time_min")
        if not _is_number(time) or time < 0:
            errors.append(f"event {index}: time_min must be a non-negative number")
        if event.get("type") not in ("block_edge", "unblock_edge"):
            errors.append(f"event {index}: invalid type")

    if not _connected(adjacency, set()):
        errors.append("road graph is disconnected")
    elif blocked and not _connected(adjacency, blocked):
        errors.append("road graph is disconnected with event roads blocked")

    total_scooters = total_target = 0
    for index, zone in enumerate(data["zones"]):
        node = zone.get("node")
        if type(node) is not int or node not in coordinates:
            errors.append(f"zone {index}: unknown node")
        zone_type = zone.get("type")
        if not isinstance(zone_type, str) or zone_type not in ZONE_TYPES:
            errors.append(f"zone {index}: invalid type")
        scooters, target = zone.get("scooters"), zone.get("target")
        if type(scooters) is not int or type(target) is not int or min(scooters, target) < 0:
            errors.append(f"zone {index}: scooters and target must be non-negative integers")
        else:
            total_scooters += scooters
            total_target += target
    if total_scooters != total_target:
        errors.append(f"sum of scooters ({total_scooters}) differs from targets ({total_target})")

    for index, van in enumerate(data["vans"]):
        start = van.get("start_node")
        if type(start) is not int or start not in coordinates:
            errors.append(f"van {index}: unknown start_node")
        load, capacity = van.get("initial_load"), van.get("capacity")
        if type(load) is not int or type(capacity) is not int or not 0 <= load <= capacity:
            errors.append(f"van {index}: initial_load must be between zero and capacity")
    depot = data["depot"]
    if type(depot) is not int or depot not in coordinates:
        errors.append("unknown depot node")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    failed = False
    for path in args.files:
        try:
            errors = check_benchmark(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as error:
            errors = [str(error)]
        if errors:
            failed = True
            for error in errors:
                print(f"{path}: {error}")
        else:
            print(f"OK {path}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
