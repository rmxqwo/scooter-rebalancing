---
title: 3D stage 3: build the city scene and render one video per algorithm (Greedy, SA, GA, Hybrid)
paths: blender/build_scene.py, tests/test_build_scene_cli.py, results/3d/
done: pytest -q tests/test_build_scene_cli.py && "${BLENDER:-blender}" -b -P blender/build_scene.py -- --input web/data/easy_greedy.json --out /tmp/scooter_preview.mp4 --preview && python -c "import os,sys; fs=['results/3d/hard_%s.%s' % (a, e) for a in ('greedy','sa','ga','hybrid') for e in ('mp4','png')]; bad=[f for f in fs if not os.path.exists(f) or os.path.getsize(f) < 50_000]; print(bad); sys.exit(1 if bad else 0)"
requires: blender
priority: 5
---
## Context
**Read `agent/BLENDER_WORKER.md` (§1, §3, §5–7) first.** Merged and ready to use:
- `blender/assets.py` (051): `PALETTE`, `ASSET_SPECS`, `make_<name>(collection, seed)` for 8 houses, cafe,
  trees, depot, truck (children `wheel_FL/FR/RL/RR`, empty `cargo` with `obj["role"]`), scooter, road
  pieces, barrier, cone, zone_pad; 1 unit = 10 m, forward = +Y. Preview: `results/3d/assets_preview.png`.
- `blender/city_layout.py` (052): `build_layout(sim, seconds, fps, seed)` → roads, buildings (asset names),
  trees, pads (slots, visible scooters, ring state per frame), trucks (position, heading, cargo, hops per
  frame), overlay per frame, camera (units), blocked roads.
- Inputs (Python 3.11 official runs): `web/data/hard_greedy.json`, `web/data/hard_sa.json`,
  `web/data/hard_ga.json`, `results/3d/hard_hybrid_sim.json`.
Do not modify `assets.py`, `city_layout.py`, `scene_plan.py`, `src/` or other scripts.

## What to do
`blender/build_scene.py` — headless: `"$BLENDER" -b -P blender/build_scene.py -- --input <sim.json>
--out <file.mp4> [--seconds 24 --fps 24 --seed 0 --preview --still <file.png>]`:
1. `parse_args(argv)` works **without bpy** (handles the `--` separator); `bpy` is imported only in `main()`.
2. Fresh scene → build roads, crossings, lane marks, buildings, trees (instances), depot, zone pads, parked
   scooters (instances on pad slots), trucks — all from `build_layout` + `assets.make_*`.
3. Keyframes per frame: truck location/rotation, cargo scooters visibility (0–10 stacked), pad scooters
   visibility + ring colour (surplus/deficit/balanced), hop arcs (1–3 scooters per load change), blocked
   roads turning red + barriers/cones scaling in, a glowing new-path line for ~2 s after a replan,
   overlay text (algo · bench, clock, makespan, distance, scooters moved) parented to the camera.
4. Look (§3): Sun warm, world sky colour, Eevee AO + soft shadows, slow camera orbit ~60°, city fills ~80 %.
5. Output: 1280×720, 24 fps, H.264 mp4 ≤ 20 MB (lower CRF if bigger); `--still` renders frame ~60 % at 1920×1080.
   `--preview` = 480×270, 12 fps, 4 s, Eevee 8 samples (fast smoke test).
6. Render the four official videos + stills into `results/3d/hard_<algo>.mp4|png` (algo = greedy, sa, ga,
   hybrid). Watch at least the start, the first road block and the end of each; fix what looks wrong.

## Check
`tests/test_build_scene_cli.py` (no Blender): `parse_args` defaults and `--` handling; module imports without
bpy. The `done` command also runs a preview render and checks the 8 output files exist (> 50 KB).
Final message: render time per video, scene triangle count, file sizes, and what is visible at the first
road block. Commit videos only if ≤ 20 MB each (otherwise report path + size and do not commit).
