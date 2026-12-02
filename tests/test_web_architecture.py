"""Check that the roadmap distinguishes proposals and references real code."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "docs/web_architecture.md").read_text(encoding="utf-8")
PREFIXES = ("web/", "src/", "scripts/", "docs/", "blender/", "benchmarks/",
            "submissions/", "tests/", "results/")


def missing_repo_paths(text):
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    missing = []
    for line in text.splitlines():
        for match in re.finditer(r"`([^`\n]+)`", line):
            path = match.group(1)
            if not path.startswith(PREFIXES):
                continue
            planned = line[match.end():].lstrip().startswith("(planned)")
            if not planned and not (ROOT / path).exists():
                missing.append(path)
    return missing


def test_four_stages_and_architecture_diagram():
    assert re.findall(r"^## Stage ([1-4])\b", TEXT, flags=re.MULTILINE) == ["1", "2", "3", "4"]
    assert "```mermaid" in TEXT and "flowchart" in TEXT
    assert "proposals" in TEXT
    assert "GitHub Pages" in TEXT


def test_backticked_repo_paths_exist_or_are_explicitly_planned():
    assert missing_repo_paths(TEXT) == []
    assert missing_repo_paths("`docs/missing-roadmap-file.md`") == ["docs/missing-roadmap-file.md"]
    assert missing_repo_paths("`docs/missing-roadmap-file.md` (planned)") == []
    assert missing_repo_paths("`POST /solve` and `GET /benchmarks`") == []


def test_api_live_scaling_and_dependencies_are_concrete():
    for required in ("POST /solve", "POST /simulate", "GET /benchmarks", "WebSocket",
                     "session affinity", "dedicated process", "graph/traffic",
                     "FastAPI", "Uvicorn", "Pydantic", "Redis", "three.js"):
        assert required in TEXT
    assert "Latency budget" in TEXT
    assert "TODO" not in TEXT.upper()
