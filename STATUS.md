# STATUS

Updated: 02.12 19:38 (orchestrator, loop every 20 min)

**Done:** 50 tasks merged, `pytest` 200 passed. Final deck `results/presentation.pdf` (13 pages, 217 KB) with
official Python 3.11 numbers — hard: Greedy 121.6/216.7, SA 99.2/190.0, GA 86.2/171.5 (min/km).
Web: static 2D viewer `web/` + `web/data/` regenerated; roadmap `docs/web_architecture.md`.

**Queue:** 3D track (D43): 052 city layout, 055 Hybrid export (any worker), 051 assets (needs Blender); later 053 render, 054 compare.

**For humans:** team names (Q2) → `team.json` → rerun make_slides + slides_to_pdf; rehearsal on the defense
laptop (`python scripts/preflight.py`, `docs/demo_script.md`, `docs/talk_script.md`); upload PDF to Moodle by 08:50.
