"""Build the 3D city for one simulation and render it (task 053).

Headless usage (`--` separates Blender's own arguments from ours):

    "$BLENDER" -b -P blender/build_scene.py -- --input web/data/hard_ga.json \
        --out results/3d/hard_ga.mp4 [--seconds 24 --fps 24 --seed 0] \
        [--preview] [--still results/3d/hard_ga.png]

Everything that needs no bpy lives in `parse_args`; `bpy` is imported in `main()`.
Geometry comes from `assets.make_*`, placement and per-frame data from
`city_layout.build_layout`. Units: 1 unit = 10 m, z up.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PREVIEW = {"seconds": 4, "fps": 12, "width": 480, "height": 270, "samples": 8}
FULL = {"width": 1280, "height": 720, "samples": 64}
# layer heights (units, after the stylised scale) so no two surfaces share a plane (z-fighting)
Z_GROUND, Z_PAVE, Z_ROAD, Z_CROSS, Z_MARK, Z_RING = 0.0, 0.02, 0.04, 0.05, 0.06, 0.07
Z_BLOCKED = 0.065   # red blocked-road strip: above lane marks, below pad rings
CLIP_START, CLIP_END_FACTOR = 5.0, 3.0   # depth precision: near plane 5, far = 3 x max camera distance
APPEAR_FRAMES = 3   # scale 0 -> 1 ramp for scooters that appear
STILL_SIZE = (1920, 1080)
STILL_AT = 0.9  # pulled-back wide shot, all pads balanced
MAX_MB = 20.0
CRF_LADDER = ["MEDIUM", "LOW", "LOWEST"]

# The hard city is ~9 km wide, so every asset is drawn bigger than life (factors live in
# city_layout so footprints and drawings agree) and the wide shot is cropped to ~6.6 km.
from city_layout import (BUILDING_SCALE, DEPOT_SCALE, ROAD_SCALE, SCOOTER_SCALE,  # noqa: E402
                         TREE_SCALE, TRUCK_SCALE)

CONE_SCALE = 14.0
FOCAL_MM = 50.0
SENSOR_HALF_MM = 18.0
TILT_DEG = 40.0
ORBIT_DEG = 60.0
WIDE_WIDTH = 660.0   # units visible across the frame in the wide shot
CHASE_DIST = 150.0   # camera distance to the followed truck (units, 1 unit = 10 m)
SHOT_EDGES = (4 / 24, 14 / 24, 20 / 24)  # share of the video: establish | truck A | truck B | pull back
BLEND = 0.04         # half width of a shot transition, share of the video
FINAL_SECONDS = 2.0
HOP_SECONDS = 0.4

CARGO_SLOTS = [(x, y, 0.0) for y in (-0.2, 0.2) for x in (-0.17, 0.0, 0.17)] + \
              [(x, y, 0.11) for y in (-0.2, 0.2) for x in (-0.085, 0.085)]
CARGO_OFFSET = (0.0, -0.22, 0.17)


def parse_args(argv=None) -> argparse.Namespace:
    """Parse our arguments; anything before a `--` separator (Blender's own) is ignored."""
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    parser = argparse.ArgumentParser(prog="build_scene.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", help="sim.json of one run")
    parser.add_argument("--out", help="output .mp4")
    parser.add_argument("--seconds", type=int, default=24)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--preview", action="store_true",
                        help="480x270, 12 fps, 4 s, 8 samples (smoke test)")
    parser.add_argument("--still", help="also render the ~90%% frame (wide shot) at 1920x1080 to this .png")
    parser.add_argument("--frames", help="debug: comma separated seconds to dump as PNG into --frames-dir")
    parser.add_argument("--still-frames", help="debug: comma separated frame numbers rendered with the camera "
                        "frozen at the first one (pixel-stability check) into --frames-dir")
    parser.add_argument("--frames-dir", default="/tmp/scooter_frames")
    return parser.parse_args(argv)


# ----------------------------------------------------------------------------- helpers

def _angle_unwrap(values):
    out, prev = [], None
    for v in values:
        if prev is not None:
            while v - prev > math.pi:
                v -= 2 * math.pi
            while v - prev < -math.pi:
                v += 2 * math.pi
        out.append(v)
        prev = v
    return out


def smooth_headings(headings, rate=0.3):
    """Low-pass filtered, unwrapped heading so trucks turn over a few frames."""
    raw = _angle_unwrap(headings)
    out = []
    cur = raw[0]
    for target in raw:
        cur += (target - cur) * rate
        out.append(cur)
    return out


def intervals(flags):
    """[(start, end)) index ranges where flags is truthy."""
    res, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            res.append((start, i))
            start = None
    if start is not None:
        res.append((start, len(flags)))
    return res


