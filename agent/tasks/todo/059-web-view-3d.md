---
title: Web app 4/5: 3D view in the browser (three.js, low-poly city, trucks with scooters)
paths: web/app/view3d.js, web/app/city3d.js, web/vendor/three/, tests/test_view3d.py
done: pytest -q tests/test_view3d.py
priority: 3
---
## Context
**Contract: `docs/web_api.md`** — implement the same view interface as the 2D view:
`export function mount(container) -> {load(timeline), setTime(t), onRoadClick(cb), resize(), dispose()}`.
The app shell (task 058, parallel) loads `./view3d.js` lazily and switches 2D/3D with the same timeline.
**Art brief: `agent/BLENDER_WORKER.md` §1, §3, §5 and the readability rule** (palette, low-poly, stylised
scale: buildings ×4–6, trucks/scooters ×8–10; the city is ~10 km, 1 unit = 10 m). This is the browser twin of
the Blender video — same look, but real-time. Do not modify files outside `paths`.

## What to do
- Vendor three.js locally (no CDN at runtime): `web/vendor/three/three.module.min.js` and
  `web/vendor/three/OrbitControls.js` from the npm package **three@0.160.0** (`build/three.module.min.js`,
  `examples/jsm/controls/OrbitControls.js` — fix its import to `./three.module.min.js`), plus the MIT
  `LICENSE`. Import with relative paths.
- `city3d.js`: procedural low-poly builders (BoxGeometry / CylinderGeometry / ConeGeometry, flat
  `MeshStandardMaterial` colours from the palette, `flatShading`): 8 house types (cottage, two-storey, row
  houses, apartments, office tower, mall, university, station), cafe, 2 trees, depot, truck (cab + cargo box +
  4 wheels), scooter, road strips (width by category) with lane marks, zone pads with rings. Zone buildings
  match zone type (same mapping as `blender/city_layout.py`); fill blocks with seeded filler buildings and trees
  (port the lot logic from `blender/city_layout.py` or do a simpler grid version — no overlaps with roads).
  **Instancing** (`InstancedMesh`) for scooters, trees and filler houses — target ≥ 50 fps on a laptop.
- `view3d.js`: scene, `HemisphereLight` + warm `DirectionalLight` with soft shadows, sky background, ground;
  `load(timeline)` builds the city once; `setTime(t)` interpolates trucks (position + heading), cargo (0–10
  scooters stacked in the box), pad scooters (count) and ring colours (surplus / deficit / balanced), blocked
  roads red + barrier; OrbitControls + buttons "Overview" / "Follow van N" (smooth damped follow camera);
  raycast road click → `onRoadClick({u, v, t})`; **no z-fighting** (layer offsets, `polygonOffset` on roads,
  sensible near/far planes) — see `agent/BLENDER_WORKER.md` §9.
- A standalone preview page is not required; the app shell hosts the view.

## Check
`tests/test_view3d.py` (Python, no browser): vendored files exist and contain three's `REVISION = "160"`;
`view3d.js` exports `mount` with the 5 methods; imports are relative only; `city3d.js` defines builders for the
8 house types, truck, scooter, tree, depot; uses `InstancedMesh`; no `http(s)://` in JS. If `node` exists:
`node --check` on `view3d.js` and `city3d.js`. Final message: screenshot path (take one with any headless
browser you have, optional) and fps estimate.
