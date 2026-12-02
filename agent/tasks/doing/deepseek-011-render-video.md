---
title: Role 4: backup demo video (GIF/MP4) rendered from the simulation
paths: scripts/render_video.py, tests/test_render_video.py
done: pytest -q tests/test_render_video.py
priority: 1
---
## Context
Live demo is 3% of the grade; we need a backup video (20–30 s) for the slides in case the laptop
fails. Public API: `load_benchmark`, `scenario_matrix`, `genetic_algorithm`, `greedy_allocate`,
`Simulation` (`step`, `van_position`, `vans`, `zones`, `city`, `log`, `block_edge`) — see
`docs/interfaces.md`. Do not modify `src/` or `scripts/demo.py` (task 006 owns it).

## What to do
`scripts/render_video.py` with matplotlib only (Agg backend, `matplotlib.animation`):
- `render(bench="hard", algo="GA", out="results/demo.gif", fps=15, seconds=24, extra_block_at=None)`:
  step the simulation so the whole night fits into `seconds`; draw roads (blocked in red),
  zones coloured by imbalance sign with `current/target`, vans with `load/cap`, remaining paths,
  title with clock `22:00 + t` and the last log line. Optional `extra_block_at=t` blocks a road on
  a driving van's path at that sim time (shows replanning).
- Writer: `PillowWriter` for `.gif`; if `out` ends with `.mp4` and ffmpeg is available use
  `FFMpegWriter`, otherwise fall back to gif and print the path.
- CLI: `python scripts/render_video.py --bench hard --algo GA --out results/demo.gif`.

## Check
`tests/test_render_video.py`: `render("easy", "Greedy", out=tmp_path/"d.gif", fps=4, seconds=3)`
creates a file > 10 KB; the number of frames (open with PIL) == fps*seconds (±1); with
`extra_block_at` the returned dict reports `replans >= 1`. Test runs < 60 s.