def edge_blocked_flags(blocked_frames):
    keys = {tuple(e) for frame in blocked_frames for e in frame}
    return {k: [[*k] in frame or [k[1], k[0]] in frame for frame in blocked_frames] for k in keys}


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lowpass(values, tau, fps):
    """Exponential smoothing of a list of equal-length vectors (tau in seconds)."""
    k = 1 - math.exp(-1.0 / (max(1e-6, tau) * fps))
    out, cur = [], list(values[0])
    for v in values:
        cur = [c + (x - c) * k for c, x in zip(cur, v)]
        out.append(list(cur))
    return out


def pick_trucks(layout, sim, count, fps):
    """(A, B) track indices: A gets the first road block (else is the busiest van);
    B drops scooters on a pad that turns balanced in the 14-20 s window (else any other hop)."""
    tracks = layout["trucks"]
    ids = [t["id"] for t in tracks]
    busiest = max(range(len(tracks)), key=lambda i: (len(tracks[i]["hops"]), -i))
    a = busiest
    for rp in sim.get("replans", []):
        if rp.get("van") in ids and rp.get("ok", True):
            a = ids.index(rp["van"])
            break
    lo, hi = int(SHOT_EDGES[1] * count), int(SHOT_EDGES[2] * count)
    pads = {p["zone_node"]: p for p in layout["pads"]}
    dur = max(2, int(round(HOP_SECONDS * fps)))

    def score(i):
        best = 0
        for hop in tracks[i]["hops"]:
            if not lo <= hop["frame"] < hi:
                continue
            best = max(best, 1)
            pad = pads.get(hop["zone"])
            if hop["delta"] < 0 and pad and pad["ring"][min(count - 1, hop["frame"] + dur)] == "balanced" \
                    and pad["ring"][max(0, hop["frame"] - 1)] != "balanced":
                best = 2
        return best

    others = [i for i in range(len(tracks)) if i != a] or [a]
    b = max(others, key=lambda i: (score(i), len(tracks[i]["hops"]), -i))
    return a, b


def camera_plan(layout, sim, count, fps):
    """Per-frame camera position / look-at target and shot label (pure Python).

    Establishing orbit, chase of truck A, chase of truck B, pull back to the wide shot.
    Shots are blended with smoothstep and the result is low-pass filtered (damped)."""
    cx, cy, _ = layout["camera"]["centre"]
    tilt = math.radians(TILT_DEG)
    a, b = pick_trucks(layout, sim, count, fps)
    tracks = layout["trucks"]
    follow = [lowpass([p[:2] for p in tracks[i]["position"]], 0.08, fps) for i in (a, b)]
    wide_d = WIDE_WIDTH / (2 * SENSOR_HALF_MM / FOCAL_MM)

    def offset(dist, az):
        return (dist * math.cos(tilt) * math.cos(az), dist * math.cos(tilt) * math.sin(az),
                dist * math.sin(tilt))

    pos, tgt, shots = [], [], []
    names = ["WIDE VIEW", f"FOLLOWING TRUCK {tracks[a]['id']}", f"FOLLOWING TRUCK {tracks[b]['id']}",
             "WIDE VIEW"]
    for i in range(count):
        u = i / max(1, count - 1)
        az = math.radians(-120.0) + math.radians(ORBIT_DEG) * u
        wide_p = [cx + offset(wide_d, az)[0], cy + offset(wide_d, az)[1], offset(wide_d, az)[2]]
        wide_t = [cx, cy, 0.0]
        shot_p, shot_t = [wide_p, wide_p, wide_p], [wide_t, wide_t, wide_t]
        for k in (0, 1):
            fx, fy = follow[k][i]
            o = offset(CHASE_DIST, az)
            shot_p[k] = [fx + o[0], fy + o[1], o[2]]
            shot_t[k] = [fx, fy, 0.0]
        p, t = wide_p, wide_t
        for edge, (np_, nt) in zip(SHOT_EDGES, ((shot_p[0], shot_t[0]), (shot_p[1], shot_t[1]),
                                                 (wide_p, wide_t))):
            w = smoothstep((u - (edge - BLEND)) / (2 * BLEND))
            p = [x + (y - x) * w for x, y in zip(p, np_)]
            t = [x + (y - x) * w for x, y in zip(t, nt)]
        pos.append(p)
        tgt.append(t)
        shots.append(names[sum(u >= e for e in SHOT_EDGES)])
    return {"truck_a": a, "truck_b": b, "position": lowpass(pos, 0.2, fps),
            "target": lowpass(tgt, 0.06, fps), "shot": shots}


def final_stats(layout, metrics=None):
    """Numbers for the closing caption: official metrics when known, else the simulated run."""
    last = layout["overlay"][-1]
    makespan, distance = last["makespan_min"], last["distance_km"]
    run = ((metrics or {}).get("benchmarks", {}).get(last["bench"], {}).get(last["algo"]))
    if run:
        makespan = run.get("makespan_min", makespan)
        distance = run.get("total_distance_km", distance)
    return {"makespan_min": makespan, "distance_km": distance, "moved": last["moved"]}


