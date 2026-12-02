---
title: Team: Q&A preparation for the defense (5 min of questions)
paths: docs/qa_prep.md, tests/test_qa_prep.py
done: pytest -q tests/test_qa_prep.py
priority: 1
---
## Context
Defense = 10 min talk + 5 min Q&A; every member must explain their own part (individual contribution
is 2%). Sources: `docs/algorithms.md`, `docs/interfaces.md`, `results/summary.md`,
`results/metrics.json`, `docs/presentation_outline.md` (Pros & Cons), `TASKS.md` (roles).
Do not modify other files.

## What to do
`docs/qa_prep.md`: sections `## Role 1` … `## Role 5` and `## General`, each with 4–6 likely examiner
questions and short answers (2–4 sentences, plain English) grounded in our code and numbers, e.g.
"Why is your A* heuristic admissible?", "Why GA beats SA on hard but not on easy?", "What happens if a
road block disconnects a zone?", "How do you guarantee the van never exceeds capacity?", "Why
replan reordering rarely fires?", "How would you scale to 1000 scooters?". Each answer names the file
or function that implements it (e.g. `pathfinding.astar`, `metrics.validate`). No invented numbers:
quote only values from `results/`.

## Check
`tests/test_qa_prep.py`: 6 sections; >= 26 questions total (lines starting with `**Q`); every
backticked `module.function` exists (import from `rebalance` and `hasattr`); every number followed by
`min`, `km` or `%` appears in or is derivable from `results/metrics.json` (reuse the approach of
`tests/test_outline_numbers.py`); no "TODO".
