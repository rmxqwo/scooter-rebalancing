---
title: Web 3D — 063b without the crash, no empty column beside the windows, matching van colours, Easter egg
paths: web/app/view3d.js, web/app/city3d.js, web/app/egg3d.js, tests/test_models3d.py, tests/test_web_multiview.py, tests/test_view3d.py, tests/test_egg3d.py
done: pytest -q tests/test_models3d.py tests/test_web_multiview.py tests/test_view3d.py tests/test_egg3d.py
priority: 10
---
## Context
063b (`origin/task/063b-web-3d-polish`, Qusshka) has good sizes, depot and speed-aware damping, but was NOT merged: choosing
"Follow van 1" throws `ReferenceError: followLast is not defined` every frame (assigned at view3d.js:400, 568, 718, never
declared) and the view freezes. Tests stayed green because none follows a van. Task 065 (parallel) owns app.css/app.js/index.html.

## What to do
1. `git checkout origin/task/063b-web-3d-polish -- web/app/view3d.js web/app/city3d.js tests/test_models3d.py tests/test_web_multiview.py`.
2. Declare `followLast` in `mount`; look for any other undeclared identifier.
3. **No empty rectangle beside/below the camera windows** (team lead, twice). In low-fps mode the main view is cut to
   `mainWidth` and the rest of the column is a flat block (light before 063b, dark after). Always render the main view over the
   **full width**, and draw every window on top each frame. To save time at low fps reduce the pixel ratio to 1 instead of
   skipping windows; remove `skipSmall`, `columnDirty`, `COLUMN_BG` and the column clear.
4. **Van colours:** window labels (`PALETTE.vanColors`) and trucks (`library.vanColors`) use different orders: Van 2 has a green
   label and an orange truck. Use one array for trucks, labels, path lines and markers; keep it equal to view2d's VAN_COLORS.
5. Pad labels cover the truck in the small windows: hide pad label sprites while a chase window is rendered.
6. **Easter egg** (approved by the team lead): `web/app/egg3d.js` `makeEgg()` — a plain low-poly yellow ball with two black eyes
   and a smile, our own simple shapes, no textures and no third-party artwork. It stands still outside the city bounding box,
   turned to the city centre, visible from Overview, takes no part in simulation or picking.

## Check
- A node smoke test (`__TEST_NO_GL__`) that loads `web/data/easy_ga.json`, calls `setTime`, selects a van in the follow select, dispatches
  `change`, runs several animation frames and asserts nothing throws. Same for clicking a window and Overview.
- Low fps: the main scissor width always equals the full width, every frame renders all windows.
- Label colour equals truck colour for every van. Egg lies outside the node bounds and is not in the raycast targets.
Say in the report what you saw in a real browser, or that you had none.
