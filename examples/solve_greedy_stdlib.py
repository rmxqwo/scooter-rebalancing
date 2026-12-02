"""Solve a shared scooter benchmark with the Python standard library."""

import argparse
import heapq
import json
import math
from pathlib import Path


def _travel_from(graph, start):
    times = {start: 0.0}
    distances = {start: 0.0}
    pending = [(0.0, start)]
    while pending:
        time, node = heapq.heappop(pending)
        if time > times[node]:
            continue
        for neighbor, road_time, length in graph[node]:
            arrival = time + road_time
            if arrival < times.get(neighbor, math.inf):
                times[neighbor] = arrival
                distances[neighbor] = distances[node] + length
                heapq.heappush(pending, (arrival, neighbor))
    return times, distances


def solve(data):
    """Return a greedy plan and its full-precision planned metrics."""
    slot = data.get("slot", "night")
    traffic = data["traffic"][slot]
    graph = {node["id"]: [] for node in data["nodes"]}
    for edge in data["edges"]:
        u, v = edge["u"], edge["v"]
        travel_time = edge["base_time_min"] * traffic[edge["category"]]
        length = edge["length_km"]
        graph[u].append((v, travel_time, length))
        graph[v].append((u, travel_time, length))

    vans = data["vans"]
    depot = data["depot"]
    params = data.get("params", {})
    service = params.get("service_time_per_scooter_min", 0.5)
    key_nodes = {depot, *(van["start_node"] for van in vans),
                 *(zone["node"] for zone in data["zones"])}
    matrix = {node: _travel_from(graph, node) for node in key_nodes}
    surplus = {}
    deficit = {}
    for zone in data["zones"]:
        imbalance = zone["scooters"] - zone["target"]
        if imbalance > 0:
            surplus[zone["node"]] = imbalance
        elif imbalance < 0:
            deficit[zone["node"]] = -imbalance

    routes = [[] for _ in vans]
    nodes = [van["start_node"] for van in vans]
    loads = [van.get("initial_load", 0) for van in vans]
    finishes = [0.0] * len(vans)
    distances = [0.0] * len(vans)
    available = [(0.0, index) for index in range(len(vans))]
    heapq.heapify(available)
    while available and (surplus or deficit):
        time, index = heapq.heappop(available)
        load = loads[index]
        capacity = vans[index].get("capacity", 10)
        if load < capacity and surplus:
            remaining, amount, sign = surplus, capacity - load, 1
        elif load > 0 and deficit:
            remaining, amount, sign = deficit, load, -1
        else:
            continue

        times, lengths = matrix[nodes[index]]
        zone = min(remaining, key=lambda node: (times.get(node, math.inf), node))
        if zone not in times:
            raise ValueError(f"zone {zone} is unreachable from node {nodes[index]}")
        quantity = min(amount, remaining[zone])
        remaining[zone] -= quantity
        if remaining[zone] == 0:
            del remaining[zone]
        routes[index].append({"zone": zone, "delta": sign * quantity})
        loads[index] += sign * quantity
        nodes[index] = zone
        finishes[index] = time + times[zone] + service * quantity
        distances[index] += lengths[zone]
        heapq.heappush(available, (finishes[index], index))

    if surplus or deficit:
        raise ValueError("the available vans could not balance all zones")
    if params.get("return_to_depot", False):
        for index, route in enumerate(routes):
            if route:
                times, lengths = matrix[nodes[index]]
                finishes[index] += times[depot]
                distances[index] += lengths[depot]
    return {
        "plan": routes,
        "metrics": {"makespan_min": max(finishes, default=0.0),
                    "total_distance_km": sum(distances)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = solve(json.loads(args.benchmark.read_text(encoding="utf-8")))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    metrics = result["metrics"]
    print(f"makespan_min={metrics['makespan_min']:.6f} "
          f"total_distance_km={metrics['total_distance_km']:.6f}")


if __name__ == "__main__":
    main()
