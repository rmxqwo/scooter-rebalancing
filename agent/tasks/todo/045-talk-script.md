---
title: Team: 10-minute talk script with timing and a speaker per slide
paths: docs/talk_script.md, tests/test_talk_script.py
done: pytest -q tests/test_talk_script.py
priority: 3
---
## Context
Defense: 10 min talk + 5 min Q&A, every member must present their own part (individual
contribution 2%). Slide plan: `docs/presentation_outline.md` (sections 1–10); deck:
`docs/slides.md`; official numbers: `results/metrics.json` / `results/summary.md` (Python 3.11 run);
demo steps: `docs/demo_script.md`. Roles: `TASKS.md` (Role 1 City & Data … Role 5 Integration).
Real names are not known yet → use `Role N` as the speaker label. Do not modify other files.

## What to do
`docs/talk_script.md`: one section per slide `## Slide N — <title> (Role K, mm:ss–mm:ss)` with the
spoken text (plain English, short sentences, what to point at on the slide). Budget: 9:30 total
(30 s reserve), demo slide 2:00, each role speaks at least once, hand-over phrases between speakers
("Now Role 3 will show how we optimise…"). Numbers only from `results/metrics.json`.
Add a final "If something breaks" box: demo fallback = `results/demo.gif`, PDF backup, who does what.

## Check
`tests/test_talk_script.py`: >= 10 slide sections; time ranges are contiguous, start at 00:00 and end
<= 09:30; demo section >= 1:30; every `Role 1`…`Role 5` appears as a speaker; total words <= 1350
(~140 wpm); every number followed by `min`/`km`/`%` is derivable from `results/metrics.json` (reuse the
helper approach from `tests/test_outline_numbers.py`); no "TODO".
