import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/preflight.py"
SPEC = importlib.util.spec_from_file_location("preflight", SCRIPT)
preflight = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preflight)


@pytest.fixture(scope="module")
def checks():
    return preflight.run_checks(ROOT, headless=True)


def test_real_repo_passes_all_hard_headless_checks(checks):
    assert all(row["ok"] for row in checks), checks
    rows = {row["name"]: row for row in checks}
    assert set(("numpy", "matplotlib", "pygame", "pytest")) <= rows.keys()
    assert "easy, medium, hard: valid" in rows["benchmarks"]["detail"]
    assert "30 frames" in rows["headless demo"]["detail"]
    assert rows["hard GA < 5 s"]["ok"]
    assert rows["screen resolution"]["skipped"] is True
    assert all(set(("name", "ok", "detail", "fix")) <= row.keys() for row in checks)


def test_missing_benchmarks_fail_with_fix_but_missing_backup_only_warns(tmp_path):
    rows = {row["name"]: row for row in preflight.run_checks(tmp_path, headless=True)}
    assert not rows["benchmarks"]["ok"]
    assert rows["benchmarks"]["fix"]
    for name in ("backup GIF", "presentation PDF"):
        assert rows[name]["ok"]
        assert rows[name]["warning"]
        assert "WARNING" in rows[name]["detail"]
        assert rows[name]["fix"]


def test_cli_reports_every_check_and_returns_nonzero_for_hard_failure(checks, tmp_path):
    def invoke(root):
        return subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT),
                               "--headless", "--root", str(root)],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
    ready = invoke(ROOT)
    assert ready.returncode == 0, ready.stdout + ready.stderr
    assert "✅" in ready.stdout
    for row in checks:
        assert row["name"] in ready.stdout
    broken = invoke(tmp_path)
    assert broken.returncode == 1, broken.stdout + broken.stderr
    assert "❌ benchmarks" in broken.stdout
    assert "⚠ WARN backup GIF" in broken.stdout
