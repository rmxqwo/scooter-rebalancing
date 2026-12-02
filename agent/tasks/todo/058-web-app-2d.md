---
title: Web app 3/5: app shell + 2D view — generate city, pick algorithm, play, click roads to block
paths: web/app/index.html, web/app/app.css, web/app/app.js, web/app/api.js, web/app/view2d.js, tests/test_web_app.py
done: pytest -q tests/test_web_app.py
priority: 5
---
## Context
**Contract: `docs/web_api.md`** (endpoints, JSON shapes, the `mount(container)` view interface, demo mode).
The server (056 service + 057 HTTP) is being built in parallel; until it exists your app must work in **demo
mode** with the static timelines in `web/data/` (`index.json` + `<bench>_<algo>.json`). The 3D view
(`web/app/view3d.js`) is task 059 — load it lazily if present, otherwise hide the 3D toggle.
Reuse ideas/code from the existing static viewer `web/viewer.js` (canvas drawing, interpolation, palette) —
copy what you need into `view2d.js`; do not modify `web/viewer.js` or `web/index.html`.
Plain HTML + ES modules + canvas, **no build step, no npm, no CDN** (works offline). Visual style: same
palette as `agent/BLENDER_WORKER.md` §3 (light UI, dark mode via `prefers-color-scheme`).

## What to do
- `index.html` + `app.css`: left sidebar with sections **City** (rows, cols, zones, vans, scooters, imbalance
  slider, blocks, seed + 🎲 random, buttons *Generate* / *Load benchmark ▾*), **Algorithm** (Greedy / SA / GA /
  Hybrid, budget fast/full, *Solve*, *Compare all*), **Playback** (play/pause, speed ×1…×64, time slider,
  clock 22:00+t, reorder toggle), **Metrics** (makespan, distance, replans, balanced; compare table with the
  best value highlighted), **Log** (events, replans, errors). Main area: view container + 2D/3D toggle.
  Responsive down to 1024 px width; status badge "Live API" / "Demo mode".
- `api.js`: functions from the contract; `fetch` with timeout + JSON errors → readable messages; demo fallback.
- `view2d.js`: implements `mount(container)` → `{load, setTime, onRoadClick, resize, dispose}`; draws roads by
  category, blocked roads red with an ✕, zones coloured by type with `current/target` and a surplus/deficit
  ring, depot, vans as rounded rects with `load/cap` and their remaining path; hit-testing for road clicks
  (nearest edge within 8 px); devicePixelRatio-aware; zoom with wheel, pan with drag.
- `app.js`: state machine (no scenario → scenario → plan → timeline), wires the buttons to the API, playback
  loop with `requestAnimationFrame`, road click → `api.simulate` with `extra_events` (contract "Live road
  block") → keep playing from the same `t`; disables controls while a request runs; keyboard: Space, ←/→, 1–4
  algorithms, B toggles 2D/3D.

## Check
`tests/test_web_app.py` (Python, no browser): all files exist; index.html loads only relative module scripts
(no `http(s)://`); `api.js` references every endpoint path of the contract and the demo fallback (`data/index.json`);
`view2d.js` exports `mount` and the 5 interface methods; serve `web/` with `http.server` in a thread and GET
`app/index.html`, `app/app.js` (200). If `node` exists: `node --check` every JS file.
