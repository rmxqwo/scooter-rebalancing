# Live demo: two minutes

## Before the talk

```console
python scripts/serve.py --open
```

In the app: **Load benchmark → hard**, method **GA**, budget **full**, **Solve**. The
metrics must read 86.23 min and 171.53 km. Set speed 4 and leave the time at 22:00.
Keep `results/3d/hard_ga.mp4` open in a player as the backup.

## Steps

| Time | Action | Say |
|---|---|---|
| 0:00–0:20 | Press Play in the 3D view | Five vans leave the depot; green rings are surplus, red rings deficit; each camera shows the load |
| 0:20–0:40 | Pause near 22:20 and find a van that is driving | The plan exists before departure; now something goes wrong |
| 0:40–1:10 | **Shift+click** a road ahead of the van on the minimap (bottom left) | The road turns red, the simulation is recomputed, the log shows the block and the replan |
| 1:10–1:25 | Play; point at the detour | Same stops, same load, new path from A* |
| 1:25–1:40 | Switch to **2D** (a plain click on a road blocks it here) | The same simulation on a flat map |
| 1:40–2:00 | **Compare all**, then drag the time slider to the end | Four algorithms on one city; all zones are balanced |

Choose a road that is still ahead: a van always finishes the road it is already on.
A closure that would cut the city apart is rejected with a message.

## Backup

1. `results/3d/hard_ga.mp4` (with a road block and a detour), `results/3d/compare_hard.mp4`.
2. Offline desktop version: `python scripts/demo.py --bench hard --algo GA`; click a road
   to block it, `G/S/A/H` switch the algorithm, `Space` pauses, `R` restarts.
3. `results/demo.gif` and the screenshots in `results/demo_scenario/` (rebuild them with
   `python scripts/demo_scenario.py --headless --out-dir results/demo_scenario`).
