---
title: Web app 2/5: HTTP server (stdlib) — static app + JSON API, one command to run
paths: scripts/serve.py, tests/test_serve.py, README.md
done: pytest -q tests/test_serve.py tests/test_readme.py
priority: 5
---
## Context
Contract: `docs/web_api.md`. The service layer `src/rebalance/service.py` (task 056) is merged and implements
every function. The front-end lives in `web/app/` (058) and `web/data/`. Constraint: **standard library only**
(`http.server.ThreadingHTTPServer`, `json`, `urllib.parse`) — no Flask/FastAPI, no new dependencies.

## What to do
`scripts/serve.py`:
- `python scripts/serve.py [--host 127.0.0.1] [--port 8000] [--open]` serves `web/` as static files
  (correct MIME types for `.js` modules = `text/javascript`, `.json`, `.css`, `.png`, `.mp4`), redirects `/` →
  `/app/`, and routes every endpoint of the contract to `rebalance.service` (add `src/` to `sys.path`).
- JSON parsing with a 2 MB body limit, `ServiceError` → 400/422 `{"error", "field"}`, other exceptions → 500
  with a short message (log the traceback to stderr), request log line with method, path, status, ms.
- Long requests (`budget: "full"`) run in the request thread; concurrent requests allowed (ThreadingHTTPServer).
- `--open` opens the browser. Graceful Ctrl-C.
- One README row for the script + a "Run the web app" section (2 commands).

## Check
`tests/test_serve.py`: start the server on a free port in a thread; `/api/health`, `/api/benchmarks`,
`/api/benchmarks/easy`, `POST /api/generate` (small city), `/api/solve` (Greedy + GA fast), `/api/simulate` with an
extra block (replans ≥ 1), `/api/compare`; bad JSON → 400; disconnecting block → 422; `GET /app/index.html` 200
with HTML; `.js` served as `text/javascript`; path traversal (`/../src/`) → 404.