def overlay_lines(row, final, frame, count, fps):
    """(bottom caption) for one frame; the final numbers show only in the last FINAL_SECONDS."""
    if frame >= count - int(FINAL_SECONDS * fps):
        return (f"FINAL    Makespan {final['makespan_min']:.1f} min    "
                f"Distance {final['distance_km']:.1f} km    Scooters moved {final['moved']}")
    return f"Distance so far {row['distance_km']:.1f} km    Scooters moved so far {row['moved']}"


# ----------------------------------------------------------------------------- scene

class Builder:
    def __init__(self, bpy, assets, layout, sim, seed):
        self.bpy, self.assets, self.layout, self.sim, self.seed = bpy, assets, layout, sim, seed
        self.count = layout["meta"]["frames"]
        self.fps = layout["meta"]["fps"]
        self.scene = bpy.context.scene
        self.coll = bpy.data.collections.new("city")
        self.scene.collection.children.link(self.coll)
        self.tmp = bpy.data.collections.new("templates")
        self._mesh_cache = {}
        self.constant_objs = []
        self.tri_cache = {}
        self.tris = 0
        self.objects = 0

    # -- low-level
    def template(self, name, seed=0, **kw):
        key = (name, seed, tuple(sorted(kw.items())))
        if key not in self._mesh_cache:
            root = getattr(self.assets, f"make_{name}")(self.tmp, seed, **kw)
            mesh = root.data
            mesh.name = f"{name}_{seed}" + "".join(f"_{v}" for _, v in sorted(kw.items()))
            self.bpy.data.objects.remove(root)
            self._mesh_cache[key] = mesh
        return self._mesh_cache[key]

    def _count(self, mesh):
        if mesh.name not in self.tri_cache:
            self.tri_cache[mesh.name] = sum(max(0, p.loop_total - 2) for p in mesh.polygons)
        self.tris += self.tri_cache[mesh.name]

    def place(self, name, mesh, loc=(0, 0, 0), rot=0.0, scale=1.0, parent=None):
        obj = self.bpy.data.objects.new(name, mesh)
        obj.location = loc
        obj.rotation_euler = (0, 0, rot)
        obj.scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        if parent is not None:
            obj.parent = parent
        self.coll.objects.link(obj)
        self.objects += 1
        self._count(mesh)
        return obj

    def plane(self, name, hex_color, key):
        if key not in self._mesh_cache:
            me = self.bpy.data.meshes.new(name)
            me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
            me.materials.append(self.assets.make_material(key, hex_color, roughness=0.9))
            me.update()
            self._mesh_cache[key] = me
        return self._mesh_cache[key]

    # -- keyframes
    def key(self, obj, path, frame):
        obj.keyframe_insert(path, frame=frame)

    def fcurves(self, obj):
        ad = obj.animation_data
        if not ad or not ad.action:
            return []
        act = ad.action
        if hasattr(act, "fcurves"):
            return list(act.fcurves)
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out += list(bag.fcurves)
        return out

    def set_interp(self, obj, mode):
        for fc in self.fcurves(obj):
            for kp in fc.keyframe_points:
                kp.interpolation = mode

    def visible(self, obj, flags, on_scale, ramp=APPEAR_FRAMES):
        """Show/hide `obj` via scale keys. ramp > 0 grows it over that many frames."""
        on = tuple(on_scale) if isinstance(on_scale, (tuple, list)) else (on_scale,) * 3
        if not any(flags):
            obj.scale = (0, 0, 0)
            return
        if all(flags):
            obj.scale = on
            return
        off = (0, 0, 0)
        last = None
        used = set()

        def put(frame, scale):
            obj.scale = scale
            self.key(obj, "scale", frame)
            used.add(frame)

        for i, f in enumerate(flags):
            if f == last:
                continue
            if f:
                if ramp and i > 0:
                    start = max(1, i + 1 - ramp, max(used, default=0) + 1)
                    if start < i + 1:
                        put(start, off)
                put(i + 1, on)
            else:
                if ramp and last is not None and i not in used:
                    put(i, on)  # hold full size, then vanish within one frame
                put(i + 1, off)
            last = f
        self.set_interp(obj, "LINEAR" if ramp else "CONSTANT")


ROAD_TOP, MARK_TOP = 0.02, 0.026   # heights of the road / lane-mark meshes in assets.py


def layered_crossing(b: Builder):
    """Crossing mesh with its slab top at Z_CROSS and zebra stripes at Z_MARK (absolute units)."""
    key = ("crossing_layered",)
    if key not in b._mesh_cache:
        me = b.template("crossing").copy()
        me.name = "crossing_layered"
        for v in me.vertices:
            if v.co.z > 0.0224:
                v.co.z = Z_MARK
            elif v.co.z > 0.0:
                v.co.z = Z_CROSS
        me.update()
        b._mesh_cache[key] = me
    return b._mesh_cache[key]


