"""README freshness checks (task 025-readme-refresh).

Keeps README.md in sync with the repository:
  * every script in scripts/ is mentioned;
  * every backticked path that looks like `scripts/...py`, `docs/...md`
    or `benchmarks/...` actually exists;
  * the CLI commands `solve`, `check`, `simulate` are documented;
  * results numbers are pointed at results/summary.md instead of being copied.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"

BACKTICK = re.compile(r"`([^`\n]+)`")
# tokens inside backticks that must resolve to real files/directories
PATH_PATTERNS = (
    re.compile(r"^scripts/\S+\.py$"),
    re.compile(r"^docs/\S+\.md$"),
    re.compile(r"^benchmarks/"),
)
CLI_COMMANDS = ("solve", "check", "simulate")


def readme_text() -> str:
    return README.read_text(encoding="utf-8")


def referenced_paths(text: str) -> list[str]:
    """Return backticked tokens that look like repo paths."""
    paths = []
    for match in BACKTICK.finditer(text):
        token = match.group(1).strip().rstrip(".,;:")
        if any(pattern.match(token) for pattern in PATH_PATTERNS):
            paths.append(token)
    return paths


def test_all_scripts_mentioned():
    text = readme_text()
    scripts = sorted((ROOT / "scripts").glob("*.py"))
    assert scripts, "scripts/ must not be empty"
    missing = [s.name for s in scripts if s.name not in text]
    assert not missing, f"scripts not mentioned in README.md: {missing}"


def test_referenced_paths_exist():
    text = readme_text()
    missing = [p for p in referenced_paths(text) if not (ROOT / p).exists()]
    assert not missing, f"README references paths that do not exist: {missing}"


def test_cli_commands_mentioned():
    text = readme_text()
    for command in CLI_COMMANDS:
        mentioned = f"`{command}`" in text or f"rebalance {command}" in text
        assert mentioned, f"CLI command '{command}' is not documented in README.md"


def test_results_point_to_summary():
    text = readme_text()
    assert "results/summary.md" in text, "README must point to results/summary.md"
    # the numbers live in results/summary.md; README must not copy the table
    assert not re.search(r"\|\s*(easy|medium|hard)\s*\|", text), (
        "README copies the results table; link to results/summary.md instead"
    )


def test_extraction_flags_missing_path():
    # edge case: a non-existent referenced path is detected by the checker
    sample = "see `docs/definitely_missing_report.md` and real `scripts/demo.py`"
    paths = referenced_paths(sample)
    assert "docs/definitely_missing_report.md" in paths
    assert "scripts/demo.py" in paths
    assert not (ROOT / "docs/definitely_missing_report.md").exists()
    assert (ROOT / "scripts/demo.py").exists()


def test_plain_tokens_are_ignored():
    # edge case: backticked non-paths (commands, code) are not treated as files
    assert referenced_paths("`pytest -q` and `python -m rebalance`") == []
