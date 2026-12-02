# Individual contributions

Names come from Git authors and must be mapped to real team members manually (QUESTIONS.md, Q2). Line counts describe code history, not a contribution grade.

Counts include historical reverted work, flagged below. Queue files and generated benchmark variant JSON are excluded. Each author's lines are counted once, even on tasks with several authors.

## Per author

| Author | Tasks | Roles | Commits | Lines added | Lines deleted | Reverted tasks |
|---|---|---|---:|---:|---:|---|
| MuS0rKa | 025-readme-refresh, 031-pros-cons-real-numbers, 035-final-results-v2 | Role 5 | 3 | 1486 | 1133 | — |
| darklllidan | 001-benchmark-validator, 006-demo-clock-highlight, 007-cli-solve, 008-metrics-json, 009-route-sheet-export, 010-benchmark-realism, 012-slides-from-metrics, 017-export-sim-json, 018-alt-heuristic, 019-variant-benchmarks, 023-compare-variants, 024-algorithms-doc, 027-alt-in-report, 028-cli-hybrid-reopt, 029-stdlib-example-solver | Bonus, Role 1, Role 2, Role 3, Role 4, Role 5 | 15 | 2015 | 108 | — |
| deepseek | 002-pathfinding-report, 003-replan-reorder, 004-sa-temperature, 005-tune-script, 011-render-video, 014-benchmarks-reoptimize, 015-hybrid-ga-sa, 020-final-results-slides, 021-blender-scene, 022-demo-hybrid-toggle, 030-reorder-never-fires, 034-chat-icebreaker, 035b-final-results-py311, 037-slides-pdf | Bonus, Role 2, Role 3, Role 4, Role 5, Unassigned | 14 | 3511 | 1508 | 005-tune-script |
| polinaiakovleva | 005b-tune-script, 013-demo-scenario, 026-contrib-report, 033-backup-artifacts | Role 3, Role 4, Role 5 | 4 | 19907 | 0 | — |

## Per task

