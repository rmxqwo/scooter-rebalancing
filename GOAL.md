# GOAL: criterion → status → task

Deadlines: PDF in Moodle **03.12 08:50**, defense **03.12 11:00** (10 min + 5 min Q&A).
By 07:00: metrics easy/medium/hard, demo scenario, slides, mp4 backup.

| Criterion | Weight | Status | Task(s) |
|---|---|---|---|
| Prototype demo: allocation → routes → road block → replan | 3% | 🟢 works end-to-end (`scripts/demo.py`, `run_benchmarks.py`); needs demo polish + backup video | 006-demo-clock-highlight, 011-render-video |
| Methodology & algorithms (graph, A*, SA/GA, replan) | 2% | 🟡 implemented and documented in `docs/algorithms.md`; replan keeps stop order, SA under-tuned | 003-replan-reorder, 004-sa-temperature, 002-pathfinding-report |
| Individual contribution | 2% | 🔴 no per-person slide yet; commits must come from role branches/tasks | slide from `docs/presentation_outline.md` (Role 5, human) |
| Presentation quality (mandatory slides + benchmark) | 1% | 🟡 `results/metrics.json` ✅ (008), route-sheet export ✅ (009); no slides yet | 012-slides-from-metrics |
| Pros & Cons | 1% | 🟡 draft in `docs/presentation_outline.md` | refine after tuning (Role 5) |
| Future Work | 1% | 🟡 draft in `docs/presentation_outline.md` | refine (Role 5) |
| Bonus: shared benchmark / 3D / extra feature | +1% | 🟡 benchmark + format doc + validator ✅ (001); 3D not started | 010-benchmark-realism, 007-cli-solve, 3D after core (Q1) |
| Core health: `pytest` green | — | 🟢 47 passed | every task keeps it green |
