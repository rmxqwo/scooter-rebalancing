---
title: Bonus 3D (part 1): scene plan from sim.json, pure Python (no Blender needed)
paths: blender/scene_plan.py, tests/test_blender_scene.py
done: pytest -q tests/test_blender_scene.py
priority: 1
---
## Context
`scripts/export_sim.py` writes `sim.json` (format: `docs/sim_json_format.md`). 3D video is the
+1% bonus and a backup for the demo. Assumption (QUESTIONS Q1): schematic city, mp4 20–30 s.
This task is the Blender-independent part; rendering is a separate task (requires blender) that
will read your `plan_scene` output. Do not modify `src/` or other scripts.

## What to do
`blender/scene_plan.py` — pure Python, must NOT import `bpy`:
`plan_scene(sim: dict, seconds=24, fps=24) -> dict` with
- `objects`: roads (two endpoints, width by category), zones (position, colour by type),
  vans (colour by van id), depot; coordinates in metres (km * 1000), z = 0 ground;
- `frames`: list of length seconds*fps; each has van positions (interpolated from sim frames,
  night time compressed into `seconds`), zone heights (proportional to scooters), list of red
  (blocked) roads, clock text `HH:MM` starting 22:00;
- `camera`: orbit centre and radius covering the city bbox.
Also `load_sim(path)` and a CLI `python blender/scene_plan.py results/sim.json` printing a summary.

## Check
`tests/test_blender_scene.py` (generate sim.json in `tmp_path` via `scripts/export_sim.py` on easy):
frame count == seconds*fps; every van has a position in every frame inside the bbox; zone heights
in the last frame match targets; on hard a road from `events` is red after its event time and not
before; module imports without `bpy` installed.
