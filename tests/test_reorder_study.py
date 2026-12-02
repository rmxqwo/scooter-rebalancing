import importlib.util
from pathlib import Path

import pytest

from rebalance.allocation import greedy_allocate
from rebalance.io import load_benchmark
from rebalance.pathfinding import scenario_matrix
from rebalance.simulation import Simulation

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "reorder_study.py"
SPEC = importlib.util.spec_from_file_location("reorder_study", SCRIPT)
study_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study_module)


@pytest.mark.parametrize("bench", ["easy", "hard"])
def test_blocks_are_repeatable_and_keep_open_roads_connected(bench):
    scenario = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
    routes = greedy_allocate(scenario, scenario_matrix(scenario))
    trials = study_module.random_blocks(scenario, routes, n=6, seed=1)
    repeat = study_module.random_blocks(scenario, routes, n=6, seed=1)
    assert [trial.events for trial in trials] == [trial.events for trial in repeat]
    assert len(trials) == 6
    for trial in trials:
        assert 1 <= len(trial.events) <= 3
        city = trial.city.copy()
        for event in trial.events:
            city.block(event.u, event.v)
            assert city.is_connected(ignore_blocked=True)
        sim = Simulation(trial, routes)
        result = sim.run()
        assert result.balanced and result.all_done
        assert {(event.u, event.v) for event in trial.events} <= {
            record.edge for record in result.replans
        }


def test_study_counts_each_paired_trial_and_writes_outputs(tmp_path):
    easy = study_module.study("easy", "Greedy", n=6, seed=2)
    repeats = study_module.study("easy", "Greedy", n=6, seed=2)
    assert easy["deltas_min"] == repeats["deltas_min"]
    assert easy["balanced"]
    assert easy["helped"] + easy["hurt"] + easy["same"] == 6

    results = study_module.main(out_dir=tmp_path, n=6)
    assert set(results) == {"Greedy", "SA", "GA"}
    for row in results.values():
        assert row["balanced"]
        assert row["helped"] + row["hurt"] + row["same"] == 6
        assert sum(row[key] for key in ("helped_share", "hurt_share", "same_share")) == pytest.approx(1)
    report = (tmp_path / "reorder_study.md").read_text()
    assert "## Conclusions" in report and "| GA |" in report
    assert (tmp_path / "reorder_study.png").stat().st_size > 0
