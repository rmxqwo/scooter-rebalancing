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


---
FAILED 2026-12-02 20:36 на MacBook-Pro-Matvej.local
agent=1 done=False artifact=True push=True
Hybrid**. `scripts/export_sim.py`" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Ignoring --allowedTools rule "(`OPTIMIZERS = {"SA": ..., "GA": ...}`). `rebalance.optimizer.hybrid(scenario, matrix, *, seed=0, generations=100, sa_iterations=20000, lam=0.5)` exists": Wildcard tool name "(`OPTIMIZERS = {"SA": ..., "GA": ...}`). `rebalance.optimizer.hybrid(scenario, matrix, *, seed=0, generations=100, sa_iterations=20000, lam=0.5)` exists" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Error: Input must be provided either through stdin or as a prompt argument when using --print

$ pytest -q tests/test_export_sim.py && python scripts/export_sim.py --bench hard --algo Hybrid --out results/3d/hard_hybrid_sim.json
/bin/bash: pytest: command not found

$ git add -A

$ git push --force origin HEAD:refs/heads/task/055-export-sim-hybrid
remote: 
remote: Create a pull request for 'task/055-export-sim-hybrid' on GitHub by visiting:        
remote:      https://github.com/rmxqwo/scooter-rebalancing/pull/new/task/055-export-sim-hybrid        
remote: 
To https://github.com/rmxqwo/scooter-rebalancing.git
 * [new branch]      HEAD -> task/055-export-sim-hybrid

