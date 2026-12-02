# STATUS

Updated: 02.12 22:40 (orchestrator, loop every 20 min)

**Done:** 50 tasks merged, `pytest` 200 passed. Final deck `results/presentation.pdf` (13 pages, 217 KB) with
official Python 3.11 numbers — hard: Greedy 121.6/216.7, SA 99.2/190.0, GA 86.2/171.5 (min/km).
Web: static 2D viewer `web/` + `web/data/` regenerated; roadmap `docs/web_architecture.md`.

**3D track (D43):** assets ✅ 051, layout ✅ 052, Hybrid ✅ 055, first render ✅ 053 (4 videos, but unreadable scale) → **053b readability (Blender)**, then 054 compare.
`pytest` 460 passed (parametrized asset tests).

**For humans:** team names (Q2) → `team.json` → rerun make_slides + slides_to_pdf; rehearsal on the defense
laptop (`python scripts/preflight.py`, `docs/demo_script.md`, `docs/talk_script.md`); upload PDF to Moodle by 08:50.

**Web app track (D46):** service ✅ 056, app + 2D ✅ 058, 3D ✅ 059; fixes in todo: 058b demo path, 059b 3D readability; 057 server todo; planned: 060 e2e + docs.
