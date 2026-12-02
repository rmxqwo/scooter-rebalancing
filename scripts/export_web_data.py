"""Generate reproducible simulation JSON for the static web viewer."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import evaluate  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402

SPEC = importlib.util.spec_from_file_location("export_sim", ROOT / "scripts" / "export_sim.py")
export_sim = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(export_sim)


def _plan_metrics(bench: str, algo: str):
    scenario = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
    matrix = scenario_matrix(scenario)
    if algo == "Greedy":
        routes = greedy_allocate(scenario, matrix)
    else:
        routes = export_sim.OPTIMIZERS[algo](scenario, matrix, seed=0).routes
    return evaluate(scenario, routes, matrix)


def _compact_timeline(timeline: dict) -> None:
    meta = timeline["meta"]
    meta["dt"] = round(meta["dt"], 2)
    meta["makespan_min"] = round(meta["makespan_min"], 2)
    # The viewer manifest holds plan metrics. The replay holds closure-aware timing.
    meta["sim_makespan_min"] = meta["makespan_min"]
    for node in timeline["nodes"]:
        node["x"], node["y"] = round(node["x"], 3), round(node["y"], 3)
    for edge in timeline["edges"]:
        edge["base_time_min"] = round(edge["base_time_min"], 2)
    frames = []
    for frame in timeline["frames"]:
        frame["t"] = round(frame["t"], 2)
        for van in frame["vans"]:
            van["x"], van["y"] = round(van["x"], 3), round(van["y"], 3)
        if frames and frames[-1]["t"] == frame["t"]:
            frames[-1] = frame
        else:
            frames.append(frame)
    timeline["frames"] = frames
    for event in timeline["events"]:
        event["t"] = round(event["t"], 2)
    for replan in timeline["replans"]:
        replan["t"] = round(replan["t"], 2)
        # Replanning wall time varies between runs and is not part of playback.
        replan.pop("ms", None)


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


def export_all(out_dir, benches=("easy", "medium", "hard"),
               algos=("Greedy", "SA", "GA"), dt=0.5) -> dict:
    """Export the requested runs and write the versioned manifest last."""
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    runs = []
    for bench in sorted(benches):
        for algo in sorted(algos):
            run_id = f"{bench}_{algo.lower()}"
            filename = f"{run_id}.json"
            path = directory / filename
            timeline = export_sim.export(bench, algo, path, dt=dt)
            metrics = _plan_metrics(bench, algo)
            _compact_timeline(timeline)
            _write_json(path, timeline)
            runs.append({
                "id": run_id,
                "bench": bench,
                "algo": algo,
                "file": filename,
                "makespan_min": round(metrics.makespan_min, 2),
                "total_distance_km": round(metrics.total_distance_km, 2),
            })
    manifest = {"version": 1, "runs": runs}
    _write_json(directory / "index.json", manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "web" / "data")
    args = parser.parse_args()
    export_all(args.out)
