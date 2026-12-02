---
title: Role 5: end-to-end smoke test of every CLI before the defense
paths: tests/test_end_to_end.py
done: pytest -q tests/test_end_to_end.py
priority: 5
---
## Context
28+ tasks were merged by different workers; each tested its own module. Nothing checks that all
user-facing commands still run together. Commands (see README / script docstrings):
`python -m rebalance solve|check|simulate` (PYTHONPATH=src), `scripts/validate_benchmark.py`,
`scripts/run_benchmarks.py --fast --no-plots`, `scripts/pathfinding_report.py`,
`scripts/render_video.py`, `scripts/export_sim.py`, `scripts/compare_variants.py`,
`scripts/contrib_report.py`, `scripts/make_slides.py`, `scripts/demo.py --headless --frames N --screenshot`,
`scripts/demo_scenario.py --headless`, `examples/solve_greedy_stdlib.py`, `blender/scene_plan.py`.
Do not modify any script — only write the test.

## What to do
`tests/test_end_to_end.py`: one test per command, each run via `subprocess.run([sys.executable, ...],
cwd=tmp_path-or-repo, env with PYTHONPATH=src, SDL_VIDEODRIVER=dummy, MPLBACKEND=Agg)` with the
smallest arguments (easy benchmark, fast flags, tiny fps/seconds), all outputs redirected into
`tmp_path` (never write into the repo's `results/`; if a script has no output option, mark the test
with a clear skip reason and name the missing option in the final message). Assert exit code 0 and that
the expected output file exists / stdout contains the key metric. Chain one flow:
`solve --algo ga --out plan.json` → `check` → `simulate --reoptimize`.

## Check
`pytest -q tests/test_end_to_end.py` passes in < 3 minutes. Report any command that needed a skip.
