import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "export_sim.py"
SPEC = importlib.util.spec_from_file_location("export_sim", SCRIPT)
exporter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(exporter)


def test_easy_timeline_covers_the_run_and_balances_zones(tmp_path):
    path = tmp_path / "sim.json"
    data = exporter.export("easy", "Greedy", path, dt=0.5)
    assert data == json.loads(path.read_text())
    frames = data["frames"]
    assert frames[0]["t"] == 0
    assert frames[-1]["t"] == data["meta"]["makespan_min"]
    assert [frame["t"] for frame in frames[:-1]] == [i * 0.5 for i in range(len(frames) - 1)]
    assert 0 < frames[-1]["t"] - frames[-2]["t"] <= 0.5
    assert frames[-1]["zones"] == {str(zone["node"]): zone["target"] for zone in data["zones"]}

    xs = [node["x"] for node in data["nodes"]]
    ys = [node["y"] for node in data["nodes"]]
    for frame in frames:
        for van in frame["vans"]:
            assert min(xs) <= van["x"] <= max(xs)
            assert min(ys) <= van["y"] <= max(ys)
    assert all(van["state"] == "done" for van in frames[-1]["vans"])


def test_hard_timeline_tracks_road_blocks(tmp_path):
    path = tmp_path / "hard.json"
    data = exporter.export("hard", "Greedy", path)
    assert path.stat().st_size < 5_000_000
    assert data["events"] and data["replans"]
    for event in data["events"]:
        edge = sorted((event["u"], event["v"]))
        before = next(frame for frame in reversed(data["frames"]) if frame["t"] < event["t"])
        after = next(frame for frame in data["frames"] if frame["t"] >= event["t"])
        assert edge not in before["blocked"]
        assert edge in after["blocked"]
        assert len(after["blocked"]) > len(before["blocked"])
    assert all(record["old_path"] and record["new_path"] for record in data["replans"])


@pytest.mark.parametrize("dt", [0, -0.5, float("inf")])
def test_rejects_invalid_frame_interval(dt, tmp_path):
    with pytest.raises(ValueError, match="dt"):
        exporter.export("easy", "Greedy", tmp_path / "no.json", dt=dt)


def test_hybrid_export_is_a_valid_timeline(tmp_path):
    data = exporter.export("easy", "Hybrid", tmp_path / "hybrid.json")
    assert data["meta"]["algo"] == "Hybrid"
    last = data["frames"][-1]
    assert last["zones"] == {str(zone["node"]): zone["target"] for zone in data["zones"]}
    assert all(van["state"] == "done" for van in last["vans"])
    capacity = {van["id"]: van["capacity"] for van in json.loads(
        (exporter.ROOT / "benchmarks" / "easy.json").read_text())["vans"]}
    for frame in data["frames"]:
        for van in frame["vans"]:
            assert 0 <= van["load"] <= capacity[van["id"]]
    assert "Hybrid" in exporter.ALGORITHMS
