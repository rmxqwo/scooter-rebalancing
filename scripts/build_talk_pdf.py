"""Printable talk script: docs/talk_script.md + slide pictures -> results/talk_script.pdf (macOS).

Usage:
    python scripts/build_talk_pdf.py
"""
from __future__ import annotations

import html
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLORS = {"1": "#2a78d6", "2": "#b4530f", "3": "#128257", "4": "#6250d6", "5": "#12213a"}
SLIDE = re.compile(r"^## Slide (\d+) — (.+?) \(Role (\d), ([\d:]+)–([\d:]+)\)\n(.*?)(?=^## )", re.M | re.S)
KEY = re.compile(r"(\d+(?:\.\d+)? (?:min|km)\b|\d+%|Shift-click|Compare all)")
CSS = """*{box-sizing:border-box;margin:0}body{width:794px;font-family:-apple-system,'Helvetica Neue',Arial,sans-serif;color:#12213a}
section{width:794px;height:1123px;position:relative;overflow:hidden;padding:44px 46px;background:#fff}
h1{font-size:36px;letter-spacing:-.8px}h2{font-size:20px;margin:26px 0 10px}p,li{font-size:15px;line-height:1.5}li{margin-bottom:5px}
.lead{color:#52606f;margin-top:8px;font-size:16px}table{border-collapse:collapse;width:100%;font-size:15px}th{text-align:left;color:#52606f;font-weight:600}
td,th{padding:7px 10px;border-bottom:1px solid #e1e5eb;font-variant-numeric:tabular-nums}td b{white-space:nowrap}
.dot{display:inline-block;width:12px;height:12px;border-radius:6px;background:var(--c);margin-right:8px}
.card{margin-bottom:26px;border-left:6px solid var(--c);padding-left:18px}
.head{display:flex;align-items:baseline;gap:12px;margin-bottom:10px}.head b{font-size:20px}.head .who{color:var(--c);font-weight:700;font-size:16px}
.head .t{margin-left:auto;font-size:16px;font-variant-numeric:tabular-nums;color:#52606f}.body{display:flex;gap:20px}.body img{width:252px;height:142px;border:1px solid #d5dae2;border-radius:6px;flex:none}
.say{font-size:16px;line-height:1.52}.say b{white-space:nowrap;background:#fff1c9;padding:0 2px;font-weight:600}.cue{font-size:14px;color:#52606f;margin-top:8px}.cue b{color:var(--c)}
footer{position:absolute;left:46px;right:46px;bottom:20px;font-size:12px;color:#6b7688;display:flex;justify-content:space-between}"""


def secs(t: str) -> int:
    m, s = t.split(":")
    return int(m) * 60 + int(s)


def inline(text: str) -> str:
    text = html.escape(" ".join(text.split()), quote=False)
    return re.sub(r"\*\*(.+?)\*\*|`(.+?)`", lambda m: f"<b>{m[1] or m[2]}</b>", text)


def build() -> str:
    md = (ROOT / "docs/talk_script.md").read_text(encoding="utf-8")
    names = dict(re.findall(r"Role (\d) ([a-z.]+[a-z])", md.split("## Slide")[0]))
    role = lambda t: re.sub(r"Role (\d)", lambda m: names[m[1]], t)
    slides = SLIDE.findall(md)
    rows, cards = [], []
    for n, title, r, a, b, text in slides:
        say = " ".join(re.findall(r"“(.*?)”", text, re.S))
        cue = re.sub(r"“.*?”", "", text, flags=re.S).strip()
        length = secs(b) - secs(a)
        rows.append(f'<tr style="--c:{COLORS[r]}"><td><b>{n}</b></td><td>{html.escape(title)}</td><td><span class="dot"></span>{names[r]}</td>'
                    f"<td>{a}–{b}</td><td>{length // 60}:{length % 60:02d}</td></tr>")
        cues = f'<p class="cue"><b>Do:</b> {inline(role(cue).replace("`docs/demo_script.md`", "the last page"))}</p>' if cue else ""
        spoken = KEY.sub(r"<b>\1</b>", inline(say))
        cards.append(f'<div class="card" style="--c:{COLORS[r]}"><div class="head"><b>{n}. {html.escape(title)}</b><span class="who">{names[r]}</span>'
                     f'<span class="t">{a}–{b}</span></div><div class="body"><img src="{n}.jpg"><div>'
                     f'<p class="say">{spoken}</p>{cues}</div></div></div>')
    demo = (ROOT / "docs/demo_script.md").read_text(encoding="utf-8")
    steps = [[c.strip() for c in line.strip("|").split("|")] for line in demo.splitlines() if re.match(r"\| \d:", line)]
    demo_rows = "".join(f"<tr><td><b>{inline(t)}</b></td><td>{inline(d)}</td><td>{inline(s)}</td></tr>" for t, d, s in steps)
    backup = re.sub(r"^>\s?", "", md.split("## If something breaks", 1)[1].strip(), flags=re.M)
    pages = [f"""<h1>Talk script</h1><p class="lead">Smart Scooter Rebalancing · 9:30 talk + 0:30 reserve · 5 min questions</p>
<h2>Who speaks when</h2><table><tr><th>Slide</th><th>Topic</th><th>Speaker</th><th>Clock</th><th>Length</th></tr>{"".join(rows)}</table>
<h2>Before you start</h2><ul><li>{names["5"]} turns the slides and watches the clock.</li>
<li>{names["4"]} opens the web app and loads hard, GA, full budget, Solve: 86.23 min and 171.53 km.</li>
<li>Read the colour bar: it shows whose text it is. Highlighted words must not be skipped.</li>
<li>At 7:50 the demo ends, even if a step is missing.</li></ul>"""]
    groups = [cards[0:4], cards[4:7], cards[7:10], cards[10:14]]
    pages += ["".join(g) for g in groups]
    pages.append(f"""<h1>Live demo, 2 minutes</h1><p class="lead">{names["4"]} · 05:50–07:50</p><h2>Steps</h2>
<table><tr><th>Time</th><th>Action</th><th>Say</th></tr>{demo_rows}</table>
<h2>Choose the right road</h2><p>Pick a road still ahead of the van: a van always finishes the road it is on. A closure that would cut the city apart is rejected with a message.</p>
<h2>If something breaks</h2><p>{inline(role(backup))}</p>""")
    body = "".join(f"<section>{p}<footer><span>Smart Scooter Rebalancing · talk script</span><span>{i}</span></footer></section>"
                   for i, p in enumerate(pages, 1))
    return f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body>{body}</body>'


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["swift", str(ROOT / "scripts/pdf_thumbs.swift"), str(ROOT / "results/presentation.pdf"), tmp], check=True)
        page = Path(tmp) / "talk.html"
        page.write_text(build(), encoding="utf-8")
        return subprocess.run(["swift", str(ROOT / "scripts/html_to_pdf.swift"), str(page),
                               str(ROOT / "results/talk_script.pdf"), "794", "1123"], check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
