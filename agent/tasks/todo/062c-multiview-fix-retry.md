---
title: Web multi-view fixes, retry of 062b — black chase windows + minimap, WITHOUT breaking the layout
paths: web/app/view3d.js, web/app/view2d.js, web/app/app.css, web/app/app.js, tests/test_web_multiview.py
done: pytest -q tests/test_web_multiview.py tests/test_view3d.py tests/test_web_app.py tests/test_web_e2e.py
priority: 10
---
## Context
062 (multi-view: main 3D + minimap + per-van third-person windows) is in main and its **layout works**, but the
right-hand chase windows render **black** and the minimap is cramped with overlapping labels.
062b (MuS0rKa, branch `origin/task/062b-multiview-fix`, commit 86bb900) fixed the chase viewport maths (CSS pixels, y from
bottom, per-camera aspect, sky clear colour) and the minimap look — **but it was reverted** after an orchestrator browser
check (scripts/serve.py, hard → GA → Play, dpr 2):
- the minimap "auto-detect mode" in `view2d.js` makes the minimap canvas full size (744×719 at the top of the view area)
  and the 3D canvas is pushed **below** it (top 765) — the page grows to 1484 px; the 3D view is off-screen;
- every click on the **3D** button appends **another** WebGL canvas (3 clicks → 3 canvases at top 765 / 1484 / 2203) —
  the old view is not disposed / the toggle re-mounts;
- default view after load is 2D (`2D: active`), which contradicts 062 (default = 3D with minimap).

## What to do
1. Start from 062b: `git checkout origin/task/062b-multiview-fix -- web/app/view3d.js web/app/view2d.js web/app/app.css
   tests/test_web_multiview.py` — keep its chase-window and minimap-look fixes.
2. Make the minimap mode **explicit** (e.g. `view2d.mount(container, {minimap: true})`), never inferred from size; the minimap
   container is an absolutely positioned overlay (bottom-left, ~26 % width, fixed aspect) inside the 3D view area and
   never affects the flow.
3. 2D/3D toggle in `app.js`: mount each view **once**, switch with `display`/visibility, never re-mount; `dispose()` only on
   unload. Default = 3D with minimap. The page must never scroll (document height == viewport height).
4. Keep the `docs/web_api.md` interface.

## Check
Extend `tests/test_web_multiview.py` (static checks: explicit minimap option, toggle does not call `mount` repeatedly).
**Required real-browser check** (any headless Chrome / Playwright / your browser) — report in the final message:
`document.documentElement.scrollHeight <= innerHeight`; number of `<canvas>` elements stays constant after clicking
3D/2D/3D; the main 3D view is visible at the top-left of the view area; the 5 right-hand windows each show their truck
(not black); the minimap shows the whole city without overlapping labels. Attach a screenshot path if you can.
