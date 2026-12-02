import importlib
import re
from pathlib import Path

from test_outline_numbers import collect_percent_values, collect_raw_values, extract_numbers, load_metrics

DOC = Path(__file__).resolve().parents[1] / "docs" / "qa_prep.md"
QUESTION = re.compile(r"(?m)^\*\*Q\d+\.")
REFERENCE = re.compile(r"`([a-z_]\w*)\.([A-Za-z_]\w*)`")


def test_qa_has_each_role_and_enough_questions():
    text = DOC.read_text(encoding="utf-8")
    headings = re.findall(r"(?m)^## (.+)$", text)
    assert headings == ["Role 1", "Role 2", "Role 3", "Role 4", "Role 5", "General"]
    sections = re.split(r"(?m)^## .+$", text)[1:]
    counts = [len(QUESTION.findall(section)) for section in sections]
    assert all(4 <= count <= 6 for count in counts)
    assert sum(counts) >= 26
    assert "TODO" not in text


def test_each_answer_cites_existing_code():
    text = DOC.read_text(encoding="utf-8")
    for question in QUESTION.split(text)[1:]:
        references = REFERENCE.findall(question)
        assert references, question.splitlines()[0]
        for module, attribute in references:
            assert hasattr(importlib.import_module(f"rebalance.{module}"), attribute)


def test_metrics_claims_match_recorded_results():
    metrics = load_metrics()
    values = collect_raw_values(metrics)
    percentages = collect_percent_values(metrics)
    claims = extract_numbers(DOC.read_text(encoding="utf-8"))
    assert claims
    for value, unit in claims:
        expected = percentages if unit == "%" else values
        assert value in expected, f"No recorded or derived metric for {value:g} {unit}"
