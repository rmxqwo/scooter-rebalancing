"""Export a scooter simulation timeline for rendering tools."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark, save_json  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

BENCHMARKS = ("easy", "medium", "hard")
OPTIMIZERS = {"SA": simulated_annealing, "GA": genetic_algorithm, "Hybrid": hybrid}
ALGORITHMS = ("Greedy", *OPTIMIZERS)


def _frame(sim: Simulation) -> dict:
    vans = []
    for van in sim.vans:
        x, y = sim.van_position(van)
        vans.append({
            "id": sim.scenario.vans[van.idx].id,
            "x": x,
            "y": y,
            "load": van.load,
            "state": van.state,
        })
    return {
        "t": sim.t,
        "vans": vans,
        "zones": {str(zone.node): zone.scooters for zone in sim.zones.values()},
        "blocked": [list(edge) for edge in sorted(sim.city.blocked_edges())],
    }


def export(bench: str, algo: str, out: str | Path, dt: float = 0.5) -> dict:
    """Write the selected plan's simulation timeline and return the exported data."""
    if bench not in BENCHMARKS or algo not in ALGORITHMS:
        raise ValueError(f"unknown benchmark or algorithm: {bench!r}, {algo!r}")
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be a positive finite number of minutes")
    scenario = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
    matrix = scenario_matrix(scenario)
    if algo == "Greedy":
        routes = greedy_allocate(scenario, matrix)
    else:
        routes = OPTIMIZERS[algo](scenario, matrix, seed=0).routes

    sim = Simulation(scenario, routes)
    frames = [_frame(sim)]
    while not sim.done:
        if sim.t >= 10_000:
            raise RuntimeError("simulation did not finish within 10,000 minutes")
        sim.step(dt)
        frames.append(_frame(sim))

    makespan = sim.result().makespan_min
    frames[-1]["t"] = makespan
    static = scenario.to_dict()
    timeline = {
        "meta": {"bench": bench, "algo": algo, "dt": dt, "makespan_min": makespan},
        "nodes": static["nodes"],
        "edges": static["edges"],
        "zones": static["zones"],
        "frames": frames,
        "events": [
            {"t": event.time_min, "type": event.type, "u": event.u, "v": event.v}
            for event in sorted(scenario.events, key=lambda event: event.time_min)
        ],
        "replans": [
            {
                "t": record.time_min,
                "van": scenario.vans[record.van].id,
                "edge": list(record.edge),
                "old_path": record.old_path,
                "new_path": record.new_path,
                "ms": record.ms,
                "expanded": record.expanded,
                "ok": record.ok,
            }
            for record in sim.replans
        ],
    }
    save_json(timeline, out)
    return timeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", default="hard", choices=BENCHMARKS)
    parser.add_argument("--algo", default="GA", choices=ALGORITHMS)
    parser.add_argument("--out", default="results/sim.json", type=Path)
    parser.add_argument("--dt", default=0.5, type=float, help="minutes between frames")
    args = parser.parse_args()
    export(args.bench, args.algo, args.out, args.dt)


if __name__ == "__main__":
    main()