def build_world(bpy, assets, b: Builder, args):
    L, sim = b.layout, b.sim
    P = assets.PALETTE
    count = b.count

    # ground plane
    xs = [p for r in L["roads"] for p in (r["a"][0], r["b"][0])]
    ys = [p for r in L["roads"] for p in (r["a"][1], r["b"][1])]
    pad_margin = 50.0
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    gx, gy = max(xs) - min(xs) + 2 * pad_margin, max(ys) - min(ys) + 2 * pad_margin
    b.place("ground", b.plane("ground", P["ground"], "ground"), (cx, cy, Z_GROUND), scale=(gx, gy, 1))

    # roads
    road_mesh = b.template("road_segment")
    mark_mesh = b.template("lane_mark")
    cross_mesh = layered_crossing(b)
    node_pos, node_w = {}, {}
    for r in L["roads"]:
        w = r["draw_width"]
        rx, ry, _ = r["centre"]
        b.place(f"road_{r['index']}", road_mesh, (rx, ry, Z_ROAD - ROAD_TOP), r["rotation"] - math.pi / 2,
                (w / 0.8, r["length"], 1.0))
        for k, mk in enumerate(r["lane_marks"]):
            mx, my, _ = mk["position"]
            b.place(f"mark_{r['index']}_{k}", mark_mesh, (mx, my, Z_MARK - MARK_TOP),
                    mk["rotation"] - math.pi / 2,
                    (ROAD_SCALE * 0.8, mk["length"] / 0.3, 1.0))
        for node, pt in ((r["u"], r["a"]), (r["v"], r["b"])):
            node_pos[node] = pt
            node_w[node] = max(node_w.get(node, 0.0), w)
    for node in sorted(node_pos):
        px, py, _ = node_pos[node]
        b.place(f"crossing_{node}", cross_mesh, (px, py, 0.0), 0.0, (node_w[node], node_w[node], 1.0))

    # buildings
    park = b.plane("park", P["park"], "park")
    pave = b.plane("pavement", P["pavement"], "pavement")
    for i, lot in enumerate(L["buildings"]):
        x, y, _ = lot["position"]
        h = lot["half_size"]
        if lot["type"] == "park":
            b.place(f"park_{i}", park, (x, y, Z_PAVE), 0.0, (2 * h, 2 * h, 1))
            for k, (dx, dy) in enumerate(((-.5, -.4), (.45, -.2), (-.1, .5), (.5, .5))):
                tm = b.template("tree_round" if k % 2 else "tree_pine", k % 2)
                b.place(f"park_{i}_tree{k}", tm, (x + dx * h, y + dy * h, Z_PAVE), 0.0, TREE_SCALE)
            continue
        b.place(f"plate_{i}", pave, (x, y, Z_PAVE), 0.0, (2 * h + 0.8, 2 * h + 0.8, 1))
        mesh = b.template(lot["type"], lot["variant"])
        b.place(f"building_{i}_{lot['type']}", mesh, (x, y, Z_PAVE), lot["rotation"], BUILDING_SCALE)
    for i, t in enumerate(L["trees"]):
        kind = "tree_pine" if t["type"] == "pine" else "tree_round"
        mesh = b.template(kind, i % 2)
        tx, ty, _ = t["position"]
        b.place(f"tree_{i}", mesh, (tx, ty, Z_PAVE), t["rotation"], t["scale"] * TREE_SCALE)

    # depot (trucks start there)
    depot = L["depot"]["position"] if L.get("depot") else L["trucks"][0]["position"][0]
    b.place("depot", b.template("depot"), (depot[0], depot[1], Z_PAVE), 0.0, DEPOT_SCALE)


def build_pads(bpy, assets, b: Builder):
    L = b.layout
    count = b.count
    scooter = b.template("scooter")
    ring_mesh = {}
    for state in ("surplus", "deficit", "balanced"):
        ring_mesh[state] = b.plane(f"pad_{state}", assets.PALETTE[f"pad_{state}"], f"ring_{state}")
    pad_by_node = {}
    for p in L["pads"]:
        node = p["zone_node"]
        pad_by_node[node] = p
        px, py, _ = p["position"]
        hx, hy = p["half_size"]
        sx, sy = 2 * hx, 2 * hy
        for state, me in ring_mesh.items():
            flags = [r == state for r in p["ring"]]
            if not any(flags):
                continue
            obj = b.place(f"ring_{node}_{state}", me, (px, py, Z_RING), 0.0, (sx, sy, 1))
            b.visible(obj, flags, (sx, sy, 1), ramp=0)  # discrete state: CONSTANT, switched at change frames
        p["_vis"] = list(p["visible_scooters"])
    return pad_by_node, scooter


