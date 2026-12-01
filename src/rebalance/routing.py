"""Route sheets: expand a sequence of zones into full road paths with timing.

For each van the sheet lists every leg:
    from -> to, node path, travel time, distance, arrival time,
    service time, departure time, delta, load after the stop.
Paths are computed with A* on the city's current traffic and road blocks.
"""
from __future__ import annotations

from .pathfinding import astar
from .scenario import Scenario, Routes


def route_sheet(scenario: Scenario, van_idx: int, route) -> dict:
    city = scenario.city
    van = scenario.vans[van_idx]
    svc = scenario.service_time_per_scooter_min
    v_max = city.max_speed_km_per_min()
    node, t, load, dist = van.start_node, 0.0, van.initial_load, 0.0
    legs = []
    stops = list(route)
    if scenario.return_to_depot and stops:
        stops.append((scenario.depot, 0))
    for z, delta in stops:
        res = astar(city, node, z, v_max)
        arrive = t + res.time_min
        service = svc * abs(delta)
        load += delta
        legs.append({
            "from": node, "to": z, "path": res.path,
            "travel_min": round(res.time_min, 3), "distance_km": round(res.length_km, 3),
            "arrive_min": round(arrive, 3), "service_min": round(service, 3),
            "depart_min": round(arrive + service, 3), "delta": delta, "load_after": load,
            "zone_type": scenario.zones[z].type if z in scenario.zones else "depot",
        })
        t = arrive + service
        dist += res.length_km
        node = z
    return {"van": van.id, "start_node": van.start_node, "legs": legs,
            "finish_min": round(t, 3), "distance_km": round(dist, 3)}


def route_sheets(scenario: Scenario, routes: Routes) -> list[dict]:
    return [route_sheet(scenario, i, r) for i, r in enumerate(routes)]


def format_route_sheet(sheet: dict) -> str:
    """Human-readable text version of one route sheet."""
    lines = [f"Van {sheet['van']} (start node {sheet['start_node']})"]
    for k, leg in enumerate(sheet["legs"], 1):
        act = f"pick {leg['delta']}" if leg["delta"] > 0 else (
            f"drop {-leg['delta']}" if leg["delta"] < 0 else "return")
        lines.append(
            f"  {k:2d}. {leg['from']:>3} -> {leg['to']:>3} [{leg['zone_type']}] "
            f"{leg['travel_min']:6.2f} min {leg['distance_km']:5.2f} km | "
            f"arrive {leg['arrive_min']:7.2f} | {act:<8} load {leg['load_after']:2d} | "
            f"path {'-'.join(map(str, leg['path']))}")
    lines.append(f"  finish {sheet['finish_min']:.2f} min, distance {sheet['distance_km']:.2f} km")
    return "\n".join(lines)
