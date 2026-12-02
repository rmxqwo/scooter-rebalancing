"""Export one simulation to a single JSON file for the 3D / video render.

The renderer (Blender or three.js) knows nothing about our Python code: it reads
`sim.json` and plays back `frames`. Format: `docs/sim_json_format.md`.

    python scripts/export_sim.py --bench hard --algo GA --out results/sim.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.optimizer import genetic_algorithm, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

MAX_NIGHT_MIN = 10_000.0


def _plan(scen, matrix, algo: str):
    key = algo.lower()
    if key == "greedy":
        return greedy_allocate(scen, matrix)
    if key == "sa":
        return simulated_annealing(scen, matrix, seed=0, iterations=5_000).routes
    if key == "ga":
        return genetic_algorithm(scen, matrix, seed=0, generations=30).routes
    raise ValueError(f"unknown algo {algo!r}, expected greedy/SA/GA")


def _city_json(scen) -> tuple[list[dict], list[dict], list[dict]]:
    nodes = [{"id": n.id, "x": n.x, "y": n.y} for n in scen.city.nodes.values()]
    edges = [{"u": e.u, "v": e.v, "length_km": e.length_km,
              "base_time_min": e.base_time_min, "category": e.category}
             for e in scen.city.edges.values()]
    zones = [{"node": z.node, "type": z.type, "scooters": z.scooters, "target": z.target}
             for z in scen.zones.values()]
    return nodes, edges, zones


def _frame(sim) -> dict:
    return {
        "t": round(sim.t, 4),
        "vans": [{"id": agent.idx,
                  "x": round(sim.van_position(agent)[0], 4),
                  "y": round(sim.van_position(agent)[1], 4),
                  "load": agent.load,
                  "state": agent.state}
                 for agent in sim.vans],
        "zones": {str(zone.node): zone.scooters for zone in sim.zones.values()},
        "blocked": [[u, v] for (u, v) in sim.city.blocked_edges()],
    }


def export(bench: str = "hard", algo: str = "GA", out: str = "results/sim.json",
           dt: float = 0.5) -> dict:
    """Run one scenario and write every `dt` minutes of the night into `out`."""
    scen = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
    matrix = scenario_matrix(scen)
    routes = _plan(scen, matrix, algo)

    sim = Simulation(scen, routes)
    frames = [_frame(sim)]
    while not sim.done and sim.t < MAX_NIGHT_MIN:
        sim.step(dt)
        frames.append(_frame(sim))

    result = sim.result()
    nodes, edges, zones = _city_json(scen)
    data = {
        "meta": {
            "bench": bench,
            "algo": algo,
            "dt": dt,
            "makespan_min": round(result.makespan_min, 3),
            "balanced": result.balanced,
            "frames": len(frames),
            "schema": 1,
        },
        "nodes": nodes,
        "edges": edges,
        "zones": zones,
        "frames": frames,
        "events": [{"t": event.time_min, "type": event.type,
                    "u": event.u, "v": event.v} for event in scen.events],
        "replans": [{"t": round(record.time_min, 3), "van": record.van,
                     "edge": list(record.edge), "old_path": record.old_path,
                     "new_path": record.new_path, "ms": round(record.ms, 3),
                     "expanded": record.expanded, "ok": record.ok}
                    for record in sim.replans],
    }

    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return {"out": str(path), "frames": len(frames), "bytes": path.stat().st_size,
            "makespan_min": data["meta"]["makespan_min"],
            "replans": len(sim.replans), "balanced": result.balanced}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", default="hard", choices=("easy", "medium", "hard"))
    parser.add_argument("--algo", default="GA", choices=("greedy", "SA", "GA"))
    parser.add_argument("--out", default=str(ROOT / "results" / "sim.json"))
    parser.add_argument("--dt", type=float, default=0.5)
    args = parser.parse_args()

    info = export(args.bench, args.algo, args.out, args.dt)
    for key, value in info.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
