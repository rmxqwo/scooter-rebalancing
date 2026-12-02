---
title: 3D stage 3c: remove flicker from the videos (BLENDER_WORKER.md §9) and re-render
paths: blender/build_scene.py, tests/test_build_scene_cli.py, results/3d/
done: pytest -q tests/test_build_scene_cli.py tests/test_city_layout.py && "${BLENDER:-blender}" -b -P blender/build_scene.py -- --input web/data/easy_greedy.json --out /tmp/scooter_preview.mp4 --preview && python -c "import os,sys; fs=['results/3d/hard_%s.%s' % (a, e) for a in ('greedy','sa','ga','hybrid') for e in ('mp4','png')]; bad=[f for f in fs if not os.path.exists(f) or os.path.getsize(f) < 50_000]; print(bad); sys.exit(1 if bad else 0)"
requires: blender
priority: 5
---
## Context
053b (Qusshka) is merged and the videos are now **readable** (trucks visible, red blocked road with barriers, pads,
"so far" overlay, shot labels — reviewed on `results/3d/hard_ga.png`). But the team lead reported that the first
videos **flicker a lot**, and 053b did not apply the anti-flicker checklist (`agent/BLENDER_WORKER.md` §9 — added
after 053b had started). Current `blender/build_scene.py` still has `cam_data.clip_start = 0.5`,
`cam_data.clip_end = 20000.0` and `FULL = {..., "samples": 24}`. Do not change the look/layout from 053b; only
remove flicker. Do not modify `city_layout.py` or `assets.py`.

## What to do (all items of §9)
1. Camera `clip_start = 5`, `clip_end` ≈ 3 × the max camera distance used by the shots (not 20000).
2. Layer z offsets: ground 0, pavement 0.02, roads 0.04, crossings 0.05, lane marks / pads 0.06, rings 0.07 (units,
   after the stylised scale — check the actual values you place).
3. Final renders: Eevee samples ≥ 64, motion blur off, shadow quality high (cube/cascade ≥ 2048 or EEVEE-Next
   default high).
4. No per-frame `hide_render` toggling of many objects: only on real state changes; appearance via scale 0→1 over 3–4
   frames; CONSTANT interpolation for discrete state, LINEAR/BEZIER for motion; ring/road material switches only at
   change frames; overlay text bodies change only when the shown value changes.
5. Verify: render frames N, N+1, N+2 at the busiest moment of hard_ga at full settings and compare them (numpy/PIL or
   Blender image pixels): static areas (a crop without trucks) must differ by < 1 % of pixels; report the number.
6. Re-render the 4 videos + stills (same names, ≤ 20 MB each).

## Check
The `done` command. Final message: what you changed for each §9 item, the 3-frame stability number, render times
and sizes.
