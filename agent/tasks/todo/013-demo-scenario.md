---
title: Role 4: scripted demo scenario (headless rehearsal + screenshots for slides)
paths: scripts/demo_scenario.py, docs/demo_script.md, tests/test_demo_scenario.py
done: pytest -q tests/test_demo_scenario.py
priority: 5
---
## Context
`scripts/demo.py` (pygame) now has a clock, replan highlights (`Demo.highlights`) and an event
timeline. Live demo is 3% of the grade and must be rehearsed. Do not modify `scripts/demo.py`
or `src/`; import `Demo` via `importlib` like `tests/test_demo_headless.py` does.

## What to do
- `scripts/demo_scenario.py`: `run_scenario(out_dir, headless=True)` drives `Demo` through the
  exact defense script: hard + GA → run to ~25 min → block a road on a driving van's path (pick it
  programmatically) → run 2 s → switch to Greedy (key `g`) → run to end. Save a screenshot after
  each step (`step1_start.png` ...), return a dict with makespan/replans per step.
- `docs/demo_script.md`: the 2-minute script for the presenter (what to say + what to click),
  matching the steps, with fallback "if something breaks: show results/demo.gif".

## Check
`tests/test_demo_scenario.py` (SDL_VIDEODRIVER=dummy): `run_scenario(tmp_path)` creates >= 4 PNGs,
reports >= 1 replan after the manual block, and finishes < 90 s.
