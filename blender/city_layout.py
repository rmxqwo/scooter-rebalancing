"""City layout for the 3D scene from `sim.json` (pure Python, no bpy).

Turns a simulation timeline plus `scene_plan.plan_scene` output into a complete,
renderer-ready description: road strips, building lots, scooter pads, truck
tracks and per-frame overlay text. The Blender stage only instantiates it.

Units: 1 unit = 10 m (sim km x 100), z up, angles in radians, counter-clockwise
from +x. All per-frame lists have `seconds * fps` entries, in step with
`plan_scene(...)["frames"]`.

    python blender/city_layout.py web/data/hard_ga.json
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from assets import ASSET_SPECS  # noqa: E402
from scene_plan import VAN_COLORS, plan_scene  # noqa: E402

UNITS_PER_KM = 100.0
UNITS_PER_M = 0.1

# Stylised scale (readability over realism): the city is ~9 km wide, so every asset is drawn
# bigger than life. build_scene.py uses the same factors, and every footprint below already
# includes them, so nothing drawn overlaps a road or a neighbour.
ROAD_SCALE = 6.0
BUILDING_SCALE = 5.0
TREE_SCALE = 4.0
DEPOT_SCALE = 4.0
TRUCK_SCALE = 16.0
SCOOTER_SCALE = 14.0

ROAD_WIDTH = {"arterial": 1.2, "center": 1.0, "residential": 0.8}
DEFAULT_ROAD_WIDTH = 0.8
ROAD_MARGIN = 1.2
BUILDING_GAP = 1.5
LANE_DASH = 3.0
LANE_PERIOD = 8.0

# zone type -> asset name from blender/assets.py (`park` = trees + benches)
ZONE_BUILDING = {
    "residential": "apartments",
    "business": "office_tower",
    "mall": "mall",
    "university": "university",
    "transport_hub": "station",
    "nightlife": "cafe",
    "park": "park",
}

PARK_HALF = 9.0


def _native_half(name: str) -> float:
    return max(ASSET_SPECS[name]["footprint"]) / 2


# asset -> half-size of its (scaled) square footprint, in units
HALF_SIZE = {name: round(_native_half(name) * BUILDING_SCALE, 2) for name in (
    "cottage", "two_storey", "row_houses", "apartments", "office_tower", "mall", "university",
    "station", "cafe")}
HALF_SIZE["park"] = PARK_HALF
TREE_HALF = round(_native_half("tree_round") * TREE_SCALE * 1.2, 2)
DEPOT_HALF = round(_native_half("depot") * DEPOT_SCALE, 2)

PAD_COLS, PAD_ROWS = 5, 3
PAD_SPACING = (2.8, 6.4)  # between scooter slots: across x, along y (scooters point along +y)
PAD_HALF = ((PAD_COLS - 1) * PAD_SPACING[0] / 2 + 2.0, (PAD_ROWS - 1) * PAD_SPACING[1] / 2 + 3.2)
MAX_VISIBLE = PAD_COLS * PAD_ROWS
MAX_CARGO = 10
MAX_HOP = 3

CELL_STEP = 34.0
MAX_FILLER = 900
MAX_TREES = 900


# --------------------------------------------------------------------------- geometry

def point_segment_distance(px, py, ax, ay, bx, by) -> float:
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _segment_hits_rect(ax, ay, bx, by, hx, hy) -> bool:
    """Liang-Barsky clip of a segment against the rect [-hx, hx] x [-hy, hy]."""
    t0, t1 = 0.0, 1.0
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax + hx), (dx, hx - ax), (-dy, ay + hy), (dy, hy - ay)):
        if p == 0:
            if q < 0:
                return False
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return False
    return True


def rect_segment_distance(cx, cy, hx, hy, ax, ay, bx, by) -> float:
    """Distance between an axis-aligned rect (centre, half extents) and a segment."""
    ax, ay, bx, by = ax - cx, ay - cy, bx - cx, by - cy
    if _segment_hits_rect(ax, ay, bx, by, hx, hy):
        return 0.0
    best = min(math.hypot(max(abs(x) - hx, 0.0), max(abs(y) - hy, 0.0))
               for x, y in ((ax, ay), (bx, by)))
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            best = min(best, point_segment_distance(sx, sy, ax, ay, bx, by))
    return best


def rects_overlap(a: tuple, b: tuple, gap: float = 0.0) -> bool:
    """Rects are (cx, cy, hx, hy)."""
    return (abs(a[0] - b[0]) < a[2] + b[2] + gap) and (abs(a[1] - b[1]) < a[3] + b[3] + gap)


class _Grid:
    """Tiny bucket index over axis-aligned boxes."""

    def __init__(self, cell: float = 40.0):
        self.cell = cell
        self.buckets: dict[tuple[int, int], list[int]] = {}

    def _keys(self, x0, y0, x1, y1):
        c = self.cell
        for i in range(int(math.floor(x0 / c)), int(math.floor(x1 / c)) + 1):
            for j in range(int(math.floor(y0 / c)), int(math.floor(y1 / c)) + 1):
                yield i, j

    def add(self, item: int, x0, y0, x1, y1) -> None:
        for key in self._keys(x0, y0, x1, y1):
            self.buckets.setdefault(key, []).append(item)

    def near(self, x0, y0, x1, y1) -> set[int]:
        found: set[int] = set()
        for key in self._keys(x0, y0, x1, y1):
            found.update(self.buckets.get(key, ()))
        return found


class _World:
    """Road segments plus already placed rects, with clearance queries."""

    def __init__(self, strips: list[dict]):
        self.strips = strips
        self.road_grid = _Grid()
        for i, s in enumerate(strips):
            (ax, ay), (bx, by) = s["a"][:2], s["b"][:2]
            self.road_grid.add(i, min(ax, bx) - 3, min(ay, by) - 3, max(ax, bx) + 3, max(ay, by) + 3)
        self.rects: list[tuple] = []
        self.rect_grid = _Grid()

    def road_clear(self, cx, cy, hx, hy, extra: float) -> bool:
        for i in self.road_grid.near(cx - hx - 4, cy - hy - 4, cx + hx + 4, cy + hy + 4):
            s = self.strips[i]
            need = s["draw_width"] / 2 + extra
            if rect_segment_distance(cx, cy, hx, hy, *s["a"][:2], *s["b"][:2]) < need:
                return False
        return True

    def rect_clear(self, rect: tuple, gap: float) -> bool:
        cx, cy, hx, hy = rect
        for i in self.rect_grid.near(cx - hx - 8, cy - hy - 8, cx + hx + 8, cy + hy + 8):
            if rects_overlap(rect, self.rects[i], gap):
                return False
        return True

    def add_rect(self, rect: tuple) -> None:
        cx, cy, hx, hy = rect
        self.rect_grid.add(len(self.rects), cx - hx, cy - hy, cx + hx, cy + hy)
        self.rects.append(rect)

    def nearest_road_angle(self, x, y) -> float | None:
        best, angle = None, None
        candidates = self.road_grid.near(x - 40, y - 40, x + 40, y + 40) or range(len(self.strips))
        for i in candidates:
            (ax, ay), (bx, by) = self.strips[i]["a"][:2], self.strips[i]["b"][:2]
            d = point_segment_distance(x, y, ax, ay, bx, by)
            if best is None or d < best:
                dx, dy = bx - ax, by - ay
                length2 = dx * dx + dy * dy
                t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length2))
                best, angle = d, math.atan2(ay + t * dy - y, ax + t * dx - x)
        return angle


def _quarter_turns(angle: float) -> float:
    return round(angle / (math.pi / 2)) * (math.pi / 2)


# --------------------------------------------------------------------------- helpers

def _nodes(sim: dict) -> dict[int, tuple[float, float]]:
    return {n["id"]: (n["x"] * UNITS_PER_KM, n["y"] * UNITS_PER_KM) for n in sim["nodes"]}


def _frame_index(sim: dict, count: int) -> list[int]:
    """Sim snapshot index for each video frame (same time mapping as scene_plan)."""
    times = [f["t"] for f in sim["frames"]]
    night = times[-1]
    return [max(0, min(bisect.bisect_right(times, night * i / max(1, count - 1) + 1e-9) - 1,
                       len(times) - 1)) for i in range(count)]


def road_strips(sim: dict) -> list[dict]:
    nodes = _nodes(sim)
    strips = []
    for index, edge in enumerate(sim["edges"]):
        (ax, ay), (bx, by) = nodes[edge["u"]], nodes[edge["v"]]
        length = math.hypot(bx - ax, by - ay)
        angle = math.atan2(by - ay, bx - ax)
        width = ROAD_WIDTH.get(edge["category"], DEFAULT_ROAD_WIDTH)
        marks = []
        if edge["category"] == "arterial" and length > 0:
            lead = width * ROAD_SCALE / 2 + 1.0
            s = lead
            while s + LANE_DASH <= length - lead:
                m = s + LANE_DASH / 2
                marks.append({"position": [ax + math.cos(angle) * m, ay + math.sin(angle) * m, 0.0],
                              "length": LANE_DASH, "rotation": angle})
                s += LANE_PERIOD
        strips.append({
            "index": index, "u": edge["u"], "v": edge["v"], "category": edge["category"],
            "a": [ax, ay, 0.0], "b": [bx, by, 0.0],
            "centre": [(ax + bx) / 2, (ay + by) / 2, 0.0],
            "length": length, "rotation": angle, "width": width,
            "draw_width": width * ROAD_SCALE, "lane_marks": marks,
        })
    return strips


# --------------------------------------------------------------------------- zone sites

def depot_position(sim: dict) -> tuple[float, float]:
    """Where the trucks start: the exported depot node, else the first van position."""
    nodes = _nodes(sim)
    depot = sim.get("depot")
    if isinstance(depot, int) and depot in nodes:
        return nodes[depot]
    van = sim["frames"][0]["vans"][0]
    return van["x"] * UNITS_PER_KM, van["y"] * UNITS_PER_KM


def _depot_rect(sim: dict) -> tuple:
    x, y = depot_position(sim)
    return (x, y, DEPOT_HALF, DEPOT_HALF)


def _zone_sites(sim: dict, strips: list[dict]) -> tuple[list[dict], _World]:
    """Place pad + building for every zone (deterministic, seed independent)."""
    nodes = _nodes(sim)
    world = _World(strips)
    world.add_rect(_depot_rect(sim))
    incident: dict[int, list[float]] = {}
    for s in strips:
        incident.setdefault(s["u"], []).append(s["rotation"])
        incident.setdefault(s["v"], []).append(s["rotation"] + math.pi)

    sites = []
    for zone in sorted(sim["zones"], key=lambda z: z["node"]):
        nx, ny = nodes[zone["node"]]
        roads = incident.get(zone["node"], [])
        kind = ZONE_BUILDING.get(zone["type"], "two_storey")
        bh = HALF_SIZE[kind]

        def gap_score(angle: float) -> float:
            if not roads:
                return math.pi
            return min(abs((angle - r + math.pi) % (2 * math.pi) - math.pi) for r in roads)

        angles = sorted((2 * math.pi * k / 16 for k in range(16)), key=lambda a: -gap_score(a))
        site = None
        for dist_cap, extra in ((70.0, ROAD_MARGIN), (140.0, 0.2)):
            for angle in angles:
                ux, uy = math.cos(angle), math.sin(angle)
                d = 6.0
                while d <= dist_cap and site is None:
                    pad = (nx + ux * d, ny + uy * d, *PAD_HALF)
                    if world.road_clear(*pad, extra) and world.rect_clear(pad, BUILDING_GAP):
                        reach = abs(ux) * PAD_HALF[0] + abs(uy) * PAD_HALF[1]
                        g = BUILDING_GAP
                        while g <= 12.0 and site is None:
                            r = reach + bh + g
                            b = (pad[0] + ux * r, pad[1] + uy * r, bh, bh)
                            if (world.road_clear(*b, extra) and world.rect_clear(b, BUILDING_GAP)
                                    and not rects_overlap(b, pad, BUILDING_GAP)):
                                site = (pad, b, angle)
                            g += 1.0
                    d += 2.0
                if site:
                    break
            if site:
                break
        if site is None:
            raise ValueError(f"no free space for zone at node {zone['node']}")
        pad, b, angle = site
        world.add_rect(pad)
        world.add_rect(b)
        sites.append({"zone": zone, "kind": kind, "pad": pad, "building": b, "angle": angle})
    return sites, world


# --------------------------------------------------------------------------- buildings

FILLER_FILL = 0.8  # share of grid cells that get a building in the first pass


def _filler_kind(rng: random.Random, near: float) -> str:
    roll = rng.random()
    if roll < 0.07:
        return "park"
    roll = rng.random()
    if near < 0.3:
        return "office_tower" if roll < 0.55 else "apartments"
    if near < 0.65:
        return "row_houses" if roll < 0.4 else ("apartments" if roll < 0.75 else "two_storey")
    return "two_storey" if roll < 0.5 else ("cottage" if roll < 0.8 else "row_houses")


def building_lots(sim: dict, seed: int = 0, max_buildings: int = MAX_FILLER,
                  max_trees: int = MAX_TREES) -> list[dict]:
    """Buildings (`kind == "building"`, `park` included) and trees (`kind == "tree"`), no overlaps.

    Pavement belongs under buildings only; everything else is grass with trees. Sizes are
    already scaled by BUILDING_SCALE / TREE_SCALE.
    """
    rng = random.Random(seed)
    strips = road_strips(sim)
    sites, world = _zone_sites(sim, strips)
    base = list(world.rects)
    nodes = _nodes(sim)
    xs = [p[0] for p in nodes.values()]
    ys = [p[1] for p in nodes.values()]
    cx0, cy0 = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    radius = max(1.0, 0.5 * math.hypot(max(xs) - min(xs), max(ys) - min(ys)))

    lots: list[dict] = []
    for site in sites:
        bx, by, h, _ = site["building"]
        px, py = site["pad"][:2]
        lots.append({
            "kind": "building", "type": site["kind"], "zone_node": site["zone"]["node"],
            "position": [bx, by, 0.0], "half_size": h,
            "rotation": _quarter_turns(math.atan2(py - by, px - bx)),
            "variant": rng.randrange(4),
        })

    margin = CELL_STEP
    fillers: list[tuple] = []

    def try_filler(px, py, kind, variant) -> bool:
        h = HALF_SIZE[kind]
        rect = (px, py, h, h)
        if world.road_clear(*rect, ROAD_MARGIN) and world.rect_clear(rect, BUILDING_GAP):
            world.add_rect(rect)
            fillers.append((px, py, h, kind, variant))
            return True
        return False

    missed: list[tuple] = []
    y = min(ys) - margin
    while y <= max(ys) + margin:
        x = min(xs) - margin
        while x <= max(xs) + margin:
            px = x + rng.uniform(-0.2, 0.2) * CELL_STEP
            py = y + rng.uniform(-0.2, 0.2) * CELL_STEP
            near = math.hypot(px - cx0, py - cy0) / radius
            kind = _filler_kind(rng, near)
            variant = rng.randrange(4)
            if rng.random() < FILLER_FILL:
                if not try_filler(px, py, kind, variant):
                    missed.append((px, py, variant))
            else:
                missed.append((px, py, variant))
            x += CELL_STEP
        y += CELL_STEP
    # second pass: small buildings in cells the first pass left empty, so blocks do not stay bare
    for px, py, variant in missed:
        for kind in ("two_storey", "cottage"):
            if try_filler(px, py, kind, variant):
                break

    if len(fillers) > max_buildings:
        fillers = sorted(rng.sample(fillers, max_buildings))
    # rebuild the occupancy so trees only see surviving buildings
    world.rects, world.rect_grid = [], _Grid()
    for rect in base:
        world.add_rect(rect)
    for px, py, h, kind, variant in fillers:
        world.add_rect((px, py, h, h))
        angle = world.nearest_road_angle(px, py)
        lots.append({
            "kind": "building", "type": kind, "zone_node": None,
            "position": [px, py, 0.0], "half_size": h,
            "rotation": _quarter_turns(angle) if angle is not None else 0.0,
            "variant": variant,
        })

    trees: list[dict] = []

    def try_tree(tx: float, ty: float) -> None:
        rect = (tx, ty, TREE_HALF, TREE_HALF)
        if world.road_clear(*rect, 0.6) and world.rect_clear(rect, 0.4):
            world.add_rect(rect)
            trees.append({
                "kind": "tree", "type": "pine" if rng.random() < 0.5 else "round",
                "position": [tx, ty, 0.0], "half_size": TREE_HALF,
                "rotation": rng.choice([0.0, math.pi / 2, math.pi, 3 * math.pi / 2]),
                "scale": round(rng.uniform(0.8, 1.2), 3),
            })

    step = CELL_STEP / 2
    y = min(ys) - margin
    while y <= max(ys) + margin and len(trees) < max_trees:
        x = min(xs) - margin
        while x <= max(xs) + margin and len(trees) < max_trees:
            px = x + step / 2 + rng.uniform(-0.3, 0.3) * step
            py = y + step / 2 + rng.uniform(-0.3, 0.3) * step
            outer = math.hypot(px - cx0, py - cy0) / radius > 0.55
            if rng.random() < (0.55 if outer else 0.3):
                try_tree(px, py)
            x += step
        y += step
    return lots + trees


# --------------------------------------------------------------------------- pads

def zone_pads(sim: dict, seconds: int = 24, fps: int = 24) -> list[dict]:
    strips = road_strips(sim)
    sites, _ = _zone_sites(sim, strips)
    count = seconds * fps
    index = _frame_index(sim, count)
    pads = []
    for site in sites:
        zone = site["zone"]
        px, py, hx, hy = site["pad"]
        slots = []
        for row in range(PAD_ROWS):
            for col in range(PAD_COLS):
                slots.append([px + (col - (PAD_COLS - 1) / 2) * PAD_SPACING[0],
                              py + (row - (PAD_ROWS - 1) / 2) * PAD_SPACING[1], 0.0])
        key = str(zone["node"])
        counts = [sim["frames"][k]["zones"].get(key, 0) for k in index]
        rings = ["surplus" if c > zone["target"] else "deficit" if c < zone["target"] else "balanced"
                 for c in counts]
        pads.append({
            "zone_node": zone["node"], "type": zone["type"], "target": zone["target"],
            "position": [px, py, 0.0], "half_size": [hx, hy], "slots": slots,
            "count": counts,
            "visible_scooters": [min(c, MAX_VISIBLE) for c in counts],
            "overflow": [max(0, c - MAX_VISIBLE) for c in counts],
            "ring": rings,
        })
    return pads


# --------------------------------------------------------------------------- trucks

def truck_tracks(sim: dict, plan: dict) -> list[dict]:
    zones = {z["node"]: _nodes(sim)[z["node"]] for z in sim["zones"]}
    frames = plan["frames"]
    count = len(frames)
    index = _frame_index(sim, count)
    colors = {v["id"]: v["color"] for v in plan["objects"]["vans"]}
    tracks = []
    for j, van0 in enumerate(sim["frames"][0]["vans"]):
        van_id = van0["id"]
        positions = []
        for frame in frames:
            x, y = frame["vans"][j]["position"][:2]
            positions.append([x * UNITS_PER_M, y * UNITS_PER_M, 0.0])

        headings: list[float | None] = [None] * count
        last = None
        for i in range(count):
            if i > 0:
                dx = positions[i][0] - positions[i - 1][0]
                dy = positions[i][1] - positions[i - 1][1]
                if math.hypot(dx, dy) > 1e-6:
                    last = math.atan2(dy, dx)
            headings[i] = last
        first = next((h for h in headings if h is not None), 0.0)
        headings = [first if h is None else h for h in headings]

        loads = [sim["frames"][k]["vans"][j]["load"] for k in index]
        states = [sim["frames"][k]["vans"][j]["state"] for k in index]
        hops = []
        for i in range(1, count):
            delta = loads[i] - loads[i - 1]
            if delta == 0:
                continue
            before, after = sim["frames"][index[i - 1]]["zones"], sim["frames"][index[i]]["zones"]
            changed = [int(n) for n in after if after[n] - before.get(n, after[n]) != 0
                       and (after[n] - before.get(n, after[n])) * delta < 0]
            pool = [n for n in changed if n in zones] or list(zones)
            vx, vy = positions[i][:2]
            node = min(pool, key=lambda n: (math.hypot(zones[n][0] - vx, zones[n][1] - vy), n))
            n = max(1, min(MAX_HOP, abs(delta)))
            hops.append({"frame": i, "zone": node, "n": n if delta > 0 else -n, "delta": delta})
        tracks.append({
            "id": van_id, "color": colors.get(van_id, VAN_COLORS[j % len(VAN_COLORS)]),
            "position": positions, "heading": headings, "cargo": loads, "state": states,
            "hops": hops,
        })
    return tracks


# --------------------------------------------------------------------------- overlay

def overlay(sim: dict, plan: dict) -> list[dict]:
    frames = plan["frames"]
    count = len(frames)
    index = _frame_index(sim, count)
    snaps = sim["frames"]

    moved = [0]
    for k in range(1, len(snaps)):
        dropped = sum(max(0, a["load"] - b["load"])
                      for a, b in zip(snaps[k - 1]["vans"], snaps[k]["vans"]))
        moved.append(moved[-1] + dropped)

    distance = 0.0
    previous = None
    rows = []
    for i, frame in enumerate(frames):
        current = [v["position"][:2] for v in frame["vans"]]
        if previous is not None:
            distance += sum(math.hypot(c[0] - p[0], c[1] - p[1]) * UNITS_PER_M
                            for c, p in zip(current, previous)) / UNITS_PER_KM
        previous = current
        rows.append({
            "frame": i, "algo": sim["meta"]["algo"], "bench": sim["meta"]["bench"],
            "clock": frame["clock"], "makespan_min": sim["meta"]["makespan_min"],
            "distance_km": round(distance, 3), "moved": moved[index[i]],
        })
    return rows


# --------------------------------------------------------------------------- everything

def build_layout(sim: dict, seconds: int = 24, fps: int = 24, seed: int = 0) -> dict:
    plan = plan_scene(sim, seconds=seconds, fps=fps)
    lots = building_lots(sim, seed=seed)
    camera = plan["camera"]
    return {
        "meta": {"seconds": seconds, "fps": fps, "frames": seconds * fps, "seed": seed,
                 "bench": sim["meta"]["bench"], "algo": sim["meta"]["algo"],
                 "units": "1 unit = 10 m"},
        "roads": road_strips(sim),
        "buildings": [lot for lot in lots if lot["kind"] == "building"],
        "trees": [lot for lot in lots if lot["kind"] == "tree"],
        "pads": zone_pads(sim, seconds, fps),
        "trucks": truck_tracks(sim, plan),
        "overlay": overlay(sim, plan),
        "camera": {"centre": [c * UNITS_PER_M for c in camera["centre"]],
                   "radius": camera["radius"] * UNITS_PER_M,
                   "height": camera["height"] * UNITS_PER_M},
        "blocked": [frame["blocked"] for frame in plan["frames"]],
        "depot": {"node": (plan["objects"]["depot"] or {}).get("node"),
                  "position": [*depot_position(sim), 0.0], "half_size": DEPOT_HALF},
        "scale": {"road": ROAD_SCALE, "building": BUILDING_SCALE, "tree": TREE_SCALE,
                  "depot": DEPOT_SCALE, "truck": TRUCK_SCALE, "scooter": SCOOTER_SCALE},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim", help="path to sim.json")
    parser.add_argument("--seconds", type=int, default=24)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", help="write the layout as JSON")
    args = parser.parse_args()

    with open(args.sim, encoding="utf-8") as handle:
        layout = build_layout(json.load(handle), args.seconds, args.fps, args.seed)
    print(f"roads: {len(layout['roads'])}")
    print(f"lane marks: {sum(len(r['lane_marks']) for r in layout['roads'])}")
    print(f"buildings: {len(layout['buildings'])}")
    print(f"trees: {len(layout['trees'])}")
    print(f"pads: {len(layout['pads'])}")
    print(f"trucks: {len(layout['trucks'])}")
    print(f"hops: {sum(len(t['hops']) for t in layout['trucks'])}")
    print(f"frames: {layout['meta']['frames']}")
    if args.out:
        Path(args.out).write_text(json.dumps(layout), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
