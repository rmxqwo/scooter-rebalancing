---
title: 3D stage 4: 2×2 comparison video of the four algorithms + docs/render_3d.md
paths: blender/compare_videos.py, docs/render_3d.md, tests/test_compare_videos.py, results/3d/compare_hard.mp4, results/3d/compare_hard.png
done: pytest -q tests/test_compare_videos.py && python -c "import os,sys; f='results/3d/compare_hard.mp4'; s=os.path.getsize(f) if os.path.exists(f) else 0; print(s); sys.exit(0 if 200_000 < s < 30_000_000 else 1)"
requires: blender
priority: 3
---
## Context
The four per-algorithm videos are final (053 → 053b readability → 053c anti-flicker, all merged):
`results/3d/hard_greedy.mp4`, `hard_sa.mp4`, `hard_ga.mp4`, `hard_hybrid.mp4` (1280×720, 24 fps, 24 s) + stills.
Brief: `agent/BLENDER_WORKER.md` §6 (compare_hard.mp4: 2×2 grid, same clock, ≤ 30 MB). Official numbers for labels:
`results/metrics.json` (hard: Greedy, SA, GA; Hybrid from `results/3d/hard_hybrid_sim.json` meta). Do not modify
`build_scene.py` or the four videos.

## What to do
- `blender/compare_videos.py`: headless Blender **Video Sequence Editor** script
  (`"$BLENDER" -b -P blender/compare_videos.py -- --out results/3d/compare_hard.mp4`): four movie strips scaled to
  50 % in a 2×2 grid (Greedy top-left, SA top-right, GA bottom-left, Hybrid bottom-right), a thin dark separator, a
  text strip per quadrant with the algorithm name and its **final** makespan / distance (official values), a title
  card for the first 1.5 s ("Same city, same night, four algorithms"), H.264 1280×720 24 fps, CRF chosen to stay
  ≤ 30 MB. Also write a still `compare_hard.png` from ~60 %.
- Keep the parts that do not need bpy (layout maths, label text from metrics) in pure functions; test them.
- `docs/render_3d.md`: how to re-render everything (export_sim → build_scene for 4 algos → compare_videos), render
  times on your machine, file sizes, anti-flicker notes (§9), and a short "what you see" description for the slides.

## Check
`tests/test_compare_videos.py` (no Blender): grid layout maths (4 quadrants cover 1280×720 without overlap), label
text uses the official numbers from `results/metrics.json`; the module imports without bpy. The `done` command checks
the committed video size. Final message: render time, size, and one sentence per quadrant on what is visible at the
first road block.
