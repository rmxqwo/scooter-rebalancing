"""Tests for scripts/export_sim.py (task 017, Bonus 3D prep)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from export_sim import export  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_easy_export_structure_and_last_frame(tmp_path):
    out = tmp_path / "sim.json"
    info = export("easy", "Greedy", str(out), dt=0.5)
    data = _load(out)

    assert info["frames"] == len(data["frames"]) == data["meta"]["frames"]
    assert data["meta"]["schema"] == 1
    assert data["meta"]["makespan_min"] > 0

    frames = data["frames"]
    assert frames[0]["t"] == 0.0
    assert all(b["t"] > a["t"] for a, b in zip(frames, frames[1:]))
    assert frames[-1]["t"] >= data["meta"]["makespan_min"] - 0.5 - 1e-6

    targets = {str(zone["node"]): zone["target"] for zone in data["zones"]}
    assert frames[-1]["zones"] == targets


def test_van_positions_stay_inside_the_city(tmp_path):
    out = tmp_path / "sim.json"
    export("easy", "Greedy", str(out), dt=1.0)
    data = _load(out)

    xs = [node["x"] for node in data["nodes"]]
    ys = [node["y"] for node in data["nodes"]]
    for frame in data["frames"]:
        for van in frame["vans"]:
            assert min(xs) - 1e-6 <= van["x"] <= max(xs) + 1e-6
            assert min(ys) - 1e-6 <= van["y"] <= max(ys) + 1e-6


def test_blocked_list_grows_after_events_on_hard(tmp_path):
    out = tmp_path / "sim.json"
    export("hard", "Greedy", str(out), dt=0.5)
    data = _load(out)

    events = data["events"]
    assert events, "hard must contain road-block events"
    first_event = events[0]["t"]

    before = [f for f in data["frames"] if f["t"] < first_event][-1]
    after = [f for f in data["frames"] if f["t"] >= first_event][0]
    assert len(after["blocked"]) > len(before["blocked"])

    assert len(data["frames"][-1]["blocked"]) >= 1
    assert out.stat().st_size < 5 * 1024 * 1024


def test_export_is_deterministic(tmp_path):
    first = export("easy", "Greedy", str(tmp_path / "a.json"), dt=1.0)
    second = export("easy", "Greedy", str(tmp_path / "b.json"), dt=1.0)

    assert first["frames"] == second["frames"]
    assert _load(tmp_path / "a.json") == _load(tmp_path / "b.json")
