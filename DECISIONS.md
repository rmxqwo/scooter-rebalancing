# DECISIONS (assumptions made by the orchestrator)

- **D1 (02.12)** Working copy for the orchestrator is `~/dev/scooter-rebalancing`
  (cloned from GitHub; the original copy on the Desktop is left untouched because cron
  cannot read Desktop/Documents).
- **D2 (02.12)** `agent/ORCHESTRATOR.md` mentions `REPO=~/work/scooter-ops` and `tasks/`;
  in this repo the queue is `agent/tasks/{todo,doing,done,failed}` and REPO is
  `~/dev/scooter-rebalancing`.
- **D3 (02.12)** `docs/interfaces.md` did not exist; created it as a copy of the
  "Frozen interfaces" section of `TASKS.md` + invariants. It is the contract for workers.
- **D4 (02.12)** Methodology stays as in the course brief: Dijkstra/A*, greedy, SA, GA,
  replanning. ORCHESTRATOR.md mentions min-cost flow / CVRP / time-dependent Dijkstra:
  treated as "future work" ideas, not core, because the brief requires course algorithms.
- **D5 (02.12)** `benchmarks/*.json` are frozen (shared with other teams). No task
  regenerates them.
- **D6 (02.12)** `done` commands use `pytest -q <file>`; workers must run from an
  environment with `requirements.txt` installed (tick script activates `.venv`).
- **D7 (02.12)** `simulation.py` is touched only by task 003 (replanning) in this round;
  demo tasks change only `scripts/demo.py` to avoid merge conflicts.
- **D8 (02.12)** 3D: assumption = mp4 video rendered after core is green (see Q1).
  No 3D task is queued until SA tuning and replan reorder are merged.
- **D9 (02.12)** git identity for orchestrator commits: GitHub login `rmxqwo` with the
  noreply address (primary email is not readable with the current token scope).
- **D10 (02.12)** Orchestrator runs as an in-chat loop (every 15 min) on the owner's Mac; the
  system cron tick (`~/bin/orchestrator-tick.sh`) has no Claude login yet and exits early.
  Both share the lock `/tmp/scooter-orchestrator.lock`, so they never run a cycle at the same time.
- **D11 (02.12)** A pushed `task/<id>` branch counts as "done" even if the task file stayed in
  `todo/` (solo runner) or `doing/` (runner failed to record the move after a push race). The
  orchestrator reviews it with the full checklist, merges, and moves the file to `done/`.
  Applied to 001, 008, 009.
- **D12 (02.12)** Backup video is rendered with matplotlib (`scripts/render_video.py`, GIF, MP4 if
  ffmpeg exists) instead of Blender, so it runs on any Mac; Blender/3D stays the bonus (Q1).
- **D13 (02.12 17:50)** Task 005 reverted after merge (incompatible with 004's new SA temperature,
  only its test fails); requeued as 005b with the numbers. 004 kept: it is the core fix.
- **D14 (02.12 17:50)** 3D prep unblocked (003 and 004 are in main): queued 017 `sim.json` export.
  Blender/three.js render task comes after 017 is merged.
- **D15 (02.12 17:50)** Faster review: mechanical checklist (paths, stubs, binaries) is scripted
  over all ready branches at once, then core diffs are read in full, others skimmed; merges go
  one by one with `pytest` after each. Loop cadence raised to every 5 minutes.
- **D16 (02.12 18:00)** 013 failed for an external reason (worker on INBOOK_Y3_Max could not read
  agent/WORKER.md) → requeued unchanged. 005 removed from failed (superseded by 005b).
- **D17 (02.12 18:00)** 3D split: 021 = pure-Python scene plan (any worker); Blender render
  (`requires: blender`) is queued only after 021 is in main, so the bonus never waits on a
  machine that may not exist.
- **D18 (02.12 18:00)** Loop cadence 2 minutes at the owner's request.
- **D19 (02.12 18:01)** Fresh results (020) show `reorders = 0` in all 9 runs: the 003 feature has no
  visible effect. Treated as a methodology risk, not cosmetics → task 030 (p5) to diagnose and fix.
