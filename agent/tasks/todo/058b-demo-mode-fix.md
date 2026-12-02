---
title: Web app 3b: demo mode is broken (wrong data path) + hide 3D toggle when view3d is missing
paths: web/app/api.js, web/app/app.js, tests/test_web_app.py
done: pytest -q tests/test_web_app.py
priority: 5
---
## Context
Task 058 (deepseek) is merged; the orchestrator opened `/app/` in a real browser with `python -m http.server -d web`
(no API yet = demo mode). Findings:
1. **Demo data 404:** the app requests `GET /app/data/index.json` → 404. The data lives in `web/data/`, i.e.
   `/data/index.json` relative to the site root. From `web/app/` the correct relative URL is `../data/index.json`
   (and `../data/<file>` for timelines). Result: the "Load demo run ▾" list is empty and the map stays black — demo
   mode does nothing. The current test only greps the string `data/index.json`, so it did not catch it.
2. **3D toggle visible** although `web/app/view3d.js` does not exist yet (task 059 in progress) — per 058 the
   toggle must be hidden/disabled until the dynamic `import('./view3d.js')` succeeds.
3. In demo mode, *Generate* / *Solve* / *Compare* are disabled — fine, but show a one-line hint
   "Start `python scripts/serve.py` for generation" next to the badge.
Contract: `docs/web_api.md`. Server task 057 will serve `web/` at `/` with `/` → `/app/`, so `../data/` is right in
both setups. Do not modify other files.

## What to do
Fix the URLs (build them with `new URL('../data/index.json', import.meta.url)`), load the first demo run
automatically in demo mode so the map is never empty, hide/disable the 3D button until `view3d.js` imports,
add the hint.

## Check
Strengthen `tests/test_web_app.py`: serve `web/` with `http.server` in a thread, then **resolve every data URL the
way the browser does** (parse the URL expressions in `api.js`, join with `/app/api.js`) and GET them → 200 for
`index.json` and every `file` listed in it; keep existing tests. If `node` exists, `node --check` all JS.
