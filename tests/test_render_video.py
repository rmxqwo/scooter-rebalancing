"""Tests for scripts/render_video.py (task 011, Role 4)."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from render_video import render  # noqa: E402


def test_render_gif_with_expected_frame_count(tmp_path):
    out = tmp_path / "demo.gif"
    info = render("easy", "greedy", out=str(out), fps=4, seconds=3)

    assert out.exists(), info
    assert out.stat().st_size > 10_000
    assert info["frames"] == 12
    with Image.open(out) as image:
        assert abs(image.n_frames - 12) <= 1


def test_extra_block_triggers_a_replan(tmp_path):
    info = render("easy", "greedy", out=str(tmp_path / "blocked.gif"),
                  fps=4, seconds=4, extra_block_at=0.0)

    assert info["replans"] >= 1, info