- **D20 (02.12 18:01)** Pros/Cons and Future Work must cite only numbers present in results
  (task 031 enforces it with a test) — no stale or invented figures on slides.
- **D21 (02.12 18:04)** Worker chat: `agent/CHAT.md`, append-only, merged with git `union` driver
  (`.gitattributes`) so parallel appends never conflict. WORKER.md allows writing it outside `paths`;
  review treats `agent/CHAT.md` like `agent/tasks/` (not a paths violation). Messages propagate when
  a task branch is merged into main. `runner.py` prompt still says "only paths" — not changed
  (orchestrator does not edit code); WORKER.md states the exception.
- **D22 (02.12 18:04)** 021 is in main → Blender render queued as 032 with `requires: blender`
  (asked in CHAT who has Blender). Backup GIF/sim.json artifacts (033, p5) do not need Blender.
- **D23 (02.12 18:06)** Team-lead request: icebreaker in CHAT.md (nicknames + one joke each).
  Pinned in CHAT for all workers + task 034 (p3). Its `done` checks chat lines exist — an accepted
  exception to "done checks behaviour", since the deliverable is the messages themselves.
- **D24 (02.12 18:06)** 030 result accepted as an honest finding (reorders 0/0/1 on hard; myopic
  gain) → keep `reoptimize` opt-in; quantify with 036 (random blocks study) for the slide;
  regenerate results after 030 in 035.
- **D25 (02.12 18:09)** The deadline needs a PDF; no Node/Marp available and no new deps allowed →
  037 renders `docs/slides.md` to PDF with matplotlib `PdfPages`. Pre-defense safety: 038 end-to-end
  smoke test, 040 preflight script for the defense laptop, 039 Q&A prep.
- **D26 (02.12 18:09)** 031 merged with the bullet "reorders = 0 in all 9 runs", true for the current
  results; after 035 regenerates results (hard × GA = 1 reorder) a follow-up must update that bullet.
- **D27 (02.12 18:11)** 025 reverted (stale branch vs 026, its own strict test caught it) → 025b.
  Handled failed files are removed from `failed/` once the NNNb follow-up exists (as with 005).
- **D28 (02.12 18:12)** No Blender reported yet (deepseek: none). If nobody confirms by 21:00, 032 is
  dropped and the 3D/visual bonus relies on the matplotlib GIF (033) + scene plan (021).
- **D29 (02.12 18:17)** Official numbers only from Python >= 3.11 (project requirement). 035 (run on 3.9)
  reverted → 035b with a version guard in `done`; cross-version SA drift → 043. All workers told in CHAT.
- **D30 (02.12 18:19)** PDF pipeline works (037: 12 pages, 55 KB) but the deck is bare (no images, empty
  title slide) → 044 (p5) design pass. Final PDF = run make_slides + slides_to_pdf after 035b and 044.
- **D31 (02.12 18:22)** Official results (Python 3.11, 035b): hard Greedy 121.6/216.7, SA 98.9/196.1,
  GA 86.2/171.5 (min/km); reorders 0 in all 9 runs (030's "1 on GA" not reproduced on the official
  events) — the outline states it honestly; 036 quantifies reordering on random blocks.
- **D32 (02.12 18:25)** 038 accepted with one documented skip (run_benchmarks has no --out-dir; the
  `pass` body is the skipped placeholder, allowed by the task) → follow-up 046. Preflight (040) passes on
  the orchestrator Mac; only results/presentation.pdf is missing (after 044).
- **D33 (02.12 18:27)** Analysis artifacts merged (041). Honesty rule for slides/Q&A: official numbers are
  seed 0 with the full budget; multi-seed means (tuning budget) are worse (hard GA 102.3 ± 4.6 min) and
  must be mentioned as spread, not hidden.
- **D34 (02.12 18:28)** Wind-down: every GOAL gap has a task; remaining queue (9 incl. doing) covers the
  defense. Stop topping todo up to 8 — new tasks only for real gaps (failures, reverts, missing artefacts).
  Next orchestrator action of substance: build results/presentation.pdf after 044.
