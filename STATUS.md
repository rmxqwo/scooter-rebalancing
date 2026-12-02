# STATUS

Updated: 03.12 00:20 (orchestrator, loop every 20 min)

**Done:** 50 tasks merged, `pytest` 512 passed, 1 skipped. Final deck `results/presentation.pdf` (13 pages, 217 KB) with
official Python 3.11 numbers — hard: Greedy 121.6/216.7, SA 99.2/190.0, GA 86.2/171.5 (min/km).
Web: static 2D viewer `web/` + `web/data/` regenerated; roadmap `docs/web_architecture.md`.

**3D track (D43):** final videos ✅ (053c anti-flicker) → **054 2×2 compare** in todo.
`pytest` 512 passed, 1 skipped (parametrized asset tests).

**For humans:** team names (Q2) → `team.json` → rerun make_slides + slides_to_pdf; rehearsal on the defense
laptop (`python scripts/preflight.py`, `docs/demo_script.md`, `docs/talk_script.md`); upload PDF to Moodle by 08:50.

**Web app track (D46): ✅ complete** — `python scripts/serve.py --open`; docs `docs/web_app.md`; e2e tests green.

**Web 3D upgrade (D53):** glTF models ✅ 061 · multi-view ✅ 062 (bugs → 062b: black chase windows, cramped minimap) · 063 use models (planned, after 062b).
