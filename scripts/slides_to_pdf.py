"""Build the presentation PDF from the Marp-style `docs/slides.md`.

No Node, no Marp, no new dependencies: matplotlib's PdfPages draws one 16:9 page
per slide with wrapped bullets, tables and images.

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

SLIDE_SEPARATOR = re.compile(r"^-{3,}\s*$")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET = re.compile(r"^(\s*)[-*]\s+(.*)$")
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
TABLE_SEPARATOR = re.compile(r"^:?-{2,}:?$")


def _plain(text: str) -> str:
    """Drop the light markdown emphasis used on the slides."""
    return (text.replace("**", "").replace("`", "").strip())


def parse_slides(md: str, base_dir: str | Path | None = None) -> list[dict]:
    """Split markdown into slides: title, bullets with level, tables, image paths."""
    base = Path(base_dir) if base_dir is not None else Path(".")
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
            slides.append({"title": title, "bullets": bullets,
                           "tables": tables, "images": images})
    return slides


def _wrapped(bullets: list[dict], width: int) -> list[tuple[int, str, bool]]:
    lines: list[tuple[int, str, bool]] = []
    for bullet in bullets:
        indent = "  " * bullet["level"]
        pieces = textwrap.wrap(bullet["text"], width=width) or [""]
        for i, piece in enumerate(pieces):
            prefix = "" if bullet.get("bold") else ("• " if i == 0 else "  ")
            lines.append((bullet["level"], indent + prefix + piece, bool(bullet.get("bold"))))
    return lines


def _capacity(has_table: bool, has_image: bool) -> int:
    if has_table:
        return 5
    return 18


def _draw_page(fig, slide: dict, lines: list[tuple[int, str, bool]], page: int,
               continued: bool) -> None:
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    title = slide["title"] + (" (cont.)" if continued else "")
    ax.text(0.05, 0.94, title, fontsize=22, fontweight="bold", va="top", ha="left")

    has_image = bool(slide["images"]) and not continued
    text_right = 0.47 if has_image else 0.95

    y = 0.85
    for level, line, bold in lines:
        ax.text(0.06 + 0.02 * level, y, line, va="top", ha="left",
                fontsize=15 if bold else 14, fontweight="bold" if bold else "normal")
        y -= 0.041

    if has_image:
        image_ax = fig.add_axes([0.52, 0.12, 0.44, 0.68])
        image_ax.axis("off")
        try:
            image_ax.imshow(plt.imread(slide["images"][0]))
        except (OSError, ValueError):
            image_ax.text(0.5, 0.5, "image not found", ha="center", va="center")

    if slide["tables"] and not continued:
        rows = slide["tables"][0]
        if len(rows) >= 2:
            ax.table(cellText=rows[1:], colLabels=rows[0],
                     cellLoc="center", loc="center",
                     bbox=[0.05, 0.12, 0.90, 0.60])
    else:
        ax.text(0.06, 0.02, "", fontsize=9)

    fig.text(0.965, 0.93, str(page), fontsize=9, ha="right")


def render_pdf(slides: list[dict], out_path: str | Path,
               size: tuple[float, float] = (13.33, 7.5)) -> Path:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    page = 0

    with PdfPages(out) as pdf:
        for slide in slides:
            has_table = bool(slide["tables"])
            width = 52 if slide["images"] else 92
            lines = _wrapped(slide["bullets"], width)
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
