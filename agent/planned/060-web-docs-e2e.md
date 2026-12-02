---
title: Web app 5/5: end-to-end test of the whole web app + user docs
paths: docs/web_app.md, tests/test_web_e2e.py
done: pytest -q tests/test_web_e2e.py tests/test_web_architecture.py
priority: 3
---
## Context
Merged: service (056), server `scripts/serve.py` (057), app shell + 2D view (058), 3D view (059). Contract:
`docs/web_api.md`; roadmap: `docs/web_architecture.md` (stage 2 "API" is now real). Do not modify code.

## What to do
- `tests/test_web_e2e.py`: start `scripts/serve.py` on a free port (subprocess), then run the full user flow
  over HTTP exactly as `web/app/app.js` does it: generate (seed 7, 6×6, 2 vans) → solve with each algorithm
  (fast) → simulate → simulate again with a live block at t = 5 on a van's path → compare; assert shapes match
  the contract, all plans valid, timelines end balanced, block produced a replan; fetch every file referenced by
  `web/app/index.html` and the JS imports of `app.js` / `view2d.js` / `view3d.js` (follow relative imports) →
  200. If Chrome/Chromium or Playwright is installed, also load `/app/` headless, click Generate → Solve and
  assert the canvas is non-empty (otherwise skip that one test with a clear reason).
- `docs/web_app.md`: how to run (`python scripts/serve.py --open`), screenshots (2D and 3D, put PNGs in
  `docs/img/` if you can take them, otherwise describe), feature list, keyboard shortcuts, demo mode, limits &
  budgets, how a live road block works, how it maps to the roadmap stages in `docs/web_architecture.md`.

## Check
The `done` command; the e2e test runs < 3 min.
