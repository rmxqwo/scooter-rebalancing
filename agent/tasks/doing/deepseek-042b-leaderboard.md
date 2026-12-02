---
title: Bonus (shared benchmark): leaderboard — retry of 042 with the README line
paths: scripts/leaderboard.py, submissions/README.md, submissions/our-team/, tests/test_leaderboard.py, README.md
done: pytest -q tests/test_leaderboard.py tests/test_readme.py
priority: 3
---
## Context
Task 042 (deepseek, branch `origin/task/042-leaderboard`) is good but was reverted on merge:
`tests/test_readme.py::test_all_scripts_mentioned` failed because `scripts/leaderboard.py` is not
mentioned in README.md (025b merged the strict README test meanwhile — the author predicted it in CHAT).

## What to do
1. Take the files from the branch: `git checkout origin/task/042-leaderboard -- scripts/leaderboard.py
   submissions tests/test_leaderboard.py`.
2. Add `scripts/leaderboard.py` to the scripts table in README.md (one row: what it does → output
   `results/leaderboard.md`) and a short "Other teams: submit your plan" pointer to `submissions/README.md`.
   Only append/insert those lines; do not rewrite other README sections.

## Check
The `done` command on current main.
