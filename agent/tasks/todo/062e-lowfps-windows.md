---
title: Web multi-view: chase windows are covered/blinking below 40 fps (strip overlay + clear on skipped frames)
paths: web/app/view3d.js, tests/test_web_multiview.py
done: pytest -q tests/test_web_multiview.py tests/test_view3d.py tests/test_web_app.py
priority: 10
---
## Context
062d is merged and its layout, minimap and 2D/3D toggle are verified. The right-hand windows are still dark.
**The earlier "device pixels vs CSS pixels" diagnosis (062b/c/d) was wrong.** Measured in a real browser on hard:
- in low-fps mode (`fpsAverage < FPS_LOW`) `renderViews()` sets `strip.style.display = "block"`; `strip` is an opaque
  `#141820` div at rect (844, 46, 180×719) inside `.van-column` (z-index 2), i.e. **on top of the canvas**. It has
  `pointer-events: none`, so `elementsFromPoint` does not list it;
- with `strip` hidden, one window pixel over 8 consecutive frames alternates `154,180,118` (city, correct) and
  `207,227,242` (sky): the `skipSmall` branch calls `renderer.clear()` on the column every 2nd frame, so windows **blink**.
The chase cameras and viewports themselves are right.

## What to do
- Remove `strip` completely (element, style code, dispose list).
- On `skipSmall` frames do not touch the column: no `clear()`, no render. The renderer has `preserveDrawingBuffer: true`
  and the main view is already scissored to `mainWidth`, so the previous window images stay on screen.
- Keep the gaps between windows painted: clear the column once on resize / page change / mode change only.
- In `updateChase` set `near`/`far` **before** `updateProjectionMatrix()` (now after, so they have no effect).
- Style of "Overview" / "Follow van…": white text on white in dark mode — set an explicit dark text colour.

## Check
Extend `tests/test_web_multiview.py`: no `strip` left; using the `__TEST_NO_GL__` stub with call recording, force low fps and
assert that skipped frames issue no `clear` and no `render` inside the column, while the next frame renders every window.
