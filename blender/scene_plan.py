"""Turn `sim.json` into a renderer-agnostic scene plan (pure Python, no bpy).

The plan is the contract between our data and the 3D renderer (a Blender script
or a three.js viewer). Units are metres, `z = 0` is the ground.

    python blender/scene_plan.py results/sim.json

The plan has three parts:

* `objects` — static geometry: roads (width by category), zone discs coloured by
  type, vans coloured by id, depot if the export carries one;
* `frames`  — `seconds * fps` frames with van positions, zone heights, blocked
  roads and a wall clock, so the whole night fits into `seconds`;
* `camera`  — orbit centre, radius and height that cover the city bounding box.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
from pathlib import Path

ROAD_WIDTH_M = {"center": 9.0, "arterial": 6.0, "residential": 4.0}
ZONE_COLORS = {
    "residential": "#90be6d",
    "transport_hub": "#577590",
    "university": "#f9c74f",
    "business": "#4d908e",
    "mall": "#f9844a",
    "park": "#43aa8b",
    "nightlife": "#9b5de5",
}
VAN_COLORS = ("#e63946", "#1d3557", "#2a9d8f", "#f4a261", "#6a4c93", "#457b9d")
HEIGHT_PER_SCOOTER_M = 1.5
ZONE_RADIUS_M = 70.0


def load_sim(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _clock(minutes: float) -> str:
    total = 22 * 60 + int(minutes)
    return f"{total // 60:02d}:{total % 60:02d}"


def _blocked_at(events: list[dict], t: float) -> list[list[int]]:
    """Roads closed at time `t`, derived from the event list (no frame lag)."""
    blocked: set[tuple[int, int]] = set()
    for event in sorted(events, key=lambda item: item["t"]):
        if event["t"] > t + 1e-9:
            break
        key = tuple(sorted((event["u"], event["v"])))
        if event["type"] == "block_edge":
            blocked.add(key)
        else:
            blocked.discard(key)
    return [list(key) for key in sorted(blocked)]


def _camera(nodes: dict[int, tuple[float, float]], margin: float = 1.15) -> dict:
    xs = [x for x, _ in nodes.values()]
    ys = [y for _, y in nodes.values()]
    centre = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0.0]
    radius = 0.5 * math.hypot(max(xs) - min(xs), max(ys) - min(ys)) * margin
    return {"centre": centre, "radius": radius, "height": radius * 0.8}


def plan_scene(sim: dict, seconds: int = 24, fps: int = 24) -> dict:
    nodes = {node["id"]: (node["x"] * 1000.0, node["y"] * 1000.0) for node in sim["nodes"]}

    roads = []
    for edge in sim["edges"]:
        a = nodes[edge["u"]]
        b = nodes[edge["v"]]
        roads.append({
            "a": [a[0], a[1], 0.0],
            "b": [b[0], b[1], 0.0],
            "width": ROAD_WIDTH_M.get(edge["category"], 5.0),
            "category": edge["category"],
        })

    zones = []
    for zone in sim["zones"]:
        x, y = nodes[zone["node"]]
        zones.append({
            "node": zone["node"],
            "type": zone["type"],
            "position": [x, y, 0.0],
            "color": ZONE_COLORS.get(zone["type"], "#b0bec5"),
            "radius": ZONE_RADIUS_M,
        })

    van_ids = [van["id"] for van in sim["frames"][0]["vans"]]
    vans = [{"id": van_id, "color": VAN_COLORS[i % len(VAN_COLORS)]}
            for i, van_id in enumerate(van_ids)]

    depot = None
    if isinstance(sim.get("depot"), int) and sim["depot"] in nodes:
        x, y = nodes[sim["depot"]]
        depot = {"node": sim["depot"], "position": [x, y, 0.0]}

    sim_frames = sim["frames"]
    times = [frame["t"] for frame in sim_frames]
    night = times[-1]
    count = seconds * fps
    events = sim.get("events", [])

    frames = []
    for i in range(count):
        t = night * i / max(1, count - 1)
        k = max(0, min(bisect.bisect_right(times, t + 1e-9) - 1, len(sim_frames) - 1))
        current = sim_frames[k]
        if k + 1 < len(sim_frames) and current["t"] < t:
            following = sim_frames[k + 1]
            span = following["t"] - current["t"]
            alpha = (t - current["t"]) / span if span > 0 else 0.0
        else:
            following, alpha = current, 0.0

        frame_vans = []
        for van, nxt in zip(current["vans"], following["vans"]):
            x = van["x"] * 1000.0 + (nxt["x"] - van["x"]) * 1000.0 * alpha
            y = van["y"] * 1000.0 + (nxt["y"] - van["y"]) * 1000.0 * alpha
            frame_vans.append({"id": van["id"], "position": [x, y, 0.0]})

        heights = {}
        for node, scooters in current["zones"].items():
            following_scooters = following["zones"].get(node, scooters)
            value = scooters + (following_scooters - scooters) * alpha
            heights[node] = max(0.0, value) * HEIGHT_PER_SCOOTER_M

        frames.append({
            "t": round(t, 4),
            "clock": _clock(t),
            "vans": frame_vans,
            "zone_heights": heights,
            "blocked": _blocked_at(events, t),
        })

    return {
        "objects": {"roads": roads, "zones": zones, "vans": vans, "depot": depot},
        "frames": frames,
        "camera": _camera(nodes),
        "meta": {"seconds": seconds, "fps": fps, "night_minutes": night},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim", help="path to sim.json")
    parser.add_argument("--seconds", type=int, default=24)
    parser.add_argument("--fps", type=int, default=24)
    args = parser.parse_args()

    plan = plan_scene(load_sim(args.sim), seconds=args.seconds, fps=args.fps)
    print(f"roads: {len(plan['objects']['roads'])}")
    print(f"zones: {len(plan['objects']['zones'])}")
    print(f"vans: {len(plan['objects']['vans'])}")
    print(f"frames: {len(plan['frames'])}")
    print(f"camera radius: {plan['camera']['radius']:.0f} m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
