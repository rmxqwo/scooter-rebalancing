---
title: FINAL: regenerate every result on Python 3.11 after 043, sync all numbers, build the presentation PDF
paths: results/, web/data/, docs/slides.md, docs/presentation_outline.md, docs/qa_prep.md, docs/talk_script.md, docs/algorithms.md
done: python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" && python scripts/run_benchmarks.py && python scripts/export_web_data.py --out web/data && python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md && python scripts/slides_to_pdf.py docs/slides.md --out results/presentation.pdf && python -c "import os,sys; sys.exit(0 if os.path.getsize('results/presentation.pdf') > 100_000 else 1)" && pytest -q
priority: 10
---
## Context
Task 043 made SA identical across Python versions (indices from `random()`, capped T0, separate
calibration RNG). New official SA (seed 0, Python 3.11): easy 48.8 min / 37.7 km, medium 79.1 / 82.9,
hard 99.2 / 190.0. Greedy and GA are unchanged (hard GA 86.2 / 171.5, Greedy 121.6 / 216.7).
Everything below still shows the OLD SA numbers (98.9 / 196.1 on hard, 88.1 / 97.2 on medium, and
104.8 / 89.5 from Python 3.9 in `web/data/`). Task 044 restyled the deck; task 045 wrote the talk for
12 slides. This is the **last** content task before the 08:50 PDF deadline. Do not modify any script or
`src/` — only regenerate outputs and edit the listed docs.

## What to do (in this order, all with Python >= 3.11)
1. `python scripts/run_benchmarks.py` (plots on) → `results/` (summary, metrics.json, per-run JSON, PNGs).
2. Analysis that depends on SA: `python scripts/tune.py`, `python scripts/compare_variants.py`,
   `python scripts/reorder_study.py` (writes `results/reorder_study.md/.png`), `python scripts/leaderboard.py
   --out results/leaderboard.md`, `python scripts/contrib_report.py --out results/contributions.md`.
3. `python scripts/export_web_data.py --out web/data` (all 9 runs, Python 3.11 numbers).
4. Update every SA number in `docs/presentation_outline.md`, `docs/qa_prep.md`, `docs/talk_script.md`
   (and `docs/algorithms.md` if it quotes numbers) to the new `results/metrics.json`; keep "official run =
   seed 0, see results/tuning.md for spread" wording. Their tests (`test_outline_numbers`, `test_qa_prep`,
   `test_talk_script`) enforce this.
5. `python scripts/make_slides.py --metrics results/metrics.json --out docs/slides.md` (add `--team team.json`
   only if a `team.json` exists in the repo root), then
   `python scripts/slides_to_pdf.py docs/slides.md --out results/presentation.pdf`.
6. If the slide count is no longer 12, resync slide numbers/timing in `docs/talk_script.md` (9:30 total).
7. Open the PDF pages (e.g. render a few with matplotlib or check page count) and report: page count, size,
   the hard row for Greedy/SA/GA, and any number you changed in the docs.

## Check
The `done` command (version guard, full pipeline, PDF > 100 KB, full `pytest -q` green).
