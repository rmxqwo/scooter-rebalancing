"""Procedural low-poly asset library for the 3D city (task 051).

Units: 1 unit = 10 m, z up, every origin sits at the ground centre of the asset.
Vehicles and scooters look along +Y. Toy proportions: vans and scooters are drawn
bigger than real life so they stay readable next to 10-metre houses.

The module has two layers:

* pure Python (imports without bpy): ``PALETTE``, ``ASSET_SPECS`` and the geometry
  generators (``build_model``) that return plain vertex/face lists, so budgets and
  determinism are testable without Blender;
* bpy builders ``make_<name>(collection, seed=0)`` that turn a model into objects.
  Extra parts are children of the returned root object and carry ``obj["role"]``
  (``wheel_FL`` ... for trucks, ``cargo`` for the empty that parents loaded scooters).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

try:  # bpy only exists inside Blender
    import bpy
except ImportError:  # pragma: no cover - exercised by the spec tests
    bpy = None

# --------------------------------------------------------------------------- data

PALETTE: dict[str, str] = {
    "ground": "#A8C686",
    "park": "#8DB36B",
    "pavement": "#E9E4D8",
    "road": "#4A4E57",
    "lane_mark": "#F2F2F2",
    "road_blocked": "#E0453A",
    "barrier": "#F28C28",
    "wall_a": "#F4EDE1",
    "wall_b": "#EBD9C2",
    "roof_a": "#C8553D",
    "roof_b": "#8C5E58",
    "office": "#B7C4CF",
    "window_band": "#6F8FAF",
    "mall_accent": "#E8C547",
    "light_grey": "#DADADA",
    "university": "#C9B79C",
    "column": "#F4EDE1",
    "hub_canopy": "#5C7AEA",
    "cafe_awning": "#7B4B94",
    "crown_a": "#5E9C52",
    "crown_b": "#77B36B",
    "trunk": "#7A5236",
    "depot": "#2F3440",
    "depot_stripe": "#F2C14E",
    "truck_cab": "#F7F7F7",
    "scooter_deck": "#20242B",
    "scooter_accent": "#2ECC71",
    "pad_surplus": "#2ECC71",
    "pad_deficit": "#E74C3C",
    "pad_balanced": "#BDBDBD",
    "sun": "#FFF4E0",
    "sky": "#CFE3F2",
}

# scripts/demo.py VAN_COLORS as hex; trucks take one of them via ``color=``.
VAN_COLORS_HEX = ["#E63946", "#1D3557", "#F4A261", "#2A9D8F", "#8338EC", "#FF006E", "#3A86FF"]

# palette keys with a non-default metallic value (brief: trucks 0.1)
_METALLIC = {"truck_cab": 0.1}

HOUSES = ["cottage", "two_storey", "row_houses", "apartments", "office_tower", "mall",
          "university", "station"]


def _spec(footprint, height, budget, materials, variants):
    return {"footprint": footprint, "height": height, "budget": budget,
            "materials": materials, "variants": variants}


ASSET_SPECS: dict[str, dict] = {
    "cottage": _spec((0.9, 0.8), (0.5, 0.7), 400,
                     ["wall_a", "wall_b", "roof_a", "roof_b", "window_band"], 4),
    "two_storey": _spec((1.0, 0.9), (0.7, 0.9), 400,
                        ["wall_a", "wall_b", "roof_a", "roof_b", "window_band", "light_grey"], 4),
    "row_houses": _spec((1.6, 0.85), (0.7, 0.9), 400,
                        ["wall_a", "wall_b", "roof_a", "roof_b", "window_band"], 2),
    "apartments": _spec((1.25, 1.15), (1.5, 1.8), 400,
                        ["wall_a", "wall_b", "roof_b", "window_band", "light_grey"], 2),
    "office_tower": _spec((1.2, 1.2), (2.5, 4.0), 400,
                          ["office", "window_band", "light_grey"], 1),
    "mall": _spec((2.5, 2.1), (0.8, 1.0), 400,
                  ["light_grey", "mall_accent", "window_band", "office"], 1),
    "university": _spec((2.25, 1.45), (1.0, 1.3), 400,
                        ["university", "column", "roof_b", "window_band"], 1),
    "station": _spec((2.0, 1.45), (0.8, 0.8), 400,
                     ["light_grey", "hub_canopy", "window_band", "depot"], 1),
    "cafe": _spec((0.9, 0.9), (0.5, 0.5), 300,
                  ["wall_a", "wall_b", "cafe_awning", "window_band", "roof_b"], 1),
    "tree_pine": _spec((0.4, 0.4), (0.8, 1.2), 80, ["crown_a", "crown_b", "trunk"], 2),
    "tree_round": _spec((0.5, 0.5), (0.7, 1.0), 80, ["crown_a", "crown_b", "trunk"], 2),
    "depot": _spec((2.1, 1.75), (0.7, 0.7), 300,
                   ["depot", "depot_stripe", "light_grey"], 1),
    "truck": _spec((0.65, 1.35), (0.46, 0.46), 500,
                   ["van_color", "truck_cab", "window_band", "scooter_deck"], 7),
    "scooter": _spec((0.12, 0.4), (0.29, 0.29), 80,
                     ["scooter_deck", "scooter_accent"], 1),
    "road_segment": _spec((0.8, 1.0), (0.02, 0.02), 60, ["road"], 1),
    "crossing": _spec((1.0, 1.0), (0.022, 0.0225), 60, ["road", "lane_mark"], 1),
    "lane_mark": _spec((0.05, 0.3), (0.026, 0.026), 60, ["lane_mark"], 1),
    "barrier": _spec((0.5, 0.06), (0.26, 0.26), 60, ["barrier", "lane_mark"], 1),
    "cone": _spec((0.12, 0.12), (0.18, 0.18), 60, ["barrier", "lane_mark"], 1),
    "zone_pad": _spec((1.8, 1.8), (0.01, 0.01), 64,
                      ["pad_balanced", "pad_surplus", "pad_deficit"], 3),
}

# --------------------------------------------------------------------------- mesh kit


def _normal(pts):
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % n]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return nx, ny, nz


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class Mesh:
    """Plain polygon soup: vertices, faces, per-face material key and smooth flag."""

    def __init__(self):
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.face_mat: list[str] = []
        self.face_smooth: list[bool] = []

    # -- bookkeeping
    def tris(self) -> int:
        return sum(len(f) - 2 for f in self.faces)

    def materials(self) -> list[str]:
        seen: list[str] = []
        for m in self.face_mat:
            if m not in seen:
                seen.append(m)
        return seen

    def bounds(self):
        xs, ys, zs = zip(*self.verts)
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def _add_face(self, pts, mat, smooth):
        base = len(self.verts)
        self.verts.extend(pts)
        self.faces.append(tuple(range(base, base + len(pts))))
        self.face_mat.append(mat)
        self.face_smooth.append(smooth)

    # -- convex primitives, faces oriented outwards, downward faces dropped
    def _convex(self, verts, faces, mat, skip_down=True):
        c = tuple(sum(v[i] for v in verts) / len(verts) for i in range(3))
        remap: dict[int, int] = {}
        for idx, smooth in faces:
            pts = [verts[i] for i in idx]
            nrm = _normal(pts)
            fc = tuple(sum(p[i] for p in pts) / len(pts) for i in range(3))
            if _dot(nrm, (fc[0] - c[0], fc[1] - c[1], fc[2] - c[2])) < 0:
                idx = tuple(reversed(idx))
                nrm = (-nrm[0], -nrm[1], -nrm[2])
            length = math.sqrt(_dot(nrm, nrm)) or 1.0
            if skip_down and nrm[2] / length < -0.9:
                continue
            for i in idx:
                if i not in remap:
                    remap[i] = len(self.verts)
                    self.verts.append(verts[i])
            self.faces.append(tuple(remap[i] for i in idx))
            self.face_mat.append(mat)
            self.face_smooth.append(smooth)

    def box(self, x0, y0, z0, x1, y1, z1, mat, skip_down=True):
        xs, ys, zs = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
        verts = [(xs[i & 1], ys[(i >> 1) & 1], zs[(i >> 2) & 1]) for i in range(8)]
        quads = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4),
                 (1, 3, 7, 5)]
        self._convex(verts, [(q, False) for q in quads], mat, skip_down)

    def prism(self, plane, profile, a0, a1, mat, skip_down=True):
        """Extrude a convex (u, z) profile. plane 'xz' extrudes along y, 'yz' along x."""
        n = len(profile)
        verts = []
        for a in (a0, a1):
            for u, z in profile:
                verts.append((u, a, z) if plane == "xz" else (a, u, z))
        faces = [(tuple(range(n)), False), (tuple(range(n, 2 * n)), False)]
        for i in range(n):
            j = (i + 1) % n
            faces.append(((i, j, n + j, n + i), False))
        self._convex(verts, faces, mat, skip_down)

    def cylinder(self, axis, c, t0, t1, r0, r1, n, mat, smooth=False, rot=0.0,
                 caps=True, skip_down=True):
        """(Truncated) cone or cylinder along ``axis``; ``c`` is the centre in the other two
        axes (x,y for z; y,z for x; x,z for y). r == 0 collapses that end to an apex."""
        def pt(t, r, k):
            a = rot + 2 * math.pi * k / n
            u, v = c[0] + r * math.cos(a), c[1] + r * math.sin(a)
            return {"z": (u, v, t), "x": (t, u, v), "y": (u, t, v)}[axis]

        verts: list = []

        def ring(t, r):
            start = len(verts)
            if r <= 0:
                verts.append(pt(t, 0.0, 0))
                return [start]
            verts.extend(pt(t, r, k) for k in range(n))
            return list(range(start, start + n))

        a, b = ring(t0, r0), ring(t1, r1)
        faces = []
        for k in range(n):
            k2 = (k + 1) % n
            if len(a) == 1:
                f = (a[0], b[k], b[k2])
            elif len(b) == 1:
                f = (a[k], a[k2], b[0])
            else:
                f = (a[k], a[k2], b[k2], b[k])
            faces.append((f, smooth))
        if caps:
            if len(a) > 1:
                faces.append((tuple(a), False))
            if len(b) > 1:
                faces.append((tuple(b), False))
        self._convex(verts, faces, mat, skip_down)

    def ico(self, c, radii, mat):
        """Icosahedron (20 triangles) scaled to the ellipsoid ``radii``."""
        p = (1 + math.sqrt(5)) / 2
        raw = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p),
               (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
        norm = math.sqrt(1 + p * p)
        verts = [(c[0] + radii[0] * x / norm, c[1] + radii[1] * y / norm,
                  c[2] + radii[2] * z / norm) for x, y, z in raw]
        tris = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9),
                (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2),
                (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
                (8, 6, 7), (9, 8, 1)]
        self._convex(verts, [(t, False) for t in tris], mat, skip_down=False)

    # -- flat decals (windows, doors, stripes)
    def quad(self, pts, mat, hint):
        if _dot(_normal(pts), hint) < 0:
            pts = list(reversed(pts))
        self._add_face(list(pts), mat, False)

    def decal(self, axis, plane, sign, u0, u1, z0, z1, mat, eps=0.004):
        """Rectangle on a wall. axis 'y': wall plane y=plane, u along x; 'x': u along y.
        ``sign`` is the outward direction (+1/-1)."""
        p = plane + sign * eps
        if axis == "y":
            pts = [(u0, p, z0), (u1, p, z0), (u1, p, z1), (u0, p, z1)]
            hint = (0, sign, 0)
        else:
            pts = [(p, u0, z0), (p, u1, z0), (p, u1, z1), (p, u0, z1)]
            hint = (sign, 0, 0)
        self.quad(pts, mat, hint)

    def windows(self, axis, plane, sign, u0, u1, z0, z1, cols, rows, mat, fill=(0.55, 0.55),
                skip=()):
        cw, ch = (u1 - u0) / cols, (z1 - z0) / rows
        for r in range(rows):
            for c in range(cols):
                if (r, c) in skip:
                    continue
                uc, zc = u0 + (c + 0.5) * cw, z0 + (r + 0.5) * ch
                self.decal(axis, plane, sign, uc - cw * fill[0] / 2, uc + cw * fill[0] / 2,
                           zc - ch * fill[1] / 2, zc + ch * fill[1] / 2, mat)

    def flat_ring(self, r_in, r_out, z, n, mat):
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            pts = [(r_out * math.cos(a0), r_out * math.sin(a0), z),
                   (r_out * math.cos(a1), r_out * math.sin(a1), z),
                   (r_in * math.cos(a1), r_in * math.sin(a1), z),
                   (r_in * math.cos(a0), r_in * math.sin(a0), z)]
            self.quad(pts, mat, (0, 0, 1))


@dataclass
class Part:
    name: str
    mesh: Mesh
    loc: tuple = (0.0, 0.0, 0.0)
    role: str = ""


@dataclass
class Model:
    """First part is the root object, the others are its children."""
    parts: list[Part]
    empties: list[tuple] = field(default_factory=list)  # (name, loc, role)

    def tris(self) -> int:
        return sum(p.mesh.tris() for p in self.parts)

    def bounds(self):
        lo, hi = [math.inf] * 3, [-math.inf] * 3
        for p in self.parts:
            (a, b) = p.mesh.bounds()
            for i in range(3):
                lo[i] = min(lo[i], a[i] + p.loc[i])
                hi[i] = max(hi[i], b[i] + p.loc[i])
        return tuple(lo), tuple(hi)

    def materials(self) -> list[str]:
        seen: list[str] = []
        for p in self.parts:
            for m in p.mesh.materials():
                if m not in seen:
                    seen.append(m)
        return seen


def _rng(name, seed):
    return random.Random(f"{name}:{seed}")


def _lerp(rng, lo, hi):
    return lo + (hi - lo) * rng.random()


def _walls(seed):
    return ["wall_a", "wall_b"][seed % 2]


def _roofs(seed):
    return ["roof_a", "roof_b"][(seed // 2) % 2]


# --------------------------------------------------------------------------- houses


def geo_cottage(seed):
    rng = _rng("cottage", seed)
    w, d = 0.8, 0.7
    h = _lerp(rng, 0.5, 0.7)
    wh = 0.55 * h
    wall, roof = _walls(seed), _roofs(seed)
    m = Mesh()
    m.box(-w / 2, -d / 2, 0, w / 2, d / 2, wh, wall)
    o = 0.05
    m.prism("yz", [(-d / 2 - o, wh), (d / 2 + o, wh), (0, h)], -w / 2 - o, w / 2 + o, roof)
    m.box(0.2, 0.05, wh, 0.3, 0.15, h, "roof_b")  # chimney
    m.decal("y", -d / 2, -1, -0.07, 0.07, 0.0, 0.2, "roof_b")  # door
    m.windows("y", -d / 2, -1, -0.38, -0.12, 0.1, 0.28, 1, 1, "window_band", fill=(1, 1))
    m.windows("y", -d / 2, -1, 0.12, 0.38, 0.1, 0.28, 1, 1, "window_band", fill=(1, 1))
    m.windows("x", w / 2, 1, -0.2, 0.2, 0.1, 0.28, 1, 1, "window_band", fill=(0.6, 1))
    m.windows("x", -w / 2, -1, -0.2, 0.2, 0.1, 0.28, 1, 1, "window_band", fill=(0.6, 1))
    return Model([Part("cottage", m)])


def geo_two_storey(seed):
    rng = _rng("two_storey", seed)
    h = _lerp(rng, 0.7, 0.9)
    wh = 0.62 * h
    wall, roof = _walls(seed), _roofs(seed)
    m = Mesh()
    x0, x1 = -0.45, 0.17
    m.box(x0, -0.4, 0, x1, 0.4, wh, wall)
    o = 0.05
    m.prism("xz", [(x0 - o, wh), (x1 + o, wh), ((x0 + x1) / 2, h)], -0.4 - o, 0.4 + o, roof)
    m.box(0.17, -0.34, 0, 0.45, 0.2, 0.28, "wall_b" if wall == "wall_a" else "wall_a")  # garage
    m.box(0.15, -0.36, 0.28, 0.47, 0.22, 0.32, roof)
    m.decal("y", -0.34, -1, 0.22, 0.4, 0.0, 0.22, "light_grey")  # garage door
    m.windows("y", -0.4, -1, x0 + 0.04, x1 - 0.04, 0.06, wh - 0.03, 3, 2, "window_band",
              skip={(0, 1)})
    m.decal("y", -0.4, -1, -0.19, -0.07, 0.0, 0.2, "roof_b")  # door
    m.windows("y", 0.4, 1, x0 + 0.04, x1 - 0.04, 0.06, wh - 0.03, 3, 2, "window_band")
    m.windows("x", x0, -1, -0.3, 0.3, 0.06, wh - 0.03, 2, 2, "window_band")
    m.box(-0.3, 0.1, wh, -0.2, 0.2, h - 0.02, "roof_b")  # chimney
    return Model([Part("two_storey", m)])


def geo_row_houses(seed):
    rng = _rng("row_houses", seed)
    h = _lerp(rng, 0.7, 0.9)
    wh = 0.6 * h
    m = Mesh()
    n, uw = 4, 0.4
    for i in range(n):
        x0 = -0.8 + i * uw
        wall = ["wall_a", "wall_b"][(i + seed) % 2]
        roof = ["roof_a", "roof_b"][(i + seed // 2) % 2]
        m.box(x0, -0.4, 0, x0 + uw, 0.4, wh, wall)
        m.prism("xz", [(x0, wh), (x0 + uw, wh), (x0 + uw / 2, h)], -0.42, 0.42, roof)
        cx = x0 + uw / 2
        m.decal("y", -0.4, -1, cx - 0.05, cx + 0.05, 0.0, 0.2, "roof_b")
        m.windows("y", -0.4, -1, x0 + 0.05, x0 + uw - 0.05, wh * 0.45, wh - 0.04, 1, 1,
                  "window_band", fill=(0.8, 0.9))
        m.windows("y", 0.4, 1, x0 + 0.05, x0 + uw - 0.05, 0.08, wh - 0.04, 1, 2,
                  "window_band", fill=(0.8, 0.7))
    return Model([Part("row_houses", m)])


def geo_apartments(seed):
    rng = _rng("apartments", seed)
    h = _lerp(rng, 1.5, 1.8)
    w, d = 1.2, 1.0
    wall = _walls(seed)
    m = Mesh()
    m.box(-w / 2, -d / 2, 0, w / 2, d / 2, h - 0.04, wall)
    m.box(-w / 2 - 0.02, -d / 2 - 0.02, h - 0.04, w / 2 + 0.02, d / 2 + 0.02, h, "roof_b")
    m.box(0.2, 0.1, h - 0.04, 0.45, 0.3, h - 0.0, "light_grey")  # roof access (flush)
    zl, zh = 0.04, h - 0.1
    m.windows("y", -d / 2, -1, -w / 2 + 0.06, w / 2 - 0.06, zl, zh, 4, 5, "window_band",
              skip={(0, 1), (0, 2)})
    m.windows("y", d / 2, 1, -w / 2 + 0.06, w / 2 - 0.06, zl, zh, 4, 5, "window_band")
    m.windows("x", w / 2, 1, -d / 2 + 0.08, d / 2 - 0.08, zl, zh, 3, 5, "window_band")
    m.windows("x", -w / 2, -1, -d / 2 + 0.08, d / 2 - 0.08, zl, zh, 3, 5, "window_band")
    m.decal("y", -d / 2, -1, -0.1, 0.1, 0.0, 0.22, "roof_b")  # door
    m.box(-0.2, -d / 2 - 0.12, 0.24, 0.2, -d / 2, 0.28, "light_grey")  # entrance canopy
    return Model([Part("apartments", m)])


def geo_office_tower(seed):
    rng = _rng("office_tower", seed)
    h = _lerp(rng, 2.5, 4.0)
    m = Mesh()
    m.box(-0.6, -0.6, 0, 0.6, 0.6, 0.35, "light_grey")  # podium
    m.box(-0.45, -0.45, 0.35, 0.45, 0.45, h - 0.12, "office")
    m.box(-0.25, -0.25, h - 0.12, 0.25, 0.25, h - 0.04, "light_grey")
    m.box(-0.02, -0.02, h - 0.04, 0.02, 0.02, h, "light_grey")  # antenna
    n = max(3, int((h - 0.6) / 0.2))
    step = (h - 0.6) / n
    for i in range(n):
        z0 = 0.45 + i * step
        z1 = z0 + step * 0.5
        m.decal("y", -0.45, -1, -0.4, 0.4, z0, z1, "window_band")
        m.decal("y", 0.45, 1, -0.4, 0.4, z0, z1, "window_band")
        m.decal("x", 0.45, 1, -0.4, 0.4, z0, z1, "window_band")
        m.decal("x", -0.45, -1, -0.4, 0.4, z0, z1, "window_band")
    m.windows("y", -0.6, -1, -0.5, 0.5, 0.06, 0.28, 4, 1, "window_band", fill=(0.7, 1))
    m.windows("x", 0.6, 1, -0.5, 0.5, 0.06, 0.28, 4, 1, "window_band", fill=(0.7, 1))
    return Model([Part("office_tower", m)])


def geo_mall(seed):
    rng = _rng("mall", seed)
    h = _lerp(rng, 0.8, 1.0)
    w, d = 2.4, 1.8
    m = Mesh()
    m.box(-w / 2, -d / 2, 0, w / 2, d / 2, h - 0.1, "light_grey")
    m.box(-w / 2 - 0.03, -d / 2 - 0.03, h - 0.1, w / 2 + 0.03, d / 2 + 0.03, h - 0.04,
          "mall_accent")
    m.box(-0.5, -d / 2 + 0.05, h - 0.04, 0.5, -d / 2 + 0.15, h, "mall_accent")  # signage
    m.box(0.6, 0.2, h - 0.04, 0.9, 0.5, h - 0.01, "office")  # rooftop units
    m.box(-0.9, 0.2, h - 0.04, -0.6, 0.5, h - 0.01, "office")
    m.box(-0.45, -d / 2 - 0.25, 0.3, 0.45, -d / 2, 0.36, "mall_accent")  # entrance canopy
    m.decal("y", -d / 2, -1, -0.3, 0.3, 0.0, 0.28, "window_band")
    m.windows("y", -d / 2, -1, -w / 2 + 0.1, -0.5, 0.1, h - 0.3, 3, 1, "window_band",
              fill=(0.8, 0.8))
    m.windows("y", -d / 2, -1, 0.5, w / 2 - 0.1, 0.1, h - 0.3, 3, 1, "window_band",
              fill=(0.8, 0.8))
    m.windows("x", w / 2, 1, -d / 2 + 0.2, d / 2 - 0.2, 0.15, h - 0.35, 3, 1, "window_band",
              fill=(0.7, 0.6))
    m.windows("x", -w / 2, -1, -d / 2 + 0.2, d / 2 - 0.2, 0.15, h - 0.35, 3, 1,
              "window_band", fill=(0.7, 0.6))
    return Model([Part("mall", m)])


def geo_university(seed):
    rng = _rng("university", seed)
    h = _lerp(rng, 1.0, 1.3)
    m = Mesh()
    bh = 0.55
    m.box(-1.1, -0.45, 0, 1.1, 0.7, bh, "university")
    m.box(-1.12, -0.47, bh, 1.12, 0.72, bh + 0.04, "roof_b")
    m.box(-0.55, -0.7, 0, 0.55, -0.45, 0.06, "column")  # steps
    for i in range(6):
        x = -0.45 + i * 0.18
        m.box(x - 0.035, -0.62, 0.06, x + 0.035, -0.55, 0.5, "column")
    m.box(-0.58, -0.7, 0.5, 0.58, -0.45, 0.58, "column")  # entablature
    m.prism("xz", [(-0.58, 0.58), (0.58, 0.58), (0.0, 0.78)], -0.7, -0.45, "column")
    m.box(-0.2, 0.0, bh + 0.04, 0.2, 0.4, h - 0.22, "university")  # tower
    m.cylinder("z", (0.0, 0.2), h - 0.22, h, 0.31, 0.0, 4, "roof_b", rot=math.pi / 4)
    m.windows("y", -0.45, -1, -1.0, -0.65, 0.1, bh - 0.05, 2, 2, "window_band")
    m.windows("y", -0.45, -1, 0.65, 1.0, 0.1, bh - 0.05, 2, 2, "window_band")
    m.windows("x", 1.1, 1, -0.3, 0.55, 0.1, bh - 0.05, 3, 2, "window_band")
    m.windows("x", -1.1, -1, -0.3, 0.55, 0.1, bh - 0.05, 3, 2, "window_band")
    m.decal("y", -0.45, -1, -0.12, 0.12, 0.06, 0.3, "roof_b")  # door
    return Model([Part("university", m)])


def geo_station(seed):
    rng = _rng("station", seed)
    m = Mesh()
    m.box(-1.0, -0.7, 0, 1.0, 0.1, 0.05, "light_grey")  # platform
    m.box(-0.7, 0.1, 0, 0.7, 0.7, 0.42, "light_grey")  # hall
    m.box(-0.75, 0.05, 0.42, 0.75, 0.75, 0.48, "hub_canopy")
    for x in (-0.9, -0.45, 0.0, 0.45, 0.9):
        m.box(x - 0.025, -0.65, 0.05, x + 0.025, -0.6, 0.4, "light_grey")
    m.box(-1.0, -0.7, 0.4, 1.0, 0.1, 0.45, "hub_canopy", skip_down=False)  # canopy
    m.box(-0.15, 0.3, 0.48, 0.15, 0.6, 0.8, "light_grey")  # clock tower
    m.box(-0.18, 0.27, 0.8 - 0.04, 0.18, 0.63, 0.8, "hub_canopy")
    m.decal("y", 0.1, -1, -0.6, 0.6, 0.1, 0.32, "window_band")
    m.decal("y", 0.1, -1, -0.08, 0.08, 0.0, 0.2, "depot")  # door
    m.box(-1.0, -0.12, 0.0, 1.0, -0.08, 0.02, "depot")  # rail
    m.box(-1.0, -0.35, 0.0, 1.0, -0.31, 0.02, "depot")
    m.windows("x", 0.7, 1, 0.2, 0.6, 0.1, 0.34, 2, 1, "window_band")
    m.windows("x", -0.7, -1, 0.2, 0.6, 0.1, 0.34, 2, 1, "window_band")
    return Model([Part("station", m)])


def geo_cafe(seed):
    m = Mesh()
    m.box(-0.4, -0.2, 0, 0.4, 0.4, 0.38, "wall_a")
    m.box(-0.43, -0.23, 0.38, 0.43, 0.43, 0.42, "cafe_awning")
    m.box(-0.2, 0.0, 0.42, 0.2, 0.04, 0.5, "cafe_awning")  # sign
    for i in range(4):
        x0 = -0.4 + i * 0.2
        mat = "cafe_awning" if i % 2 == 0 else "wall_b"
        m.prism("yz", [(-0.2, 0.32), (-0.2, 0.28), (-0.42, 0.2), (-0.42, 0.24)],
                x0, x0 + 0.2, mat)
    m.decal("y", -0.2, -1, -0.28, 0.0, 0.04, 0.2, "window_band")
    m.decal("y", -0.2, -1, 0.1, 0.24, 0.0, 0.2, "roof_b")
    m.windows("x", 0.4, 1, 0.0, 0.3, 0.1, 0.28, 1, 1, "window_band")
    for x in (-0.25, 0.25):  # tables
        m.cylinder("z", (x, -0.4), 0.0, 0.08, 0.05, 0.05, 6, "cafe_awning")
    return Model([Part("cafe", m)])


def geo_tree_pine(seed):
    rng = _rng("tree_pine", seed)
    h = _lerp(rng, 0.8, 1.2)
    crown = ["crown_a", "crown_b"][seed % 2]
    m = Mesh()
    m.box(-0.03, -0.03, 0, 0.03, 0.03, 0.2 * h / 1.0, "trunk")
    layers = [(0.12 * h, 0.55 * h, 0.2), (0.3 * h, 0.75 * h, 0.16), (0.5 * h, h, 0.11)]
    for z0, z1, r in layers:
        m.cylinder("z", (0.0, 0.0), z0, z1, r, 0.0, 7, crown)
    return Model([Part("tree_pine", m)])


def geo_tree_round(seed):
    rng = _rng("tree_round", seed)
    h = _lerp(rng, 0.7, 1.0)
    crown = ["crown_a", "crown_b"][seed % 2]
    other = "crown_b" if crown == "crown_a" else "crown_a"
    m = Mesh()
    m.box(-0.035, -0.035, 0, 0.035, 0.035, 0.35 * h, "trunk")
    r = 0.45 * h
    m.ico((0.0, 0.0, h - r), (0.25, 0.25, r), crown)
    m.ico((0.1, 0.05, 0.5 * h), (0.15, 0.15, 0.2 * h), other)
    return Model([Part("tree_round", m)])


# --------------------------------------------------------------------------- vehicles


def geo_truck(seed, color=None):
    body = "hex:" + (color or VAN_COLORS_HEX[seed % len(VAN_COLORS_HEX)])
    hw = 0.275
    m = Mesh()
    # open cargo bed (floor + four walls) so loaded scooters stay visible
    m.box(-hw, -0.65, 0.12, hw, 0.22, 0.17, body)
    m.box(-hw, -0.65, 0.17, -hw + 0.03, 0.22, 0.34, body)
    m.box(hw - 0.03, -0.65, 0.17, hw, 0.22, 0.34, body)
    m.box(-hw + 0.03, -0.65, 0.17, hw - 0.03, -0.62, 0.34, body)
    m.box(-hw + 0.03, 0.19, 0.17, hw - 0.03, 0.22, 0.34, body)
    # cab: wedge with sloped windscreen
    m.prism("yz", [(0.22, 0.12), (0.65, 0.12), (0.65, 0.3), (0.52, 0.46), (0.22, 0.46)],
            -hw, hw, "truck_cab")
    m.quad([(-0.22, 0.575, 0.34), (0.22, 0.575, 0.34), (0.22, 0.527, 0.43),
            (-0.22, 0.527, 0.43)], "window_band", (0, 0.7, 0.7))
    for sx in (-1, 1):
        m.decal("x", sx * hw, sx, 0.3, 0.5, 0.3, 0.42, "window_band")
    m.box(-hw, 0.65, 0.1, hw, 0.68, 0.16, "scooter_deck")  # bumper
    parts = [Part("truck", m)]
    for tag, x, y in (("FL", -hw, 0.45), ("FR", hw, 0.45), ("RL", -hw, -0.4), ("RR", hw, -0.4)):
        w = Mesh()
        w.cylinder("x", (0.0, 0.0), -0.04, 0.04, 0.11, 0.11, 8, "scooter_deck", smooth=True)
        parts.append(Part(f"wheel_{tag}", w, (x, y, 0.11), role=f"wheel_{tag}"))
    return Model(parts, empties=[("cargo", (0.0, -0.22, 0.17), "cargo")])


def geo_scooter(seed):
    m = Mesh()
    m.box(-0.03, -0.12, 0.03, 0.03, 0.12, 0.055, "scooter_deck")
    m.quad([(-0.02, -0.08, 0.057), (0.02, -0.08, 0.057), (0.02, 0.06, 0.057),
            (-0.02, 0.06, 0.057)], "scooter_accent", (0, 0, 1))
    m.box(-0.008, 0.125, 0.03, 0.008, 0.14, 0.28, "scooter_accent")  # stem
    m.box(-0.06, 0.115, 0.27, 0.06, 0.145, 0.29, "scooter_deck")  # handlebar
    for y in (-0.15, 0.155):
        m.cylinder("x", (y, 0.045), -0.01, 0.01, 0.045, 0.045, 6, "scooter_deck", smooth=True)
    return Model([Part("scooter", m)])


# --------------------------------------------------------------------------- street kit


def geo_road_segment(seed):
    m = Mesh()
    m.box(-0.4, -0.5, 0, 0.4, 0.5, 0.02, "road")
    return Model([Part("road_segment", m)])


def geo_crossing(seed):
    m = Mesh()
    m.box(-0.5, -0.5, 0, 0.5, 0.5, 0.022, "road")
    z = 0.0225
    for k in range(3):
        o = -0.22 + k * 0.22
        for sgn in (-1, 1):
            e = sgn * 0.44
            m.quad([(o - 0.05, e - 0.04, z), (o + 0.05, e - 0.04, z), (o + 0.05, e + 0.04, z),
                    (o - 0.05, e + 0.04, z)], "lane_mark", (0, 0, 1))
            m.quad([(e - 0.04, o - 0.05, z), (e + 0.04, o - 0.05, z), (e + 0.04, o + 0.05, z),
                    (e - 0.04, o + 0.05, z)], "lane_mark", (0, 0, 1))
    return Model([Part("crossing", m)])


def geo_lane_mark(seed):
    m = Mesh()
    m.box(-0.025, -0.15, 0.02, 0.025, 0.15, 0.026, "lane_mark")
    return Model([Part("lane_mark", m)])


def geo_barrier(seed):
    m = Mesh()
    for x in (-0.2, 0.2):
        m.box(x - 0.015, -0.03, 0, x + 0.015, 0.03, 0.26, "lane_mark")
    m.box(-0.25, -0.025, 0.16, 0.25, 0.025, 0.26, "barrier", skip_down=False)
    m.box(-0.25, -0.025, 0.05, 0.25, 0.025, 0.13, "lane_mark", skip_down=False)
    return Model([Part("barrier", m)])


def geo_cone(seed):
    m = Mesh()
    m.box(-0.06, -0.06, 0, 0.06, 0.06, 0.012, "barrier")
    c = (0.0, 0.0)
    m.cylinder("z", c, 0.012, 0.07, 0.05, 0.0375, 6, "barrier", caps=False)
    m.cylinder("z", c, 0.07, 0.11, 0.0378, 0.0285, 6, "lane_mark", caps=False)
    m.cylinder("z", c, 0.11, 0.18, 0.0285, 0.01, 6, "barrier", caps=True)
    return Model([Part("cone", m)])


def geo_zone_pad(seed):
    m = Mesh()
    m.flat_ring(0.78, 0.9, 0.01, 24, "pad_balanced")
    return Model([Part("zone_pad", m)])


def geo_depot(seed):
    m = Mesh()
    m.box(-1.0, -0.75, 0, 1.0, 0.75, 0.6, "depot")
    m.box(-1.04, -0.79, 0.6, 1.04, 0.79, 0.7, "depot")
    for sgn in (-1, 1):
        m.decal("y", sgn * 0.75, sgn, -1.0, 1.0, 0.48, 0.54, "depot_stripe")
        m.decal("x", sgn * 1.0, sgn, -0.75, 0.75, 0.48, 0.54, "depot_stripe")
    for i in range(3):
        cx = -0.6 + i * 0.6
        m.decal("y", -0.75, -1, cx - 0.22, cx + 0.22, 0.0, 0.38, "light_grey")
    m.box(-0.8, -0.95, 0.0, 0.8, -0.75, 0.01, "depot_stripe")  # yard apron
    return Model([Part("depot", m)])


GEOMETRY = {
    "cottage": geo_cottage, "two_storey": geo_two_storey, "row_houses": geo_row_houses,
    "apartments": geo_apartments, "office_tower": geo_office_tower, "mall": geo_mall,
    "university": geo_university, "station": geo_station, "cafe": geo_cafe,
    "tree_pine": geo_tree_pine, "tree_round": geo_tree_round, "depot": geo_depot,
    "truck": geo_truck, "scooter": geo_scooter, "road_segment": geo_road_segment,
    "crossing": geo_crossing, "lane_mark": geo_lane_mark, "barrier": geo_barrier,
    "cone": geo_cone, "zone_pad": geo_zone_pad,
}


def build_model(name, seed=0, **kwargs) -> Model:
    """Pure-Python geometry of an asset; same (name, seed) always gives the same model."""
    return GEOMETRY[name](seed, **kwargs)


# --------------------------------------------------------------------------- bpy layer


def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b), 1.0)


def make_material(name, hex_color, roughness=0.7, metallic=0.0):
    """Flat-colour Principled BSDF material, created once per ``name``."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    rgba = hex_to_rgba(hex_color)
    mat.diffuse_color = rgba
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _material_for(key):
    """Palette key or ``hex:#RRGGBB`` (van paint) to a material."""
    if key.startswith("hex:"):
        hx = key[4:]
        return make_material("van_" + hx.lstrip("#").upper(), hx, metallic=0.1)
    return make_material(key, PALETTE[key], metallic=_METALLIC.get(key, 0.0))


