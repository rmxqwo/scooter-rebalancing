---
title: Role 5: individual contribution report from git history (2% of the grade)
paths: scripts/contrib_report.py, tests/test_contrib_report.py
done: pytest -q tests/test_contrib_report.py
priority: 5
---
## Context
The defense has a mandatory slide "who did what" (2% of the grade, must be honest and backed by
commits). Work arrives as branches `task/<id>` merged with messages `merge task/<id>`; every task
file `agent/tasks/done/<id>.md` has a `title:` that starts with the role (`Role 1:` … `Role 5:`,
or `Bonus`). Workers commit as different git authors (e.g. darklllidan, deepseek, polinaiakovleva).
Do not modify any other file.

## What to do
`scripts/contrib_report.py` (stdlib + subprocess git only):
- `collect(repo=".") -> list[dict]`: for every merge commit `merge task/<id>` take the task branch
  commits (`git log <merge>^1..<merge>^2 --no-merges`), and return rows
  `{task_id, title, role, authors: [..], commits, insertions, deletions}` (numbers from
  `git log --numstat`, ignore `agent/tasks/` and `benchmarks/variants/*.json`).
  Reverted merges (a later commit `revert merge task/<id>`) are marked `reverted: True`.
- `summarize(rows) -> dict`: per author → tasks, roles, lines added; per role → authors.
- `to_markdown(summary, rows) -> str` and CLI `python scripts/contrib_report.py --out results/contributions.md`.
  The markdown has a per-author table and a per-task table, and a note that names come from git
  authors and must be mapped to real team members by hand (QUESTIONS Q2).

## Check
`tests/test_contrib_report.py`: build a throw-away git repo in `tmp_path` (git init, two authors via
`-c user.name=...`, two task branches merged with `--no-ff -m "merge task/001-x"`, one reverted) and
assert rows/authors/lines are correct and the reverted task is flagged; also run `collect()` on the
real repo and assert it finds >= 10 merged tasks.
