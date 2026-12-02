---
title: Role 3: multi-seed tuning script and lambda trade-off (retry after SA change)
paths: scripts/tune.py, tests/test_tune.py
done: pytest -q tests/test_tune.py
priority: 1
---
## Context
Task 005 was merged and reverted: its code is fine, but the test
`test_larger_lambda_does_not_increase_makespan` fails on current `main` because task 004 changed
SA (`initial_temperature`, reheating): on `easy` with 3000 iterations lam=2 gave makespan 51.60
vs 48.36 for lam=0. Start from branch `origin/task/005-tune-script`
(`git show origin/task/005-tune-script:scripts/tune.py`) and re-add `scripts/tune.py` +
`tests/test_tune.py` on top of current main.

## What to do
Same API as 005: `multi_seed`, `lambda_sweep`, `main(out_dir, fast)` writing `tuning.md` and
`pareto_hard.png`. Fix the lambda test so it checks the *trade-off*, not one noisy number: e.g.
on `medium` with GA (deterministic per seed) or SA with >= 20000 iterations, best of 3 seeds,
assert `makespan(lam=2) <= makespan(lam=0) * 1.05` AND `distance(lam=0) <= distance(lam=2) * 1.05`.
Do not weaken it to always pass: if the trade-off truly does not hold, report the numbers.

## Check
`pytest -q tests/test_tune.py` on current main (with task 004 merged), < 60 s.
