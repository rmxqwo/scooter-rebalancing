"""Guard the rehearsal schedule, speaker coverage and sourced measurements."""
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "docs/talk_script.md").read_text(encoding="utf-8")
HEADING = re.compile(
    r"^## Slide (?P<slide>\d+) — (?P<title>.+?) "
    r"\(Role (?P<role>[1-5]), (?P<start>\d{2}:\d{2})–(?P<end>\d{2}:\d{2})\)$",
    re.MULTILINE,
)


def seconds(value):
    minutes, remainder = map(int, value.split(":"))
    assert 0 <= remainder < 60
    return minutes * 60 + remainder


def test_slide_schedule_is_contiguous_and_fits_the_budget():
    slides = list(HEADING.finditer(TEXT))
    assert len(slides) >= 10
    assert [int(m["slide"]) for m in slides] == list(range(1, len(slides) + 1))
    assert seconds(slides[0]["start"]) == 0
    previous_end = 0
    for match in slides:
        start, end = seconds(match["start"]), seconds(match["end"])
        assert start == previous_end
        assert end > start
        previous_end = end
    assert previous_end == 9 * 60 + 30
    demos = [m for m in slides if "demo" in m["title"].lower()]
    assert len(demos) == 1
    assert seconds(demos[0]["end"]) - seconds(demos[0]["start"]) == 120
    assert {m["role"] for m in slides} == {"1", "2", "3", "4", "5"}


def test_word_budget_and_backup_owners():
    assert len(re.findall(r"\b\w+(?:[-']\w+)*\b", TEXT)) <= 1350
    assert "TODO" not in TEXT.upper()
    fallback = TEXT.split("## If something breaks", 1)[1]
    assert "results/demo.gif" in fallback
    assert "results/presentation.pdf" in fallback
    assert "Role 4" in fallback and "Role 5" in fallback
    assert "official seed-zero" in TEXT
    assert "multi-seed" in TEXT


def test_every_measured_number_is_backed_by_official_metrics():
    spec = importlib.util.spec_from_file_location(
        "talk_number_helpers", ROOT / "tests/number_helpers.py")
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    metrics = json.loads((ROOT / "results/metrics.json").read_text(encoding="utf-8"))
    raw = helpers.collect_raw_values(metrics)
    percents = helpers.collect_percent_values(metrics)
    external = json.loads(
        (ROOT / "results/benchmarks_v2/summary.json").read_text(encoding="utf-8"))
    raw |= {round(v[k], 1) for group in external["modes"]["explicit"].values()
            for v in group.values() for k in ("makespan_min", "distance_km")}
    claims = helpers.extract_numbers(TEXT)
    assert len(claims) >= 8, "Keep actual quantitative comparisons in the talk"
    for value, unit in claims:
        if unit == "%":
            assert value in percents, f"Unsupported improvement: {value}%"
        else:
            assert round(value, 1) in raw, f"Unsupported measurement: {value} {unit}"


def test_external_wins_match_the_report():
    groups = json.loads((ROOT / "results/benchmarks_v2/summary.json").read_text(
        encoding="utf-8"))["modes"]["explicit"]
    both = sum(groups[n]["Hybrid"]["both"] for n in ("easy", "medium", "hard"))
    cities = sum(groups[n]["Hybrid"]["runs"] for n in ("easy", "medium", "hard"))
    assert f"{both} of {cities} cities" in " ".join(TEXT.split())
