---
title: Role 4: demo clock, replanned-path highlight, event timeline
paths: scripts/demo.py, tests/test_demo_headless.py
done: pytest -q tests/test_demo_headless.py
priority: 5
---
## Context
`scripts/demo.py` (pygame) is the live demo (3% of the grade). It uses the `Simulation` API from
`docs/interfaces.md` (`sim.replans`, `sim.log`, `sim.t`, `sim.events`). Do not modify `src/`.

## What to do
1. Show a wall clock in the side panel: `22:00 + sim.t` formatted `HH:MM`.
2. After a replan, draw the new path of that van highlighted (thick dashed/pulsing) for ~3 s of
   real time, and the old path greyed out; keep track in `self.highlights` (list of dicts with
   `van`, `old_path`, `new_path`, `until`).
3. Small timeline at the bottom of the panel: scheduled benchmark events (from the scenario) as
   ticks, current time marker.
4. Keep `--headless --frames N --screenshot` working.

## Check
`tests/test_demo_headless.py` (set `SDL_VIDEODRIVER=dummy` before importing pygame; import the
module via `importlib` from `scripts/demo.py`): create `Demo("medium", "Greedy", headless=True)`,
step 1 min, block an edge on a driving van's path through `handle()` with a synthetic
`MOUSEBUTTONDOWN` at the edge midpoint → `len(demo.highlights) >= 1`; `draw()` does not raise;
clock string for t=75 is `23:15`; `run(frames=5, screenshot=tmp_path/'x.png')` creates the PNG.
