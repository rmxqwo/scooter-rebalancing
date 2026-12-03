"""Check that quantitative claims in the "Draft: Pros & Cons" and
"Draft: Future Work" sections of docs/presentation_outline.md are backed by
numbers from results/metrics.json.

Every number followed by ``%``, ``min`` or ``km`` inside those two sections must be
either a raw metric from metrics.json rounded to 1 decimal, or a percent change
between two algorithms on the same benchmark rounded to an integer, or an
A*/Dijkstra saving. Also checks the minimum bullet counts and absence of TODOs.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTLINE_PATH = ROOT / "docs" / "presentation_outline.md"
METRICS_PATH = ROOT / "results" / "metrics.json"

PROS_HEADING = "## Draft: Pros & Cons"
FUTURE_HEADING = "## Draft: Future Work"
CONS_MARKER = "**Cons**"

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


def load_outline() -> str:
    return OUTLINE_PATH.read_text(encoding="utf-8")


def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def split_sections(text: str) -> dict:
    """Return {'pros_cons': ..., 'future': ...} for the two draft sections."""
    pros_start = text.index(PROS_HEADING) + len(PROS_HEADING)
    future_start = text.index(FUTURE_HEADING) + len(FUTURE_HEADING)
    return {
        "pros_cons": text[pros_start:future_start],
        "future": text[future_start:],
    }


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


def bullets(section: str, marker: str = None) -> list:
    """Lines starting with '* ' (bullets), optionally only after `marker`."""
    if marker is not None:
        idx = section.index(marker)
        section = section[idx + len(marker):]
    return [line for line in section.splitlines() if line.lstrip().startswith("* ")]


def test_sections_present():
    text = load_outline()
    assert PROS_HEADING in text
    assert FUTURE_HEADING in text


def test_every_number_is_backed_by_metrics():
    metrics = load_metrics()
    raw = collect_raw_values(metrics)
    percents = collect_percent_values(metrics)
    sections = split_sections(load_outline())
    checked = 0
    for section in sections.values():
        for value, unit in extract_numbers(section):
            if unit == "%":
                assert int(value) in percents, (
                    f"{value:g}% is not a percent change / A*-saving from metrics.json"
                )
            else:
                assert round(value, 1) in raw, (
                    f"{value:g} {unit} is not a metric (rounded to 1 decimal) "
                    f"from metrics.json"
                )
            checked += 1
    # The sections must actually contain quantitative claims to check.
    assert checked >= 10, f"only {checked} numbers parsed from the two sections"


def test_bullet_counts():
    sections = split_sections(load_outline())
    pros_section, cons_part = sections["pros_cons"], sections["pros_cons"]
    pros = bullets(pros_section.split(CONS_MARKER)[0])
    cons = bullets(cons_part, CONS_MARKER)
    future = bullets(sections["future"])
    assert len(pros) >= 3, f"only {len(pros)} Pros bullets"
    assert len(cons) >= 3, f"only {len(cons)} Cons bullets"
    assert len(future) >= 5, f"only {len(future)} Future Work bullets"


def test_no_todo():
    sections = split_sections(load_outline())
    for name, section in sections.items():
        assert "TODO" not in section.upper(), f"TODO left in {name}"


def test_extractor_edge_cases():
    assert extract_numbers("86.2 min") == [(86.2, "min")]
    assert extract_numbers("44%") == [(44.0, "%")]
    assert extract_numbers("171.5 km") == [(171.5, "km")]
    # Units glued to other words are not quantitative claims.
    assert extract_numbers("10 mins, 3 kmh, 5 minutes") == []
    assert extract_numbers("no units here: 4 replans, 0 reorders, 200 pairs") == []
    assert extract_numbers("") == []
