---
title: 3D stage 2: city layout from sim.json — buildings, scooter pads, cargo, overlays (pure Python)
paths: blender/city_layout.py, tests/test_city_layout.py
done: pytest -q tests/test_city_layout.py tests/test_blender_scene.py
priority: 3
---
## Context
**Read `agent/BLENDER_WORKER.md` §5 (data → scene mapping).** This stage needs **no Blender**: it turns
a sim.json (`docs/sim_json_format.md`, e.g. `web/data/hard_ga.json`) plus `blender/scene_plan.plan_scene`
output into a complete, bpy-free scene description that the Blender stage (053) will only instantiate.
Do not import bpy. Do not modify `blender/scene_plan.py` or anything outside `paths`.

## What to do
`blender/city_layout.py`, units: 1 unit = 10 m (km × 100), z up:
- `road_strips(sim) -> list[dict]` — per edge: endpoints, width by category (arterial 1.2, center 1.0,
  residential 0.8), lane-mark positions for arterial roads.
- `building_lots(sim, seed=0) -> list[dict]` — fill free space between roads (grid sampling + distance
  to every road strip ≥ half width + margin, no overlaps): asset type chosen by distance to the centre
  (offices/apartments in the centre, houses mid, cottages + trees at the edge), rotation in 90° steps
  facing the nearest road; the building at each **zone** node matches the zone type (mapping in §5).
- `zone_pads(sim) -> list[dict]` — pad position next to the zone node on the side away from roads,
  `slots` (grid of up to 15 scooter positions), and per-frame `visible_scooters`, `overflow` (+N label),
  `ring` state (`surplus` / `deficit` / `balanced` from current vs target).
- `truck_tracks(sim, plan) -> list[dict]` — per van per video frame: position, heading (radians, from
  movement direction, kept when standing), `cargo` (0–10), and `hops` events (frame, zone, +/-1..3) when
  load changes, for the pick-up animation.
- `overlay(sim, plan) -> list[dict]` — per video frame: algo, bench, clock `HH:MM`, makespan, distance,
  scooters moved so far.
- `build_layout(sim, seconds=24, fps=24, seed=0) -> dict` combining all of the above (+ the `camera` and
  `blocked` data from `plan_scene`) and a CLI printing counts.

## Check
`tests/test_city_layout.py` on `web/data/easy_greedy.json` and `web/data/hard_ga.json`: no building
overlaps a road or another building; every zone has a building of the mapped type and a pad with
≤ 15 slots; visible scooters at the last frame equal targets (capped at 15 + overflow); truck cargo is
always in [0, 10] and equals sim `load` at sampled frames; headings are finite; deterministic for a
seed; layout of hard has ≥ 60 buildings and builds in < 5 s; module imports without bpy.


---
FAILED 2026-12-02 20:36 на MacBook-Pro-Matvej.local
agent=1 done=False artifact=True push=True
ver>__ prefix. Deny and ask rules accept wildcards anywhere.
Ignoring --allowedTools rule "**no": Wildcard tool name "**no" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Ignoring --allowedTools rule "Blender**:": Wildcard tool name "Blender**:" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Ignoring --allowedTools rule "**zone**": Wildcard tool name "**zone**" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Error: Input must be provided either through stdin or as a prompt argument when using --print

$ pytest -q tests/test_city_layout.py tests/test_blender_scene.py
/bin/bash: pytest: command not found

$ git add -A

$ git push --force origin HEAD:refs/heads/task/052-city-layout
remote: 
remote: Create a pull request for 'task/052-city-layout' on GitHub by visiting:        
remote:      https://github.com/rmxqwo/scooter-rebalancing/pull/new/task/052-city-layout        
remote: 
To https://github.com/rmxqwo/scooter-rebalancing.git
 * [new branch]      HEAD -> task/052-city-layout

