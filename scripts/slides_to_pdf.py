"""Build the presentation PDF from the Marp-style `docs/slides.md`.

No Node, no Marp, no new dependencies: matplotlib's PdfPages draws one 16:9 page
per slide with wrapped bullets, tables and images. Every slide gets a dark
accent bar with the title in white, a footer and a page number; the title slide
(`#` heading) is centered and big. `<!-- notes -->` speaker notes are ignored.

    python scripts/slides_to_pdf.py docs/slides.md --out results/presentation.pdf
"""
from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

SLIDE_SEPARATOR = re.compile(r"^-{3,}\s*$")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET = re.compile(r"^(\s*)[-*]\s+(.*)$")
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
TABLE_SEPARATOR = re.compile(r"^:?-{2,}:?$")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)

ACCENT = "#1F3B73"
HEADER_SHADE = "#D6E0F5"
FOOTER_TEXT = "Smart Scooter Rebalancing · IU 2026"
BAR_HEIGHT = 0.12


def _plain(text: str) -> str:
    """Drop the light markdown emphasis used on the slides."""
    text = LINK.sub(lambda m: f"{m.group(1)} ({m.group(2)})", text)
    return (text.replace("**", "").replace("`", "").strip())


def parse_slides(md: str, base_dir: str | Path | None = None) -> list[dict]:
    """Split markdown into slides: title, bullets with level, tables, image paths.

    `<!-- notes ... -->` speaker-note blocks are stripped and never rendered.
    """
    base = Path(base_dir) if base_dir is not None else Path(".")
    md = COMMENT.sub("", md)
    lines = md.splitlines()

    if lines and SLIDE_SEPARATOR.match(lines[0].strip()):
        closing = next((i for i in range(1, len(lines))
                        if SLIDE_SEPARATOR.match(lines[i].strip())), None)
        if closing is not None:
            lines = lines[closing + 1:]

    blocks: list[list[str]] = [[]]
    for line in lines:
        if SLIDE_SEPARATOR.match(line.strip()):
            blocks.append([])
        else:
            blocks[-1].append(line)

    slides: list[dict] = []
    for block in blocks:
        title = ""
        heading_level = 0
        bullets: list[dict] = []
        tables: list[list[list[str]]] = []
        images: list[str] = []
        table: list[list[str]] | None = None

        def flush_table() -> None:
            nonlocal table
            if table:
                tables.append(table)
                table = None

        for raw in block:
            line = raw.rstrip()
            stripped = line.strip()
            if not stripped:
                flush_table()
                continue
            if stripped.startswith("#"):
                match = HEADING.match(stripped)
                if match:
                    if not title:
                        title = _plain(match.group(2))
                        heading_level = len(match.group(1))
                    continue
            image = IMAGE.search(stripped)
            if image:
                path = image.group(1)
                resolved = (base / path).resolve() if not Path(path).is_absolute() else Path(path)
                images.append(str(resolved))
                continue
            if stripped.startswith("|"):
                cells = [_plain(cell) for cell in stripped.strip("|").split("|")]
                if all(TABLE_SEPARATOR.match(cell) for cell in cells):
                    continue
                if table is None:
                    table = [cells]
                else:
                    table.append(cells)
                continue
            flush_table()
            bullet = BULLET.match(line)
            if bullet:
                indent = len(bullet.group(1))
                inner = bullet.group(2).strip()
                bold = inner.startswith("**") and inner.endswith("**") and inner.count("**") == 2
                bullets.append({"text": _plain(inner), "level": indent // 2, "bold": bold})
                continue
            if bullets and line.startswith((" ", "\t")):
                bullets[-1]["text"] += " " + _plain(stripped)
                continue
            bold = stripped.startswith("**") and stripped.endswith("**") and stripped.count("**") == 2
            bullets.append({"text": _plain(stripped), "level": 0, "bold": bold})
        flush_table()

        if not title:
            title = bullets[0]["text"] if bullets else ""
        if title or bullets or tables or images:
            slides.append({"title": title, "heading_level": heading_level,
                           "bullets": bullets, "tables": tables, "images": images})
    return slides


def _wrapped(bullets: list[dict], width: int, prefix_bullets: bool = True) -> list[tuple[int, str, bool]]:
    lines: list[tuple[int, str, bool]] = []
    for bullet in bullets:
        indent = "  " * bullet["level"]
        pieces = textwrap.wrap(bullet["text"], width=width) or [""]
        for i, piece in enumerate(pieces):
            prefix = ""
            if prefix_bullets and not bullet.get("bold"):
                prefix = "• " if i == 0 else "  "
            lines.append((bullet["level"], indent + prefix + piece, bool(bullet.get("bold"))))
    return lines


def _capacity(has_table: bool, has_image: bool) -> int:
    if has_table:
        return 5
    return 18


def _load_image(path: str):
    """Return the image array, or None when the file is missing or unreadable."""
    if not Path(path).exists():
        return None
    try:
        return plt.imread(path)
    except (OSError, ValueError):
        return None


def _draw_image(fig, path: str, box: list[float]) -> None:
    """Draw an image inside `box` = [x0, y0, w, h], keeping its aspect ratio."""
    image = _load_image(path)
    if image is None:
        return
    height, width = image.shape[:2]
    x0, y0, w, h = box
    box_aspect, image_aspect = w / h, width / height
    if image_aspect > box_aspect:  # wider than the box: fit width, center vertically
        new_h = w / image_aspect
        y0 += (h - new_h) / 2
        h = new_h
    else:  # taller than the box: fit height, center horizontally
        new_w = h * image_aspect
        x0 += (w - new_w) / 2
        w = new_w
    ax = fig.add_axes([x0, y0, w, h])
    ax.axis("off")
    ax.imshow(image, aspect="auto")


def _draw_table(ax, rows: list[list[str]], with_image: bool) -> None:
    if len(rows) < 2:
        return
    bbox = [0.04, 0.12, 0.48, 0.55] if with_image else [0.05, 0.12, 0.90, 0.60]
    table = ax.table(cellText=rows[1:], colLabels=rows[0],
                     cellLoc="center", loc="center", bbox=bbox)
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    for column in range(len(rows[0])):
        cell = table[(0, column)]
        cell.set_facecolor(HEADER_SHADE)
        cell.set_text_props(fontweight="bold")


def _draw_page(fig, slide: dict, lines: list[tuple[int, str, bool]], page: int,
               continued: bool) -> None:
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    title_slide = slide.get("heading_level") == 1

    # dark accent bar with the title in white, on every slide
    ax.add_patch(Rectangle((0, 1 - BAR_HEIGHT), 1, BAR_HEIGHT, facecolor=ACCENT, edgecolor="none"))
    ax.text(0.04, 1 - BAR_HEIGHT / 2, slide["title"] + (" (cont.)" if continued else ""),
            fontsize=22 if title_slide else 18, fontweight="bold",
            color="white", va="center", ha="left")

    images = [] if continued else [path for path in slide["images"]
                                   if _load_image(path) is not None]
    has_table = bool(slide["tables"]) and not continued

    if title_slide:
        # centered, big title-slide content
        y = 0.80
        for _, line, bold in lines:
            ax.text(0.5, y, line, fontsize=17 if bold else 14, ha="center", va="top",
                    fontweight="bold" if bold else "normal", color="#222222")
            y -= 0.06
    else:
        text_right = 0.47 if images else 0.96
        y = 0.82
        for level, line, bold in lines:
            if y < 0.12:
                break
            ax.text(0.06 + 0.02 * level, y, line, va="top", ha="left",
                    fontsize=15 if bold else 14,
                    fontweight="bold" if bold else "normal")
            y -= 0.041

    if has_table:
        _draw_table(ax, slide["tables"][0], with_image=bool(images))

    if images:
        if len(images) >= 2:  # two images side by side
            top = 0.68 if has_table else 0.70
            _draw_image(fig, images[0], [0.53, 0.14, 0.21, top])
            _draw_image(fig, images[1], [0.755, 0.14, 0.21, top])
        else:
            _draw_image(fig, images[0], [0.52, 0.12, 0.44, 0.68])

    fig.text(0.04, 0.018, FOOTER_TEXT, fontsize=9, color="#555555")
    fig.text(0.965, 0.018, str(page), fontsize=9, color="#555555", ha="right")


def render_pdf(slides: list[dict], out_path: str | Path,
               size: tuple[float, float] = (13.33, 7.5)) -> Path:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    page = 0

    with PdfPages(out) as pdf:
        for slide in slides:
            has_table = bool(slide["tables"])
            width = 52 if slide["images"] else 92
            lines = _wrapped(slide["bullets"], width,
                             prefix_bullets=slide.get("heading_level") != 1)
            capacity = max(1, _capacity(has_table, bool(slide["images"])))
            chunks = [lines[i:i + capacity] for i in range(0, len(lines), capacity)] or [[]]
            for index, chunk in enumerate(chunks):
                page += 1
                fig = plt.figure(figsize=size)
                _draw_page(fig, slide, chunk, page, continued=index > 0)
                pdf.savefig(fig)
                plt.close(fig)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", help="path to docs/slides.md")
    parser.add_argument("--out", default="results/presentation.pdf")
    args = parser.parse_args()

    path = Path(args.markdown)
    slides = parse_slides(path.read_text(encoding="utf-8"), base_dir=path.parent)
    out = render_pdf(slides, args.out)
    print(f"slides: {len(slides)}")
    print(f"pdf: {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
