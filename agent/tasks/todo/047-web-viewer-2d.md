---
title: Web (stage 1): static 2D browser viewer for sim.json — no backend
paths: web/index.html, web/viewer.js, web/style.css, tests/test_web_viewer.py
done: pytest -q tests/test_web_viewer.py
priority: 3
---
## Context
We want a web version that can scale later (API, live simulation, 3D). Stage 1 = a **static** 2D
viewer: plain HTML + vanilla JS + `<canvas>`, no build step, no npm, no external CDN (works offline on
the defense laptop and on GitHub Pages). Data contract = `sim.json` (format: `docs/sim_json_format.md`,
produced by `scripts/export_sim.py`; example: `results/sim.json`). Task 049 (parallel) produces
`web/data/index.json` + `web/data/<bench>_<algo>.json`. Do not modify anything outside `paths`.

Manifest format (shared with 049, do not change):
`{"version": 1, "runs": [{"id": "hard_ga", "bench": "hard", "algo": "GA", "file": "hard_ga.json",
"makespan_min": 86.2, "total_distance_km": 171.5}]}`

## What to do
- `web/index.html` + `web/style.css`: layout = canvas (left) + side panel (right): run selector (from
  `data/index.json`; fallback: file input to open any sim.json), play/pause, speed (×1…×64), time slider,
  clock `HH:MM` from 22:00, per-van load `3/10`, makespan/distance, event log (blocks, replans).
- `web/viewer.js` (ES module, no dependencies): `loadManifest()`, `loadRun(url)`, `fitTransform(nodes,
  w, h)`, `drawFrame(ctx, sim, frameIdx)` (roads by category, blocked roads red, zones coloured by type
  with `current/target`, vans as rounded rects with load, depot), `interpolate(frames, t)` for smooth
  playback; responsive to window size and devicePixelRatio; dark/light via `prefers-color-scheme`.
- Keep rendering code separate from data loading (so stage 2 can swap `loadRun` for an API call and
  stage 4 can swap `drawFrame` for three.js).
- How to run: `python -m http.server -d web 8000` (documented in a comment at the top of index.html).

## Check
`tests/test_web_viewer.py` (Python only, no browser): index.html references `viewer.js` and
`style.css` with relative paths and no `http(s)://` script/style sources; viewer.js uses every top-level
key required by `docs/sim_json_format.md` (`meta`, `nodes`, `edges`, `zones`, `frames`, `events`) and
reads `data/index.json`; serves `web/` with `http.server` in a thread and GETs `index.html`,
`viewer.js` (200). Optional: if `node` is installed, `node --check web/viewer.js`.
