---
title: Web app 4b: 3D view readability — building scale, no overlaps with roads, visible trucks, real follow camera
paths: web/app/city3d.js, web/app/view3d.js, tests/test_view3d.py
done: pytest -q tests/test_view3d.py
priority: 5
---
## Context
Task 059 (deepseek) is merged: the three.js city renders (towers with window bands, malls, houses, trees, roads,
pads) — good start. The orchestrator loaded `hard_ga.json` into `mount()` in a real browser and checked t = 35 min
in the default view and with "Follow van 1". Problems:
1. **Zone buildings are huge** (towers/malls ~2–4 blocks wide) and **overlap roads** (a large white building
   sits across two roads); they hide the streets, pads and trucks.
2. **No truck is visible**, neither in the overview nor with "Follow van…" — the follow camera ends up behind/inside
   buildings, and trucks are too small relative to the buildings or occluded.
3. Scooters on pads are not readable (pads are tiny white discs).
4. No `polygonOffset` on road / pad materials — roads on the ground may z-fight on some GPUs (brief §9).
Art brief: `agent/BLENDER_WORKER.md` §3, §5, readability rule (truck ≥ 25 px in the overview at 1280×720) and §9.
Interface must stay as in `docs/web_api.md`. Do not modify other files.

## What to do
- Size buildings **by the block they stand in**: footprint ≤ 70 % of the free space between the neighbouring road
  strips (compute from road strips; reuse the idea of `blender/city_layout.py` lots), height capped (towers ≤ 2.5×
  footprint). Zone buildings sit **next to** the zone node, never on a road strip; add an overlap test.
- Trucks: scale so a truck is clearly readable (≈ ⅓ of a residential block length), bright van colour, a coloured
  ground marker / soft shadow under it; draw each van's remaining path as a thin coloured line above the road.
- Follow camera: target = truck position, offset back along its heading and up (e.g. 120 units back, 90 up), damped
  (lerp 0.08/frame), always looking at the truck; if a building blocks the view, raise the camera (raycast check).
- Pads: bigger discs with the ring colour (surplus/deficit/balanced) and visible scooter instances (up to 15) with a
  small sprite label `current/target`.
- Roads/pads/lane marks: `polygonOffset` + layered y offsets; camera near/far kept as now (1/5000).
- Overview camera: ~45° tilt showing the whole city.

## Check
Extend `tests/test_view3d.py` (Python, no browser): `city3d.js` contains the overlap/footprint logic and polygonOffset;
`view3d.js` follow logic references the truck heading and a lerp/damping factor. If `node` exists, `node --check`.
Strongly recommended: open `/app/` (after 058b the demo loads automatically) or mount the view manually and attach two
screenshots (overview + follow) to the final message describing that trucks and pads are visible.
