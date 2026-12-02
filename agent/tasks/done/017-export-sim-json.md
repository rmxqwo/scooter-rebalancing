---
title: Bonus 3D prep: export simulation frames to sim.json
paths: scripts/export_sim.py, tests/test_export_sim.py, docs/sim_json_format.md
done: pytest -q tests/test_export_sim.py
priority: 1
---
## Context
3D render (Blender mp4 or three.js) will read one JSON file. Public API: `Simulation`
(`step`, `vans`, `van_position`, `zones`, `city`, `log`, `replans`, `events`). Do not modify `src/`.

## What to do
`scripts/export_sim.py`: `export(bench, algo, out, dt=0.5)` writes
`{"meta": {bench, algo, dt, makespan_min}, "nodes": [...], "edges": [...], "zones": [...],
"frames": [{"t", "vans": [{"id", "x", "y", "load", "state"}], "zones": {node: scooters},
"blocked": [[u, v], ...]}], "events": [{"t", "type", "u", "v"}], "replans": [...]}`.
Document the format in `docs/sim_json_format.md`. CLI: `--bench hard --algo GA --out results/sim.json`.

## Check
`tests/test_export_sim.py`: on easy+Greedy, frames cover 0..makespan with step dt; last frame
zones equal targets; van positions are within the city bbox; on hard the blocked list grows after
each event time; file < 5 MB for hard with dt=0.5.
