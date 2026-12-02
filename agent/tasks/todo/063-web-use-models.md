---
title: Web 3D models 3/3: use our glTF models in the browser (trucks, scooters, houses, trees, depot)
paths: web/app/models3d.js, web/app/city3d.js, web/app/view3d.js, web/vendor/three/GLTFLoader.js, web/vendor/three/BufferGeometryUtils.js, tests/test_models3d.py
done: pytest -q tests/test_models3d.py tests/test_view3d.py tests/test_web_multiview.py tests/test_web_e2e.py
priority: 5
---
## Context
Merged: 061 exported our Blender library to `web/models/<name>.glb` + `web/models/index.json` (files, tris, bounds,
materials incl. a truck body material, empties incl. truck `cargo`, `palette`, `van_colors`, `scales`); 062 added the
multi-view layout (main view, minimap, third-person windows per van) in `view3d.js`. The city is still built from
primitives in `web/app/city3d.js`. Team lead: the web must use **our** models (same as the Blender video).
three.js is vendored at `web/vendor/three/three.module.min.js` (r160). No CDN at runtime.

## What to do
- Vendor `GLTFLoader.js` (from three@0.160.0 `examples/jsm/loaders/GLTFLoader.js`) and its dependency
  `BufferGeometryUtils.js` (`examples/jsm/utils/`) into `web/vendor/three/`, rewrite their imports to relative files.
- `web/app/models3d.js`: `loadModels(baseUrl) -> Promise<Library>` reads `index.json`, loads every `.glb` once, exposes
  `library.instance(name)` (clone) and `library.instancedMesh(name, count)` (one `InstancedMesh` per material primitive,
  geometry merged per material) and `library.scale(kind)` from the manifest `scales`.
- `city3d.js`: replace the primitive builders with the library: zone buildings by type (same mapping as now /
  `blender/city_layout.py`), filler houses and trees as **InstancedMesh**, depot, zone pads; trucks = clones of `truck`
  with the body material recoloured to the van colour; **cargo**: up to 10 `scooter` instances stacked at the truck's
  `cargo` empty; pad scooters = `scooter` instances on the pad slots. Keep the footprint/no-overlap logic and
  polygonOffset from 059b; keep the primitive builders as a **fallback** if `loadModels` fails (log a warning).
- `view3d.js`: await the library before building the city in `load(timeline)` (show a small "Loading models…" label);
  keep the 062 multi-view and the `docs/web_api.md` interface unchanged.
- Performance target: ≥ 40 fps on hard with all views; total draw calls reported in the final message.

- **Frame-rate independent damping** (found while verifying 062e): the chase/follow cameras use a per-frame lerp
  (`CHASE_LERP = 0.1`), so below ~10 fps or at high playback speed they trail far behind and the windows show an empty road.
  Use `alpha = 1 - Math.exp(-dtSeconds / TAU)` (TAU ~ 0.25 s) and snap when the camera is > 3x CHASE_BACK from its target.
  Measured: at 1.6 fps windows show no truck while playing, all 5 trucks appear ~38 frames after pausing.

## Check
`tests/test_models3d.py`: vendored loader files exist with relative imports only; `models3d.js` reads `index.json`,
uses `InstancedMesh`, recolours the truck body; `city3d.js` keeps a fallback path; every model name used in JS exists in
`web/models/index.json`. Existing web tests pass. Final message: screenshot / description of trucks with stacked
scooters and the fps. Also test that damping depends on dt.
Do not trust green tests alone: open `/app/` in a browser if you have one and say in the report what you did or did not see.
