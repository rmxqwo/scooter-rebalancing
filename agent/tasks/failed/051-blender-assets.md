---
title: 3D stage 1: procedural low-poly asset library in Blender (8 houses, truck, scooter, roads, trees)
paths: blender/assets.py, blender/check_assets.py, tests/test_blender_assets_spec.py
done: pytest -q tests/test_blender_assets_spec.py && "${BLENDER:-blender}" -b -P blender/check_assets.py -- --out results/3d/assets_preview.png
requires: blender
priority: 5
---
## Context
**Read `agent/BLENDER_WORKER.md` first** — it is the full art brief (palette, triangle budgets, style).
Goal of the whole 3D track: one low-poly video per algorithm with a city, parked scooters and trucks
moving scooters. This stage builds only the reusable models. No downloads, no external .blend files.
Do not modify anything outside `paths` (except appending to `agent/CHAT.md`).

## What to do
- `blender/assets.py`:
  - `PALETTE: dict[str, str]` — exactly the hex colours from BLENDER_WORKER.md §3;
  - `ASSET_SPECS: dict[str, dict]` — pure data (no bpy) per asset: footprint (w, d) in units,
    height range, triangle budget, materials used, variant count. Must import **without bpy**.
  - bpy builders `make_<name>(collection, seed=0)` for: 8 house types (`cottage`, `two_storey`,
    `row_houses`, `apartments`, `office_tower`, `mall`, `university`, `station`), `cafe`, `tree_pine`,
    `tree_round`, `depot`, `truck` (cab + cargo box with an empty "cargo" empty-object as parent for
    scooter instances + 4 wheels), `scooter`, `road_segment`, `crossing`, `lane_mark`, `barrier`, `cone`,
    `zone_pad`. Flat shading, Principled BSDF flat colours, origins at ground centre, deterministic.
  - `make_material(name, hex)` cached per name.
- `blender/check_assets.py`: headless script that builds every asset in a fresh scene, counts triangles
  per object (evaluated mesh), fails (exit 1) if any exceeds its budget, lays them out in a row with
  labels and renders `--out` PNG (Eevee, 1280×720, palette lighting from §3).

## Check
`tests/test_blender_assets_spec.py` (no Blender): `assets.py` imports without bpy; 8 house types present;
every spec has a positive budget within BLENDER_WORKER.md limits; palette hex values are valid and match
the brief. Then the Blender part of `done` builds all assets within budget and renders the preview.
Attach the preview path and the triangle table to the final message. Commit the PNG (< 2 MB).


---
FAILED 2026-12-02 20:36 на MacBook-Pro-Matvej.local
agent=1 done=False artifact=True push=True
ule "first**": Wildcard tool name "first**" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Ignoring --allowedTools rule "**without": Wildcard tool name "**without" is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Ignoring --allowedTools rule "bpy**.": Wildcard tool name "bpy**." is not supported in allow rules. An allow pattern must name the scope it widens — globs are permitted only in the tool position after a literal mcp__<server>__ prefix. Deny and ask rules accept wildcards anywhere.
Error: Input must be provided either through stdin or as a prompt argument when using --print

$ pytest -q tests/test_blender_assets_spec.py && "${BLENDER:-blender}" -b -P blender/check_assets.py -- --out results/3d/assets_preview.png
/bin/bash: pytest: command not found

$ git add -A

$ git push --force origin HEAD:refs/heads/task/051-blender-assets
remote: 
remote: Create a pull request for 'task/051-blender-assets' on GitHub by visiting:        
remote:      https://github.com/rmxqwo/scooter-rebalancing/pull/new/task/051-blender-assets        
remote: 
To https://github.com/rmxqwo/scooter-rebalancing.git
 * [new branch]      HEAD -> task/051-blender-assets