| Task | Title | Role | Authors | Commits | Insertions | Deletions | Reverted |
|---|---|---|---|---:|---:|---:|---|
| 001-benchmark-validator | Role 1: benchmark validator script for other teams | Role 1 | darklllidan | 1 | 214 | 0 | no |
| 009-route-sheet-export | Role 5: export route sheets as CSV and Markdown per van | Role 5 | darklllidan | 1 | 142 | 0 | no |
| 008-metrics-json | Role 5: results/metrics.json for slide generation | Role 5 | darklllidan | 1 | 105 | 33 | no |
| 002-pathfinding-report | Role 2: A* vs Dijkstra + replanning statistics report | Role 2 | deepseek | 1 | 265 | 0 | no |
| 003-replan-reorder | Role 2: re-optimize order of remaining stops after a road block | Role 2 | deepseek | 1 | 203 | 1 | no |
| 004-sa-temperature | Role 3: tune simulated annealing (initial temperature, cooling) | Role 3 | deepseek | 1 | 99 | 3 | no |
| 005-tune-script | Role 3: multi-seed tuning script and lambda trade-off | Role 3 | deepseek | 1 | 259 | 0 | yes |
| 006-demo-clock-highlight | Role 4: demo clock, replanned-path highlight, event timeline | Role 4 | darklllidan | 1 | 124 | 4 | no |
| 007-cli-solve | Role 5: CLI `python -m rebalance solve` for us and other teams | Role 5 | darklllidan | 1 | 153 | 0 | no |
| 010-benchmark-realism | Role 1: realism checks of the shared benchmarks + stats in the format doc | Role 1 | darklllidan | 1 | 116 | 0 | no |
| 012-slides-from-metrics | Role 5: generate slide markdown from results/metrics.json | Role 5 | darklllidan | 1 | 183 | 0 | no |
| 011-render-video | Role 4: backup demo video (GIF/MP4) rendered from the simulation | Role 4 | deepseek | 1 | 213 | 0 | no |
| 014-benchmarks-reoptimize | Role 2: benchmark column for replanning with stop reordering | Role 2 | deepseek | 1 | 19 | 5 | no |
| 015-hybrid-ga-sa | Role 3: memetic hybrid (GA then SA on the best plan) | Role 3 | deepseek | 1 | 76 | 0 | no |
| 017-export-sim-json | Bonus 3D prep: export simulation frames to sim.json | Bonus | darklllidan | 1 | 189 | 0 | no |
| 019-variant-benchmarks | Role 1: extra benchmark variants (evening traffic, return to depot) | Role 1 | darklllidan | 1 | 89 | 0 | no |
| 005b-tune-script | Role 3: multi-seed tuning script and lambda trade-off (retry after SA change) | Role 3 | polinaiakovleva | 1 | 309 | 0 | no |
| 018-alt-heuristic | Role 2: ALT landmark heuristic for A* (compare with straight-line) | Role 2 | darklllidan | 1 | 99 | 0 | no |
| 024-algorithms-doc | Role 2: update docs/algorithms.md with everything merged since the baseline | Role 2 | darklllidan | 1 | 150 | 26 | no |
| 013-demo-scenario | Role 4: scripted demo scenario (headless rehearsal + screenshots for slides) | Role 4 | polinaiakovleva | 1 | 245 | 0 | no |
| 020-final-results-slides | Role 5: regenerate results/ and build docs/slides.md from metrics.json | Role 5 | deepseek | 1 | 1612 | 1352 | no |
| 021-blender-scene | Bonus 3D (part 1): scene plan from sim.json, pure Python (no Blender needed) | Bonus | deepseek | 1 | 238 | 0 | no |
| 023-compare-variants | Role 3: compare algorithms on benchmark variants (evening traffic, return to depot) | Role 3 | darklllidan | 1 | 135 | 0 | no |
| 028-cli-hybrid-reopt | Role 5: CLI support for hybrid algorithm and replanning with reordering | Role 5 | darklllidan | 1 | 45 | 7 | no |
| 026-contrib-report | Role 5: individual contribution report from git history (2% of the grade) | Role 5 | polinaiakovleva | 1 | 304 | 0 | no |
| 029-stdlib-example-solver | Bonus: stdlib-only example solver for other teams using our benchmark | Bonus | darklllidan | 1 | 171 | 0 | no |
| 030-reorder-never-fires | Role 2: replan reordering never fires on benchmarks (reorders = 0 everywhere) — diagnose and fix | Role 2 | deepseek | 1 | 80 | 65 | no |
| 027-alt-in-report | Role 2: add ALT (landmarks) to the pathfinding comparison report | Role 2 | darklllidan | 1 | 100 | 38 | no |
| 031-pros-cons-real-numbers | Role 5: Pros & Cons and Future Work with real numbers from results/metrics.json | Role 5 | MuS0rKa | 1 | 216 | 22 | no |
| 022-demo-hybrid-toggle | Role 4: demo keys for Hybrid algorithm and replan-reorder toggle | Role 4 | deepseek | 1 | 49 | 5 | no |
| 025-readme-refresh | Role 5: README refresh — all scripts, CLI, variants, 3D, agent workflow | Role 5 | MuS0rKa | 1 | 151 | 27 | no |
| 034-chat-icebreaker | Team: icebreaker in agent/CHAT.md — nicknames for each other + one joke each | Unassigned | deepseek | 1 | 5 | 0 | no |
| 033-backup-artifacts | Role 4: produce the backup demo artifacts (GIF + sim.json) for the slides | Role 4 | polinaiakovleva | 1 | 19049 | 0 | no |
| 035-final-results-v2 | Role 5: regenerate benchmark results and slides after the reorder fix (030) | Role 5 | MuS0rKa | 1 | 1119 | 1084 | no |
| 037-slides-pdf | Role 5: build the presentation PDF (Moodle deadline 03.12 08:50) from docs/slides.md | Role 5 | deepseek | 1 | 288 | 0 | no |
| 035b-final-results-py311 | Role 5: regenerate results/ and slides with Python 3.11 (retry of 035) + fix reorder bullet | Role 5 | deepseek | 1 | 105 | 77 | no |

## Per role

- Bonus: darklllidan, deepseek
- Role 1: darklllidan
- Role 2: darklllidan, deepseek
- Role 3: darklllidan, deepseek, polinaiakovleva
- Role 4: darklllidan, deepseek, polinaiakovleva
- Role 5: MuS0rKa, darklllidan, deepseek, polinaiakovleva
- Unassigned: deepseek
