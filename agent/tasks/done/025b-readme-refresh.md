---
title: Role 5: README refresh (retry) — rebase 025 onto current main and cover new scripts
paths: README.md, tests/test_readme.py
done: pytest -q tests/test_readme.py
priority: 3
---
## Context
Task 025 (branch `origin/task/025-readme-refresh`, author MuS0rKa) was merged and **reverted**:
its own test `test_all_scripts_mentioned` failed on main with
`scripts not mentioned in README.md: ['contrib_report.py']` — the branch was cut before task 026
added `scripts/contrib_report.py`. The work itself is good.

## What to do
1. Take README.md and tests/test_readme.py from the branch:
   `git show origin/task/025-readme-refresh:README.md > README.md` (same for the test).
2. Add every script that exists in `scripts/` now and is missing (at least `contrib_report.py`;
   check also `preflight.py`, `slides_to_pdf.py`, `reorder_study.py` if they landed — list
   `ls scripts/` at the time you work) and `examples/solve_greedy_stdlib.py`.
3. Keep the test strict (it must keep failing for any future unmentioned script) — do not weaken it.

## Check
`pytest -q tests/test_readme.py` passes on current main.