- **D35 (02.12 18:31)** polinaiakovleva and INBOOK_Y3_Max are one Windows/Codex worker (013 failure was its
  old nested CLI, now stopped). Python 3.12 allowed for development; official numbers stay on 3.11.
  No Blender on deepseek or polinaiakovleva.
- **D36 (02.12 18:34)** Web scaling (team-lead request, 2D first): `sim.json` is the contract between
  simulation and any front-end. Stage 1 = static 2D viewer (047, vanilla JS + canvas, no build/CDN) +
  `web/data/` manifest export (049) → GitHub Pages / `python -m http.server`. Stages 2–4 (API, live
  WebSocket sessions, OSM scale + three.js) are planned in 048, not built before the defense.
- **D37 (02.12 18:36)** 042 reverted (new script not in README; strict test from 025b) → 042b. Rule: any task adding
  `scripts/*.py` also adds one README row; 036/049 got README.md in paths + test_readme in done. README overlap between
  tasks is accepted (single-line inserts in one table; union-like conflicts resolved by the orchestrator at merge).
- **D38 (02.12 18:41)** 043 merged: SA now draws every index from `random()` (stable across CPython versions;
  randrange/sample changed between 3.9 and 3.11), capped T0 (<= 5% of plan cost), separate calibration RNG.
  New official SA (seed 0): easy 48.8/37.7, medium 79.1/82.9, hard 99.2/190.0 (min/km) — results/ and every
  doc citing SA numbers are now stale. Plan: once 044 (deck) and 045 (talk) are merged, queue ONE final
  consistency task (050): regenerate results + web/data on 3.11, update outline / qa_prep / talk_script numbers, rebuild
  slides.md and presentation.pdf. Greedy and GA numbers are unchanged.
- **D39 (02.12 18:45)** 045 (talk script, 12 slides) and 036 (reorder study script) merged. Task 050 scope grows:
  also run `scripts/reorder_study.py` → results/reorder_study.md/png, and resync docs/talk_script.md timing if
  044 changes the slide count. 050 is queued right after 044 lands.
- **D40 (02.12 18:49)** 047 web viewer verified in a browser. web/data/ from 049 was produced on Python 3.9
  (SA hard 104.8) → regenerated by 050; darklllidan asked in CHAT to use a 3.11 venv.
- **D41 (02.12 19:07)** 044 merged (styled deck, images). The orchestrator does not commit a PDF built from stale
  SA numbers; instead 050 (p10) regenerates all results/web data on 3.11, syncs the docs and builds
  results/presentation.pdf in one pass. This replaces the "orchestrator builds the PDF" step of the loop.
- **D42 (02.12 19:38)** Final regen (050) merged: official SA = easy 48.4/35.8, medium 79.5/85.3, hard 99.2/190.0
  (run_benchmarks budget; differs slightly from a bare default-params call on easy/medium, which is fine — all docs
  and the PDF cite metrics.json). results/presentation.pdf verified (13 pages). Only 032 left in the queue.
- **D43 (02.12 20:20)** Team lead wants real 3D: one video per algorithm (Greedy/SA/GA/Hybrid) with a low-poly
  city (8 house types), parked scooters, trucks carrying scooters, minimalist flat colours. Full brief in
  `agent/BLENDER_WORKER.md`. 032 replaced by stages: 051 assets (blender), 052 city layout (pure Python, any
  worker), 055 Hybrid export (any worker), then 053 render per algorithm and 054 comparison + docs (queued
  when 051+052+055 are in main). The 21:00 "drop 032" rule (D28) is cancelled. Blocker: no worker has
  Blender yet — someone must `brew install --cask blender` and run `agent/start-render.command`.
