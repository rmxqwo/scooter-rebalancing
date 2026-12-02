---
title: Web multi-view, final attempt — 062c + fix the ReferenceError that kills the 3D view
paths: web/app/view3d.js, web/app/view2d.js, web/app/app.css, web/app/app.js, tests/test_web_multiview.py
done: pytest -q tests/test_web_multiview.py tests/test_view3d.py tests/test_web_app.py tests/test_web_e2e.py
priority: 10
---
## Context
Third attempt at the multi-view fix (062b reverted: layout; 062c reverted: crash). 062c
(`origin/task/062c-multiview-fix-retry`, MuS0rKa) got the layout right — the orchestrator verified in a real browser:
document height == viewport (768), canvas count stays 2 after toggling 2D/3D/2D/3D. **But the 3D view never starts:**
`view3d.mount()` throws
`ReferenceError: Cannot access 'debugViews' before initialization at mount (view3d.js:163)` —
line 163 `if (debugViews) container.appendChild(debugLayer);` runs before line 173
`const debugViews = debugViewsEnabled();` (temporal dead zone). `app.js` catches the import/mount error and silently
falls back to 2D (`showView("2d")`), so the user only ever sees the 2D map and the tests stay green.

## What to do
1. `git checkout origin/task/062c-multiview-fix-retry -- web/app/view3d.js web/app/view2d.js web/app/app.css web/app/app.js
   tests/test_web_multiview.py`.
2. Fix the TDZ: declare `debugViews` (and anything else used during `mount`) **before** first use; scan the whole `mount`
   body for the same pattern.
3. In `app.js`, the fallback to 2D must **log the error** (`console.error` + a line in the app Log panel: "3D view failed:
   <message>") instead of failing silently.
4. Add a **no-browser smoke test that actually executes `mount`**: if `node` exists, run a tiny ES-module script that stubs
   the minimum DOM (`document.createElement` returning objects with `style`, `appendChild`, `addEventListener`,
   `getBoundingClientRect`) and a fake WebGL-free renderer path — or import `view3d.js` with a `globalThis.__TEST_NO_GL__`
   switch that skips `new THREE.WebGLRenderer` — and asserts `mount()` returns the 5 interface methods without throwing.
   If that is impossible, at least add a static test: every identifier declared with `const`/`let` inside `mount` is
   declared before its first use (parse with a simple regex scan of the function body).

## Check
The `done` command + the smoke test. Final message: confirm that `mount()` no longer throws (paste the node smoke output)
and, if you can open any browser, that 3D is the default view with 5 non-black chase windows and the minimap.
