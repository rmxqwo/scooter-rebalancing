"""CLI-level tests for blender/build_scene.py (no Blender needed)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

import build_scene  # noqa: E402


def test_imports_without_bpy():
    assert "bpy" not in sys.modules


def test_defaults():
    args = build_scene.parse_args(["--input", "a.json", "--out", "b.mp4"])
    assert (args.input, args.out) == ("a.json", "b.mp4")
    assert (args.seconds, args.fps, args.seed) == (24, 24, 0)
    assert args.preview is False and args.still is None


def test_blender_separator_is_ignored():
    argv = ["blender", "-b", "-P", "x.py", "--", "--input", "a.json", "--out", "b.mp4",
            "--preview", "--still", "s.png", "--seconds", "10"]
    args = build_scene.parse_args(argv)
    assert args.input == "a.json" and args.preview and args.still == "s.png"
    assert args.seconds == 10


def test_help_exits_zero():
    try:
        build_scene.parse_args(["--", "--help"])
    except SystemExit as exc:
        assert exc.code == 0
    else:  # pragma: no cover
        raise AssertionError("expected SystemExit")


def test_smoothing_unwraps_angle_jump():
    import math
    out = build_scene.smooth_headings([3.0, -3.0, -3.0, -3.0], rate=1.0)
    assert max(abs(a - b) for a, b in zip(out, out[1:])) < math.pi


def test_intervals():
    assert build_scene.intervals([0, 1, 1, 0, 1]) == [(1, 3), (4, 5)]
