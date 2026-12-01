"""Load / save benchmarks and results as JSON."""
from __future__ import annotations

import json
from pathlib import Path

from .scenario import Scenario, Routes


def load_benchmark(path: str | Path) -> Scenario:
    with open(path, encoding="utf-8") as f:
        return Scenario.from_dict(json.load(f))


def save_benchmark(scenario: Scenario, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scenario.to_dict(), f, indent=1)


def routes_to_json(routes: Routes) -> list[list[dict]]:
    return [[{"zone": z, "delta": d} for z, d in r] for r in routes]


def routes_from_json(data: list[list[dict]]) -> Routes:
    return [[(int(s["zone"]), int(s["delta"])) for s in r] for r in data]


def save_json(obj, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)
