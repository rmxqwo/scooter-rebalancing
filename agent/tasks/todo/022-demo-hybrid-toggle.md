---
title: Role 4: demo keys for Hybrid algorithm and replan-reorder toggle
paths: scripts/demo.py, tests/test_demo_headless.py
done: pytest -q tests/test_demo_headless.py
priority: 1
---
## Context
`scripts/demo.py` supports G/S/A (Greedy/SA/GA). New in `src/`: `optimizer.hybrid(...)` (015)
and `Simulation(..., reoptimize=True)` (003). Do not modify `src/`.

## What to do
- Key `H` → Hybrid plan (cached like the others; use `generations=60, sa_iterations=15000`
  so it computes < 5 s on hard).
- Key `O` → toggle `reoptimize` (restarts the simulation with the flag); show `Reorder: on/off`
  in the panel; reorder log lines appear in the replanning log.
- Update the help lines at the bottom of the panel.

## Check
Extend `tests/test_demo_headless.py`: pressing `h` sets `demo.algo == "Hybrid"` and a valid plan;
pressing `o` flips `demo.sim.reoptimize`; after blocking a road on a driving van with reorder on,
`draw()` still works. Existing tests keep passing.
