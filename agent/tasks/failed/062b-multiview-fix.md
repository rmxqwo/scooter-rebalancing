---
title: Web multi-view fixes: third-person windows render black + minimap unreadable
paths: web/app/view3d.js, web/app/view2d.js, web/app/app.css, tests/test_web_multiview.py
done: pytest -q tests/test_web_multiview.py tests/test_view3d.py tests/test_web_app.py tests/test_web_e2e.py
priority: 5
---
## Context
062 (Qusshka) is merged: layout is right — main 3D view, right column with 5 windows and correct labels
(`Van 0 · 7/10 · → zone 5`, van colours), minimap panel bottom-left, Overview / Follow van… The orchestrator checked it in
a real browser (`scripts/serve.py`, hard, GA, Play, devicePixelRatio = 2, main canvas CSS 744×719, backing 1488×1438):
1. **All chase windows are black.** The `.van-window` / `.van-column` overlays are transparent (`rgba(0,0,0,0)`), so the
   black comes from the canvas: only the clear colour is drawn in those regions — the chase render lands outside its
   scissor box or the camera sees nothing. Most likely cause: mixing device pixels and CSS pixels. In three.js
   `renderer.setViewport/setScissor(x, y, w, h)` take **CSS pixels** with **y from the bottom** (three multiplies by the
   pixel ratio itself); compute `y = canvasCssHeight - rect.bottom_relative_to_canvas`, not from `canvas.height`. Also check
   each chase camera's `aspect = w / h` + `updateProjectionMatrix()`, its position (scene units, not km) and that
   `lookAt` targets the truck. Main view must not be drawn over the column (scissor main to its own width).
2. **Minimap unreadable:** the 2D map is squeezed into the top-left part of the panel and zone labels overlap. In minimap
   mode: fit the city to the whole panel (use `fitTransform` with the panel's CSS size), hide `current/target` labels and
   van load text, smaller zone dots (radius 3–4 px), keep roads/blocked roads/vans/camera marker.
Interface in `docs/web_api.md` unchanged. Task 063 (glTF models) waits for this fix; do not touch `city3d.js`.

## What to do
Fix both; add a debug flag `?debugViews=1` that outlines every viewport rectangle (helps verify the scissor boxes).

## Check
Extend `tests/test_web_multiview.py`: the viewport/scissor y is computed from CSS height (no `canvas.height` /
`drawingBufferHeight` in that code path), chase cameras call `updateProjectionMatrix`, minimap mode hides labels. Existing
tests pass. **Required:** open `/app/` (hard, GA, Play) in any browser you have and confirm in the final message that each
right-hand window shows its truck from behind (screenshot path if possible) and that the whole city fits the minimap.


---
REVERTED 03.12 00:40 by orchestrator after a browser check: on a fresh load (hard, GA, Play) the 2D minimap canvas is 744x719 at the top of the view area and the 3D canvas is pushed below it (top 765), document height 1484-2922; every click on "3D" appends another WebGL canvas below (3 clicks = 3 canvases). Chase-window fix itself not verifiable because 3D is off-screen. Follow-up: 062c.
