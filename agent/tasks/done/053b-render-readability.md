---
title: 3D stage 3b: make the videos readable — stylised scale, denser blocks, chase camera, clearer overlay
paths: blender/build_scene.py, blender/city_layout.py, tests/test_build_scene_cli.py, tests/test_city_layout.py, results/3d/
done: pytest -q tests/test_build_scene_cli.py tests/test_city_layout.py && "${BLENDER:-blender}" -b -P blender/build_scene.py -- --input web/data/easy_greedy.json --out /tmp/scooter_preview.mp4 --preview && python -c "import os,sys; fs=['results/3d/hard_%s.%s' % (a, e) for a in ('greedy','sa','ga','hybrid') for e in ('mp4','png')]; bad=[f for f in fs if not os.path.exists(f) or os.path.getsize(f) < 50_000]; print(bad); sys.exit(1 if bad else 0)"
requires: blender
priority: 5
---
## Context
053 (Qusshka) works end to end and is merged: 4 videos (24 s, ~9.8 MB) + stills in `results/3d/`.
The orchestrator reviewed `results/3d/hard_ga.png` against `agent/BLENDER_WORKER.md` and the result is
**not readable yet**:
1. **Scale:** buildings are real-size (10–30 m) on a ~10 km city seen from far away → houses are specks;
   **trucks and scooters are not visible at all**, although they are the story of the video.
2. **Camera:** the whole video is a far, static-ish overview; you cannot see a pick-up, a drop-off or a
   road block happening.
3. **Blocks:** most blocks are empty light pavement tiles with a tiny house — it does not read as a
   "toy city".
4. **Overlay:** "Distance 101.2 km" at 22:51 is distance *so far* — label it, and show the final makespan /
   distance only at the end, otherwise it contradicts the slides (GA final = 171.5 km).

## What to do
- **Stylised scale (readability over realism):** buildings ×4–6, trucks ×8–10, scooters ×8–10, depot ×4,
  trees ×4 (scale at instancing in `build_scene.py`; footprints in `city_layout.py` must use the same
  factors so nothing overlaps roads). Roads stay as wide as now or slightly wider. Target: at the wide shot
  a truck is ≥ 25 px long at 1280×720 and a pad with scooters is clearly visible.
- **Denser blocks** in `city_layout.py`: fewer, bigger buildings; pavement tiles only under buildings,
  grass + trees elsewhere; every block has 1–4 buildings or a park; keep determinism and the existing
  zone-type → building mapping and no-overlap guarantees (update tests).
- **Camera choreography (24 s):** 0–4 s wide establishing shot (slow orbit); 4–14 s follow one truck
  (the one that gets the first road block, from `replans`/`events`; otherwise the busiest van) at
  ~150–300 m distance, 35–45° tilt, smooth (damped) — show at least one pick-up hop and the road block
  with barriers + new-path glow; 14–20 s second truck or a zone pad turning balanced (ring → grey);
  20–24 s pull back to the wide shot with all pads balanced.
- **Overlay:** `Distance so far`, `Scooters moved so far`; at the last 2 s show `Final makespan / distance`
  from `meta` / `results/metrics.json` values for that run.
- Re-render the 4 videos + stills (same names). Look at frames at 2 s, 8 s (pick-up), the road block, and
  23 s for each; describe them in the final message.

## Check
The `done` command (tests incl. updated layout no-overlap tests, preview render, 8 outputs). Final message:
per-video render time and size (≤ 20 MB), truck pixel length at the wide shot, and what each of the 4 checked
frames shows.
