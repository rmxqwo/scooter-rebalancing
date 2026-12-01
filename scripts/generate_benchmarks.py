"""Generate benchmarks/easy.json, medium.json, hard.json (deterministic by seed).

    python scripts/generate_benchmarks.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.generator import generate_scenario  # noqa: E402
from rebalance.io import save_benchmark  # noqa: E402

SPECS = {
    "easy": dict(rows=6, cols=5, n_zones=15, n_vans=2, n_scooters=150, seed=11,
                 imbalance_level=0.4, n_block_events=0,
                 description="30 nodes, 15 zones, 2 vans, 150 scooters, small imbalance."),
    "medium": dict(rows=8, cols=8, n_zones=30, n_vans=3, n_scooters=175, seed=22,
                   imbalance_level=0.7, n_block_events=1,
                   description="64 nodes, 30 zones, 3 vans, 175 scooters, 1 road block."),
    "hard": dict(rows=10, cols=10, n_zones=50, n_vans=5, n_scooters=200, seed=33,
                 imbalance_level=1.0, n_block_events=3,
                 description="100 nodes, 50 zones, 5 vans, 200 scooters, large imbalance, "
                             "3 road blocks during the night."),
}


def main() -> None:
    out = ROOT / "benchmarks"
    for name, spec in SPECS.items():
        scen = generate_scenario(name, **spec)
        save_benchmark(scen, out / f"{name}.json")
        imb = scen.imbalance()
        moved = sum(d for d in imb.values() if d > 0)
        print(f"{name:7s} nodes={len(scen.city.nodes):3d} edges={len(scen.city.edges):3d} "
              f"zones={len(scen.zones):2d} vans={len(scen.vans)} scooters={scen.total_scooters} "
              f"to_move={moved} events={len(scen.events)}")


if __name__ == "__main__":
    main()
