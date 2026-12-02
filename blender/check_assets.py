"""Build every asset in a fresh scene, check triangle budgets and render a preview.

    blender -b -P blender/check_assets.py -- --out results/3d/assets_preview.png

Exit code 1 if any asset exceeds its budget in ASSET_SPECS. Small assets are scaled up in
the preview only (the factor is printed in the label); triangle counts are unaffected.
"""
from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import assets  # noqa: E402
from assets import ASSET_SPECS, PALETTE  # noqa: E402

BUILDINGS = ["cottage", "two_storey", "row_houses", "apartments", "office_tower", "mall",
             "university", "station", "cafe", "depot"]
PROPS = ["tree_pine", "tree_round", "truck", "scooter", "road_segment", "crossing",
         "lane_mark", "barrier", "cone", "zone_pad"]
PREVIEW_SCALE = {"tree_pine": 1.3, "tree_round": 1.3, "truck": 2.0, "scooter": 4.0,
                 "lane_mark": 4.0, "barrier": 2.5, "cone": 4.0, "road_segment": 1.0}
GAP = 0.7


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="check_assets.py",
                                 description="Build all assets, check budgets, render preview.")
    ap.add_argument("--out", default="results/3d/assets_preview.png", help="preview PNG path")
    ap.add_argument("--samples", type=int, default=32, help="Eevee render samples")
    return ap.parse_args(argv)


def _try(obj, attr, value):
    try:
        setattr(obj, attr, value)
    except (AttributeError, TypeError):
        pass


def mesh_objects(root):
    return [o for o in [root, *root.children_recursive] if o.type == "MESH"]


def count_triangles(root):
    """Triangles of the evaluated meshes of ``root`` and all its descendants."""
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in mesh_objects(root):
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        total += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    return total


def make_label(text, loc, size=0.2):
    cu = bpy.data.curves.new("label", "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "TOP"
    ob = bpy.data.objects.new("label_" + text.split("\n")[0], cu)
    ob.location = loc
    ob.data.materials.append(assets.make_material("scooter_deck", PALETTE["scooter_deck"]))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def plane(name, size, loc, color_key):
    me = bpy.data.meshes.new(name)
    sx, sy = size
    me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0),
                    (-sx / 2, sy / 2, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.data.materials.append(assets.make_material(color_key, PALETTE[color_key]))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_all():
    """Build and lay out all assets in two rows.

    Returns ([(name, tris, budget, root)], width of the widest row).
    """
    scene = bpy.context.scene
    col = bpy.data.collections.new("assets")
    scene.collection.children.link(col)
    results, row_widths = [], []
    for names, y in ((BUILDINGS, 2.2), (PROPS, -2.6)):
        widths = [ASSET_SPECS[n]["footprint"][0] * PREVIEW_SCALE.get(n, 1.0) for n in names]
        total = sum(widths) + GAP * (len(names) - 1)
        x = -total / 2
        for n, w in zip(names, widths):
            root = getattr(assets, f"make_{n}")(col, seed=0)
            s = PREVIEW_SCALE.get(n, 1.0)
            root.scale = (s, s, s)
            root.location = (x + w / 2, y, 0.0)
            depth = ASSET_SPECS[n]["footprint"][1] * s
            tris = count_triangles(root)
            label = f"{n}" + (f" x{s:g}" if s != 1.0 else "") + f"\n{tris}/{ASSET_SPECS[n]['budget']} tris"
            make_label(label, (x + w / 2, y - depth / 2 - 0.2, 0.002), size=0.2)
            results.append((n, tris, ASSET_SPECS[n]["budget"], root))
            x += w + GAP
        row_widths.append(total)
    return results, max(row_widths)


def setup_render(width, out, samples):
    scene = bpy.context.scene
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.image_settings.file_format = "PNG"
    r.filepath = out
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            r.engine = engine
            break
        except TypeError:
            continue
    ev = scene.eevee
    _try(ev, "taa_render_samples", samples)
    _try(ev, "use_gtao", True)  # ambient occlusion (legacy Eevee)
    _try(ev, "use_soft_shadows", True)
    _try(ev, "use_bloom", False)
    _try(ev, "use_ssr", False)
    _try(ev, "use_raytracing", False)
    _try(scene.view_settings, "view_transform", "Standard")
    _try(scene.view_settings, "look", "None")

    # world: soft sky
    world = bpy.data.worlds.new("sky")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = assets.hex_to_rgba(PALETTE["sky"])
    bg.inputs["Strength"].default_value = 0.8

    # one warm sun
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 3.0
    sun_data.angle = math.radians(4)
    sun_data.color = assets.hex_to_rgba(PALETTE["sun"])[:3]
    _try(sun_data, "use_shadow", True)
    sun = bpy.data.objects.new("sun", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(-35))
    scene.collection.objects.link(sun)

    # perspective camera, ~40 deg tilt, 55 mm
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 55
    cam = bpy.data.objects.new("cam", cam_data)
    tilt = math.radians(40)
    dist = (width / 2 * 0.98) / math.tan(math.atan(cam_data.sensor_width / 2 / cam_data.lens))
    target = Vector((0.0, -0.1, 0.5))
    cam.location = target + Vector((0.0, -dist * math.cos(tilt), dist * math.sin(tilt)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    plane("ground", (80, 60), (0, 0, -0.004), "ground")
    results, width = build_all()
    for y in (2.2, -2.6):
        plane(f"pavement_{y}", (width + 2, 4.6 if y > 0 else 3.4), (0, y - 0.1, -0.002),
              "pavement")
    setup_render(width, os.path.abspath(args.out), args.samples)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    print(f"{'asset':14}{'tris':>6}{'budget':>8}  status")
    bad = []
    for name, tris, budget, _ in results:
        ok = tris <= budget
        if not ok:
            bad.append(name)
        print(f"{name:14}{tris:6}{budget:8}  {'ok' if ok else 'OVER BUDGET'}")
    print(f"{'total':14}{sum(r[1] for r in results):6}")

    bpy.ops.render.render(write_still=True)
    print(f"preview: {args.out}")
    if bad:
        print("FAILED: over budget: " + ", ".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
