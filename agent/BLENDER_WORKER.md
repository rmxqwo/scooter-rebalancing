# Blender worker: 3D visualisation brief

Read this before any task with `requires: blender` or any file in `blender/`.
Also read `agent/WORKER.md` (general rules) and the last ~30 lines of `agent/CHAT.md`.

## 1. What we want to see

One short **3D video per algorithm** (Greedy, SA, GA, Hybrid) on the `hard` benchmark, plus a
side-by-side comparison. The viewer must understand in 5 seconds:

- a small **low-poly city**: roads, blocks with houses, offices, a mall, a university, a station, parks;
- **scooters standing on the ground** at every zone (real little scooter models, not dots);
- **trucks (vans)** leaving the depot, driving along the roads, **picking scooters up** in surplus zones
  and **dropping them off** in deficit zones; the cargo visibly fills and empties (0–10 scooters);
- a **road block** appearing (red road + barriers) and the affected truck taking a **new route**;
- an overlay with algorithm name, clock (22:00 + t), makespan and distance.

Style: **minimalist, low polygon, flat colours, but beautiful** — think "isometric toy city":
soft light, gentle shadows, a calm palette with a few bright accents (trucks, scooters, blocks).

## 2. Inputs (all already in the repo)

| What | Where |
|---|---|
| Simulation timeline per run | `web/data/<bench>_<algo>.json` (format: `docs/sim_json_format.md`) |
| Fresh timeline for any run | `python scripts/export_sim.py --bench hard --algo GA --out results/sim.json` |
| Timing / camera / per-frame plan | `blender/scene_plan.py` → `plan_scene(sim, seconds, fps)` (pure Python, no bpy) |
| City layout (buildings, scooter slots, cargo) | `blender/city_layout.py` (task 052, pure Python) |
| Asset library | `blender/assets.py` (task 051, bpy) |
| Official numbers for overlays | `results/metrics.json` |

Coordinates in sim.json are **km**; in Blender use **1 unit = 10 m** (multiply km by 100), z up.
**Readability rule (added after 053):** the city is ~10 km wide, so real-size objects vanish. Use a
stylised scale — buildings ×4–6, trucks and scooters ×8–10, trees ×4 — and a camera that follows a truck
for the middle of the video. A truck must be ≥ 25 px long in the wide shot at 1280×720.
Use the `BLENDER` environment variable set by the runner, or `blender` on PATH, in headless mode:
`"$BLENDER" -b -P <script.py> -- <args>`.

## 3. Art direction

**Palette (hex, use exactly these so all videos match):**

| Element | Colour |
|---|---|
| Ground / grass | `#A8C686` (parks slightly darker `#8DB36B`) |
| Block pavement | `#E9E4D8` |
| Roads | `#4A4E57`, lane marks `#F2F2F2`, arterial roads slightly wider |
| Blocked road | `#E0453A` + orange/white barriers `#F28C28` |
| Houses (residential) | walls `#F4EDE1` / `#EBD9C2`, roofs `#C8553D` / `#8C5E58` |
| Offices / business | `#B7C4CF`, window bands `#6F8FAF` |
| Mall | `#E8C547` accents on `#DADADA` |
| University | `#C9B79C`, columns `#F4EDE1` |
| Transport hub | `#5C7AEA` canopy on `#DADADA` |
| Nightlife / café | `#7B4B94` awning on `#F4EDE1` |
| Trees | crowns `#5E9C52` / `#77B36B`, trunks `#7A5236` |
| Depot | `#2F3440` with yellow stripe `#F2C14E` |
| Trucks | one colour per van from `scripts/demo.py` `VAN_COLORS`, cab white `#F7F7F7` |
| Scooters | deck `#20242B`, stem accent `#2ECC71` (brand-like green) |
| Zone pad ring | surplus `#2ECC71`, deficit `#E74C3C`, balanced `#BDBDBD` (fades to grey when balanced) |

**Materials:** Principled BSDF, flat base colour, roughness 0.6–0.8, metallic 0 (trucks 0.1).
**No image textures.** Window bands / stripes are geometry or a second material slot.
**Shading:** flat shading for buildings, smooth only for wheels.
**Lighting:** one Sun (angle 3–5°, strength ~3, warm `#FFF4E0`), world colour soft sky `#CFE3F2`
at strength ~0.8; Eevee: ambient occlusion ON, soft shadows ON, bloom OFF (or very subtle), screen-space
reflections OFF. Optional night look: keep daylight — readability beats realism.
**Camera:** isometric-ish perspective (focal 50–70 mm, 35–45° tilt), slow orbit of ~60° over the
video, never clipping buildings; city fills ~80 % of the frame.

## 4. Asset library (task 051) — procedural, low poly

Build every asset **procedurally with bpy** (no downloads, no external .blend files), each as a function
`make_<name>(collection, seed) -> Object`, all origins at ground centre, real-ish proportions.

| Asset | Count / variants | Triangle budget (each) |
|---|---|---|
| Houses (city filler) | **8 types**: cottage with gable roof, two-storey house, row houses, apartment block (5 floors), office tower with window bands, mall (flat roof + signage box), university (columns + pediment), station / transport hub (canopy) | ≤ 400 |
| Café / nightlife | 1 (awning + sign) | ≤ 300 |
| Tree | 2 (cone pine, round crown) | ≤ 80 |
| Depot / garage | 1 | ≤ 300 |
| Truck (van) | 1 (cab + cargo box + 4 wheels, 8-sided cylinders) | ≤ 500 |
| Scooter | 1 (deck, stem, handlebar, 2 wheels) | ≤ 80 |
| Road segment, crossing patch, lane mark, barrier, traffic cone | 1 each | ≤ 60 |
| Zone pad (flat ring) | 1 | ≤ 64 |