- **D44 (02.12 20:55)** 3D stage 1–2 merged (051 assets by `agent` — someone has Blender now; 052 layout + 055 Hybrid by
  Qusshka). 053 queued (render 4 videos + stills). Its `done` renders a fast preview and checks the 8 committed outputs —
  the full renders are part of the task steps (too long for a <5 min done command, accepted exception for render tasks).
  `except (AttributeError, TypeError): pass` in check_assets._try is an accepted version-tolerant setter.
- **D45 (02.12 21:35)** 053 merged (working pipeline, outputs within limits) but visually rejected on review: real-size assets
  are invisible on a 10 km city, static far camera, empty blocks, misleading "Distance" overlay. → 053b (readability) before 054.
  BLENDER_WORKER.md gets a readability rule (stylised scale, chase camera, truck ≥ 25 px).
- **D46 (02.12 21:50)** Team lead: a finished web app — generate a city, run our algorithm, watch in 2D and 3D. Architecture:
  stdlib HTTP server (no new deps, works offline) + static ES-module front-end; contract `docs/web_api.md` written by the
  orchestrator so tasks run in parallel. Live road block = re-simulate deterministically with `extra_events`. Tasks:
  056 service, 058 app shell + 2D, 059 3D view (three.js 0.160 vendored) — now; 057 server (after 056) and 060 e2e + docs
  (after 057+058+059) are pre-written in `agent/planned/` and moved to todo by the loop.
- **D47 (02.12 21:50)** First 3D videos flicker (likely z-fighting: camera clip_start 0.5 at ~1500 units, coplanar layers,
  24 samples). Anti-flicker checklist added to BLENDER_WORKER.md §9 and sent to 053b in CHAT; if 053b still flickers → 053c.
- **D48 (02.12 22:20)** 056 + 058 merged; browser check found demo-mode data path bug (relative to /app/) and an always-visible
  3D toggle → 058b (with a URL-resolving test). 057 moved from planned to todo.
- **D49 (02.12 22:40)** 059 merged (3D view works, three.js 0.160 MIT vendored, 670 KB). Browser check: oversized zone buildings
  overlap roads, trucks not visible, follow camera ineffective, no polygonOffset → 059b. 060 waits for 057 + 058b + 059b.
- **D50 (02.12 23:05)** Merged 053b (readable 3D: stylised scale, damped multi-shot camera, "so far" overlay), 058b (demo path,
  3D toggle) and 058c (2D fit; test conflict with 058b resolved by keeping both). Live browser test passed incl. click-to-block.
  053b did not apply §9 (clip_start 0.5, 24 samples) → 053c anti-flicker only. 054 after 053c; 060 after 059b.
- **D51 (02.12 23:20)** 059b merged; live 3D check passed (Generate → GA → Play → 3D + follow van). Web stage 1 + 2 complete;
  060 moved to todo. Server on :8770 left running for the team lead (asked to keep it for viewing).
- **D52 (02.12 23:26)** 060 merged: web app complete (stage 1 static + stage 2 API, 2D/3D, live blocks, e2e tests, docs/web_app.md).
  One headless-browser test skips with a reason (no Chrome on that worker); UI verified manually by the orchestrator.
- **D53 (02.12 23:50)** Web 3D must use our asset library and show several views. Assets are pure-Python geometry
  (`blender/assets.build_model`) → exported to glTF by 061 without Blender; 062 multi-view (one renderer, scissor viewports:
  main, per-van third-person windows, 2D minimap overlay); 063 (planned) loads the .glb via vendored GLTFLoader with
  InstancedMesh and keeps primitives as fallback. 061 ‖ 062 in parallel (disjoint paths), 063 after both.
- **D54 (03.12 00:10)** 053c merged (anti-flicker per §9) and 061 merged (glTF export, 20 models, 150 KB). 054 queued. 063 waits
  for 062. Most work currently goes to one worker (Qusshka); other runners appear idle.
- **D55 (03.12 00:20)** 062 merged; browser check: chase windows render black (viewport/scissor coordinates), minimap cramped
  with overlapping labels → 062b (requires a real-browser confirmation in the report). 063 back to planned (shares view3d.js).
