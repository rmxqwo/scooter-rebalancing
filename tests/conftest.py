import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.io import load_benchmark  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402


@pytest.fixture(params=["easy", "medium", "hard"])
def bench(request):
    scen = load_benchmark(ROOT / "benchmarks" / f"{request.param}.json")
    return scen, scenario_matrix(scen)


@pytest.fixture
def easy():
    scen = load_benchmark(ROOT / "benchmarks" / "easy.json")
    return scen, scenario_matrix(scen)