def _mesh_object(name, mesh):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.verts, [], mesh.faces)
    keys = mesh.materials()
    for k in keys:
        me.materials.append(_material_for(k))
    me.polygons.foreach_set("material_index", [keys.index(k) for k in mesh.face_mat])
    me.polygons.foreach_set("use_smooth", mesh.face_smooth)
    me.update()
    me.validate()
    return bpy.data.objects.new(name, me)


def build_asset(name, collection=None, seed=0, **kwargs):
    """Create the objects of asset ``name`` in ``collection``; returns the root object."""
    model = build_model(name, seed, **kwargs)
    if collection is None:
        collection = bpy.context.scene.collection
    root = None
    for part in model.parts:
        obj = _mesh_object(part.name, part.mesh)
        obj.location = part.loc
        obj["role"] = part.role or "root"
        collection.objects.link(obj)
        if root is None:
            root = obj
            obj["asset"] = name
        else:
            obj.parent = root
    for ename, loc, role in model.empties:
        e = bpy.data.objects.new(ename, None)
        e.empty_display_type = "PLAIN_AXES"
        e.empty_display_size = 0.1
        e.location = loc
        e["role"] = role
        e.parent = root
        collection.objects.link(e)
    return root


def _builder(name):
    def make(collection=None, seed=0, **kwargs):
        return build_asset(name, collection, seed, **kwargs)
    make.__name__ = f"make_{name}"
    make.__qualname__ = make.__name__
    make.__doc__ = f"Build the '{name}' asset (see ASSET_SPECS['{name}']); returns the root object."
    return make


make_cottage = _builder("cottage")
make_two_storey = _builder("two_storey")
make_row_houses = _builder("row_houses")
make_apartments = _builder("apartments")
make_office_tower = _builder("office_tower")
make_mall = _builder("mall")
make_university = _builder("university")
make_station = _builder("station")
make_cafe = _builder("cafe")
make_tree_pine = _builder("tree_pine")
make_tree_round = _builder("tree_round")
make_depot = _builder("depot")
make_truck = _builder("truck")
make_scooter = _builder("scooter")
make_road_segment = _builder("road_segment")
make_crossing = _builder("crossing")
make_lane_mark = _builder("lane_mark")
make_barrier = _builder("barrier")
make_cone = _builder("cone")
make_zone_pad = _builder("zone_pad")