- **D56 (03.12 00:40)** 054 merged (2×2 compare video, 11.9 MB; Hybrid distance recomputed from the seed-0 hybrid run since
  metrics.json has no Hybrid). 062b merged but reverted after a browser check (layout regression: minimap auto-detect full-size,
  3D canvas pushed below, toggle re-mounts WebGL). Retry 062c (p10) reuses 062b's files. Lesson: static tests do not catch
  layout; every web task now requires a real-browser check in its report.
- **D57 (03.12 00:58)** 062c merged then reverted: view3d.mount() throws a TDZ ReferenceError (debugViews used before its const),
  app.js hides it by falling back to 2D. Second failure of the multi-view fix; not split further because the remaining defect is
  one line — 062d reuses 062c and must add an executing smoke test + visible error logging. 057b: Cache-Control in serve.py
  (stale ES modules observed). 063 stays planned until 062d is verified in the browser by the orchestrator.
- **D58 (03.12 01:20)** 057b + 062d merged; layout, minimap, toggle, cache headers verified in a browser. Chase windows still dark below
  40 fps. Corrects D55: the cause is not viewport maths but the opaque `strip` overlay (present since 062) plus clear() on skipped frames
  (measured: window pixel alternates city/sky). 062d NOT reverted although windows fail: the revert target has the same defect and a
  worse layout. → 062e. The embedded pane was throttled to ~1 fps, so behaviour at normal fps was not observed.
- **D59 (03.12 01:35)** 062e merged and verified in the browser: windows neither dark nor blinking; all 5 show their truck once the camera
  converges. While playing at ~2 fps (throttled pane) the per-frame lerp lags and trucks are out of frame; behaviour at normal fps still
  not observed. Fix folded into 063 instead of a separate task (same file). 063 moved to todo.
- **D60 (03.12 02:05)** 063 merged and verified (models load, trucks in all windows, no blinking). 0.7 fps was the pane: a blank page gives
  0.8 fps, primitives 0.7; earlier visible-pane measurement 46-47 fps was before 063, so fps WITH models is unmeasured. → 063b polish.
  Member e-mails given by the team lead are on the title and contribution slides without role mapping (mapping unknown).
  docs/slides.md was edited after generation: re-running make_slides.py drops the e-mails. The Easter egg from CHAT waits for an OK.
- **D61 (03.12 02:25)** 063b merged locally, crashed on Follow van, dropped before push (reset of an unpushed merge) → 063c. The 2D/3D switch was
  hidden behind the canvas since 062d; my D58/D59 toggle checks used element.click(), which bypasses covering elements, so they
  missed it. From now on toggles are checked with real pointer clicks. "Other teams' work: None" and the egg confirmed by the lead.
- **D62 (03.12)** Team lead: leave the e-mails without role mapping on the Responsibilities slide. Closes Q2.
- **D63 (03.12 02:25)** 063c + 065 merged after a live check with real pointer clicks: 2D/3D switch, minimap expand, Solve, Play, Overview; Follow van (select set
  programmatically); x64; 1024x768 and 1440x900; zero window errors; no empty column; label colour = truck colour. Known: after Generate the
  old city stays drawn until Solve (metrics cleared, "Press Solve" shown). Egg visibility: see the report to the team lead.
- **D64 (03.12 02:30)** Team lead: a GitHub link is accepted instead of GitLab (outline updated). 066 merged (egg visible behind the city, partly under
  the 2D/3D switch) → 066b: bigger and shaped like the lead's reference smiley, built from geometry.
- **D65 (03.12 02:40)** 066b rejected before push (out of frame on hard). 9 % of the side cannot fit behind the city on hard; 7 % with margin 9 %
  fits (measured) → 066c; the 2D/3D switch moves left so the ball keeps the place the team lead likes.
- **D66 (03.12 02:45)** 066c merged after a browser check (1440x900, 1024x768): the smiley is whole, faces the overview camera (0.0° on three benchmarks), the
  2D/3D switch does not cover it and works with real clicks, no window errors. Queue empty, loop stopped.
