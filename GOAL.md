# GOAL: criterion → status → task

Deadlines: PDF in Moodle **03.12 08:50**, defense **03.12 11:00** (10 min + 5 min Q&A).
By 07:00: metrics easy/medium/hard, demo scenario, slides, mp4 backup.

| Criterion | Weight | Status | Task(s) |
|---|---|---|---|
| Prototype demo: allocation → routes → road block → replan | 3% | 🟢 demo clock + highlight ✅ (006), backup GIF/MP4 renderer ✅ (011); rehearsal script ✅ (013) demo keys H/O ✅ (022), backup GIF + screenshots ✅ (033) preflight ✅ (040), e2e smoke ✅ (038) run_benchmarks --out-dir, no skips ✅ (046) | — |
| Methodology & algorithms (graph, A*, SA/GA, replan) | 2% | 🟢 A*/Dijkstra report ✅ (002), replan with stop reordering ✅ (003), SA auto-temperature ✅ (004) | reopt column ✅ (014), GA+SA hybrid ✅ (015); tuning ✅ (005b), ALT ✅ (018), algorithms doc ✅ (024) | reorder fix ✅ (030: 0/0/1 on hard, myopic) → 036-reorder-study, 035-final-results-v2, ALT in report ✅ (027); CLI hybrid/reopt ✅ (028) |
| Individual contribution | 2% | 🟡 contribution report ✅ (026: darklllidan 14 tasks, deepseek 10, polinaiakovleva 3, MuS0rKa 1 in progress); real names unknown (Q2) | Q2 + slide |
| Presentation quality (mandatory slides + benchmark) | 1% | 🟡 fresh results + `docs/slides.md` ✅ (020); README ✅ (025b); PDF renderer ✅ (037) but bare deck styled deck ✅ (044) | 050-final-regen (p10); talk script ✅ (045); Q&A prep ✅ (039, 30 Q) |
| Pros & Cons | 1% | 🟢 real numbers, test-enforced ✅ (031), reorder bullet refreshed ✅ (035b) | — |
| Future Work | 1% | 🟢 5+ items tied to weaknesses ✅ (031) | — |
| Bonus: shared benchmark / 3D / extra feature | +1% | 🟡 benchmark + validator ✅ (001), realism tests ✅ (010), CLI ✅ (007); 3D prep queued | sim.json ✅ (017), variants ✅ (019) | 3D scene plan ✅ (021), variants comparison ✅ (023) stdlib solver ✅ (029) | 032-blender-render |
| Core health: `pytest` green | — | 🟢 197 passed | every task keeps it green |