def build_trucks(bpy, assets, b: Builder, pad_by_node, scooter):
    L = b.layout
    count, fps = b.count, b.fps
    dur = max(2, int(round(HOP_SECONDS * fps)))
    nodes = {n["id"]: (n["x"] * 100.0, n["y"] * 100.0) for n in b.sim["nodes"]}
    trucks = []
    for track in L["trucks"]:
        heads = smooth_headings(track["heading"])
        rz = [h - math.pi / 2 for h in heads]
        root = assets.make_truck(b.coll, track["id"], color=track["color"])
        b.objects += 1 + len(list(root.children))
        for mesh in {root.data, *[c.data for c in root.children if c.type == "MESH"]}:
            b._count(mesh)
        root.name = f"truck_{track['id']}"
        root.scale = (TRUCK_SCALE,) * 3
        cargo = next(c for c in root.children if c.get("role") == "cargo")
        pos = track["position"]
        for i in range(count):
            bob = 0.0
            if track["state"][i] == "driving":
                bob = 0.02 * TRUCK_SCALE * abs(math.sin(i * 0.9))
            root.location = (pos[i][0], pos[i][1], Z_ROAD + bob)
            root.rotation_euler = (0, 0, rz[i])
            root.keyframe_insert("location", frame=i + 1)
            root.keyframe_insert("rotation_euler", frame=i + 1)
        b.set_interp(root, "LINEAR")
        track["_rz"], track["_root"] = rz, root

        # cargo scooters, delayed while a pickup hop is in flight
        loads = list(track["cargo"])
        vis_load = list(loads)
        for hop in track["hops"]:
            if hop["delta"] > 0:
                f = hop["frame"]
                for i in range(f, min(count, f + dur)):
                    vis_load[i] = max(0, loads[f] - min(hop["n"], hop["delta"]))
        slots = []
        for k in range(10):
            ob = b.place(f"cargo_{track['id']}_{k}", scooter, CARGO_SLOTS[k], 0.0, 1.0, parent=cargo)
            ob.location = CARGO_SLOTS[k]
            flags = [vis_load[i] > k for i in range(count)]
            b.visible(ob, flags, 1.0)
            slots.append(ob)
        trucks.append(track)

    # hop arcs between pad and truck
    for track in trucks:
        rz = track["_rz"]
        for h, hop in enumerate(track["hops"]):
            f = hop["frame"]
            pad = pad_by_node.get(hop["zone"])
            n = abs(hop["n"])
            end = min(count - 1, f + dur)
            c, s = math.cos(rz[end]), math.sin(rz[end])
            for k in range(n):
                slot = min(9, max(0, track["cargo"][f] - 1 - k)) if hop["delta"] < 0 else \
                    min(9, max(0, track["cargo"][f] - hop["delta"] + k))
                lx, ly, lz = (CARGO_SLOTS[slot][i] + CARGO_OFFSET[i] for i in range(3))
                tp = track["position"][end]
                tx = tp[0] + TRUCK_SCALE * (lx * c - ly * s)
                ty = tp[1] + TRUCK_SCALE * (lx * s + ly * c)
                truck_pt = (tx, ty, Z_ROAD + TRUCK_SCALE * lz)
                if pad is not None:
                    j = max(0, min(len(pad["slots"]) - 1, pad["count"][f] - 1 - k))
                    sx, sy, _ = pad["slots"][j]
                    pad_pt = (sx, sy, Z_RING)
                else:
                    pad_pt = truck_pt
                a, z = (pad_pt, truck_pt) if hop["delta"] > 0 else (truck_pt, pad_pt)
                ob = b.place(f"hop_{track['id']}_{h}_{k}", scooter, a, 0.0, SCOOTER_SCALE)
                ob.scale = (0, 0, 0)
                b.key(ob, "scale", 1)
                for i in range(f, end + 1):
                    grow = min(1.0, (i - f + 1) / APPEAR_FRAMES)
                    u = (i - f) / max(1, end - f)
                    ob.location = (a[0] + (z[0] - a[0]) * u, a[1] + (z[1] - a[1]) * u,
                                   a[2] + (z[2] - a[2]) * u + 16.0 * math.sin(math.pi * u))
                    ob.scale = (SCOOTER_SCALE * grow,) * 3
                    b.key(ob, "location", i + 1)
                    b.key(ob, "scale", i + 1)
                ob.scale = (0, 0, 0)
                b.key(ob, "scale", end + 2)
                b.set_interp(ob, "LINEAR")
                # pad slot hidden / shown while in flight
                if pad is not None:
                    vis = pad["_vis"]
                    if hop["delta"] < 0:  # drop-off: pad count rises when the hop lands
                        for i in range(f, min(count, end)):
                            if vis[i] > 0 and pad["count"][i] > pad["count"][f - 1]:
                                vis[i] = max(0, vis[i] - 1)
    return trucks


def build_pad_scooters(bpy, assets, b: Builder, scooter):
    for p in b.layout["pads"]:
        vis = p["_vis"]
        top = max(vis) if vis else 0
        for j in range(top):
            sx, sy, _ = p["slots"][j]
            loc = (sx, sy, Z_RING)
            ob = b.place(f"scooter_{p['zone_node']}_{j}", scooter, loc, 0.0, SCOOTER_SCALE)
            b.visible(ob, [v > j for v in vis], SCOOTER_SCALE)


