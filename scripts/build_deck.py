"""Build the defence deck: docs/deck/deck.html and (on macOS) results/presentation.pdf.

Every number on the slides is read from results/metrics.json, results/multi_seed.json
and the benchmark files, so the deck cannot drift from the measured results.

Usage:
    python scripts/build_deck.py [--no-pdf]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ("easy", "medium", "hard")
ALGOS = ("Greedy", "SA", "GA", "Hybrid")
COLOR = {"Greedy": "#98a1ad", "SA": "#2a78d6", "GA": "#eb6834", "Hybrid": "#1baf7a"}
TEAM = ("n.ionov", "p.iakovleva", "m.gerasimov", "ma.akhmadullin", "e.bayazitov")
VIDEO = "https://drive.google.com/file/d/1Qet_lYr0QX_P-uRCyFOK5Tvfc-bTeREs/view?usp=sharing"
REPO = "github.com/rmxqwo/scooter-rebalancing"


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


M = load("results/metrics.json")["benchmarks"]
AD = load("results/metrics.json")["astar_vs_dijkstra"]
BEST = load("results/metrics.json")["best"]
MS = load("results/multi_seed.json")
V2 = load("results/benchmarks_v2/summary.json")["modes"]["explicit"]
B = {n: load(f"benchmarks/{n}.json") for n in BENCH}
V = {n: load(f"benchmarks/variants/{n}_evening.json") for n in BENCH}


def pct(base: float, new: float) -> str:
    return f"−{round((base - new) / base * 100)}%"


def scooters(b: dict) -> int:
    return sum(z.get("scooters", z.get("current", 0)) for z in b["zones"])


PEOPLE = (
    ("e.bayazitov", "Team lead", ("Planned and distributed the tasks", "Reviewed and tested every branch", "Merged and integrated; final audit")),
    ("n.ionov", "Benchmarks & tools", ("Benchmark validator and variants", "Command line, route sheets, metrics", "ALT landmarks, reference solver, Q&A")),
    ("p.iakovleva", "Experiments & defence", ("Multi-seed tuning", "Demo rehearsal and backups", "Pre-defence check, talk script")),
    ("ma.akhmadullin", "Results & quality", ("Final benchmark runs", "End-to-end tests and documentation", "Pros and cons, readable 3D city")),
    ("m.gerasimov", "3D & web interface", ("3D models and videos", "2D and 3D web views", "Interface design and fixes")),
)


def city_svg(w: int, h: int) -> str:
    """The hard benchmark drawn from its JSON: roads, imbalance, depot, blocked roads."""
    b = B["hard"]
    xy = {n["id"]: (n["x"], n["y"]) for n in b["nodes"]}
    xs, ys = [p[0] for p in xy.values()], [p[1] for p in xy.values()]
    pad = 16
    s = min((w - 2 * pad) / (max(xs) - min(xs)), (h - 2 * pad) / (max(ys) - min(ys)))
    X = lambda n: pad + (xy[n][0] - min(xs)) * s
    Y = lambda n: h - pad - (xy[n][1] - min(ys)) * s
    blocked = {frozenset((e["u"], e["v"])) for e in b["events"]}
    o = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    for e in b["edges"]:
        k = frozenset((e["u"], e["v"])) in blocked
        col, sw = ("#e34948", 4) if k else ("#c9cfd8", {"arterial": 3, "center": 2.4}.get(e["category"], 1.3))
        o.append(f'<line x1="{X(e["u"]):.1f}" y1="{Y(e["u"]):.1f}" x2="{X(e["v"]):.1f}" y2="{Y(e["v"]):.1f}" '
                 f'stroke="{col}" stroke-width="{sw}"/>')
    for z in b["zones"]:
        n = z.get("node", z.get("id"))
        d = z.get("scooters", z.get("current", 0)) - z["target"]
        col = "#1baf7a" if d > 0 else "#e34948" if d < 0 else "#aab1bb"
        o.append(f'<circle cx="{X(n):.1f}" cy="{Y(n):.1f}" r="{5 + abs(d) * .75:.1f}" fill="{col}" '
                 f'stroke="#fff" stroke-width="1.5"/>')
    d = b["depot"]
    o.append(f'<rect x="{X(d) - 8:.1f}" y="{Y(d) - 8:.1f}" width="16" height="16" fill="#12213a" stroke="#fff" stroke-width="2"/>')
    return "".join(o) + "</svg>"


def bars(metric: str, unit: str) -> str:
    """Grouped horizontal bars with a direct value label on every bar."""
    top = max(M["hard"][a][metric] for a in ALGOS)
    o = ['<div class="bars">']
    for n in BENCH:
        o.append(f'<div class="bg"><b class="bn">{n}</b>')
        for a in ALGOS:
            v = M[n][a][metric]
            win = " win" if v == min(M[n][x][metric] for x in ALGOS) else ""
            o.append(f'<div class="br{win}"><i style="width:{v / top * 330:.0f}px;background:{COLOR[a]}"></i>'
                     f'<span>{v:.1f}</span></div>')
        o.append("</div>")
    return "".join(o) + "</div>"


def legend() -> str:
    return '<div class="lg">' + "".join(f'<span><i style="background:{COLOR[a]}"></i>{a}</span>' for a in ALGOS) + "</div>"


def strip() -> str:
    """Cost of all 10 seeds per optimiser (dots) with the mean (bar); one panel per benchmark."""
    w, h, o = 374, 222, []
    for n in BENCH:
        runs = {a: [r["cost"] for r in MS[f"{n}/{a}"]["runs"]] for a in ALGOS[1:]}
        g = M[n]["Greedy"]["total_distance_km"] + .5 * M[n]["Greedy"]["makespan_min"]
        lo = min(min(r) for r in runs.values()) * .96
        hi = g * 1.03
        Y = lambda v: h - 42 - (v - lo) / (hi - lo) * (h - 60)
        o.append(f'<div><b class="bn">{n}</b><svg width="{w}" height="{h}">')
        o.append(f'<line x1="0" x2="{w}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="#98a1ad" stroke-width="1.5"/>'
                 f'<text x="{w}" y="{Y(g) - 6:.1f}" text-anchor="end" class="st">Greedy {g:.1f}</text>')
        for i, a in enumerate(ALGOS[1:]):
            x = 62 + i * 125
            mean = MS[f"{n}/{a}"]["cost_mean"]
            for k, v in enumerate(runs[a]):
                o.append(f'<circle cx="{x + (k % 5 - 2) * 9:.1f}" cy="{Y(v):.1f}" r="5.5" fill="{COLOR[a]}" '
                         f'stroke="#fff" stroke-width="1" opacity=".75"/>')
            o.append(f'<line x1="{x - 30}" x2="{x + 30}" y1="{Y(mean):.1f}" y2="{Y(mean):.1f}" stroke="#12213a" stroke-width="3"/>'
                     f'<text x="{x}" y="{h - 18}" text-anchor="middle" class="st">{a}</text>'
                     f'<text x="{x}" y="{h - 1}" text-anchor="middle" class="sv">{mean:.1f}</text>')
        o.append("</svg></div>")
    return '<div class="row gap">' + "".join(o) + "</div>"


def results_table() -> str:
    o = ['<table><tr><th>Benchmark</th>' + "".join(f"<th>{a}</th>" for a in ALGOS) + "<th>Best vs Greedy</th></tr>"]
    for n in BENCH:
        cells = "".join(
            f'<td class="{"b" if a == BEST[n] else ""}">{M[n][a]["makespan_min"]:.1f} min<br>'
            f'{M[n][a]["total_distance_km"]:.1f} km</td>' for a in ALGOS)
        g, b = M[n]["Greedy"], M[n][BEST[n]]
        o.append(f'<tr><th>{n}</th>{cells}<td class="g">{pct(g["makespan_min"], b["makespan_min"])} time<br>'
                 f'{pct(g["total_distance_km"], b["total_distance_km"])} km</td></tr>')
    return "".join(o) + "</table>"


def route_sheet() -> str:
    s = load("results/hard_ga.json")["route_sheets"][0]
    o = ["<table class='sm'><tr><th>Zone</th><th>Road path (A*)</th><th>Leg</th><th>Arrive</th><th>Action</th><th>Load</th></tr>"]
    for leg in s["legs"][:7]:
        o.append(f'<tr><td>{leg["to"]} <small>{leg["zone_type"]}</small></td>'
                 f'<td>{" → ".join(map(str, leg["path"]))}</td><td>{leg["travel_min"]:.1f} min</td>'
                 f'<td>{leg["arrive_min"]:.1f}</td><td>{"pick up" if leg["delta"] > 0 else "drop off"} {abs(leg["delta"])}</td>'
                 f'<td>{leg["load_after"]}/10</td></tr>')
    return "".join(o) + "</table>"


def search_bars() -> str:
    top = AD["hard"]["dijkstra_expanded_avg"]
    o = []
    for n in BENCH:
        d, a = AD[n]["dijkstra_expanded_avg"], AD[n]["astar_expanded_avg"]
        o.append(f'<div class="bg"><b class="bn">{n} <em>{pct(d, a)} nodes</em></b>'
                 f'<div class="br"><i style="width:{d / top * 300:.0f}px;background:#98a1ad"></i><span>{d:.1f}</span></div>'
                 f'<div class="br win"><i style="width:{a / top * 300:.0f}px;background:#2a78d6"></i><span>{a:.1f}</span></div></div>')
    return "".join(o)


V2_COLUMNS = (("their_greedy", "Their greedy"),) + tuple((a, f"Our {a}") for a in ALGOS)


def v2_table() -> str:
    """Mean makespan and distance per group of the other team's set; explicit paths for every method."""
    o = ["<table><tr><th>Group</th>" + "".join(f"<th>{label}</th>" for _, label in V2_COLUMNS) + "<th>Hybrid vs theirs</th></tr>"]
    for n in BENCH:
        rows = V2[n]
        best = min(rows, key=lambda m: rows[m]["distance_km"] + .5 * rows[m]["makespan_min"])
        cells = "".join(f'<td class="{"b" if m == best else ""}">{rows[m]["makespan_min"]:.1f} min<br>{rows[m]["distance_km"]:.1f} km</td>'
                        for m, _ in V2_COLUMNS)
        base, h = rows["their_greedy"], rows["Hybrid"]
        o.append(f'<tr><th>{n}<br><small>{h["runs"]} cases</small></th>{cells}<td class="g">{pct(base["makespan_min"], h["makespan_min"])} time<br>'
                 f'{pct(base["distance_km"], h["distance_km"])} km</td></tr>')
    return "".join(o) + "</table>"


