"""Generate evening-traffic and return-to-depot variants of the frozen benchmarks."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.io import load_benchmark, save_benchmark  # noqa: E402

BENCHMARKS = ROOT / "benchmarks"


def generate_variants(out_dir: Path = BENCHMARKS / "variants") -> None:
    for name in ("easy", "medium", "hard"):
        base = load_benchmark(BENCHMARKS / f"{name}.json")
        evening = base.copy()
        evening.name = f"{name}_evening"
        evening.slot = "evening"
        evening.city.set_slot(evening.slot)
        save_benchmark(evening, out_dir / f"{evening.name}.json")

        depot = base.copy()
        depot.name = f"{name}_depot"
        depot.return_to_depot = True
        save_benchmark(depot, out_dir / f"{depot.name}.json")


if __name__ == "__main__":
    generate_variants()
