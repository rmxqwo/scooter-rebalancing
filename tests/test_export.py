import csv
from datetime import datetime, timedelta

from rebalance.allocation import greedy_allocate
from rebalance.export import export_all, sheets_to_markdown
from rebalance.routing import route_sheets


def test_export_greedy_plan(easy, tmp_path):
    scenario, matrix = easy
    routes = greedy_allocate(scenario, matrix)
    sheets = route_sheets(scenario, routes)
    out_dir = tmp_path / "dispatch"
    export_all(scenario, routes, out_dir, "easy")

    with (out_dir / "easy_routes.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == [
            "van", "step", "from", "to", "zone_type", "action", "qty",
            "travel_min", "distance_km", "arrive_min", "depart_min", "load_after", "path",
        ]
        rows = list(reader)
    legs = [leg for sheet in sheets for leg in sheet["legs"]]
    assert len(rows) == len(legs)
    assert sum(int(row["qty"]) * {"pick": 1, "drop": -1, "return": 0}[row["action"]]
               for row in rows) == 0
    assert rows[0]["path"] == "-".join(map(str, legs[0]["path"]))

    markdown = (out_dir / "easy_routes.md").read_text(encoding="utf-8")
    first_arrival = datetime(2026, 1, 1, 22) + timedelta(minutes=legs[0]["arrive_min"])
    assert markdown.startswith("# easy\n")
    assert markdown.count("| Step |") == len(scenario.vans)
    assert f"| {first_arrival:%H:%M} |" in markdown
    assert f"finish {max(sheet['finish_min'] for sheet in sheets):.2f} min" in markdown
    assert f"distance {sum(sheet['distance_km'] for sheet in sheets):.2f} km" in markdown


def test_empty_van_keeps_table_and_return_is_exported(easy, tmp_path):
    scenario, matrix = easy
    scenario.return_to_depot = True
    routes = greedy_allocate(scenario, matrix)
    routes[-1] = []

    export_all(scenario, routes, tmp_path, "return")
    with (tmp_path / "return_routes.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[-1]["action"] == "return"
    assert rows[-1]["qty"] == "0"
    assert rows[-1]["to"] == str(scenario.depot)
    assert all(row["van"] != str(scenario.vans[-1].id) for row in rows)

    markdown = (tmp_path / "return_routes.md").read_text(encoding="utf-8")
    assert f"## Van {scenario.vans[-1].id}" in markdown
    assert "| no stops |" in markdown


def test_markdown_clock_wraps_at_midnight(easy):
    scenario, matrix = easy
    routes = greedy_allocate(scenario, matrix)
    sheets = route_sheets(scenario, routes)
    sheets[0]["legs"][0]["arrive_min"] = 121.5
    assert "| 00:01 |" in sheets_to_markdown(sheets, "Night")
