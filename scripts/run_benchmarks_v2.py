"""Run our four allocators on another team's benchmark set ("benchmarks-v2").

The set is not part of this repository. Unpack it and pass its folder:

    python scripts/run_benchmarks_v2.py path/to/benchmarks_v2 [--limit N]

Two comparison modes, never mixed in one table (as the rules of the set ask):
  explicit - every leg carries `edge_ids`, for every method. The paths come from our
             directed A*; a van learns about a closure only when it happens and
             replans at the next junction.
  stops    - no `edge_ids` at all, the evaluator routes every van itself.
In both modes the numbers come from the evaluator of the set, not from our code.
The allocators are unchanged: same objective, same budgets, seed 0.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import importlib.util
import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.city import City  # noqa: E402
from rebalance.demand import Zone  # noqa: E402
from rebalance.metrics import validate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid, simulated_annealing  # noqa: E402
from rebalance.pathfinding import TravelMatrix  # noqa: E402
from rebalance.scenario import Scenario, Van  # noqa: E402

METHODS = ("their_greedy", "Greedy", "SA", "GA", "Hybrid")
MODES = ("explicit", "stops")
GROUPS = ("easy", "medium", "hard", "edge")
LAMBDA = 0.5
EPS = 1e-9


class DirectedRoads:
    """Directed road graph of a v2 case, weights of the case period."""

    def __init__(self, case: dict):
        self.edges = {e["id"]: e for e in case["edges"]}
        self.time = {i: e["travel_minutes"][case["period"]] for i, e in self.edges.items()}
        self.out = defaultdict(list)
        for e in case["edges"]:
            self.out[e["from"]].append(e)
        self.xy = {n["id"]: (n["x_km"], n["y_km"]) for n in case["nodes"]
                   if "x_km" in n and "y_km" in n}
        # Straight-line speed bound; without coordinates A* degrades to Dijkstra.
        self.v_max = 0.0
        if len(self.xy) == len(case["nodes"]):
            self.v_max = max(math.dist(self.xy[e["from"]], self.xy[e["to"]]) / self.time[e["id"]]
                             for e in case["edges"])

    def astar(self, src: str, dst: str, closed: frozenset = frozenset()):
        """(edge ids, minutes, km) of the fastest open path, or None.

        Ties in time are broken by kilometres.
        """
        def h(n):
            return math.dist(self.xy[n], self.xy[dst]) / self.v_max if self.v_max > 0 else 0.0
        best, parent, done = {src: (0.0, 0.0)}, {}, set()
        queue = [(h(src), 0.0, 0.0, src)]
        while queue:
            _, km, minutes, u = heapq.heappop(queue)
            if u in done:
                continue
            done.add(u)
            if u == dst:
                path = []
                while u != src:
                    path.append(parent[u]["id"])
                    u = parent[u]["from"]
                return path[::-1], minutes, km
            for e in self.out[u]:
                if e["id"] in closed or e["to"] in done:
                    continue
                cost = (minutes + self.time[e["id"]], km + e["distance_km"])
                if cost < best.get(e["to"], (math.inf, math.inf)):
                    best[e["to"]] = cost
                    parent[e["to"]] = e
                    heapq.heappush(queue, (cost[0] + h(e["to"]), cost[1], cost[0], e["to"]))
        return None


def to_scenario(case: dict, roads: DirectedRoads):
    """v2 case -> (Scenario, TravelMatrix, station id of each zone node).

    The optimisers only need zones, vans and a (possibly asymmetric) travel matrix,
    so the undirected `City` stays empty. Handling is instant in this set.
    """
    number = {n["id"]: i for i, n in enumerate(case["nodes"])}
    zones, station = {}, {}
    for s in case["stations"]:
        node = number[s["node_id"]]
        if node in zones:
            raise ValueError("two stations on one node are not supported")
        zones[node] = Zone(node, "residential", s["available"], s["target"])
        station[node] = s["id"]
    vans = [Van(i, number[t["start_node_id"]], t["capacity"], t["initial_load"])
            for i, t in enumerate(case["trucks"])]
    scenario = Scenario(case["id"], City(), zones, vans[0].start_node, vans,
                        slot=case["period"], service_time_per_scooter_min=0.0,
                        slot_window_min=case["deadline_minutes"])
    name = {i: n for n, i in number.items()}
    keys = list(dict.fromkeys([v.start_node for v in vans] + list(zones)))
    matrix = TravelMatrix(keys)
    for a in keys:
        matrix.time[a], matrix.dist[a] = {}, {}
        for b in keys:
            found = roads.astar(name[a], name[b])
            matrix.time[a][b], matrix.dist[a][b] = found[1:] if found else (math.inf, math.inf)
    return scenario, matrix, station


def to_solution(case: dict, routes, station: dict) -> dict:
    out = []
    for truck, route in zip(case["trucks"], routes):
        stops = [{"station_id": station[z], "pickup" if d > 0 else "drop": abs(d)}
                 for z, d in route]
        if stops:
            out.append({"truck_id": truck["id"], "stops": stops})
    return {"routes": out}


def drive(case: dict, roads: DirectedRoads, solution: dict) -> tuple[dict, int]:
    """Drive every van online and return the plan with `edge_ids`, and the replan count."""
    events = [(e["at_minute"], frozenset(e["edge_ids"])) for e in case["events"]]
    where = {s["id"]: s["node_id"] for s in case["stations"]}
    start = {t["id"]: t["start_node_id"] for t in case["trucks"]}
    routes, replans = [], 0
    for route in solution["routes"]:
        node, now, stops = start[route["truck_id"]], 0.0, []
        for stop in route["stops"]:
            target, driven, plan, seen = where[stop["station_id"]], [], None, frozenset()
            while node != target:
                closed = frozenset().union(*(ids for at, ids in events if at <= now + EPS))
                if plan is None or (closed != seen and closed.intersection(plan)):
                    replans += plan is not None
                    found = roads.astar(node, target, closed)
                    if found is None:
                        raise ValueError(f"{case['id']}: no open path to {stop['station_id']}")
                    plan = found[0]
                seen = closed
                edge = roads.edges[plan.pop(0)]
                driven.append(edge["id"])
                now += roads.time[edge["id"]]
                node = edge["to"]
            stops.append({**stop, "edge_ids": driven})
        routes.append({"truck_id": route["truck_id"], "stops": stops})
    return {"routes": routes}, replans


def load_evaluator(folder: Path):
    spec = importlib.util.spec_from_file_location("benchmarks_v2_evaluator", folder / "benchmark.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plans_for(case: dict, roads: DirectedRoads, evaluator) -> dict[str, dict]:
    scenario, matrix, station = to_scenario(case, roads)
    ours = {
        "Greedy": greedy_allocate(scenario, matrix),
        "SA": simulated_annealing(scenario, matrix, seed=0).routes,
        "GA": genetic_algorithm(scenario, matrix, seed=0).routes,
        "Hybrid": hybrid(scenario, matrix, seed=0).routes,
    }
    plans = {"their_greedy": evaluator.greedy(case)}
    for method, routes in ours.items():
        ok, errors = validate(scenario, routes)
        if not ok:
            raise ValueError(f"{case['id']} {method}: {errors[:3]}")
        plans[method] = to_solution(case, routes, station)
    return plans


def run_case(job: tuple[Path, Path]) -> list[dict]:
    folder, path = job
    evaluator = load_evaluator(folder)
    case = json.loads(path.read_text(encoding="utf-8-sig"))
    roads = DirectedRoads(case)
    rows = []
    for method, plan in plans_for(case, roads, evaluator).items():
        explicit, replans = drive(case, roads, plan)
        for mode, solution in (("explicit", explicit), ("stops", plan)):
            row = {"case_id": case["id"], "group": case["id"].split("_")[0],
                   "period": case["period"], "mode": mode, "method": method}
            try:
                r = evaluator.evaluate(case, solution)
                row.update(complete=r["complete"], unmet=r["unmet_target"],
                           makespan_min=round(r["makespan_minutes"], 4),
                           distance_km=round(r["distance_km"], 4),
                           replans=replans if mode == "explicit" else r["reroute_count"], error="")
            except ValueError as error:
                row.update(complete=False, unmet="", makespan_min="", distance_km="",
                           replans="", error=str(error))
            rows.append(row)
    return rows


def check_manifest(folder: Path) -> int:
    cases = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["cases"]
    for item in cases:
        if hashlib.sha256((folder / item["file"]).read_bytes()).hexdigest() != item["sha256"]:
            raise SystemExit(f"checksum mismatch: {item['file']}")
    return len(cases)


def summarise(rows: list[dict]) -> dict:
    out: dict = {"cases": len({r["case_id"] for r in rows}), "lambda": LAMBDA, "seed": 0, "modes": {}}
    for mode in MODES:
        out["modes"][mode] = {}
        for group in GROUPS:
            sel = [r for r in rows if r["mode"] == mode and r["group"] == group]
            if not sel:
                continue
            base = {r["case_id"]: r for r in sel if r["method"] == "their_greedy"}
            table = {}
            for method in METHODS:
                runs = [r for r in sel if r["method"] == method]
                good = [r for r in runs if r["complete"]]
                # Wins are counted only where both plans are complete.
                pairs = [(r, base[r["case_id"]]) for r in good if base[r["case_id"]]["complete"]]
                table[method] = {
                    "runs": len(runs), "complete": len(good),
                    "makespan_min": round(fmean(r["makespan_min"] for r in good), 2),
                    "distance_km": round(fmean(r["distance_km"] for r in good), 2),
                    "replans": sum(r["replans"] for r in good),
                    "faster": sum(a["makespan_min"] < b["makespan_min"] - 1e-6 for a, b in pairs),
                    "shorter": sum(a["distance_km"] < b["distance_km"] - 1e-6 for a, b in pairs),
                    "both": sum(a["makespan_min"] < b["makespan_min"] - 1e-6
                                and a["distance_km"] < b["distance_km"] - 1e-6 for a, b in pairs),
                    "lower_cost": sum(a["distance_km"] + LAMBDA * a["makespan_min"]
                                      < b["distance_km"] + LAMBDA * b["makespan_min"] - 1e-6
                                      for a, b in pairs),
                }
            out["modes"][mode][group] = table
    return out


def markdown(s: dict) -> str:
    title = {"explicit": "Explicit paths (`edge_ids` on every leg, our A* and online replanning)",
             "stops": "Stop plans only (the evaluator routes every van)"}
    lines = ["# Results on benchmarks-v2 (another team's set)", "",
             f"{s['cases']} cases, seed {s['seed']}, the same budgets and objective "
             f"(`km + {s['lambda']} * min`) as on our own benchmarks. All numbers come from the "
             "evaluator of the set. Baseline: the greedy of the set (`their_greedy`), a heuristic "
             "with no optimality guarantee. Closures are known from the input file only to the "
             "driving loop, which reveals each one at its minute; the set has no interface that "
             "would prove online reaction independently.", "",
             "The two modes answer different questions and must not be mixed.", ""]
    for mode in MODES:
        lines += [f"## {title[mode]}", "",
                  "| group | method | complete | makespan, min | distance, km | replans "
                  "| faster / shorter / both / lower cost than the baseline |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for group, table in s["modes"][mode].items():
            for m, v in table.items():
                wins = "-" if m == "their_greedy" else (
                    f"{v['faster']} / {v['shorter']} / {v['both']} / {v['lower_cost']}")
                lines.append(f"| {group} | {m} | {v['complete']}/{v['runs']} | {v['makespan_min']:.2f} "
                             f"| {v['distance_km']:.2f} | {v['replans']} | {wins} |")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--limit", type=int, help="first N cases only; nothing is written")
    ap.add_argument("--jobs", type=int, default=None)
    args = ap.parse_args()
    print(f"{check_manifest(args.folder)} case checksums match the manifest")
    paths = sorted((args.folder / "cases").glob("*.json"))
    paths = paths[:args.limit] if args.limit else paths
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = [r for part in pool.map(run_case, [(args.folder, p) for p in paths], chunksize=4)
                for r in part]
    summary = summarise(rows)
    text = markdown(summary)
    print(text)
    bad = [r for r in rows if not r["complete"]]
    print(f"{len(rows)} evaluations, {len(bad)} incomplete or rejected", bad[:5])
    if not args.limit:
        out = ROOT / "results" / "benchmarks_v2"
        out.mkdir(parents=True, exist_ok=True)
        (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
        (out / "summary.md").write_text(text, encoding="utf-8")
        with (out / "runs.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
