#!/usr/bin/env python3
"""Build the price-against-Elo chart and the levers table on the voice page.

voice/engines.json is the one place the numbers live, and every number in it comes from one
board read on one date: Artificial Analysis's text to speech leaderboard, which publishes an
Elo from blind listening votes and a price per million characters for each model. This script
turns that into the two blocks at the top of voice/index.html:

  * an inline SVG scatter, price across and Elo up, with the Pareto frontier drawn as a
    dashed line through the engines nothing else beats on both axes at once;
  * a table of the same rows with the four intonation levers beside the rating, kept as a
    secondary fact rather than an axis.

Both are written between markers, so the page cannot drift from the data:

    python3 tools/build_voice_chart.py

tools/check_voice_chart.py fails when the page and the data disagree.
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "voice" / "index.html"
DATA = ROOT / "voice" / "engines.json"

CHART_START = "<!-- voice-chart:start -->"
CHART_END = "<!-- voice-chart:end -->"
TABLE_START = "<!-- voice-levers:start -->"
TABLE_END = "<!-- voice-levers:end -->"

W = 380
TOP = 34
BOTTOM = 44
PLOT_X0 = 112
PLOT_X1 = 366
PLOT_Y0 = TOP
PLOT_Y1 = 268
PRICE_MIN = 0.5
PRICE_MAX = 50.0
ELO_MIN = 880
ELO_MAX = 1370

DOT = "#7db4ff"
FRONTIER = "#e3c573"
GRID = "#2a2e38"
TEXT = "#c6cbd4"
FAINT = "#7d8490"
FONT = 9.6
CHAR_W = 5.2


def load():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    return data, data["engines"]


def x_for(price):
    frac = (math.log10(price) - math.log10(PRICE_MIN)) / (math.log10(PRICE_MAX) - math.log10(PRICE_MIN))
    return PLOT_X0 + frac * (PLOT_X1 - PLOT_X0)


def y_for(elo):
    frac = (elo - ELO_MIN) / (ELO_MAX - ELO_MIN)
    return PLOT_Y1 - frac * (PLOT_Y1 - PLOT_Y0)


def frontier(engines):
    """Engines nothing beats on both axes: cheapest first, keeping a higher Elo."""
    out, best = [], -1
    for e in sorted(engines, key=lambda e: (e["price"], -e["elo"])):
        if e["elo"] > best:
            out.append(e)
            best = e["elo"]
    return out


def svg(engines, data):
    front = frontier(engines)
    height = PLOT_Y1 + BOTTOM
    parts = [
        f'<svg class="scatter" viewBox="0 0 {W} {height}" role="img" aria-labelledby="scatter-title scatter-desc">',
        '<title id="scatter-title">Price per million characters against Elo from blind listening votes</title>',
        f'<desc id="scatter-desc">{len(engines)} engines placed by price per million characters and by Elo on '
        f'{data["board"]["name"]}. The dashed line is the Pareto frontier: '
        f'{" and ".join(e["name"] for e in front)}. '
        f'{" ".join(e["name"] for e in data["missing"])} are not plotted because the board does not rate them.</desc>',
    ]

    for elo in (900, 1000, 1100, 1200, 1300):
        y = y_for(elo)
        parts.append(f'<line x1="{PLOT_X0}" y1="{y:.1f}" x2="{PLOT_X1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="0.5"/>')
        parts.append(f'<text x="{PLOT_X0 - 6}" y="{y + 3:.1f}" font-size="8" fill="{FAINT}" text-anchor="end">{elo}</text>')
    parts.append(f'<text x="{PLOT_X0 - 6}" y="{PLOT_Y0 - 8}" font-size="7.4" fill="{FAINT}" text-anchor="end">Elo</text>')

    for price in (0.5, 1, 5, 10, 50):
        x = x_for(price)
        parts.append(f'<line x1="{x:.1f}" y1="{PLOT_Y0}" x2="{x:.1f}" y2="{PLOT_Y1}" stroke="{GRID}" stroke-width="0.5"/>')
        label = f"${price:g}"
        parts.append(f'<text x="{x:.1f}" y="{PLOT_Y1 + 12}" font-size="8" fill="{FAINT}" text-anchor="middle">{label}</text>')
    parts.append(
        f'<text x="{(PLOT_X0 + PLOT_X1) / 2:.0f}" y="{height - 8}" font-size="7.4" fill="{FAINT}" text-anchor="middle">'
        f'cost per million characters, log scale</text>'
    )

    if len(front) > 1:
        pts = " ".join(f"{x_for(e['price']):.1f},{y_for(e['elo']):.1f}" for e in front)
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{FRONTIER}" stroke-width="1.2" stroke-dasharray="4 3"/>')
        for e in front:
            parts.append(f'<circle cx="{x_for(e["price"]):.1f}" cy="{y_for(e["elo"]):.1f}" r="4.6" fill="none" stroke="{FRONTIER}" stroke-width="1"/>')

    placed = []
    for e in sorted(engines, key=lambda e: (-e["elo"], e["price"])):
        x, y = x_for(e["price"]), y_for(e["elo"])
        label = e.get("label") or e["name"]
        width = len(label) * CHAR_W
        box = None
        for dx, dy in ((6, 0), (6, -10), (6, 10), (-6, 0), (-6, -10), (-6, 10), (6, -20), (6, 20)):
            if dx > 0:
                x0, x1, anchor = x + dx, x + dx + width, "start"
            else:
                x0, x1, anchor = x + dx - width, x + dx, "end"
            y0, y1 = y + dy - 6, y + dy + 4
            if x0 < 2 or x1 > W - 2:
                continue
            if all(x1 + 3 < a or x0 - 3 > b or y1 + 2 < c or y0 - 2 > d for a, c, b, d in placed):
                box = (x0, y0, x1, y1, anchor, dy)
                break
        if box is None:
            x0, y0, x1, y1, anchor, dy = x + 6, y - 6, x + 6 + width, y + 4, "start", 0
        placed.append((x0, y0, x1, y1))
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{DOT}"/>')
        tx = x0 if anchor == "start" else x1
        parts.append(f'<text x="{tx:.1f}" y="{y0 + 8.2:.1f}" font-size="{FONT}" fill="{TEXT}" text-anchor="{anchor}">{label}</text>')

    parts.append("</svg>")
    missing = data["missing"]
    if missing:
        names = ", ".join(e["name"] for e in missing)
        parts.append(
            f'<p class="note">Not plotted: {names}. The board does not rate '
            f'{"them" if len(missing) > 1 else "it"}, and a rating from another board would sit on a different scale.</p>'
        )
    return "\n".join(parts)


def table(engines):
    tick = "&#10003;"
    dash = "&middot;"
    rows = [
        '<div class="table-scroll">',
        '<table class="levers">',
        "<thead><tr><th>Engine</th><th>Board model</th><th>Elo</th><th>$ per 1M characters</th><th>Votes</th>"
        "<th>Direction</th><th>Pitch, rate, pause</th><th>Reference clip</th><th>Sampling</th><th>Score</th>"
        "<th>What it rests on</th></tr></thead>",
        "<tbody>",
    ]
    for e in engines:
        cells = []
        for key in ("direction", "prosody", "reference", "sampling"):
            cells.append(f'<td class="{"yes" if e[key] else "no"}">{tick if e[key] else dash}</td>')
        score = sum(1 for k in ("direction", "prosody", "reference", "sampling") if e[k])
        rows.append(
            "<tr>"
            f'<td>{e["name"]}</td>'
            f'<td>{e["model"]}</td>'
            f'<td>{e["elo"]}</td>'
            f'<td>${e["price"]:.2f}</td>'
            f'<td>{e["votes"]:,}</td>'
            + "".join(cells)
            + f'<td>{score} of 4</td>'
            f'<td>{e["evidence"]}</td>'
            "</tr>"
        )
    rows += ["</tbody>", "</table>", "</div>"]
    return "\n".join(rows)


def blocks():
    data, engines = load()
    return {"chart": svg(engines, data), "table": table(engines)}


def replace(text, start, end, body):
    i = text.index(start) + len(start)
    j = text.index(end)
    return text[:i] + "\n" + body + "\n" + text[j:]


def main():
    b = blocks()
    page = PAGE.read_text(encoding="utf-8")
    page = replace(page, CHART_START, CHART_END, b["chart"])
    page = replace(page, TABLE_START, TABLE_END, b["table"])
    PAGE.write_text(page, encoding="utf-8")
    print(f"ok: chart and levers table written to {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
