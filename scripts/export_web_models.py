"""Export the Blender asset library (blender/assets.py, pure Python) to glTF binaries.

Writes ``<out>/<name>.glb`` for every name in ``GEOMETRY`` plus ``<out>/index.json``
(manifest: triangles, bounds, materials, empties, palette, van colours, stylised scales).
Stdlib only, no Blender. Blender axes (z up, +Y forward) become glTF axes (y up, -z forward):
``(x, y, z) -> (x, z, -y)``. 1 unit = 10 m.

    python scripts/export_web_models.py --out web/models
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from assets import GEOMETRY, PALETTE, VAN_COLORS_HEX, _METALLIC, _srgb_to_linear, build_model  # noqa: E402
import city_layout  # noqa: E402

ROUGHNESS = 0.7
VAN_METALLIC = 0.1
FLOAT, USHORT, UINT = 5126, 5123, 5125
ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER = 34962, 34963


def to_gltf(p):
    """Blender (x, y, z) -> glTF (x, z, -y)."""
    return (p[0], p[2], -p[1])


def _f32(v):
    return struct.unpack("<f", struct.pack("<f", v))[0]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _face_normal(pts):
    """Unnormalised normal (Newell) of a polygon given in glTF space."""
    nx = ny = nz = 0.0
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return (nx, ny, nz)


def _unit(n):
    ln = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    return (n[0] / ln, n[1] / ln, n[2] / ln) if ln > 1e-12 else (0.0, 1.0, 0.0)


def material_def(key):
    """(name, baseColorFactor linear rgba, metallic) for a face material key."""
    if key.startswith("hex:"):
        hx, name, metallic = key[4:], "truck_body", VAN_METALLIC
    else:
        hx, name, metallic = PALETTE[key], key, _METALLIC.get(key, 0.0)
    h = hx.lstrip("#")
    rgb = [_srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)]
    return name, [round(c, 6) for c in rgb] + [1.0], metallic


def mesh_primitives(mesh):
    """Per material key: (positions, normals, indices) with per-face duplicated vertices."""
    verts = [to_gltf(v) for v in mesh.verts]
    # smooth faces share a normal per original vertex (area-weighted average)
    smooth_acc: dict[int, list[float]] = {}
    for f, smooth in zip(mesh.faces, mesh.face_smooth):
        if smooth:
            n = _face_normal([verts[i] for i in f])
            for i in f:
                acc = smooth_acc.setdefault(i, [0.0, 0.0, 0.0])
                for k in range(3):
                    acc[k] += n[k]
    groups: dict[str, tuple[list, list, list]] = {}
    for f, mat, smooth in zip(mesh.faces, mesh.face_mat, mesh.face_smooth):
        pos, nor, idx = groups.setdefault(mat, ([], [], []))
        pts = [verts[i] for i in f]
        flat = _unit(_face_normal(pts))
        base = len(pos)
        for i, p in zip(f, pts):
            pos.append(p)
            nor.append(_unit(tuple(smooth_acc[i])) if smooth else flat)
        for k in range(1, len(f) - 1):
            idx.extend((base, base + k, base + k + 1))
    return groups


class _Buffer:
    def __init__(self):
        self.data = bytearray()
        self.views: list[dict] = []
        self.accessors: list[dict] = []

    def add(self, payload, target, count, ctype, atype, lo=None, hi=None):
        while len(self.data) % 4:
            self.data.append(0)
        self.views.append({"buffer": 0, "byteOffset": len(self.data),
                           "byteLength": len(payload), "target": target})
        self.data.extend(payload)
        acc = {"bufferView": len(self.views) - 1, "componentType": ctype, "count": count,
               "type": atype}
        if lo is not None:
            acc["min"], acc["max"] = lo, hi
        self.accessors.append(acc)
        return len(self.accessors) - 1


def _vec3_payload(vs):
    flat = [_f32(c) for v in vs for c in v]
    return struct.pack(f"<{len(flat)}f", *flat), flat


def build_glb(name, model) -> bytes:
    buf = _Buffer()
    materials: list[dict] = []
    mat_index: dict[str, int] = {}
    meshes: list[dict] = []
    nodes: list[dict] = []
    children: list[int] = []

    def material_for(key):
        mname, color, metallic = material_def(key)
        if mname not in mat_index:
            mat_index[mname] = len(materials)
            materials.append({"name": mname, "pbrMetallicRoughness": {
                "baseColorFactor": color, "metallicFactor": metallic,
                "roughnessFactor": ROUGHNESS}, "doubleSided": False})
        return mat_index[mname]

    for part in model.parts:
        prims = []
        for key, (pos, nor, idx) in mesh_primitives(part.mesh).items():
            pb, flat = _vec3_payload(pos)
            lo = [min(flat[k::3]) for k in range(3)]
            hi = [max(flat[k::3]) for k in range(3)]
            a_pos = buf.add(pb, ARRAY_BUFFER, len(pos), FLOAT, "VEC3", lo, hi)
            nb, _ = _vec3_payload(nor)
            a_nor = buf.add(nb, ARRAY_BUFFER, len(nor), FLOAT, "VEC3")
            if len(pos) < 65536:
                ib, ctype = struct.pack(f"<{len(idx)}H", *idx), USHORT
            else:
                ib, ctype = struct.pack(f"<{len(idx)}I", *idx), UINT
            a_idx = buf.add(ib, ELEMENT_ARRAY_BUFFER, len(idx), ctype, "SCALAR",
                            [min(idx)], [max(idx)])
            prims.append({"attributes": {"POSITION": a_pos, "NORMAL": a_nor}, "indices": a_idx,
                          "material": material_for(key), "mode": 4})
        meshes.append({"name": part.name, "primitives": prims})
        node = {"name": part.name, "mesh": len(meshes) - 1}
        if any(part.loc):
            node["translation"] = [_f32(c) for c in to_gltf(part.loc)]
        if part.role:
            node["extras"] = {"role": part.role}
        children.append(len(nodes) + 1)
        nodes.append(node)
    for ename, loc, role in model.empties:
        children.append(len(nodes) + 1)
        nodes.append({"name": ename, "translation": [_f32(c) for c in to_gltf(loc)],
                      "extras": {"role": role}})
    nodes = [{"name": name, "children": children}] + nodes

    gltf = {
        "asset": {"version": "2.0", "generator": "scripts/export_web_models.py"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": nodes, "meshes": meshes,
        "materials": materials, "accessors": buf.accessors, "bufferViews": buf.views,
        "buffers": [{"byteLength": (len(buf.data) + 3) & ~3}],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    bn = bytes(buf.data) + b"\0" * (-len(buf.data) % 4)
    total = 12 + 8 + len(js) + 8 + len(bn)
    return (struct.pack("<4sII", b"glTF", 2, total)
            + struct.pack("<I4s", len(js), b"JSON") + js
            + struct.pack("<I4s", len(bn), b"BIN\0") + bn)


def manifest_entry(name, model):
    lo, hi = model.bounds()
    return {
        "file": f"{name}.glb",
        "tris": model.tris(),
        "bounds": [[round(c, 6) for c in to_gltf(lo)], [round(c, 6) for c in to_gltf(hi)]],
        "materials": [material_def(k)[0] for k in model.materials()],
        "empties": {n: [round(c, 6) for c in to_gltf(loc)] for n, loc, _ in model.empties},
    }


def _bounds_fix(entry):
    """Axis swap flips min/max of the old y axis (z' = -y): reorder to min <= max."""
    lo, hi = entry["bounds"]
    entry["bounds"] = [[min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]]
    return entry


def export_all(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    models = {}
    for name in GEOMETRY:
        model = build_model(name, seed=0)
        (out / f"{name}.glb").write_bytes(build_glb(name, model))
        models[name] = _bounds_fix(manifest_entry(name, model))
    index = {
        "version": 1, "units": "1 unit = 10 m", "up": "y", "models": models,
        "palette": PALETTE, "van_colors": VAN_COLORS_HEX,
        "scales": {"building": city_layout.BUILDING_SCALE, "truck": city_layout.TRUCK_SCALE,
                   "scooter": city_layout.SCOOTER_SCALE, "tree": city_layout.TREE_SCALE,
                   "depot": city_layout.DEPOT_SCALE},
    }
    (out / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
    return index


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "web" / "models"), help="output directory")
    args = ap.parse_args(argv)
    index = export_all(Path(args.out))
    total = sum(f.stat().st_size for f in Path(args.out).iterdir())
    print(f"wrote {len(index['models'])} models to {args.out} ({total / 1024:.0f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
