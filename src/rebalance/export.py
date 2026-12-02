"""Write route sheets for dispatchers as CSV and Markdown."""

from __future__ import annotations

import csv
from pathlib import Path

from .routing import route_sheets
from .scenario import Routes, Scenario

CSV_COLUMNS = (
    "van", "step", "from", "to", "zone_type", "action", "qty",
    "travel_min", "distance_km", "arrive_min", "depart_min", "load_after", "path",
)


def _action(delta: int) -> str:
    if delta > 0:
        return "pick"
    if delta < 0:
        return "drop"
    return "return"


def _path_text(path: list[int]) -> str:
    return "-".join(map(str, path))


def sheets_to_csv(sheets: list[dict], path: str | Path) -> None:
    """Write one CSV row per leg, with positive quantities and an action column."""
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for sheet in sheets:
            for step, leg in enumerate(sheet["legs"], 1):
                row = {column: leg[column] for column in CSV_COLUMNS if column in leg}
                row.update(van=sheet["van"], step=step, action=_action(leg["delta"]),
                           qty=abs(leg["delta"]), path=_path_text(leg["path"]))
                writer.writerow(row)


def _clock(arrive_min: float) -> str:
    hour, minute = divmod((22 * 60 + int(arrive_min)) % (24 * 60), 60)
    return f"{hour:02d}:{minute:02d}"


def sheets_to_markdown(sheets: list[dict], title: str) -> str:
    """Render one arrival schedule per van and summarize the entire fleet."""
    lines = [f"# {title}"]
    for sheet in sheets:
        lines.extend((
            "",
            f"## Van {sheet['van']} (start node {sheet['start_node']})",
            "",
            "| Step | From | To | Zone | Arrival | Action | Qty | Load after | Path |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ))
        for step, leg in enumerate(sheet["legs"], 1):
            delta = leg["delta"]
            lines.append(
                f"| {step} | {leg['from']} | {leg['to']} | {leg['zone_type']} | "
                f"{_clock(leg['arrive_min'])} | {_action(delta)} | {abs(delta)} | "
                f"{leg['load_after']} | {_path_text(leg['path'])} |"
            )
        if not sheet["legs"]:
            lines.append("| no stops | | | | | | | | |")
    finish = max((sheet["finish_min"] for sheet in sheets), default=0.0)
    distance = sum(sheet["distance_km"] for sheet in sheets)
    lines.extend(("", f"Total: finish {finish:.2f} min, distance {distance:.2f} km"))
    return "\n".join(lines) + "\n"


def export_all(scenario: Scenario, routes: Routes, out_dir: str | Path, name: str) -> None:
    """Create the output directory and export both views of the same routes."""
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    sheets = route_sheets(scenario, routes)
    sheets_to_csv(sheets, directory / f"{name}_routes.csv")
    markdown = sheets_to_markdown(sheets, name)
    (directory / f"{name}_routes.md").write_text(markdown, encoding="utf-8")
