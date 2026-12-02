import importlib.util
from pathlib import Path

import pytest

from rebalance.allocation import greedy_allocate
from rebalance.io import load_benchmark
from rebalance.metrics import evaluate, validate
from rebalance.pathfinding import scenario_matrix

ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = ROOT / "benchmarks"
VARIANTS = BENCHMARKS / "variants"
NAMES = ("easy", "medium", "hard")
MODES = ("evening", "depot")


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("mode", MODES)
def test_variant_uses_base_zones_and_changes_trip_makespan(name, mode):
    base = load_benchmark(BENCHMARKS / f"{name}.json")
    variant = load_benchmark(VARIANTS / f"{name}_{mode}.json")
    assert variant.zones == base.zones
    assert variant.vans == base.vans
    assert variant.events == base.events
    assert variant.city.to_dict() == base.city.to_dict()
    assert variant.target_slot == base.target_slot
    assert variant.slot == ("evening" if mode == "evening" else base.slot)
    assert variant.city.slot == variant.slot
    assert variant.return_to_depot == (mode == "depot")

    base_matrix = scenario_matrix(base)
    variant_matrix = scenario_matrix(variant)
    routes = greedy_allocate(base, base_matrix)
    assert validate(variant, routes) == (True, [])
    assert validate(variant, greedy_allocate(variant, variant_matrix)) == (True, [])
    night = evaluate(base, routes, base_matrix).makespan_min
    variant_makespan = evaluate(variant, routes, variant_matrix).makespan_min
    if mode == "evening":
        assert variant_makespan > night
    else:
        assert variant_makespan >= night


def test_generator_reproduces_the_checked_in_files(tmp_path):
    script = ROOT / "scripts" / "generate_variants.py"
    spec = importlib.util.spec_from_file_location("generate_variants", script)
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    generator.generate_variants(tmp_path)

    filenames = {f"{name}_{mode}.json" for name in NAMES for mode in MODES}
    assert {path.name for path in VARIANTS.glob("*.json")} == filenames
    assert {path.name for path in tmp_path.glob("*.json")} == filenames
    for filename in filenames:
        assert (VARIANTS / filename).read_bytes() == (tmp_path / filename).read_bytes()
