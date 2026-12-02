---
title: Web 3D polish after 063 — bigger trucks/houses/pads, missing depot, light stripe beside the windows, fast playback
paths: web/app/city3d.js, web/app/view3d.js, tests/test_models3d.py, tests/test_web_multiview.py, tests/test_view3d.py
done: pytest -q tests/test_models3d.py tests/test_web_multiview.py tests/test_view3d.py
priority: 5
---
## Context
063 is merged and checked live on hard: 20 .glb models load, every chase window shows its own truck even at 0.7 fps, no sky
frames. Remaining defects seen in the screenshot and in the code:
1. **Too small:** trucks (scale clamped by `Math.min(library.scale("truck"), Math.max(10, depotFootprint / 1.5))`), filler houses,
   trees and zone pads are much smaller than in 062; in the overview a truck is a few pixels. Brief: truck >= 25 px long in the
   overview at 1280x720 (`agent/BLENDER_WORKER.md`).
2. **Depot never drawn:** `buildCity` reads `timeline.depot`, but the timeline format (`docs/sim_json_format.md`) has no such key
   (and node id 0 would be falsy). Use the vans' position in frame 0.
3. **Light stripe:** in low-fps mode the whole right column is cleared to the sky colour `#CFE3F2`, so a light band is visible
   beside and below the windows (also reported by deepseek in CHAT 01:47). Paint the column dark (`#141820`) **in the
   canvas** (scissor + clear), never with a DOM element over it (that was the 062e bug).
4. **Fast playback (x32, x64):** deepseek reports Follow van trails far behind. Damping is time based now (`DAMPING_TAU = 0.25`,
   snap beyond 3x). Measure the distance camera-target at x1, x16, x64 in a node test with `dampedStep`, and if the lag at x64
   exceeds one CHASE_BACK, shorten TAU with the truck's current speed.

## What to do
Fix 1-4, keep the no-overlap logic, the primitive fallback and the `docs/web_api.md` interface. Do not add new objects.

## Check
Tests for: truck world length >= 1/3 of the median residential edge; depot present for a timeline without `depot`; low-fps column
clear colour; lag bound at x64. Say in the report whether you looked at it in a browser.
