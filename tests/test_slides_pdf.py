"""Tests for scripts/slides_to_pdf.py (task 037, Role 5)."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from slides_to_pdf import parse_slides, render_pdf  # noqa: E402


def _page_count(pdf: Path) -> int:
    data = pdf.read_bytes()
    assert data.startswith(b"%PDF")
    return data.count(b"/Type /Page") - data.count(b"/Type /Pages")


def test_three_slides_with_table_and_image(tmp_path):
    image = tmp_path / "plot.png"
    plt.figure(figsize=(2, 1))
    plt.plot([0, 1], [0, 1])
    plt.savefig(image, dpi=60)
    plt.close()

    md = f"""---
marp: true
---

# Title slide

- first point
- second point

---

## Table slide

| a | b |
| --- | --- |
| 1 | 2 |
| 3 | 4 |

---

## Image slide

- with an image
  ![plot]({image.name})
"""
    slides = parse_slides(md, base_dir=tmp_path)
    assert len(slides) == 3
    assert slides[1]["tables"][0][0] == ["a", "b"]
    assert slides[2]["images"] == [str(image)]

    out = render_pdf(slides, tmp_path / "deck.pdf")
    assert _page_count(out) == 3


def test_real_slides_have_titles():
    path = ROOT / "docs" / "slides.md"
    slides = parse_slides(path.read_text(encoding="utf-8"), base_dir=path.parent)

    assert len(slides) >= 10
    assert all(slide["title"] for slide in slides)


def test_long_bullet_list_is_split_across_pages(tmp_path):
    bullets = "\n".join(f"- point number {i}" for i in range(40))
    md = f"---\nmarp: true\n---\n\n## Long slide\n\n{bullets}\n"
    slides = parse_slides(md)

    out = render_pdf(slides, tmp_path / "long.pdf")
    assert _page_count(out) >= 2
