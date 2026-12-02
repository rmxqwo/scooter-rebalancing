import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "compare_variants.py"
SPEC = importlib.util.spec_from_file_location("compare_variants", SCRIPT)
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)


def test_compare_easy_variants():
    benchmarks = ROOT / "benchmarks"
    rows = comparison.compare([
        benchmarks / "easy.json",
        benchmarks / "variants" / "easy_evening.json",
        benchmarks / "variants" / "easy_depot.json",
    ], fast=True)
    assert len(rows) == 12
    assert {row["algo"] for row in rows} == {"Greedy", "SA", "GA", "Hybrid"}
    assert all(row["valid"] and row["runtime_ms"] >= 0 for row in rows)
    greedy = {row["variant"]: row["makespan_min"] for row in rows if row["algo"] == "Greedy"}
    assert greedy["easy_evening"] > greedy["easy"]
    assert greedy["easy_depot"] >= greedy["easy"]


def test_main_writes_comparison_table_and_conclusions(tmp_path):
    comparison.main(out_dir=tmp_path, fast=True)
    report = (tmp_path / "variants.md").read_text(encoding="utf-8")
    assert "| Benchmark | Algorithm | Makespan (min) |" in report
    assert "| easy_evening | Greedy |" in report
    assert "| hard_depot | Hybrid |" in report
    conclusions = report.split("## Conclusions\n", 1)[1]
    assert conclusions.count("\n- ") == 3
    assert "24 of 24 variant plans pass validation" in conclusions
