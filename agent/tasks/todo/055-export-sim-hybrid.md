---
title: 3D prep: export_sim.py supports the Hybrid algorithm (4th 3D video)
paths: scripts/export_sim.py, tests/test_export_sim.py
done: pytest -q tests/test_export_sim.py && python scripts/export_sim.py --bench hard --algo Hybrid --out results/3d/hard_hybrid_sim.json
priority: 3
---
## Context
The 3D brief (`agent/BLENDER_WORKER.md`) wants one video per algorithm: Greedy, SA, GA and **Hybrid**.
`scripts/export_sim.py` only knows `Greedy`, `SA`, `GA` (`OPTIMIZERS = {"SA": ..., "GA": ...}`).
`rebalance.optimizer.hybrid(scenario, matrix, *, seed=0, generations=100, sa_iterations=20000, lam=0.5)`
exists since task 015. Python >= 3.11 for any committed output (D29). Do not modify `src/`.

## What to do
Add `"Hybrid": hybrid` to the exporter (CLI choice `Hybrid`, same output format), keep the other
algorithms byte-identical. Generate `results/3d/hard_hybrid_sim.json` (commit it, it is the input of the
Blender stage).

## Check
Extend `tests/test_export_sim.py`: Hybrid export on `easy` produces a valid timeline (last frame zones ==
targets, cargo within capacity, `meta.algo == "Hybrid"`); existing tests unchanged and passing.
