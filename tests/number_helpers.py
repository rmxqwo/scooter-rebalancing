"""Which numbers may be quoted in the talk, Q&A and deck: only those in results/metrics.json."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = ROOT / "results" / "metrics.json"


# A number (int or 1+ decimals), optional whitespace, then the unit.
# The lookahead rejects things like "10 mins", "3 kmh", "5 minutes" and
# "0.5 min_per" while still matching "44%", "86.2 min", "171.5 km".
NUMBER_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(%|min|km)(?![A-Za-z0-9_])")

ALGOS = ("Greedy", "SA", "GA", "Hybrid")
# Metrics a percent-change claim may be derived from (same benchmark, two algos).
PCT_METRICS = (
    "makespan_min",
    "total_distance_km",
    "sim_makespan_min",
    "sim_reopt_makespan_min",
)
SAVING_KEYS = ("expanded_avg", "ms_avg")


def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def extract_numbers(text: str) -> list:
    """All (value, unit) pairs where a number is followed by %, min or km."""
    return [(float(m.group(1)), m.group(2)) for m in NUMBER_RE.finditer(text)]


def collect_raw_values(obj) -> set:
    """Every numeric leaf of metrics.json, rounded to 1 decimal."""
    raw = set()
    if isinstance(obj, bool):
        return raw
    if isinstance(obj, (int, float)):
        raw.add(round(float(obj), 1))
    elif isinstance(obj, dict):
        for value in obj.values():
            raw |= collect_raw_values(value)
    elif isinstance(obj, list):
        for value in obj:
            raw |= collect_raw_values(value)
    return raw


def collect_percent_values(metrics: dict) -> set:
    """Integer percent changes between two algorithms on the same benchmark
    (both directions), plus A*/Dijkstra savings (integer and 1 decimal)."""
    percents = set()
    for runs in metrics.get("benchmarks", {}).values():
        for metric in PCT_METRICS:
            values = {a: runs[a][metric] for a in ALGOS}
            for a in ALGOS:
                for b in ALGOS:
                    if a == b or values[b] == 0:
                        continue
                    change = abs(values[a] - values[b]) / values[b] * 100
                    percents.add(round(change))
                    reverse = abs(values[a] - values[b]) / values[a] * 100
                    percents.add(round(reverse))
    for stats in metrics.get("astar_vs_dijkstra", {}).values():
        for key in SAVING_KEYS:
            dijkstra = stats["dijkstra_" + key]
            astar = stats["astar_" + key]
            if dijkstra == 0:
                continue
            saving = (1 - astar / dijkstra) * 100
            percents.add(round(saving))
            percents.add(round(saving, 1))
    return percents
