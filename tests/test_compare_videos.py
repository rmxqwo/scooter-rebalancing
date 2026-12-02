"""Pure-Python parts of blender/compare_videos.py (no Blender needed)."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("compare_videos", ROOT / "blender" / "compare_videos.py")
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)


def test_imports_without_bpy():
    assert "bpy" not in sys.modules
    assert cv.ALGOS == ("Greedy", "SA", "GA", "Hybrid")


@pytest.mark.parametrize("size", [(1280, 720), (480, 270), (1921, 721)])
def test_quadrants_tile_frame_without_overlap(size):
    width, height = size
    rects = cv.quadrants(width, height)
    assert set(rects) == set(cv.ALGOS)
    covered = set()
    for x, y, w, h in rects.values():
        cells = {(i, j) for i in range(x, x + w) for j in range(y, y + h)}
        assert not covered & cells
        covered |= cells
    # odd sizes lose at most the last row/column to the integer halving
    assert len(covered) == (width // 2 * 2) * (height // 2 * 2)


def test_quadrant_order_and_offsets():
    rects = cv.quadrants()
    assert rects["Greedy"] == (0, 0, 640, 360)
    assert rects["SA"] == (640, 0, 640, 360)
    assert rects["GA"] == (0, 360, 640, 360)
    assert rects["Hybrid"] == (640, 360, 640, 360)
    assert cv.strip_offset(rects["Greedy"]) == (-320, 180)
    assert cv.strip_offset(rects["Hybrid"]) == (320, -180)


def test_separators_are_thin_and_centred():
    for _, sx, sy, ox, oy in cv.separators():
        assert (ox, oy) == (0.0, 0.0)
        assert min(sx, sy) * 720 <= 6 and max(sx, sy) == 1.0


def test_label_anchor_inside_own_quadrant():
    for rect in cv.quadrants().values():
        x, y, w, h = rect
        ax, ay = cv.label_anchor(rect)
        assert x / 1280 <= ax < (x + w) / 1280
        assert 1 - (y + h) / 720 <= ay < 1 - y / 720


def test_label_text_uses_official_numbers():
    metrics = json.loads((ROOT / "results" / "metrics.json").read_text())["benchmarks"]["hard"]
    numbers = cv.official_numbers(ROOT)
    for algo in ("Greedy", "SA", "GA"):
        text = cv.label_text(algo, numbers)
        assert text.startswith(algo + "\n")
        assert f"{metrics[algo]['makespan_min']:.1f} min" in text
        assert f"{metrics[algo]['total_distance_km']:.1f} km" in text
    meta = json.loads((ROOT / "results" / "3d" / "hard_hybrid_sim.json").read_text())["meta"]
    assert f"{meta['makespan_min']:.1f} min" in cv.label_text("Hybrid", numbers)
    assert cv.label_text("Greedy", numbers) == "Greedy\nfinal 121.6 min | 216.7 km"


def test_timeline_title_then_videos():
    assert cv.timeline(576) == (36, 37, 612)
    assert cv.timeline(0, title_seconds=0) == (0, 1, 0)


def test_parse_args_after_double_dash():
    args = cv.parse_args(["blender", "-b", "--", "--out", "x.mp4", "--crf", "high"])
    assert args.out == "x.mp4" and args.crf == "high" and not args.preview
