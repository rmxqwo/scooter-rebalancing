---
title: Web server: stop browsers from running stale JS after updates (Cache-Control for the app)
paths: scripts/serve.py, tests/test_serve.py
done: pytest -q tests/test_serve.py tests/test_web_e2e.py
priority: 5
---
## Context
Orchestrator browser check after merging a web fix: the page kept executing the **old** `app.js` / `view3d.js` —
`performance.getEntriesByType('resource')` showed `transferSize: 0` for the modules (served from the HTTP cache) although the
server already had the new files. `scripts/serve.py` (stdlib `SimpleHTTPRequestHandler`) sends `Last-Modified` but no
`Cache-Control`, so browsers heuristically cache ES modules and users see stale code after every update.
Do not modify other files.

## What to do
- For static files under `/app/` (HTML, JS, CSS) and `/data/`, `/models/` JSON: send `Cache-Control: no-cache` (revalidate
  every time; 304 via `If-Modified-Since` is fine) — or `no-store` with a `--dev` flag; for `/vendor/` (three.js) and `.glb`
  allow `Cache-Control: public, max-age=3600`.
- API responses: `Cache-Control: no-store`.
- Keep everything else (MIME types, traversal protection, error JSON) unchanged.

## Check
Extend `tests/test_serve.py`: `GET /app/app.js` has `Cache-Control` containing `no-cache` (or `no-store`); `GET /vendor/three/three.module.min.js`
has `max-age`; `/api/health` has `no-store`; a conditional GET with `If-Modified-Since` returns 304 or 200 (both ok).
