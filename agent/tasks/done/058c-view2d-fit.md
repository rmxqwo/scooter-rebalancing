---
title: Web app 3c: 2D map is drawn off-screen (fit transform vs devicePixelRatio)
paths: web/app/view2d.js, tests/test_web_app.py
done: pytest -q tests/test_web_app.py
priority: 5
---
## Context
Orchestrator live test with `scripts/serve.py` (Live API): Generate (8×8, 30 zones) → Solve GA (97.45 min,
113.81 km) → Play works, but in the **2D view the map is drawn almost entirely above the visible area** — only the
bottom row of nodes appears as a strip at the top of the canvas, both at 800×600 and 1440×900. Canvas size is
correct: CSS 1120×851, backing store 2240×1702, `devicePixelRatio = 2`. So the world→screen transform mixes
device pixels and CSS pixels (e.g. computes the fit / y-flip from `canvas.height` (1702) while drawing after
`ctx.scale(dpr, dpr)` in CSS units, or applies the dpr twice). Interface (`docs/web_api.md`) unchanged. Only
`view2d.js` and its test may change (058b already fixed the demo data path; 059b works on the 3D files).

## What to do
- Compute the fit transform in **CSS pixels** (`clientWidth/clientHeight`), set the backing store to `css × dpr`,
  and apply `ctx.setTransform(dpr, 0, 0, dpr, 0, 0)` once per frame before drawing; recompute on `resize()` and
  when a new timeline is loaded; keep zoom/pan in CSS pixels; hit-testing for road clicks in CSS pixels too.
- Centre the city with a margin (≈ 24 px) and keep the aspect ratio (no stretching).

## Check
Extend `tests/test_web_app.py` with a pure-JS-logic check that does not need a browser: export the transform helper
(e.g. `export function fitTransform(nodes, cssW, cssH, pad)`) and, if `node` exists, run a tiny ES-module script
asserting that all node positions of `web/data/hard_ga.json` map inside `[pad, cssW - pad] × [pad, cssH - pad]` for
1120×851 and 800×600 (skip with a clear reason if `node` is missing). Then open `/app/` (Live or demo mode), confirm the
whole city is visible and say so in the final message (screenshot path if possible).
