---
title: Web 3D models 1/3: export our Blender asset library to glTF (.glb) for the browser — pure Python, no Blender
paths: scripts/export_web_models.py, web/models/, tests/test_export_web_models.py, README.md
done: python scripts/export_web_models.py --out web/models && pytest -q tests/test_export_web_models.py tests/test_readme.py
priority: 5
---
## Context
Team lead: "why does the web app not use our models? The trucks and scooters there are too simplified."
The web 3D view (`web/app/city3d.js`) builds its own primitives; our real low-poly library lives in
`blender/assets.py` (task 051, preview `results/3d/assets_preview.png`). Its geometry is **pure Python**:
`build_model(name, seed=0, **kwargs) -> Model` (`Model.parts: list[Part(name, mesh, loc, role)]`,
`Model.empties: [(name, loc, role)]` e.g. the truck `cargo` empty, `Mesh.verts / faces / face_mat / face_smooth`),
`GEOMETRY` (all asset names), `PALETTE`, `VAN_COLORS_HEX`, `ASSET_SPECS`, `_srgb_to_linear`. Blender axes: z up,
+Y forward, 1 unit = 10 m. Do not modify `blender/`.

## What to do
`scripts/export_web_models.py` (stdlib only — `json`, `struct`, `math`):
- For every name in `GEOMETRY` (8 houses, cafe, tree_pine, tree_round, depot, truck, scooter, road pieces, barrier,
  cone, zone_pad) build the model with seed 0 and write **`web/models/<name>.glb`** (glTF 2.0 binary, one node per
  `Part` with its `loc`, children of a root node; empties as extra nodes with `extras.role`).
- Convert axes to glTF (y up, −z forward): `(x, y, z)_blender → (x, z, −y)`.
- Flat shading: triangulate faces (fan), duplicate vertices per face, per-face normals; smooth faces (`face_smooth`)
  may share normals. One primitive per material; materials = `pbrMetallicRoughness` with linear `baseColorFactor`
  from `PALETTE` (roughness 0.7, metallic from the asset when given), material **names kept** (e.g. `truck_body`) so
  the browser can recolor trucks per van.
- `web/models/index.json`: `{"version": 1, "units": "1 unit = 10 m", "up": "y", "models": {name: {"file", "tris",
  "bounds": [[minx,miny,minz],[maxx,maxy,maxz]], "materials": [...], "empties": {"cargo": [x,y,z], ...}}},
  "palette": PALETTE, "van_colors": VAN_COLORS_HEX, "scales": {"building": .., "truck": .., "scooter": .., "tree": ..,
  "depot": ..}}` — take `scales` from the stylised-scale constants in `blender/city_layout.py` (import them; they were
  added by 053b) so the web looks like the Blender video.
- Total size of `web/models/` < 2 MB. One README row for the script.

## Check
`tests/test_export_web_models.py` (pure Python): every `.glb` starts with magic `glTF`, version 2, has a JSON chunk and
a BIN chunk of the declared lengths; triangle count per file equals `build_model(name).tris()`; every accessor's
`min/max` matches the data; manifest lists every `GEOMETRY` name; truck has a `cargo` empty and a `truck_body`-like
material; deterministic (two exports byte-identical); size limit.