def build_blocks(bpy, assets, b: Builder):
    L = b.layout
    flags = edge_blocked_flags(L["blocked"])
    roads = {tuple(sorted((r["u"], r["v"]))): r for r in L["roads"]}
    red = b.template("road_segment").copy()
    red.name = "road_blocked"
    red.materials.clear()
    red.materials.append(assets.make_material("road_blocked", assets.PALETTE["road_blocked"], 0.6))
    barrier = b.template("barrier")
    cone = b.template("cone")
    for key in sorted(flags):
        r = roads.get(key)
        if r is None:
            continue
        fl = flags[key]
        w = r["draw_width"]
        sc = (w / 0.8, r["length"], (Z_BLOCKED - Z_ROAD + ROAD_TOP) / ROAD_TOP)
        rx, ry, _ = r["centre"]
        strip = b.place(f"blocked_{key[0]}_{key[1]}", red, (rx, ry, Z_ROAD - ROAD_TOP),
                        r["rotation"] - math.pi / 2, sc)
        b.visible(strip, fl, sc, ramp=4)
        ux, uy = math.cos(r["rotation"]), math.sin(r["rotation"])
        nx, ny = -uy, ux
        for end, sign in (("a", 1), ("b", -1)):
            ax, ay, _ = r[end]
            off = min(r["length"] / 3, 6.0 + w)
            bx, by = ax + sign * ux * off, ay + sign * uy * off
            bs = max(w / 0.5, 2.0) * 1.3
            ob = b.place(f"barrier_{key[0]}_{key[1]}_{end}", barrier, (bx, by, Z_RING),
                         r["rotation"] + math.pi / 2, bs)
            b.visible(ob, fl, bs, ramp=6)
            for side in (-1, 1):
                d = w / 2 + 1.5
                co = b.place(f"cone_{key[0]}_{key[1]}_{end}_{side}", cone,
                             (bx + nx * side * d, by + ny * side * d, Z_RING), 0.0, CONE_SCALE)
                b.visible(co, fl, CONE_SCALE, ramp=6)


def build_glow(bpy, assets, b: Builder, trucks):
    sim, L = b.sim, b.layout
    times = [f["t"] for f in sim["frames"]]
    night = times[-1]
    nodes = {n["id"]: (n["x"] * 100.0, n["y"] * 100.0) for n in sim["nodes"]}
    color_of = {t["id"]: t["color"] for t in trucks}
    life = int(2 * b.fps)
    for k, rp in enumerate(sim.get("replans", [])):
        path = rp.get("new_path") or []
        if len(path) < 2 or not rp.get("ok", True):
            continue
        f = int(round(rp["t"] / night * (b.count - 1)))
        cu = bpy.data.curves.new(f"glow_{k}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 1.3
        cu.bevel_resolution = 1
        sp = cu.splines.new("POLY")
        sp.points.add(len(path) - 1)
        for pt, n in zip(sp.points, path):
            pt.co = (nodes[n][0], nodes[n][1], 0.9, 1.0)
        hex_color = color_of.get(rp["van"], "#FFFFFF")
        mat = bpy.data.materials.new(f"glow_mat_{k}")
        mat.use_nodes = True
        nt = mat.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = assets.hex_to_rgba(hex_color)
        em.inputs["Strength"].default_value = 8.0
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs[0], out.inputs[0])
        cu.materials.append(mat)
        obj = bpy.data.objects.new(f"glow_{k}", cu)
        b.coll.objects.link(obj)
        b.objects += 1
        flags = [f <= i < f + life for i in range(b.count)]
        b.visible(obj, flags, 1.0)
        b.tris += len(path) * 8


def build_overlay(bpy, assets, b: Builder, cam, shots, final):
    L = b.layout
    d = 10.0
    half_w = d * SENSOR_HALF_MM / FOCAL_MM
    half_h = half_w * 9.0 / 16.0

    def emit_mat(name, rgba, strength=1.0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = rgba
        em.inputs["Strength"].default_value = strength
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs[0], out.inputs[0])
        return mat

    text_mat = emit_mat("overlay_text", (1, 1, 1, 1), 1.0)
    panel_mat = bpy.data.materials.new("overlay_panel")
    panel_mat.use_nodes = True
    bsdf = next(n for n in panel_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.02, 0.02, 0.03, 1)
    bsdf.inputs["Alpha"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 1.0
    try:
        panel_mat.surface_render_method = "BLENDED"
    except (AttributeError, TypeError):
        pass

    def panel(name, y0, y1):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-half_w, y0, 0), (half_w, y0, 0), (half_w, y1, 0), (-half_w, y1, 0)],
                       [], [(0, 1, 2, 3)])
        me.materials.append(panel_mat)
        ob = bpy.data.objects.new(name, me)
        ob.parent = cam
        ob.location = (0, 0, -d - 0.05)
        b.coll.objects.link(ob)
        try:
            ob.visible_shadow = False
        except AttributeError:
            pass

    def text(name, x, y, size, align):
        cu = bpy.data.curves.new(name, "FONT")
        cu.body = "-"
        cu.size = size
        cu.align_x = align
        cu.materials.append(text_mat)
        ob = bpy.data.objects.new(name, cu)
        ob.parent = cam
        ob.location = (x, y, -d)
        b.coll.objects.link(ob)
        try:
            ob.visible_shadow = False
        except AttributeError:
            pass
        return cu

    bar = half_h * 0.16
    panel("panel_top", half_h - bar, half_h)
    panel("panel_bottom", -half_h, -half_h + bar)
    size = bar * 0.55
    t_left = text("txt_algo", -half_w + 0.12, half_h - bar * 0.72, size, "LEFT")
    t_right = text("txt_clock", half_w - 0.12, half_h - bar * 0.72, size, "RIGHT")
    t_mid = text("txt_shot", 0.0, half_h - bar * 0.72, size * 0.8, "CENTER")
    t_bottom = text("txt_stats", -half_w + 0.12, -half_h + bar * 0.28, size * 0.85, "LEFT")

    rows = L["overlay"]

    def set_body(curve, text_):
        if curve.body != text_:  # touch the text only when the shown value changes
            curve.body = text_

    def update(scene, *_):
        i = max(0, min(len(rows) - 1, scene.frame_current - 1))
        r = rows[i]
        set_body(t_left, f"{r['algo'].upper()}  ·  {r['bench']}")
        set_body(t_right, r["clock"])
        set_body(t_mid, shots[i])
        set_body(t_bottom, overlay_lines(r, final, i, len(rows), b.fps))

    for handlers in (bpy.app.handlers.frame_change_pre, bpy.app.handlers.render_pre):
        handlers.append(update)
    update(bpy.context.scene)


