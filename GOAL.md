# GOAL: criterion → status → task

Deadlines: PDF in Moodle **03.12 08:50**, defense **03.12 11:00** (10 min + 5 min Q&A).
By 07:00: metrics easy/medium/hard, demo scenario, slides, mp4 backup.

| Criterion | Weight | Status | Task(s) |
|---|---|---|---|
| Prototype demo: allocation → routes → road block → replan | 3% | 🟢 demo clock + highlight ✅ (006), backup GIF/MP4 renderer ✅ (011); rehearsal script ✅ (013) | 033-backup-artifacts (GIF not generated yet), 022-demo-hybrid-toggle |
| Methodology & algorithms (graph, A*, SA/GA, replan) | 2% | 🟢 A*/Dijkstra report ✅ (002), replan with stop reordering ✅ (003), SA auto-temperature ✅ (004) | reopt column ✅ (014), GA+SA hybrid ✅ (015); tuning ✅ (005b), ALT ✅ (018), algorithms doc ✅ (024) | 030-reorder-never-fires (reorders=0!), 027-alt-in-report; CLI hybrid/reopt ✅ (028) |
| Individual contribution | 2% | 🟡 3 workers committing per task; contribution report queued; names still unknown (Q2) | 026-contrib-report |
| Presentation quality (mandatory slides + benchmark) | 1% | 🟡 fresh results + `docs/slides.md` ✅ (020); README stale | 025-readme-refresh |
| Pros & Cons | 1% | 🟡 draft with stale numbers | 031-pros-cons-real-numbers |
| Future Work | 1% | 🟡 draft | 031-pros-cons-real-numbers |
| Bonus: shared benchmark / 3D / extra feature | +1% | 🟡 benchmark + validator ✅ (001), realism tests ✅ (010), CLI ✅ (007); 3D prep queued | sim.json ✅ (017), variants ✅ (019) | 3D scene plan ✅ (021), variants comparison ✅ (023) | 032-blender-render, 029-stdlib-example-solver |
| Core health: `pytest` green | — | 🟢 121 passed | every task keeps it green |
