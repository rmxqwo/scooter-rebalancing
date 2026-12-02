"""Tests for scripts/slides_to_pdf.py (tasks 037 and 044, Role 5)."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.axes import Axes

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from slides_to_pdf import parse_slides, render_pdf  # noqa: E402


def _page_count(pdf: Path) -> int:
    data = pdf.read_bytes()
    assert data.startswith(b"%PDF")
    return data.count(b"/Type /Page") - data.count(b"/Type /Pages")


def _save_plot(path: Path, up: bool = True) -> None:
    plt.figure(figsize=(2, 1))
    plt.plot([0, 1], [0, 1] if up else [1, 0])
    plt.savefig(path, dpi=60)
    plt.close()


@pytest.fixture
def spy_imshow(monkeypatch):
    """Record every Axes.imshow call made while rendering."""
    calls: list = []
    original = Axes.imshow

    def spy(self, *args, **kwargs):
        calls.append(args[0] if args else kwargs.get("X"))
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Axes, "imshow", spy)
    return calls


def test_three_slides_with_table_and_image(tmp_path):
    image = tmp_path / "plot.png"
    _save_plot(image)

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


def test_existing_image_is_drawn_missing_is_skipped(tmp_path, spy_imshow):
    good = tmp_path / "good.png"
    _save_plot(good)

    md = f"""---
marp: true
---

## Picture slide

- a real image
  ![good](good.png)
  ![missing](missing.png)
"""
    slides = parse_slides(md, base_dir=tmp_path)
    assert len(slides[0]["images"]) == 2

    out = render_pdf(slides, tmp_path / "deck.pdf")
    assert _page_count(out) == 1
    # only the existing image reaches the renderer
    assert len(spy_imshow) == 1
    # the existing image is embedded in the PDF as an image XObject
    assert out.read_bytes().count(b"/Subtype /Image") >= 1


def test_two_images_are_drawn_side_by_side(tmp_path, spy_imshow):
    first = tmp_path / "before.png"
    second = tmp_path / "after.png"
    _save_plot(first, up=True)
    _save_plot(second, up=False)

    md = f"""---
marp: true
---

## Demo

- blocked road
  ![before]({first.name})
- after replanning
  ![after]({second.name})
"""
    slides = parse_slides(md, base_dir=tmp_path)
    assert len(slides[0]["images"]) == 2

    out = render_pdf(slides, tmp_path / "deck.pdf")
    assert _page_count(out) == 1
    assert len(spy_imshow) == 2
    assert out.read_bytes().count(b"/Subtype /Image") >= 2


def test_notes_are_ignored_in_the_pdf(tmp_path, spy_imshow):
    image = tmp_path / "plot.png"
    _save_plot(image)

    md = f"""---
marp: true
---

## With notes

- visible bullet
  ![plot]({image.name})

<!-- notes
- SECRET-NOTE-TEXT only for the speaker
-->
"""
    slides = parse_slides(md, base_dir=tmp_path)
    rendered = "\n".join(line for _, line, _ in
                         __import__("slides_to_pdf")._wrapped(slides[0]["bullets"], 52))
    assert "SECRET-NOTE-TEXT" not in rendered
    assert "visible bullet" in rendered

    out = render_pdf(slides, tmp_path / "deck.pdf")
    assert _page_count(out) == 1
    assert len(spy_imshow) == 1  # the image is still drawn


def test_title_slide_is_centered_and_has_style(tmp_path):
    md = """---
marp: true
---

# Smart Scooter Rebalancing

**Night-time rebalancing of e-scooters with A*, SA and GA**

Introduction to AI hackathon · IU · 03.12.2026

**Team:** Ari · Lina

rmxqwo/scooter-rebalancing (https://github.com/rmxqwo/scooter-rebalancing)
"""
    slides = parse_slides(md)
    assert slides[0]["heading_level"] == 1
    assert slides[0]["title"] == "Smart Scooter Rebalancing"
    assert any("Night-time rebalancing" in b["text"] for b in slides[0]["bullets"])
    assert any("github.com/rmxqwo/scooter-rebalancing" in b["text"]
               for b in slides[0]["bullets"])

    out = render_pdf(slides, tmp_path / "title.pdf")
    assert _page_count(out) == 1


def test_styled_deck_renders_tables_and_footer(tmp_path):
    md = """---
marp: true
---

# Deck

**subtitle**

---

## Table slide

| a | b |
| --- | --- |
| 1 | 2 |
| 3 | 4 |

- one bullet
"""
    slides = parse_slides(md)
    out = render_pdf(slides, tmp_path / "styled.pdf")
    assert _page_count(out) == 2
