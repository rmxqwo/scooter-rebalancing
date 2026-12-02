---
title: Role 4: scripted demo scenario (headless rehearsal + screenshots for slides)
paths: scripts/demo_scenario.py, docs/demo_script.md, tests/test_demo_scenario.py
done: pytest -q tests/test_demo_scenario.py
priority: 5
---
## Context
`scripts/demo.py` (pygame) now has a clock, replan highlights (`Demo.highlights`) and an event
timeline. Live demo is 3% of the grade and must be rehearsed. Do not modify `scripts/demo.py`
or `src/`; import `Demo` via `importlib` like `tests/test_demo_headless.py` does.

## What to do
- `scripts/demo_scenario.py`: `run_scenario(out_dir, headless=True)` drives `Demo` through the
  exact defense script: hard + GA → run to ~25 min → block a road on a driving van's path (pick it
  programmatically) → run 2 s → switch to Greedy (key `g`) → run to end. Save a screenshot after
  each step (`step1_start.png` ...), return a dict with makespan/replans per step.
- `docs/demo_script.md`: the 2-minute script for the presenter (what to say + what to click),
  matching the steps, with fallback "if something breaks: show results/demo.gif".

## Check
`tests/test_demo_scenario.py` (SDL_VIDEODRIVER=dummy): `run_scenario(tmp_path)` creates >= 4 PNGs,
reports >= 1 replan after the manual block, and finishes < 90 s.


---
FAILED 2026-12-02 17:43 на INBOOK_Y3_Max
agent=0 done=False artifact=True push=True
ex_review_event', 'codex_internal_structured_log_event', 'realtime_handoff_started', 'realtime_handoff_ended'\"}]",
    "type": "invalid_request_error",
    "param": null,
    "code": null
  }
}
codex
Внешний блокер: запуск команд и Node REPL недоступен с ошибкой `app runtime provisioning service is unavailable; refusing helper fallback`.

Прочитать `agent/WORKER.md` не удалось. Файлы не изменены, `pytest` не запускался, коммит не создан. Задача не выполнена.
tokens used
16 279
Внешний блокер: запуск команд и Node REPL недоступен с ошибкой `app runtime provisioning service is unavailable; refusing helper fallback`.

Прочитать `agent/WORKER.md` не удалось. Файлы не изменены, `pytest` не запускался, коммит не создан. Задача не выполнена.

$ pytest -q tests/test_demo_scenario.py
ERROR: file or directory not found: tests/test_demo_scenario.py


no tests ran in 0.02s

$ git add -A

$ git push origin HEAD:refs/heads/task/013-demo-scenario
remote: 
remote: Create a pull request for 'task/013-demo-scenario' on GitHub by visiting:        
remote:      https://github.com/rmxqwo/scooter-rebalancing/pull/new/task/013-demo-scenario        
remote: 
To https://github.com/rmxqwo/scooter-rebalancing
 * [new branch]      HEAD -> task/013-demo-scenario


RECOVERED in chat: implemented scripts/demo_scenario.py, docs/demo_script.md and tests/test_demo_scenario.py. Targeted tests: 3 passed in 8.55s; full suite: 83 passed in 24.84s. Headless CLI saved 6 PNGs, manual block triggered 1 replan, Greedy finished balanced. Published task/013-demo-scenario for coordinator review; historical CLI error above is resolved by execution in the chat.