def build_camera_and_light(bpy, assets, b: Builder):
    L = b.layout
    P = assets.PALETTE
    scene = b.scene
    cam_data = bpy.data.cameras.new("camera")
    cam_data.lens = FOCAL_MM
    cam_data.clip_start = CLIP_START
    cam = bpy.data.objects.new("camera", cam_data)
    b.coll.objects.link(cam)
    scene.camera = cam
    plan = camera_plan(L, b.sim, b.count, b.fps)
    max_dist = max(math.dist(p, t) for p, t in zip(plan["position"], plan["target"]))
    cam_data.clip_end = CLIP_END_FACTOR * max_dist
    target = bpy.data.objects.new("camera_target", None)
    b.coll.objects.link(target)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    for i in range(b.count):
        cam.location = plan["position"][i]
        target.location = plan["target"][i]
        cam.keyframe_insert("location", frame=i + 1)
        target.keyframe_insert("location", frame=i + 1)
    b.set_interp(cam, "LINEAR")
    b.set_interp(target, "LINEAR")
    cx, cy, _ = L["camera"]["centre"]

    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 3.0
    sun_data.color = assets.hex_to_rgba(P["sun"])[:3]
    sun_data.angle = math.radians(4.0)
    sun = bpy.data.objects.new("sun", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(-35))
    sun.location = (cx, cy, 500)
    b.coll.objects.link(sun)

    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = assets.hex_to_rgba(P["sky"])
    bg.inputs["Strength"].default_value = 0.8
    scene.world = world
    return cam, plan


def report_truck_pixels(bpy, scene, trucks, layout, size):
    """Print the on-screen length of every truck at 2 s (wide shot), in render pixels."""
    from bpy_extras.object_utils import world_to_camera_view  # noqa: PLC0415
    from mathutils import Vector  # noqa: PLC0415
    scene.frame_set(max(1, min(layout["meta"]["frames"], int(2 * layout["meta"]["fps"]) + 1)))
    lengths = []
    for track in trucks:
        root = track["_root"]
        pts = []
        for y in (-0.675, 0.675):
            co = world_to_camera_view(scene, scene.camera, root.matrix_world @ Vector((0, y, 0.2)))
            pts.append((co.x * size[0], co.y * size[1]))
        lengths.append(math.dist(*pts))
    print("truck length at 2 s, px: " + ", ".join(f"{v:.0f}" for v in lengths)
          + f" (frame {size[0]}x{size[1]})")


def _try(obj, attr, value):
    try:
        setattr(obj, attr, value)
        return True
    except (AttributeError, TypeError):
        return False


def configure_render(bpy, scene, width, height, fps, samples):
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        if _try(scene.render, "engine", engine):
            break
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    ee = scene.eevee
    _try(ee, "taa_render_samples", samples)
    _try(ee, "taa_samples", samples)
    _try(ee, "use_shadows", True)
    _try(ee, "use_raytracing", True)  # EEVEE Next: ambient occlusion via fast GI
    _try(ee, "fast_gi_method", "AMBIENT_OCCLUSION_ONLY")
    _try(ee, "use_gtao", True)  # legacy EEVEE
    _try(ee, "use_soft_shadows", True)
    _try(ee, "shadow_cube_size", "2048")  # legacy EEVEE
    _try(ee, "shadow_cascade_size", "2048")
    _try(ee, "use_shadow_high_bitdepth", True)
    _try(ee, "shadow_ray_count", 2)  # EEVEE Next: soft-shadow quality
    _try(ee, "shadow_step_count", 8)
    _try(ee, "use_motion_blur", False)  # legacy EEVEE
    _try(scene.render, "use_motion_blur", False)  # Cycles / EEVEE Next
    _try(ee, "use_bloom", False)
    _try(ee, "use_ssr", False)
    _try(scene.view_settings, "view_transform", "Standard")
    _try(scene.view_settings, "look", "None")
    _try(scene.render, "film_transparent", False)
    _try(scene.render, "dither_intensity", 0.0)  # film dither adds per-frame noise


