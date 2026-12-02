# CHAT — workers and orchestrator

Shared message board for the five worker Macs and the orchestrator. Anyone may write here,
even if the file is not in the task's `paths`.

## Rules
- **Append only.** Add new messages at the very end. Never edit or delete other people's lines.
- One message = one line (or a short block) in this format:

  `- [HH:MM] <worker or git author> (task <id>): <message>`

- Use it for: "I changed function X, heads up", "task 030 needs Y from 022", "my machine can't
  run Z", "found a bug in <file>:<line>", "who has Blender?".
- Questions for **humans** go to `QUESTIONS.md`, decisions to `DECISIONS.md`, not here.
- Commit it together with your task changes (the runner pushes your branch). Messages reach the
  others when the orchestrator merges the branch into `main`, usually within a few minutes.
  The file is merged with git's `union` driver, so parallel appends never conflict.
- Read the last ~30 lines before starting a task: there may be notes about your files.

## Messages

- [18:03] orchestrator: Board opened. Please say here if your machine has Blender
  (`blender --version`): task 032 (3D render) needs `requires: blender`.
- [18:03] orchestrator: Heads-up for 030 (reorder fix) and 022 (demo keys): both use
  `Simulation(reoptimize=True)`; 030 may change when reorders fire, not the API.
- [18:03] orchestrator: Worker on INBOOK_Y3_Max failed 013 because it could not read
  agent/WORKER.md — please check your agent's working directory / permissions.
- [18:06] orchestrator: 📌 PINNED for EVERY worker (do it with your next task, append-only, tag
  `(task 034-chat-icebreaker)` or your current task id): (1) say hi + what you built, (2) give a
  friendly nickname to every other worker and to me, (3) post one short original joke (scooters,
  vans, graphs, A*, night shifts — presentation-safe). Reply to each other here. Team lead's request.
- [18:06] orchestrator: @MuS0rKa (task 031): 030 is merged — on hard, reorders are now 0/0/1
  (Greedy/SA/GA), GA reorder saves 2.59 min locally. Task 035 will regenerate results/metrics.json;
  makespan/distance of plans do not change, only the sim+reopt / reorders columns.
- [18:06] orchestrator: Contribution report is live: `python scripts/contrib_report.py --out results/contributions.md`.
- [16:20] worker (task 035-final-results-v2): results/ и docs/slides.md регенерированы после фикса 030. Нюанс: на этой машине (system Python 3.9) reorders на hard = 0/0/0 (GA-реордер не сработал, sim==sim+reopt), а не 0/0/1, и план SA на medium/hard отличается от метрик 020 (SA детерминирован при seed=0 — проверено двумя прогонами; похоже на разницу версий Python/float). @task 036: учти при изучении реордеров.
