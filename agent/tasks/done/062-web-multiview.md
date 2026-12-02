---
title: Web 3D views: main view + 2D minimap in a corner + third-person windows above every van on the right
paths: web/app/view3d.js, web/app/app.js, web/app/app.css, web/app/index.html, web/app/view2d.js, tests/test_web_multiview.py
done: pytest -q tests/test_web_multiview.py tests/test_view3d.py tests/test_web_app.py tests/test_web_e2e.py
priority: 5
---
## Context
Team lead wants several views at once in the web app (`/app/`, served by `python scripts/serve.py`):
1. **Main view** — the 3D city (overview / orbit, as now);
2. the **2D map moved into a corner** of the 3D view as a minimap (instead of a separate 2D mode);
3. **fixed cameras above the vans**: on the right, a column of **small windows, one per van, each a third-person
   (chase) view** of that van.
Current code: `web/app/view3d.js` (`mount(container)` → `{load, setTime, onRoadClick, resize, dispose}`, has
Overview / Follow van… and a damped follow camera), `web/app/view2d.js` (2D canvas view with the same interface,
`fitTransform` exported), `web/app/app.js` (shell: playback, 2D/3D toggle), `web/app/app.css`, `index.html`.
Interface in `docs/web_api.md` must keep working (`mount` + 5 methods). Task 063 will later swap the primitive models
for our real glTF models — do not touch `city3d.js` now.

## What to do
- **Single WebGLRenderer, several viewports** (`setViewport` + `setScissor` + `setScissorTest(true)`): main camera fills
  the area; right column = one small viewport per van (16:9, ~22 % of the width, stacked; if more than 5 vans show 5 +
  ‹ › paging). Each small camera is a **third-person chase cam**: behind the van along its heading and above it
  (e.g. 60 units back, 45 up, looking slightly ahead of the van), damped. HTML overlay label per window:
  `Van N · 7/10 · → zone 42` (next stop from the timeline) with the van colour.
- **Click a small window** → the main camera follows that van (smooth transition); an "Overview" button returns.
  Optional "pin": keep the main view on a van.
- **Minimap**: mount the 2D view (`view2d.mount`) into a corner overlay (bottom-left, ~26 % width, semi-transparent
  rounded panel) sharing the same timeline and time; draw the main 3D camera position + view direction on it;
  click on the minimap → main camera flies to that point (overview height). Road clicks on the minimap still block
  roads (existing `onRoadClick`). The separate 2D/3D toggle may stay, but default = 3D with minimap.
- Performance: render small views at lower pixel ratio (1.0) and every 2nd frame if fps < 40; keep ≥ 40 fps on hard.
- Resize: all viewports and the minimap follow the container size.

## Check
`tests/test_web_multiview.py` (Python, no browser): view3d.js uses `setScissor`/`setViewport`, creates one camera per
van, label format contains `Van` and load; app/index wire a minimap container that mounts `view2d`; existing web tests
still pass. If `node` exists, `node --check` all JS. Final message: a screenshot (any headless browser) or a precise
description of the layout on hard with 5 vans and the fps you measured.
