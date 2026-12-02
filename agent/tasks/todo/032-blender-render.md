---
title: Bonus 3D (part 2): render mp4 in Blender from the scene plan
paths: blender/build_scene.py, docs/render_3d.md, tests/test_build_scene_cli.py
done: pytest -q tests/test_build_scene_cli.py
requires: blender
priority: 1
---
## Context
Part 1 is merged: `blender/scene_plan.py` → `plan_scene(sim, seconds=24, fps=24)` returns
`objects` (roads, zones, vans, depot; metres), `frames` (van positions, zone heights, red roads,
clock `HH:MM`) and `camera` (orbit centre/radius); `load_sim(path)`. `sim.json` comes from
`python scripts/export_sim.py --bench hard --algo GA --out results/sim.json`.
Do not modify `blender/scene_plan.py`, `src/` or other scripts.

## What to do
`blender/build_scene.py`, run as
`blender -b -P blender/build_scene.py -- --input results/sim.json --out results/demo3d.mp4 [--seconds 24 --fps 24]`:
- import `scene_plan` from the same folder (add it to `sys.path`), build meshes from `objects`
  (roads = thin boxes, zones = cylinders with colour by type, vans = cubes, depot = black box),
  keyframe van locations / zone heights (scale z) / road colour (material emission red after block)
  for every frame, add a text object with the clock, a camera orbiting the city, a sun light;
- render with Eevee 1280x720, FFMPEG H.264 mp4. Keep the argument parsing in a function
  `parse_args(argv)` that works **without** `bpy` (import `bpy` only inside `main()`).
- `docs/render_3d.md`: commands, render time on your machine, file size.

## Check
`tests/test_build_scene_cli.py` (no Blender needed): `parse_args` handles the `--` separator and
defaults; the module imports without `bpy`. Then actually render once on your Blender machine and
put the mp4 path, duration and size in the final message. Commit the mp4 only if < 20 MB
(add `results/demo3d.mp4` to the commit then; otherwise just report).
