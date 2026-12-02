# 3D renders (Blender)

Four per-algorithm videos of the **hard** benchmark plus one 2×2 comparison video. Everything runs headless;
Blender 5.1.2 on macOS (Apple Silicon), Eevee, 64 samples.

```bash
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
```

## Re-render everything

```bash
# 1. sim timelines (dt = 0.5 min). Greedy/SA/GA already exist as web/data/hard_<algo>.json;
#    Hybrid is exported next to the videos:
python scripts/export_sim.py --bench hard --algo Hybrid --out results/3d/hard_hybrid_sim.json

# 2. one video + hero still per algorithm (24 s, 24 fps, 1280x720; still 1920x1080)
for a in greedy sa ga; do
  "$BLENDER" -b -P blender/build_scene.py -- --input web/data/hard_$a.json \
      --out results/3d/hard_$a.mp4 --still results/3d/hard_$a.png
done
"$BLENDER" -b -P blender/build_scene.py -- --input results/3d/hard_hybrid_sim.json \
    --out results/3d/hard_hybrid.mp4 --still results/3d/hard_hybrid.png

# 3. 2x2 comparison + still from ~60 %
"$BLENDER" -b -P blender/compare_videos.py -- --out results/3d/compare_hard.mp4
```

Quick checks: add `--preview` (480×270, 12 fps, 8 samples) to either script; `-- --help` exits 0 without rendering.
`compare_videos.py` needs the four `results/3d/hard_<algo>.mp4`; `--crf` picks Blender's quality preset
(default `medium`, ~12 MB; the limit is 30 MB).

## Timings and sizes (this machine)

| Step | Render time | Output size |
|---|---|---|
| `hard_greedy.mp4` (576 frames, 64 samples) | ≈ 9 min (535 s; 161 k triangles, 4032 objects) | 7.6 MB |
| `hard_sa.mp4`, `hard_ga.mp4`, `hard_hybrid.mp4` | same scene size, ≈ 9 min each (not re-timed) | 7.3 / 7.5 / 7.6 MB |
| `compare_hard.mp4` (612 frames, VSE only, no 3D) | ≈ 8 s | 11.9 MB |
| `compare_hard.png` (1280×720) | included above | ≈ 1 MB |

## Comparison video

* 1280×720, 24 fps, H.264: title card 1.5 s ("Same city, same night, four algorithms"), then 24 s of
  the four videos in sync (612 frames, 25.5 s).
* Grid: Greedy top-left, SA top-right, GA bottom-left, Hybrid bottom-right; each source is scaled to 50 %
  (640×360) and a 4 px dark separator lies on the seams.
* Label per quadrant (bottom-left): algorithm and **final** makespan / distance — official values:
  Greedy 121.6 min / 216.7 km, SA 99.2 / 190.0, GA 86.2 / 171.5 (`results/metrics.json`), Hybrid
  97.9 min / 184.1 km (makespan from `hard_hybrid_sim.json` meta; distance from the same seed-0 hybrid run,
  since `metrics.json` has no Hybrid entry). The HUD inside each video ("Distance so far", clock) keeps running.
* "Same clock" means the same *video* clock: every source maps its own night onto 24 s, so the shorter
  plans (GA) finish earlier in simulation minutes and the in-video clocks differ at equal video time.
  The first road block (t = 30.5 min) therefore appears at 6.0 s (Greedy), 7.4 s (SA), 8.5 s (GA), 7.5 s (Hybrid).
* Layout maths and label text are pure functions in `blender/compare_videos.py` (`tests/test_compare_videos.py`).

## Anti-flicker (BLENDER_WORKER.md §9, applied in `build_scene.py`)

Layered z offsets (ground 0 < pavement .02 < road .04 < crossing .05 < marks/pads .06 < rings .07);
camera `clip_start` 5 and `clip_end` 3× the camera distance; 64 samples, motion blur off, dither off;
no per-frame hide/show toggling (scale ramps over 3–4 frames, CONSTANT only for discrete state);
materials switch only on state changes; HUD text updates only when the shown value changes;
the chase camera follows an averaged target. The comparison script only re-encodes finished frames, so
it cannot add flicker; it uses the *Standard* view transform so colours match the source videos.

## What you see (for slides)

Same city, same night, four dispatch plans, played side by side with a chase camera on one truck each.
At the first road block (22:30 on the in-video clock) a red strip with a barrier closes a street. In the
Greedy quadrant a truck on its highlighted route is heading toward the red strip (Greedy needs 4 replans on
this benchmark); in the GA quadrant the truck's highlighted route meets the barrier (1 replan); SA needs none
(0 replans) and its truck keeps working a pad. The labels give the punchline: GA finishes first
(86 min, 171 km), Greedy last (122 min, 217 km); SA and Hybrid are in between (99 / 98 min).
