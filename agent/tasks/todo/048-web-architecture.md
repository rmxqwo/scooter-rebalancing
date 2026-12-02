---
title: Web scaling roadmap: from static 2D viewer to API, live simulation and 3D
paths: docs/web_architecture.md, tests/test_web_architecture.py
done: pytest -q tests/test_web_architecture.py
priority: 1
---
## Context
Team lead: "think how to scale to the web later; for now 2D". Stage 1 is being built (047 static viewer,
049 data export). This task writes the plan for the next stages so Future Work and Q&A have a concrete,
honest answer. Existing pieces: `python -m rebalance solve|check|simulate` (CLI), `Simulation` with
`block_edge` / `step` (`docs/interfaces.md`), `sim.json` contract (`docs/sim_json_format.md`),
`blender/scene_plan.py` (3D-ready scene description), leaderboard for other teams (042).

## What to do
`docs/web_architecture.md` (diagram in ASCII or mermaid + text):
1. **Stage 1 — static (now):** `web/` + `web/data/` on GitHub Pages; sim.json as the only contract.
2. **Stage 2 — API:** thin HTTP service around the existing functions (`POST /solve`, `POST /simulate`,
   `GET /benchmarks`), stateless, results cached by hash(benchmark, algo, seed); which framework and why
   (stdlib http.server for demo vs FastAPI for real), new dependencies listed explicitly.
3. **Stage 3 — live:** WebSocket session wraps one `Simulation`; client sends `block_edge`, server
   streams frames; replanning latency budget (we measured A* replans < 0.1 ms); one process per session,
   horizontal scaling behind a load balancer, session affinity.
4. **Stage 4 — scale & 3D:** real OSM city graphs (10^4–10^5 nodes → ALT/landmarks already in repo,
   precomputed distance matrices, spatial tiles), many cities/tenants, job queue for SA/GA, three.js view
   reusing `scene_plan` output, auth for operators.
5. Risks, costs, what we would measure; mapping each stage to concrete files/functions in the repo.

## Check
`tests/test_web_architecture.py`: the 4 stage headings exist; every backticked repo path in the doc
exists (except files explicitly marked "(planned)"); the endpoints `/solve`, `/simulate` and the word
`WebSocket` are mentioned; no "TODO".