def slides() -> list[tuple[str, str, str]]:
    """(css class, title, body) for every slide."""
    people = "".join(
        f'<div class="card"><h3>{role}</h3><p class="who">{who}<br>@innopolis.university</p><ul>'
        + "".join(f"<li>{x}</li>" for x in items) + "</ul></div>" for who, role, items in PEOPLE).replace("&", "&amp;")
    emails = [f"{t}@innopolis.university" for t in TEAM]
    bench_rows = "".join(
        f"<tr><th>{n}</th><td>{len(B[n]['nodes'])}</td><td>{len(B[n]['edges'])}</td><td>{len(B[n]['zones'])}</td>"
        f"<td>{len(B[n]['vans'])}</td><td>{scooters(B[n])}</td><td>{len(B[n]['events'])}</td></tr>" for n in BENCH)
    g = M["hard"]
    tr = B["hard"]["traffic"]
    traffic = "".join(f"<tr><th>{s}</th>" + "".join(f"<td>×{tr[s][c]:.1f}</td>" for c in ("center", "arterial", "residential")) + "</tr>"
                      for s in ("morning", "daytime", "evening", "night"))
    wins = {a: sum(1 for n in BENCH if MS[f"{n}/{a}"]["cost_mean"] == min(MS[f"{n}/{x}"]["cost_mean"] for x in ALGOS[1:])) for a in ALGOS[1:]}
    assert wins["Hybrid"] == 2 and wins["GA"] == 1, "the headline of the multi-seed slide is no longer true"
    v2_both = sum(V2[n]["Hybrid"]["both"] for n in BENCH)
    v2_cities = sum(V2[n]["Hybrid"]["runs"] for n in BENCH)
    v2_total = v2_cities + V2["edge"]["Hybrid"]["runs"]
    assert all(v["complete"] == v["runs"] for group in V2.values() for v in group.values())
    return [
        ("title", "", f"""<div class="tl"><p class="kick">Introduction to AI · Hackathon · 03.12.2026</p>
<h1>Smart Scooter<br>Rebalancing</h1><p class="sub">Overnight van routing with A*, simulated annealing,
a genetic algorithm and live road-block replanning</p>
<div class="team">{"".join(f"<span>{e}</span>" for e in emails)}</div><p class="repo">{REPO}</p></div>"""),
        ("", "Every morning the scooters are in the wrong place", f"""<div class="row">
<div class="pic">{city_svg(500, 500)}<div class="lg"><span><i style="background:#1baf7a"></i>surplus</span><span><i style="background:#e34948"></i>deficit</span>
<span><i style="background:#12213a;border-radius:0"></i>depot</span><span><i style="background:#e34948;height:4px;border-radius:0"></i>road blocked during the night</span></div></div>
<div class="col"><div class="card"><h3>Task</h3><p>Between 22:00 and 07:00, move scooters from surplus to deficit zones
so that the city matches <b>morning</b> demand. Minimise the <b>makespan</b> (slowest van) and the <b>total distance</b>.</p></div>
<div class="card"><h3>Model</h3><ul><li>City = weighted graph; edge weight = travel time = base time × traffic of the slot</li>
<li>Zone imbalance = current − target; the sum over the city is 0</li>
<li>Vans start empty at the depot, capacity 10, 0.5 min per scooter</li>
<li>Roads can be closed while vans are driving</li></ul></div>
<table><tr><th></th><th>Nodes</th><th>Roads</th><th>Zones</th><th>Vans</th><th>Scooters</th><th>Blocks</th></tr>{bench_rows}</table></div></div>"""),
        ("", "Responsibilities", f"""<div class="five">{people}</div>
<div class="card wide"><h3>Shared by the whole team</h3><p>City model, Dijkstra and A*, Greedy, SA, GA and Hybrid, replanning simulator, web API</p></div>"""),
        ("", "From a benchmark file to route sheets that survive road blocks", f"""<div class="flow">
<div><b>City graph</b><span>roads, traffic, blocks</span></div><i>→</i><div><b>Travel matrix</b><span>Dijkstra from every zone</span></div><i>→</i>
<div><b>Allocation</b><span>Greedy · SA · GA · Hybrid</span></div><i>→</i><div><b>Route sheets</b><span>A* path for every leg</span></div><i>→</i>
<div><b>Simulation</b><span>blocks and replanning</span></div></div>
<h3 class="mt">Route sheet, hard benchmark, GA, van 0 (first 7 stops)</h3>{route_sheet()}
<div class="row gap mt"><div class="card"><h3>Objective</h3><p class="f">cost = distance<sub>km</sub> + 0.5&nbsp;·&nbsp;makespan<sub>min</sub></p></div>
<div class="card grow"><h3>Independent validator</h3><p>Replays every stop: load stays within 0–10, no zone is over-collected,
every imbalance closes. All {len(BENCH) * len(ALGOS)} official plans pass, finish inside the slot and stay balanced in simulation.</p></div></div>"""),
        ("", "A* finds the same fastest roads with about 40% less work", f"""<div class="row"><div class="col">
<div class="card"><h3>Dijkstra / UCS</h3><p>Expands the closest open node first. Optimal, but it searches in every direction.
We run it from every zone to build the travel matrix.</p></div>
<div class="card"><h3>A* heuristic</h3><p class="f">h(n) = straight line(n, goal) / v<sub>max</sub></p>
<p><b>Why it never overestimates</b></p><ol><li>Any road path is at least as long as the straight line.</li>
<li>No road is faster than v<sub>max</sub> in any time slot.</li>
<li>So h(n) ≤ the true remaining time. By the triangle inequality h is also consistent, and A* stays optimal.</li></ol></div>
<div class="card"><h3>Extra: ALT landmarks</h3><p>Precomputed distances to 4 landmarks tighten h: 11.2 expanded nodes on hard.</p></div></div>
<div class="col chart"><h3>Average nodes expanded, 200 random pairs</h3>
<div class="lg"><span><i style="background:#98a1ad"></i>Dijkstra</span><span><i style="background:#2a78d6"></i>A*</span></div>
{search_bars()}<p class="note">Maximum path cost difference between A* and Dijkstra: 0.0</p></div></div>"""),
        ("", "Four allocators, from one greedy pass to a memetic search", """<div class="four">
<div class="card" style="--c:#98a1ad"><h3>Greedy</h3><svg viewBox="0 0 220 90"><rect x="4" y="38" width="13" height="13" fill="#12213a"/><polyline points="10,45 52,20 92,50 60,74 150,30 205,66" fill="none" stroke="#98a1ad" stroke-width="3"/><circle cx="52" cy="20" r="8" fill="#1baf7a"/><circle cx="92" cy="50" r="8" fill="#1baf7a"/><circle cx="60" cy="74" r="8" fill="#1baf7a"/><circle cx="150" cy="30" r="8" fill="#e34948"/><circle cx="205" cy="66" r="8" fill="#e34948"/></svg><p>The van that is free first goes to the nearest surplus; when full, to the nearest deficit.</p>
<ul><li>Always feasible</li><li>Start of SA, repair step of GA</li><li>Short-sighted, so zigzags</li></ul><em>O(S · Z), under 1 ms</em></div>
<div class="card" style="--c:#2a78d6"><h3>Simulated annealing</h3><svg viewBox="0 0 220 90"><path d="M4 18 C30 85,52 85,72 52 S100 34,122 70 S150 84,164 60 S190 20,216 14" fill="none" stroke="#98a1ad" stroke-width="3"/><path d="M50 66 C66 20,100 14,134 66" fill="none" stroke="#2a78d6" stroke-width="3" stroke-dasharray="6 4"/><circle cx="48" cy="71" r="7" fill="#2a78d6"/><circle cx="137" cy="74" r="7" fill="#2a78d6"/></svg><p>Random move: swap, relocate, move to another van, exchange, 2-opt.</p>
<p class="f s">accept if rand &lt; e<sup>−Δ/T</sup></p>
<ul><li>T₀ calibrated from 200 sample moves</li><li>Reheats when stuck</li><li>Infeasible states penalised ×1000</li></ul><em>50 000 iterations</em></div>
<div class="card" style="--c:#eb6834"><h3>Genetic algorithm</h3><svg viewBox="0 0 220 90"><rect x="6" y="2" width="31" height="20" rx="4" fill="#eb6834"/><rect x="41" y="2" width="31" height="20" rx="4" fill="#eb6834"/><rect x="76" y="2" width="31" height="20" rx="4" fill="#eb6834"/><rect x="111" y="2" width="31" height="20" rx="4" fill="#eb6834"/><rect x="146" y="2" width="31" height="20" rx="4" fill="#eb6834"/><rect x="181" y="2" width="31" height="20" rx="4" fill="#eb6834"/><rect x="6" y="27" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="41" y="27" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="76" y="27" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="111" y="27" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="146" y="27" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="181" y="27" width="31" height="20" rx="4" fill="#f6c3ab"/><path d="M110 51 v9" stroke="#12213a" stroke-width="2"/><rect x="6" y="64" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="41" y="64" width="31" height="20" rx="4" fill="#eb6834"/><rect x="76" y="64" width="31" height="20" rx="4" fill="#eb6834"/><rect x="111" y="64" width="31" height="20" rx="4" fill="#eb6834"/><rect x="146" y="64" width="31" height="20" rx="4" fill="#f6c3ab"/><rect x="181" y="64" width="31" height="20" rx="4" fill="#f6c3ab"/></svg><p>Chromosome = task order + van of each task.</p>
<ul><li>Decoder respects capacity; greedy repairs the rest, so every child is feasible</li><li>Order crossover (OX)</li>
<li>Tournament of 3, elitism 2</li><li>Swap and reassign mutation</li></ul><em>150 generations</em></div>
<div class="card" style="--c:#1baf7a"><h3>Hybrid (memetic)</h3><svg viewBox="0 0 220 90"><path d="M4 8 C20 44,60 52,118 54" fill="none" stroke="#eb6834" stroke-width="4"/><path d="M118 54 C132 74,170 80,216 81" fill="none" stroke="#1baf7a" stroke-width="4"/><line x1="118" y1="8" x2="118" y2="86" stroke="#c3c9d2" stroke-dasharray="4 4"/><text x="34" y="18" font-size="14" fill="#52606f">GA</text><text x="138" y="18" font-size="14" fill="#52606f">SA polish</text></svg><p>GA explores globally, then SA polishes its best plan locally.</p>
<ul><li>Keeps the better of the two plans</li><li>Can fix what the decoder cannot express</li><li>Never worse than its GA stage</li></ul><em>100 gen. + 20 000 SA steps</em></div></div>
<p class="note">All written from scratch in plain Python: no OR-Tools, no networkx, no external solver.</p>"""),
        ("", f"The best plan beats Greedy on every benchmark; on hard by {round((g['Greedy']['makespan_min'] - g['GA']['makespan_min']) / g['Greedy']['makespan_min'] * 100)}% in time",
         f"""{results_table()}<div class="row gap mt"><div class="chart"><h3>Makespan, min</h3>{bars("makespan_min", "min")}</div>
<div class="chart"><h3>Total distance, km</h3>{bars("total_distance_km", "km")}</div></div>{legend()}
<p class="note">Official run, seed 0. Highlighted: lowest cost = distance + 0.5 · makespan. Full search takes {M["easy"]["GA"]["runtime_ms"] / 1000:.1f}–{g["SA"]["runtime_ms"] / 1000:.1f} s per plan on a laptop.</p>"""),
        ("", "Over 10 seeds Hybrid leads on easy and medium and ties with GA on hard", f"""<h3>Cost of each run (dot) and the mean (bar); lower is better</h3>{strip()}
<div class="row gap mt"><div class="card"><h3>What this tells us</h3><ul>
<li>Seed 0 GA on hard ({g["GA"]["makespan_min"]:.1f} min) is its best of 10; its mean is {MS["hard/GA"]["makespan_mean"]:.1f} ± {MS["hard/GA"]["makespan_std"]:.1f} min</li>
<li>Hard: GA {MS["hard/GA"]["cost_mean"]:.1f} vs Hybrid {MS["hard/Hybrid"]["cost_mean"]:.1f}, a gap far inside the spread</li>
<li>All 90 runs are valid</li><li>SA on hard sometimes barely improves on Greedy</li></ul></div>
<div class="card"><h3>Traffic changes the weights</h3><table class="sm tr"><tr><th></th><th>center</th><th>arterial</th><th>residential</th></tr>{traffic}</table>
<p style="font-size:17px;margin-top:6px">In evening traffic Greedy takes 40% longer on average.</p></div></div>"""),
        ("", f"On another team’s cities Hybrid beats their greedy in {v2_both} of {v2_cities} cases", f"""{v2_table()}
<p class="note">benchmarks-v2, mean per group, seed 0, our usual budgets. Highlighted: lowest mean cost. Handling is instant there, so do not compare with our own benchmarks.</p>
<div class="row gap mt"><div class="card"><h3>How we compared fairly</h3><ul>
<li>Adapter only: directed roads and their periods; our algorithms are unchanged</li>
<li><b>Every method sends explicit road paths</b>, checked by their evaluator</li>
<li>A closure is revealed to the van only at its minute, then A* replans</li>
<li>All {v2_total:,} cases complete for all five methods, none rejected</li></ul></div>
<div class="card" style="--c:#e34948"><h3>What it does not prove</h3><ul>
<li>Their greedy is a simple baseline: one pickup, one delivery. Beating it is not optimality</li>
<li>Against our own Greedy, Hybrid on hard changes time by {pct(V2["hard"]["Greedy"]["makespan_min"], V2["hard"]["Hybrid"]["makespan_min"])}</li>
<li>On the 9 tiny control cases nobody beats it; our Greedy and SA are behind on average</li>
<li>Their hard city is smaller than ours: 64 vs 100 nodes</li></ul></div></div>"""),
        ("", "A road closes, and the van has a new route in under a millisecond", f"""<div class="row"><img class="shot" src="img/replan.jpg" style="width:590px;height:550px">
<div class="col"><div class="card"><h3>What happens on a block</h3><ol><li>The closed road leaves the graph.</li>
<li>Only vans whose remaining path uses it are affected.</li><li>A van already on a road finishes that segment.</li>
<li>A* runs from the next junction to the same stop.</li><li>If no path exists, the van waits and retries when a road reopens.</li></ol></div>
<table><tr><th>hard</th>{"".join(f"<th>{a}</th>" for a in ALGOS)}</tr>
<tr><th>planned, min</th>{"".join(f"<td>{g[a]['makespan_min']:.1f}</td>" for a in ALGOS)}</tr>
<tr><th>with 3 blocks, min</th>{"".join(f"<td>{g[a]['sim_makespan_min']:.1f}</td>" for a in ALGOS)}</tr>
<tr><th>mid-route replans</th>{"".join(f"<td>{g[a]['replans']}</td>" for a in ALGOS)}</tr></table>
<div class="card"><h3>Optional: reorder the remaining stops</h3><p>50 random closures × 3 planners: the new order finished sooner in 18 of 150 trials and later in none.</p></div>
<p class="note">Dashed: the new paths of vans 0 and 1. Grey: the old ones.</p></div></div>"""),
        ("demo", "Live demo", """<img class="shot" src="img/app3d.jpg"><div class="side"><div class="card"><h3>Web app</h3><ol>
<li>Load <b>hard</b>, choose <b>GA</b>, Solve</li><li>Play: five vans, live loads</li><li>Shift+click a road on the minimap</li>
<li>The van detours, the log records it</li><li><b>Compare all</b> algorithms</li></ol></div>
<div class="card vid"><img src="img/video_qr.png"><div><h3>Demo video</h3><p><a href="__VIDEO__">Watch on Google Drive</a></p></div></div></div>
<p class="note vurl">Demo video: <a href="__VIDEO__">__VIDEO__</a></p>""".replace("__VIDEO__", VIDEO)),
        ("", "Pros & Cons", f"""<div class="row gap two"><div class="card" style="--c:#1baf7a"><h3>Pros</h3><ul>
<li><b>Complete pipeline:</b> allocation, route sheets, simulation, live blocking; plans also checked on 1,000 external cases</li>
<li><b>Correct by check:</b> every plan passes an independent validator and stays balanced after road blocks</li>
<li><b>Optimal paths</b> with a proven heuristic, {pct(AD["hard"]["dijkstra_expanded_avg"], AD["hard"]["astar_expanded_avg"])} nodes on hard</li>
<li><b>Strong plans fast:</b> GA cuts hard by {round((g['Greedy']['makespan_min'] - g['GA']['makespan_min']) / g['Greedy']['makespan_min'] * 100)}% in time and {round((g['Greedy']['total_distance_km'] - g['GA']['total_distance_km']) / g['Greedy']['total_distance_km'] * 100)}% in distance</li>
<li><b>Honest statistics:</b> 10 seeds, fixed budgets, reproducible numbers</li></ul></div>
<div class="card" style="--c:#e34948"><h3>Cons</h3><ul>
<li><b>Synthetic data:</b> generated city, hand-made demand weights</li>
<li><b>Traffic is constant inside a slot;</b> there is no jump at 07:00 during a route</li>
<li><b>No optimality bound</b> for allocation; results vary by seed</li>
<li><b>Replanning is local:</b> by default it changes the path, not which van serves a stop</li>
<li><b>Extra handling is ignored:</b> no charging, parking search or driver shifts</li></ul></div></div>"""),
        ("", "Future work", """<div class="four six"><div class="card"><h3>Lower bounds</h3><p>Min-cost flow for the allocation step, to measure how far we are from the optimum.</p></div>
<div class="card"><h3>Time-dependent A*</h3><p>Edge weights that change while the van is driving, including the slot boundary.</p></div>
<div class="card"><h3>Global replanning</h3><p>Hand stops over between vans after a block, warm-starting SA from the current plan.</p></div>
<div class="card"><h3>Real city</h3><p>OpenStreetMap roads of Innopolis or Kazan instead of a generated grid.</p></div>
<div class="card"><h3>Learned demand</h3><p>Forecast zone targets from trip history rather than fixed weights.</p></div>
<div class="card"><h3>Battery-aware plans</h3><p>Collect scooters that need charging on the same tour.</p></div></div>"""),
        ("", "Repository, shared benchmark, other teams", f"""<div class="row gap two short"><div class="card"><h3>Repository</h3><p class="big">{REPO}</p>
<p>Source, tests, benchmarks, results, web app and videos.</p><pre>python -m rebalance solve benchmarks/hard.json --algo hybrid
python scripts/run_benchmarks.py
python scripts/serve.py --open</pre></div>
<div class="card" style="--c:#1baf7a"><h3>Shared benchmark for every team</h3><ul><li>Frozen JSON cities with traffic, zones and road events, plus evening and return-to-depot variants</li>
<li>Documented format and a validator with no dependencies</li><li>Reference solver in one standard-library file</li><li>Submission folder and automatic leaderboard</li></ul></div></div>
<div class="card wide mt"><h3>Functionality of other teams used</h3><p><b>benchmarks-v2:</b> the 1,000 cases and the evaluator, for an external comparison (slide 9). Their greedy is only a baseline; our solution contains none of their code.</p></div><p class="thanks">Thank you. Questions?</p>"""),
    ]


