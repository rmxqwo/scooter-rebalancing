import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/contrib_report.py"
SPEC = importlib.util.spec_from_file_location("contrib_report", SCRIPT)
report = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(report)


def git(repo, *args, author="Lead"):
    return subprocess.run(
        ["git", "-C", str(repo), "-c", f"user.name={author}",
         "-c", f"user.email={author.lower()}@example.test", *args],
        check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


@pytest.fixture
def history(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    done = repo / "agent/tasks/done"
    done.mkdir(parents=True)
    (done / "001-x.md").write_text("---\ntitle: Role 2: First feature\n---\n", encoding="utf-8")
    (done / "002-y.md").write_text("---\ntitle: Bonus: Second feature\n---\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    git(repo, "switch", "-c", "task/001-x")
    (repo / "feature.py").write_text("one\ntwo\n", encoding="utf-8")
    generated = repo / "benchmarks/variants"
    generated.mkdir(parents=True)
    (generated / "generated.json").write_text("{\n  \"generated\": true\n}\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "first feature", author="Alice")
    (repo / "feature.py").write_text("one\ntwo\nthree\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "coauthored extension", author="Bob")
    (done / "001-x.md").write_text("---\ntitle: Role 2: First feature\n---\nqueue update\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "done 001-x", author="QueueBot")
    git(repo, "switch", "main")
    git(repo, "merge", "--no-ff", "task/001-x", "-m", "merge task/001-x")
    git(repo, "switch", "-c", "task/002-y")
    (repo / "other.py").write_text("four\nfive\n", encoding="utf-8")
    (repo / "feature.py").write_text("one\ntwo\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "second feature", author="Bob")
    git(repo, "switch", "main")
    git(repo, "merge", "--no-ff", "task/002-y", "-m", "merge task/002-y")
    merge = git(repo, "rev-parse", "HEAD")
    git(repo, "revert", "-m", "1", "--no-commit", merge)
    git(repo, "commit", "-m", "revert merge task/002-y: failed review")
    git(repo, "rm", "agent/tasks/done/002-y.md")
    git(repo, "commit", "-m", "clean old queue metadata")
    return repo


def test_collect_attributes_content_and_flags_reverted_merge(history):
    first, second = report.collect(history)
    assert first["task_id"] == "001-x"
    assert first["title"] == "Role 2: First feature"
    assert first["role"] == "Role 2"
    assert first["authors"] == ["Alice", "Bob"]
    assert first["commits"] == 2
    assert (first["insertions"], first["deletions"]) == (3, 0)
    assert first["reverted"] is False
    assert second["task_id"] == "002-y"
    assert second["title"] == "Bonus: Second feature"
    assert second["role"] == "Bonus"
    assert second["authors"] == ["Bob"]
    assert second["commits"] == 1
    assert (second["insertions"], second["deletions"]) == (2, 1)
    assert second["reverted"] is True


def test_summary_does_not_double_credit_coauthors_and_cli_writes_tables(history, tmp_path):
    rows = report.collect(history)
    summary = report.summarize(rows)
    assert summary["authors"]["Alice"]["lines_added"] == 2
    bob = summary["authors"]["Bob"]
    assert bob["lines_added"] == 3
    assert bob["lines_deleted"] == 1
    assert bob["tasks"] == ["001-x", "002-y"]
    assert bob["reverted_tasks"] == ["002-y"]
    assert summary["roles"]["Role 2"] == ["Alice", "Bob"]
    assert "QueueBot" not in summary["authors"]
    out = tmp_path / "nested/contributions.md"
    subprocess.run([sys.executable, str(SCRIPT), "--repo", str(history), "--out", str(out)],
                   check=True, capture_output=True)
    markdown = out.read_text(encoding="utf-8")
    assert "## Per author" in markdown and "## Per task" in markdown
    assert "mapped to real team members" in markdown
    assert "002-y" in markdown and "yes" in markdown


def test_empty_repository_and_summary(tmp_path):
    git(tmp_path, "init", "-b", "main")
    assert report.collect(tmp_path) == []
    assert report.summarize([]) == {"authors": {}, "roles": {}}
    assert "## Per task" in report.to_markdown(report.summarize([]), [])


def test_collect_real_repository_finds_merged_tasks():
    rows = report.collect(ROOT)
    assert len(rows) >= 10
    assert all(row["task_id"] and row["title"] for row in rows)
    summary = report.summarize(rows)
    assert sum(a["lines_added"] for a in summary["authors"].values()) == sum(
        row["insertions"] for row in rows)
