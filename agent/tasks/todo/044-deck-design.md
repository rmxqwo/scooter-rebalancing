---
title: Role 5: make the PDF deck presentable — images, title slide, visual style
paths: scripts/make_slides.py, tests/test_make_slides.py, scripts/slides_to_pdf.py, tests/test_slides_pdf.py
done: pytest -q tests/test_make_slides.py tests/test_slides_pdf.py
priority: 5
---
## Context
`scripts/make_slides.py` (012) builds `docs/slides.md` from `results/metrics.json`; `scripts/slides_to_pdf.py`
(037) renders it to a 16:9 PDF with matplotlib. The orchestrator rendered the current deck: it works,
but slide 1 is just a title + one bullet on a white page and **no slide has an image**, although
`results/` has `routes_hard.png`, `convergence_hard.png`, `astar_vs_dijkstra.png` (after 041),
`demo_scenario/step3_blocked.png`, `step4_after_replan.png`, `demo.gif` (first frame). Presentation
quality is graded (1%) and the PDF is what the examiners read. Do not modify `src/` or results.

## What to do
make_slides.py:
- Title slide: project name, subtitle "Night-time rebalancing of e-scooters with A*, SA and GA",
  course + date 03.12.2026, team line (names from `--team team.json` if given, else `_TBD_`),
  repo link.
- Add images where they explain: model slide → `routes_hard.png`; algorithms → `convergence_hard.png`;
  pathfinding → `astar_vs_dijkstra.png` (skip silently if the file is missing); demo slide →
  `demo_scenario/step3_blocked.png` + `step4_after_replan.png`. Paths relative to `docs/`.
- Keep max ~6 bullets per slide; move detail to speaker notes (`<!-- notes -->` blocks).
slides_to_pdf.py:
- Style: dark accent bar on top of every slide with the title in white, slide number + short footer
  ("Smart Scooter Rebalancing · IU 2026"), centered big title slide, table header row shaded,
  images scaled to fit their box keeping aspect ratio, two images side by side when a slide has two.
- Ignore `<!-- notes -->` content in the PDF.

## Check
Tests: real `docs/slides.md`-like input with images → each referenced existing image is drawn (spy on
`imshow`/`figimage` or count image XObjects in the PDF), missing image is skipped without error,
title slide contains the subtitle and repo link, notes text is not in the PDF, two-image slide works.
Render the real deck once and report page count + PDF size in the final message.