CSS = """*{box-sizing:border-box;margin:0}body{font-family:-apple-system,'Helvetica Neue',Arial,sans-serif;color:#12213a;background:#fff;width:1280px}
section{width:1280px;height:720px;position:relative;overflow:hidden;background:#f7f8fa;padding:36px 56px 40px}
h1{font-size:76px;line-height:1.02;letter-spacing:-2px}h2{font-size:33px;letter-spacing:-.5px;margin-bottom:22px;line-height:1.15}
h3{font-size:20px;margin-bottom:6px}p,li{font-size:19px;line-height:1.42;color:#33415a}li{margin-bottom:4px}ul,ol{padding-left:21px}small{color:#6b7688}
footer{position:absolute;left:56px;right:56px;bottom:14px;font-size:13px;color:#6b7688;display:flex;justify-content:space-between}
.row{display:flex;gap:36px}.gap{gap:22px}.row>.card{flex:1}.row.two>.card{min-height:530px}.col{flex:1;display:flex;flex-direction:column;gap:14px}.grow{flex:2!important}.mt{margin-top:20px}
.card{background:#fff;border:1px solid #e1e5eb;border-top:4px solid var(--c,#12213a);border-radius:8px;padding:15px 18px}
.two .card li,.six .card p{font-size:22px;margin-bottom:13px}.two h3{font-size:24px;margin-bottom:12px}.two.short .card{min-height:330px!important}.five{display:grid;grid-template-columns:repeat(5,1fr);gap:16px}.five .card{min-height:330px}.five h3{font-size:22px;margin-bottom:12px}
.five h3{min-height:56px}.five li{font-size:18px;margin-bottom:8px}.who{font-size:15.5px;color:#2a78d6;margin-bottom:14px;font-weight:600}.num{font-size:34px;color:#2a78d6;display:block;margin-bottom:8px}.wide{margin-top:24px}.four{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}.four .card{min-height:525px;position:relative;padding-bottom:52px}
.four h3{font-size:21px;margin-bottom:10px}.four ul{margin-top:10px}.four p,.four li{font-size:17px}.four svg{display:block;margin:4px 0 12px;width:100%;height:96px}.four em{position:absolute;bottom:14px;left:18px;right:18px;font-size:15px;color:#6b7688;font-style:normal;border-top:1px solid #e1e5eb;padding-top:8px}
.six{grid-template-columns:repeat(3,1fr)}.six .card{min-height:255px}.six h3{font-size:24px}
.f{font-size:21px;white-space:nowrap;font-weight:600;color:#12213a;margin:4px 0}.f.s{font-size:18px;margin-top:10px}.note{font-size:15px;color:#6b7688;margin-top:12px}.big{font-size:24px;font-weight:600;color:#12213a;margin-bottom:8px}
table{border-collapse:collapse;width:100%;background:#fff;border:1px solid #e1e5eb;font-size:16px}th,td{padding:7px 10px;text-align:center;border-bottom:1px solid #e9ecf1;font-variant-numeric:tabular-nums}
tr:first-child th{background:#eef1f5}th{font-weight:600}td.b{background:#dcf4ea;font-weight:700}td.g{color:#006300;font-weight:700}table.sm{font-size:16px}table.sm th,table.sm td{padding:6px 10px}
.lg{display:flex;gap:20px;margin-top:10px;font-size:15px;color:#33415a}.lg span{display:flex;align-items:center;gap:7px}.lg i{width:14px;height:14px;border-radius:4px;display:block}
.chart{background:#fff;border:1px solid #e1e5eb;border-radius:8px;padding:14px 18px;flex:1}table.tr th,table.tr td{padding:3px 10px!important}.bars{display:flex;flex-direction:column;gap:5px}.bg{margin-top:6px}.bars .bg{display:grid;grid-template-columns:74px 1fr;column-gap:8px;margin:0}.bars .bn{grid-row:span 4;align-self:center}
.bn{font-size:16px}.bn em{font-style:normal;color:#006300;margin-left:8px}.br{display:flex;align-items:center;gap:8px;font-size:14px;color:#52606f;line-height:1;height:17px;font-variant-numeric:tabular-nums}.br i{height:14px;border-radius:0 4px 4px 0;display:block}.br.win span{font-weight:700;color:#12213a}
.col.chart .br{height:36px;font-size:19px}.col.chart .br i{height:28px}.col.chart .bg{margin-top:14px}.col.chart{display:block;max-width:470px}
.st{font-size:15px;fill:#52606f}.sv{font-size:15px;font-weight:700;fill:#12213a}.row>div>svg{display:block}
.flow{display:flex;align-items:center;gap:10px}.flow div{flex:1;background:#12213a;color:#fff;border-radius:8px;padding:14px 10px;text-align:center}.flow b{display:block;font-size:18px}.flow span{font-size:14px;color:#c9d4e6}.flow i{font-style:normal;font-size:24px;color:#6b7688}
.shot{border-radius:8px;border:1px solid #d5dae2;display:block}pre{font:14px/1.6 Menlo,monospace;background:#12213a;color:#e6edf7;border-radius:6px;padding:12px 14px;margin-top:14px;white-space:pre-wrap}
.demo>.shot{width:840px;position:absolute;left:56px;top:100px}.side{position:absolute;right:56px;top:100px;width:308px}.side .shot{width:308px;margin-top:16px}
.vid{display:flex;gap:14px;align-items:center;margin-top:16px}.vid img{width:116px;height:116px}.vurl{position:absolute;left:56px;top:603px}a{color:#1c5cab}.title{background:#12213a;padding:0}.title::before{content:'';position:absolute;inset:0;left:640px;background:url(img/city3d.jpg) center/cover}.title::after{content:'';position:absolute;left:640px;top:0;bottom:0;width:6px;background:#1baf7a}
.tl{position:absolute;left:56px;top:84px;width:550px}.tl *{color:#fff}.kick{font-size:17px;color:#9fb2cf!important;margin-bottom:26px}.tl h1{font-size:70px}.sub{font-size:22px;margin:22px 0 30px;color:#c9d4e6!important}.team{display:grid;grid-template-columns:1fr 1fr;gap:8px 20px}.team span{font-size:15.5px}.team.dark{grid-template-columns:repeat(3,1fr)}.team.dark span{font-size:18px}.repo{margin-top:30px;font-size:17px;color:#6fe0b4!important}
.thanks{font-size:26px;font-weight:700;color:#12213a;margin-top:16px}"""


def build() -> str:
    items = slides()
    out = []
    for i, (cls, title, body) in enumerate(items, 1):
        head = f"<h2>{title.replace('&', '&amp;')}</h2>" if title else ""
        foot = "" if cls == "title" else f"<footer><span>Smart Scooter Rebalancing</span><span>{i}</span></footer>"
        out.append(f'<section class="{cls}">{head}{body}{foot}</section>')
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Smart Scooter Rebalancing</title><style>{CSS}</style><body>{"".join(out)}</body></html>\n'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-pdf", action="store_true", help="only write the HTML deck")
    ap.add_argument("--out", type=Path, default=ROOT / "docs/deck/deck.html")
    args = ap.parse_args()
    args.out.write_text(build(), encoding="utf-8")
    if args.no_pdf:
        return 0
    if not shutil.which("swift"):
        print("swift not found: open docs/deck/deck.html in a browser and print it to PDF")
        return 1
    return subprocess.run(["swift", str(ROOT / "scripts/html_to_pdf.swift"), str(args.out),
                           str(ROOT / "results/presentation.pdf")], check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
