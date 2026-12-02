"""web/models glTF export (task 061): pure Python, no Blender."""
import importlib.util
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
SPEC = importlib.util.spec_from_file_location("export_web_models", ROOT / "scripts" / "export_web_models.py")
exp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(exp)

from assets import GEOMETRY, build_model  # noqa: E402

SIZES = {"SCALAR": 1, "VEC3": 3}
FMT = {5126: "f", 5123: "H", 5125: "I"}


def parse(data: bytes):
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2 and length == len(data)
    jl, jt = struct.unpack_from("<I4s", data, 12)
    assert jt == b"JSON"
    gltf = json.loads(data[20:20 + jl])
    off = 20 + jl
    bl, bt = struct.unpack_from("<I4s", data, off)
    assert bt == b"BIN\0"
    assert off + 8 + bl == len(data)
    return gltf, data[off + 8:off + 8 + bl]


def read_accessor(gltf, binary, i):
    a = gltf["accessors"][i]
    v = gltf["bufferViews"][a["bufferView"]]
    n = a["count"] * SIZES[a["type"]]
    return struct.unpack_from(f"<{n}{FMT[a['componentType']]}", binary, v["byteOffset"]), a


def export(tmp_path):
    exp.export_all(tmp_path)
    return tmp_path


def test_every_glb_valid_and_tris_match(tmp_path):
    export(tmp_path)
    for name in GEOMETRY:
        gltf, binary = parse((tmp_path / f"{name}.glb").read_bytes())
        assert gltf["buffers"][0]["byteLength"] == len(binary)
        tris = 0
        for mesh in gltf["meshes"]:
            for prim in mesh["primitives"]:
                idx, _ = read_accessor(gltf, binary, prim["indices"])
                tris += len(idx) // 3
        assert tris == build_model(name).tris(), name


def test_accessor_min_max_match_data(tmp_path):
    export(tmp_path)
    for name in GEOMETRY:
        gltf, binary = parse((tmp_path / f"{name}.glb").read_bytes())
        for i, acc in enumerate(gltf["accessors"]):
            vals, a = read_accessor(gltf, binary, i)
            if "min" not in a:
                continue
            k = SIZES[a["type"]]
            for c in range(k):
                assert min(vals[c::k]) == a["min"][c] and max(vals[c::k]) == a["max"][c], name


def test_manifest_truck_and_materials(tmp_path):
    export(tmp_path)
    index = json.loads((tmp_path / "index.json").read_text())
    assert set(index["models"]) == set(GEOMETRY)
    assert index["up"] == "y" and index["version"] == 1
    assert set(index["scales"]) == {"building", "truck", "scooter", "tree", "depot"}
    truck = index["models"]["truck"]
    assert "cargo" in truck["empties"]
    assert "truck_body" in truck["materials"]
    lo, hi = truck["bounds"]
    assert all(a <= b for a, b in zip(lo, hi))
    gltf, _ = parse((tmp_path / "truck.glb").read_bytes())
    assert any(n["name"] == "cargo" and n["extras"]["role"] == "cargo" for n in gltf["nodes"])
    assert "truck_body" in [m["name"] for m in gltf["materials"]]
    # axis swap: blender y is forward, glTF -z is forward
    b = build_model("truck").bounds()
    assert lo[1] == b[0][2] and hi[2] == -b[0][1]


def test_deterministic_and_small(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    exp.export_all(a)
    exp.export_all(b)
    files = sorted(p.name for p in a.iterdir())
    assert files == sorted(p.name for p in b.iterdir())
    for f in files:
        assert (a / f).read_bytes() == (b / f).read_bytes(), f
    assert sum(p.stat().st_size for p in a.iterdir()) < 2 * 1024 * 1024


def test_committed_models_present():
    models = ROOT / "web" / "models"
    assert (models / "index.json").exists()
    assert sum(p.stat().st_size for p in models.iterdir()) < 2 * 1024 * 1024
