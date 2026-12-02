"""Measure the effect of stop reordering under random connected road closures."""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.city import edge_key  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import evaluate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.scenario import RoadEvent, Routes, Scenario  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

ALGORITHMS = ("Greedy", "SA", "GA")


def _block_ahead(sim: Simulation, rng: random.Random) -> RoadEvent | None:
    candidates = set()
    for van in sim.vans:
        if van.state == "driving":
            ahead = van.path[1:] if van.edge_elapsed > 0 else van.path
            candidates.update(edge_key(u, v) for u, v in zip(ahead, ahead[1:]))
    roads = sorted(candidates.difference(sim.city.blocked_edges()))
    rng.shuffle(roads)
    for u, v in roads:
        sim.city.block(u, v)
        connected = sim.city.is_connected(ignore_blocked=True)
        sim.city.unblock(u, v)
        if connected:
            sim.block_edge(u, v)
            return RoadEvent(sim.t, u, v)
    return None


def random_blocks(scen: Scenario, routes: Routes, n: int, seed: int) -> list[Scenario]:
    """Sample replacement road events on paths ahead of vans in a path-only run."""
    rng = random.Random(seed)
    finish = evaluate(scen, routes, scenario_matrix(scen)).makespan_min
    scenarios = []
    attempts = 0
    while len(scenarios) < n and attempts < n * 10:
        attempts += 1
        trial = scen.copy()
        trial.events = []
        sim = Simulation(trial, routes, apply_events=False)
        moments = sorted(rng.uniform(0.1 * finish, 0.85 * finish)
                         for _ in range(rng.randint(1, 3)))
        for moment in moments:
            if moment > sim.t:
                sim.step(moment - sim.t)
            while not sim.done:
                event = _block_ahead(sim, rng)
                if event is not None:
                    trial.events.append(event)
                    break
                sim.step(0.25)
            if sim.done:
                break
        if trial.events:
            scenarios.append(trial)
    if len(scenarios) < n:
        raise ValueError(f"could only sample {len(scenarios)} of {n} connected closure scenarios")
    return scenarios


def study(bench: str, algo: str, n: int = 50, seed: int = 0) -> dict:
    """Compare path-only and reorder-enabled runs under the same sampled events."""
    if n < 1:
        raise ValueError("the number of scenarios must be positive")
    scenario = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
    matrix = scenario_matrix(scenario)
    if algo == "Greedy":
        routes = greedy_allocate(scenario, matrix)
    else:
        solve = {"SA": simulated_annealing, "GA": genetic_algorithm}[algo]
        routes = solve(scenario, matrix, seed=seed).routes

    deltas, overheads = [], []
    reorders = 0
    balanced = True
    for trial in random_blocks(scenario, routes, n, seed):
        base = Simulation(trial, routes)
        reorder = Simulation(trial, routes, reoptimize=True)
        start = time.perf_counter()
        base_result = base.run()
        base_seconds = time.perf_counter() - start
        start = time.perf_counter()
        reorder_result = reorder.run()
        reorder_seconds = time.perf_counter() - start

        balanced &= (base_result.all_done and base_result.balanced
                     and reorder_result.all_done and reorder_result.balanced)
        reorders += sum("reordered" in line for line in reorder.log)
        deltas.append(reorder_result.makespan_min - base_result.makespan_min)
        overheads.append((reorder_seconds - base_seconds) * 1000)

    helped = sum(delta < -1e-6 for delta in deltas)
    hurt = sum(delta > 1e-6 for delta in deltas)
    same = n - helped - hurt
    return {
        "scenarios": n,
        "balanced": balanced,
        "reorders": reorders,
        "helped": helped,
        "hurt": hurt,
        "same": same,
        "helped_share": helped / n,
        "hurt_share": hurt / n,
        "same_share": same / n,
        "mean_delta_min": mean(deltas),
        "median_delta_min": median(deltas),
        "max_delta_min": max(deltas),
        "mean_runtime_overhead_ms": mean(overheads),
        "deltas_min": deltas,
    }


def main(out_dir: str | Path = "results", n: int = 50) -> dict:
    results = {algo: study("hard", algo, n=n) for algo in ALGORITHMS}
    lines = [
        "# Stop reordering under random closures",
        "",
        f"Hard benchmark, {n} paired trials per solver. Each pair uses the same road closures.",
        "A negative delta means reordering completed the run sooner.",
        "",
        "| Solver | Reorders | Helped | Hurt | Same | Mean Δ (min) | Median Δ (min) | "
        "Max Δ (min) | Mean runtime Δ (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for algo, row in results.items():
        lines.append(
            f"| {algo} | {row['reorders']} | {row['helped_share']:.1%} | {row['hurt_share']:.1%} | "
            f"{row['same_share']:.1%} | {row['mean_delta_min']:+.2f} | {row['median_delta_min']:+.2f} | "
            f"{row['max_delta_min']:+.2f} | {row['mean_runtime_overhead_ms']:+.2f} |"
        )
    lines.extend((
        "",
        "## Conclusions",
        "",
        f"- Reordering changed the stop sequence {sum(row['reorders'] for row in results.values())} times.",
        f"- It helped {sum(row['helped'] for row in results.values())} paired trials and hurt "
        f"{sum(row['hurt'] for row in results.values())} out of {len(ALGORITHMS) * n}.",
        f"- Average added simulation time was "
        f"{mean(row['mean_runtime_overhead_ms'] for row in results.values()):+.2f} ms per trial.",
    ))
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "reorder_study.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.hist([row["deltas_min"] for row in results.values()], bins=15, label=list(ALGORITHMS))
    ax.axvline(0, color="black", linewidth=1)
    ax.set(xlabel="Makespan with reordering − path only (min)", ylabel="Paired trials",
           title="Hard benchmark under random road closures")
    ax.legend()
    fig.tight_layout()
    fig.savefig(directory / "reorder_study.png", dpi=150)
    plt.close(fig)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "results"))
    parser.add_argument("--runs", type=int, default=50)
    args = parser.parse_args()
    main(args.out_dir, n=args.runs)
