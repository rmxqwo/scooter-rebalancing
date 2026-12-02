import inspect
import re
from pathlib import Path

from rebalance import allocation, optimizer, pathfinding

DOC = Path(__file__).resolve().parents[1] / "docs" / "algorithms.md"


def test_public_algorithm_functions_are_documented():
    text = DOC.read_text(encoding="utf-8")
    functions = {
        name
        for module in (allocation, optimizer, pathfinding)
        for name, function in inspect.getmembers(module, inspect.isfunction)
        if not name.startswith("_") and function.__module__ == module.__name__
    }
    missing = {name for name in functions if not re.search(rf"\b{re.escape(name)}\b", text)}
    assert not missing, f"Missing API explanations: {sorted(missing)}"


def test_document_includes_recent_algorithm_changes():
    text = DOC.read_text(encoding="utf-8")
    assert all(term in text for term in ("reoptimize", "initial_temperature", "hybrid", "admissible"))
    assert not re.search(r"\bTODO\b", text)
