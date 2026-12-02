---
title: Role 4: produce the backup demo artifacts (GIF + sim.json) for the slides
paths: results/demo.gif, results/sim.json, results/demo_scenario/
done: python scripts/render_video.py --bench hard --algo GA --out results/demo.gif && python scripts/export_sim.py --bench hard --algo GA --out results/sim.json && python -c "import os,sys; s=os.path.getsize('results/demo.gif'); sys.exit(0 if 200_000 < s < 15_000_000 else 1)" && pytest -q tests/test_render_video.py tests/test_export_sim.py
priority: 5
---
## Context
The live demo is 3% of the grade; if the laptop fails we show a recording. Scripts already merged:
`scripts/render_video.py` (matplotlib GIF/MP4, `extra_block_at` shows a manual road block),
`scripts/export_sim.py` (sim.json for the 3D render), `scripts/demo_scenario.py` (headless
rehearsal with screenshots). No artifact has been generated and committed yet. Do not modify any
script or `src/` — only generate outputs.

## What to do
1. `python scripts/render_video.py --bench hard --algo GA --out results/demo.gif` — 20–30 s; if the
   CLI has an option for a manual block (`extra_block_at`), use ~25 min so the replanning is visible.
2. `python scripts/export_sim.py --bench hard --algo GA --out results/sim.json`.
3. `python scripts/demo_scenario.py --headless --out-dir results/demo_scenario` (screenshots for slides).
4. Open the GIF frames (e.g. with PIL) and check the clock advances and vans move; report frame
   count, duration, size of each file in the final message.

## Check
The `done` command. GIF must be 0.2–15 MB; screenshots >= 4 PNG files.
