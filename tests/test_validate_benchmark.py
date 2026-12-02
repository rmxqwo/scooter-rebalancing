import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_benchmark.py"
SPEC = importlib.util.spec_from_file_location("validate_benchmark", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


@pytest.mark.parametrize("name", ["easy", "medium", "hard"])
def test_shared_benchmark_is_valid(name):
    data = json.loads((ROOT / "benchmarks" / f"{name}.json").read_text())
    assert validator.check_benchmark(data) == []


@pytest.mark.parametrize(
    ("corrupt", "message"),
    [
        (lambda data: data.pop("traffic"), "missing field: traffic"),
        (lambda data: data["zones"][0].update(scooters=999), "sum of scooters"),
        (lambda data: data["edges"][0].update(u=-1), "unknown endpoint"),
        (lambda data: data["edges"].clear(), "disconnected"),
        (lambda data: data["events"].append({"u": -1, "v": 0, "time_min": 0,
                                            "type": "block_edge"}), "unknown edge"),
        (lambda data: data["events"].extend({"u": edge["u"], "v": edge["v"],
                                            "time_min": 0, "type": "block_edge"}
                                           for edge in data["edges"]),
         "disconnected with event roads blocked"),
    ],
)
def test_corrupt_benchmark_reports_errors(corrupt, message):
    data = json.loads((ROOT / "benchmarks" / "easy.json").read_text())
    corrupt(data)
    assert any(message in error for error in validator.check_benchmark(data))


def test_cli_checks_every_file_and_fails_if_any_are_invalid(tmp_path):
    valid = ROOT / "benchmarks" / "easy.json"
    invalid = tmp_path / "broken.json"
    invalid.write_text("{}")
    result = subprocess.run([sys.executable, str(SCRIPT), str(valid)],
                            capture_output=True, text=True)
    assert result.returncode == 0
    assert f"OK {valid}" in result.stdout
    result = subprocess.run([sys.executable, str(SCRIPT), str(invalid), str(valid)],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert "missing field" in result.stdout
    assert f"OK {valid}" in result.stdout
