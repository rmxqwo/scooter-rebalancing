# DECISIONS (assumptions made by the orchestrator)

- **D1 (02.12)** Working copy for the orchestrator is `~/dev/scooter-rebalancing`
  (cloned from GitHub; the original copy on the Desktop is left untouched because cron
  cannot read Desktop/Documents).
- **D2 (02.12)** `agent/ORCHESTRATOR.md` mentions `REPO=~/work/scooter-ops` and `tasks/`;
  in this repo the queue is `agent/tasks/{todo,doing,done,failed}` and REPO is
  `~/dev/scooter-rebalancing`.
- **D3 (02.12)** `docs/interfaces.md` did not exist; created it as a copy of the
  "Frozen interfaces" section of `TASKS.md` + invariants. It is the contract for workers.
- **D4 (02.12)** Methodology stays as in the course brief: Dijkstra/A*, greedy, SA, GA,
  replanning. ORCHESTRATOR.md mentions min-cost flow / CVRP / time-dependent Dijkstra:
  treated as "future work" ideas, not core, because the brief requires course algorithms.
- **D5 (02.12)** `benchmarks/*.json` are frozen (shared with other teams). No task
  regenerates them.
- **D6 (02.12)** `done` commands use `pytest -q <file>`; workers must run from an
  environment with `requirements.txt` installed (tick script activates `.venv`).
- **D7 (02.12)** `simulation.py` is touched only by task 003 (replanning) in this round;
  demo tasks change only `scripts/demo.py` to avoid merge conflicts.
- **D8 (02.12)** 3D: assumption = mp4 video rendered after core is green (see Q1).
  No 3D task is queued until SA tuning and replan reorder are merged.
- **D9 (02.12)** git identity for orchestrator commits: GitHub login `rmxqwo` with the
  noreply address (primary email is not readable with the current token scope).
- **D10 (02.12)** Orchestrator runs as an in-chat loop (every 15 min) on the owner's Mac; the
  system cron tick (`~/bin/orchestrator-tick.sh`) has no Claude login yet and exits early.
  Both share the lock `/tmp/scooter-orchestrator.lock`, so they never run a cycle at the same time.
- **D11 (02.12)** A pushed `task/<id>` branch counts as "done" even if the task file stayed in
  `todo/` (solo runner) or `doing/` (runner failed to record the move after a push race). The
  orchestrator reviews it with the full checklist, merges, and moves the file to `done/`.
  Applied to 001, 008, 009.
- **D12 (02.12)** Backup video is rendered with matplotlib (`scripts/render_video.py`, GIF, MP4 if
  ffmpeg exists) instead of Blender, so it runs on any Mac; Blender/3D stays the bonus (Q1).