Whole scene ≤ **250 k triangles**. Scooters and trees must be **instances** (linked duplicates or
Geometry Nodes instances), never real copies. Use a fixed `seed` for any randomness (variation of
height, roof colour, rotation in 90° steps).

## 5. Data → scene mapping

- **Roads:** every edge = a road strip between node positions (width: arterial 1.2, center 1.0,
  residential 0.8 units), crossings at nodes, dashed lane marks on arterial roads.
- **Blocks:** fill empty space between roads with buildings from the library (seeded), denser and
  taller near the city centre (offices, apartments), cottages and trees at the edges.
- **Zones:** at each zone node place a **building matching the zone type** (`residential` → house /
  apartments, `business` → office, `mall` → mall, `university` → university, `transport_hub` →
  station, `nightlife` → café, `park` → trees + benches) and a **zone pad** next to the road with
  **parked scooters** in a neat grid (show the real count up to 15, then a small "+N" label).
  The pad ring colour shows surplus / deficit / balanced and updates over time.
- **Trucks:** follow the frame positions from sim.json (interpolate, orient along the direction of
  travel, small bounce on stops). The cargo box shows `load` scooters stacked (0–10).
- **Pick-up / drop-off:** when a zone count changes, animate 1–3 scooters "hopping" between the pad
  and the truck (0.3–0.5 s arcs) — do not animate all 10 individually if it costs too much.
- **Road block events:** at event time the road turns red, 2 barriers + cones pop up (scale 0→1);
  for a replan, draw the truck's new path as a glowing line (emission, its van colour) for ~2 s.
- **Overlay:** text objects parented to the camera: top-left algorithm + benchmark, top-right clock
  `HH:MM`, bottom: makespan, distance, scooters moved. Font: Blender default, white with dark
  semi-transparent panel.

## 6. Outputs

| File | Spec |
|---|---|
| `results/3d/hard_<algo>.mp4` (greedy, sa, ga, hybrid) | 1280×720, 24 fps, 20–30 s, H.264, ≤ 20 MB each |
| `results/3d/compare_hard.mp4` | 2×2 grid of the four algorithms in sync (same clock), ≤ 30 MB |
| `results/3d/hard_<algo>.png` | hero still (frame at ~60 %), 1920×1080 |
| `docs/render_3d.md` | how to render, timings on your machine, file sizes |

If a video is larger than the limit, lower the bitrate (constant rate factor) rather than resolution;
if it is still too big, do not commit it — report the path and size in the final message.

## 7. Workflow and checks

1. Always prototype at **480×270, 12 fps, Eevee 8 samples**; only the final render at full settings.
2. Keep every computation that does not need bpy in pure-Python modules (`city_layout.py`,
   `scene_plan.py`) with pytest tests; bpy scripts only build and render.
3. Every bpy script must run headless: `"$BLENDER" -b -P blender/<script>.py -- --help` exits 0.
4. Determinism: same input + same seed → same scene (object names, counts, positions).
5. Report in the final message: render time per video, triangle count of the scene, file sizes,
   and one sentence on what is visible at the road-block moment.

## 8. Stages (the orchestrator queues them in this order)

| Task | Needs Blender | What |
|---|---|---|
| 051 asset library | yes | `blender/assets.py`, `blender/check_assets.py` (builds all assets, checks triangle budgets) |
| 052 city layout | **no** | `blender/city_layout.py` + tests: buildings, pads, scooter slots, cargo, overlays per frame |
| 053 render per algorithm | yes | `blender/build_scene.py`: assemble 051 + 052 + `scene_plan`, render the 4 videos + stills |
| 054 comparison + docs | yes | `compare_hard.mp4` (2×2), `docs/render_3d.md` |

Do not start a stage whose dependency is not in `main` yet. Questions → `agent/CHAT.md`.

## 9. Anti-flicker checklist (added after the first renders flickered)

The first videos flickered. Every render must pass this list:

1. **Layer offsets (z-fighting):** never put two surfaces in the same plane. Ground z = 0, block pavement
   0.02, roads 0.04, crossings 0.05, lane marks / zone pads 0.06, pad rings 0.07 (units). Grass under parks
   only where there is no pavement.
2. **Depth precision:** camera `clip_start` ≥ 5 and `clip_end` ≈ 3 × camera distance (not 0.5 / 10 000).
3. **Samples:** Eevee render samples ≥ 64 for the final videos (preview may stay at 8); soft shadows with
   shadow cube/cascade size ≥ 2048 (legacy) or default high quality (EEVEE Next); motion blur OFF.
4. **No per-frame on/off popping:** do not toggle `hide_render` of many objects every frame. Show/hide
   scooters only on real changes (hop events), use scale 0→1 over 3–4 frames for appearances, and
   **CONSTANT** interpolation only for discrete state, **BEZIER/LINEAR** for movement.
5. **Stable materials:** do not keyframe material colours every frame; switch ring/road materials only at the
   frames where the state changes.
6. **Text overlay:** update text bodies only when the displayed value changes (clock per minute), not every
   frame with a new float; round numbers to 1 decimal.
7. **Camera:** damp camera motion (average the follow target over ~1 s) so the frame does not jitter.
8. **Verify:** render 3 consecutive frames at the busiest moment and compare them — static buildings and
   roads must be pixel-stable (only trucks/scooters/overlay change).
