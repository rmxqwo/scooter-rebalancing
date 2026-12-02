# STATUS

Updated: 02.12 23:05 (orchestrator, loop every 20 min)

**Done:** 50 tasks merged, `pytest` 479 passed. Final deck `results/presentation.pdf` (13 pages, 217 KB) with
official Python 3.11 numbers — hard: Greedy 121.6/216.7, SA 99.2/190.0, GA 86.2/171.5 (min/km).
Web: static 2D viewer `web/` + `web/data/` regenerated; roadmap `docs/web_architecture.md`.

**3D track (D43):** assets ✅, layout ✅, Hybrid ✅, render ✅ 053, readable re-render ✅ 053b → **053c anti-flicker (Blender)**, then 054 compare.
`pytest` 479 passed (parametrized asset tests).

**For humans:** team names (Q2) → `team.json` → rerun make_slides + slides_to_pdf; rehearsal on the defense
laptop (`python scripts/preflight.py`, `docs/demo_script.md`, `docs/talk_script.md`); upload PDF to Moodle by 08:50.

**Web app track (D46):** service ✅ 056, server ✅ 057, app + 2D ✅ 058/058b/058c, 3D ✅ 059 → 059b 3D readability in progress; then 060 e2e + docs. Live test passed (generate → solve → play → click-to-block).