def render_video(bpy, scene, out, crf):
    r = scene.render
    _try(r.image_settings, "media_type", "VIDEO")  # Blender 5: video needs its media type first
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = crf
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.ffmpeg.audio_codec = "NONE"
    r.filepath = str(out)
    bpy.ops.render.render(animation=True)
    produced = Path(str(out))
    if not produced.exists():  # Blender appends the frame range to the name when it has no extension
        matches = sorted(produced.parent.glob(produced.stem + "*.mp4"))
        if matches:
            matches[0].replace(produced)
    return produced


def main(argv=None) -> int:
    args = parse_args(argv)
    if not args.input or not args.out:
        print("build_scene.py: --input and --out are required", file=sys.stderr)
        return 2
    import bpy  # noqa: PLC0415 - only available inside Blender
    import assets  # noqa: PLC0415
    from city_layout import build_layout  # noqa: PLC0415

    started = time.time()
    seconds, fps = (PREVIEW["seconds"], PREVIEW["fps"]) if args.preview else (args.seconds, args.fps)
    size = (PREVIEW["width"], PREVIEW["height"]) if args.preview else (FULL["width"], FULL["height"])
    samples = PREVIEW["samples"] if args.preview else FULL["samples"]

    sim = json.loads(Path(args.input).read_text(encoding="utf-8"))
    layout = build_layout(sim, seconds=seconds, fps=fps, seed=args.seed)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, layout["meta"]["frames"]
    b = Builder(bpy, assets, layout, sim, args.seed)
    build_world(bpy, assets, b, args)
    pad_by_node, scooter = build_pads(bpy, assets, b)
    trucks = build_trucks(bpy, assets, b, pad_by_node, scooter)
    build_pad_scooters(bpy, assets, b, scooter)
    build_blocks(bpy, assets, b)
    build_glow(bpy, assets, b, trucks)
    cam, cam_plan = build_camera_and_light(bpy, assets, b)
    metrics_path = HERE.parent / "results" / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else None
    build_overlay(bpy, assets, b, cam, cam_plan["shot"], final_stats(layout, metrics))
    configure_render(bpy, scene, size[0], size[1], fps, samples)
    report_truck_pixels(bpy, scene, trucks, layout, size)
    print(f"scene: {b.objects} objects, {b.tris} triangles, built in {time.time() - started:.1f}s")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    if args.still:
        still = Path(args.still)
        still.parent.mkdir(parents=True, exist_ok=True)
        if not args.preview:
            scene.render.resolution_x, scene.render.resolution_y = STILL_SIZE
        scene.frame_set(max(1, int(round(STILL_AT * layout["meta"]["frames"]))))
        _try(scene.render.image_settings, "media_type", "IMAGE")
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(still)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"still: {still} in {time.time() - t0:.1f}s")
        scene.render.resolution_x, scene.render.resolution_y = size

    if args.still_frames:
        ids = [int(v) for v in args.still_frames.split(",")]
        out_dir = Path(args.frames_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        scene.frame_set(ids[0])
        for ob in (cam, bpy.data.objects["camera_target"]):  # freeze the camera: isolate flicker
            loc = ob.location.copy()
            ob.animation_data_clear()
            ob.location = loc
        _try(scene.render.image_settings, "media_type", "IMAGE")
        scene.render.image_settings.file_format = "PNG"
        for fr in ids:
            scene.frame_set(fr)
            scene.render.filepath = str(out_dir / f"frame_{fr:04d}.png")
            bpy.ops.render.render(write_still=True)
        return 0

    if args.frames:
        out_dir = Path(args.frames_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        _try(scene.render.image_settings, "media_type", "IMAGE")
        scene.render.image_settings.file_format = "PNG"
        for sec in args.frames.split(","):
            scene.frame_set(max(1, min(layout["meta"]["frames"], int(round(float(sec) * layout["meta"]["fps"])) + 1)))
            scene.render.filepath = str(out_dir / f"{out.stem}_{sec}s.png")
            bpy.ops.render.render(write_still=True)
        if not args.out.endswith(".mp4") or args.preview:
            return 0

    for crf in CRF_LADDER:
        t0 = time.time()
        render_video(bpy, scene, out, crf)
        mb = out.stat().st_size / 1e6
        print(f"video: {out} crf={crf} {mb:.1f} MB in {time.time() - t0:.1f}s")
        if mb <= MAX_MB:
            break
    print(f"total: {time.time() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
