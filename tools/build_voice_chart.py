#!/usr/bin/env python3
"""Build the four panels, the offline strip, the board comparison and the levers table.

voice/engines.json is the one place the numbers live. It names each board with its own read
date, holds each engine's rating per board, and holds the throughput measured here for the
open models. Every score is drawn on its own board's axis and never compared across boards.

This script writes five blocks into voice/index.html, between markers:

  * the offline strip: the axis no leaderboard measures, with Piper marked on it;
  * one panel per Elo board, each with its own Elo axis, the same price axis and its own
    Pareto frontier, and above the plot a band for the engines that board does not rate;
  * a fourth panel for the open models: FreeLLMArena's score against rented compute cost;
  * a comparison table that lines the boards up per engine, so agreement and disagreement
    are visible rather than averaged;
  * the four intonation levers per engine, kept as a secondary fact.

    python3 tools/build_voice_chart.py

tools/check_voice_chart.py fails when the page and the data disagree.
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "voice" / "index.html"
DATA = ROOT / "voice" / "engines.json"

STRIP_START = "<!-- voice-strip:start -->"
STRIP_END = "<!-- voice-strip:end -->"
PANELS_START = "<!-- voice-chart:start -->"
PANELS_END = "<!-- voice-chart:end -->"
OPEN_START = "<!-- voice-open:start -->"
OPEN_END = "<!-- voice-open:end -->"
COMPARE_START = "<!-- voice-compare:start -->"
COMPARE_END = "<!-- voice-compare:end -->"
TABLE_START = "<!-- voice-levers:start -->"
TABLE_END = "<!-- voice-levers:end -->"

W = 380
PLOT_X0 = 96
PLOT_X1 = 366
PLOT_H = 168
PRICE_MIN = 0.5
PRICE_MAX = 120.0
COST_MIN = 0.004
COST_MAX = 0.15

DOT = "#7db4ff"
KIND_COLOURS = {"service": "#7db4ff", "open": "#8fd9a8", "both": "#c9a2ff"}
KIND_WORDS = {
    "service": "a service, a provider's API you call",
    "open": "an open-weight model, you run the weights yourself",
    "both": "both, open weights that a hosted API also serves",
}
FRONTIER = "#e3c573"
GRID = "#2a2e38"
TEXT = "#c6cbd4"
FAINT = "#7d8490"
AXIS = "#3b424f"
FONT = 9.2
CHAR_W = 5.0
BAND_FONT = 8.2
BAND_CHAR_W = 4.2
PIPER_LINE = "a small voice model, not an LLM"
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}


def load():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    return data, data["engines"], data["boards"]


def money(value):
    if value < 0.01:
        return f"${value:.4f}"
    if value < 1:
        return f"${value:.3f}"
    return f"${value:.2f}"


def cost_per_million(throughput, rate):
    return (1_000_000 / throughput) / 3600 * rate


def log_x(value, lo, hi):
    frac = (math.log10(value) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    return PLOT_X0 + frac * (PLOT_X1 - PLOT_X0)


def frontier(entries):
    out, best = [], -1
    for e in sorted(entries, key=lambda e: (e["price"], -e["rating"]["elo"])):
        if e["rating"]["elo"] > best:
            out.append(e)
            best = e["rating"]["elo"]
    return out


def kind_of(data, name):
    for engine in data["engines"]:
        if engine["name"] == name:
            return engine["kind"]
    for model in data["open_models"]:
        if model["name"] == name:
            return model["kind"]
    raise KeyError(f"no kind recorded for {name}")


def legend(data):
    items = []
    for kind in ("service", "open", "both"):
        items.append(
            f'<span class="legend-item"><span class="dot" style="background:{KIND_COLOURS[kind]}"></span>{KIND_WORDS[kind]}</span>'
        )
    joined = " ".join(items)
    return (
        f'<p class="note legend">Colour is the kind of engine, never the score: {joined}. '
        f'Filled and hollow are a different fact: a filled dot was timed here, a hollow one sits at Kokoro\'s measured rate. '
        f'Each kind rests on the engine\'s own page, the weights repository for an open-weight claim and the pricing page for a service.</p>'
    )


def page_engine_names(data):
    """Every engine on the page, so a panel can name the ones its own board does not rate."""
    names = [e["name"] for e in data["engines"]]
    for model in data["open_models"]:
        if model["name"] not in names:
            names.append(model["name"])
    return names


def rated_on(data, board_id):
    names = {e["name"] for e in data["engines"] if board_id in e["ratings"]}
    if board_id == "open":
        names |= {m["name"] for m in data["open_models"] if m["score"] is not None}
    return names


def short_name(data, name):
    for engine in data["engines"]:
        if engine["name"] == name:
            return engine["label"]
    for model in data["open_models"]:
        if model["name"] == name:
            return model["label"]
    return name


def band_cells(data, board_id):
    rated = rated_on(data, board_id)
    cells = []
    for name in page_engine_names(data):
        if name in rated:
            continue
        cells.append({
            "name": short_name(data, name),
            "sub": PIPER_LINE if name == "Piper" else None,
            "kind": kind_of(data, name),
        })
    return cells


def layout_band(cells):
    rows, row, width = [], [], 0.0
    limit = PLOT_X1 - PLOT_X0 - 6
    for cell in cells:
        cw = 8 + len(cell["name"]) * BAND_CHAR_W
        if cell["sub"]:
            cw = max(cw, 8 + len(cell["sub"]) * BAND_CHAR_W * 0.9)
        if row and width + cw + 14 > limit:
            rows.append(row)
            row, width = [], 0.0
        row.append((cell, cw))
        width += cw + 14
    if row:
        rows.append(row)
    return rows


def band(parts, rows):
    y = 8.0
    for row in rows:
        has_sub = any(cell["sub"] for cell, _ in row)
        x = PLOT_X0 + 4
        for cell, cw in row:
            parts.append(f'<circle cx="{x + 2.6:.1f}" cy="{y + 4:.1f}" r="2.4" fill="none" stroke="{KIND_COLOURS[cell["kind"]]}" stroke-width="1.1"/>')
            parts.append(f'<text x="{x + 8:.1f}" y="{y + 7:.1f}" font-size="{BAND_FONT}" fill="{FAINT}">{cell["name"]}</text>')
            if cell["sub"]:
                parts.append(f'<text x="{x + 8:.1f}" y="{y + 16:.1f}" font-size="{BAND_FONT - 0.6:.1f}" fill="{FAINT}">{cell["sub"]}</text>')
            x += cw + 14
        y += 22 if has_sub else 13
    parts.append(f'<text x="{PLOT_X0 - 6}" y="11.5" font-size="8" fill="{FAINT}" text-anchor="end">not rated, not zero</text>')
    return y


def axis_break(parts, band_bottom, plot_y1):
    parts.append(f'<line x1="{PLOT_X0}" y1="{band_bottom:.1f}" x2="{PLOT_X0}" y2="{band_bottom + 7:.1f}" stroke="{GRID}" stroke-width="0.8"/>')
    for offset in (9.5, 14.5):
        parts.append(f'<line x1="{PLOT_X0 - 3.5}" y1="{band_bottom + offset + 2:.1f}" x2="{PLOT_X0 + 3.5}" y2="{band_bottom + offset - 2:.1f}" stroke="{FAINT}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{PLOT_X0}" y1="{band_bottom + 17:.1f}" x2="{PLOT_X0}" y2="{plot_y1:.1f}" stroke="{AXIS}" stroke-width="0.8"/>')


def geometry(rows):
    band_h = sum(22 if any(c["sub"] for c, _ in r) else 13 for r in rows)
    band_bottom = 10 + band_h
    plot_y0 = band_bottom + 22
    plot_y1 = plot_y0 + PLOT_H
    return band_bottom, plot_y0, plot_y1, plot_y1 + 44


def label_points(parts, placed, points):
    for x, y, text in points:
        width = len(text) * CHAR_W
        box = None
        for dx, dy in ((10, 0), (10, -10), (10, 10), (-10, 0), (-10, -10), (-10, 10), (10, -20), (10, 20), (-10, -20), (-10, 20)):
            if dx > 0:
                x0, x1, anchor = x + dx, x + dx + width, "start"
            else:
                x0, x1, anchor = x + dx - width, x + dx, "end"
            y0, y1 = y + dy - 6, y + dy + 4
            if x0 < 2 or x1 > W - 2:
                continue
            if all(x1 + 3 < a or x0 - 3 > b or y1 + 2 < c or y0 - 2 > d for a, c, b, d in placed):
                box = (x0, y0, x1, y1, anchor)
                break
        if box is None:
            x0, y0, x1, y1, anchor = x + 10, y - 6, x + 10 + width, y + 4, "start"
        placed.append((x0, y0, x1, y1))
        tx = x0 if anchor == "start" else x1
        parts.append(f'<text x="{tx:.1f}" y="{y0 + 8.2:.1f}" font-size="{FONT}" fill="{TEXT}" text-anchor="{anchor}">{text}</text>')


def panel(board, entries, cells):
    elos = [e["rating"]["elo"] for e in entries]
    lo, hi = min(elos), max(elos)
    pad = max(12, (hi - lo) * 0.12)
    y_lo, y_hi = lo - pad, hi + pad

    rows = layout_band(cells)
    band_bottom, plot_y0, plot_y1, height = geometry(rows)

    def y_for(elo):
        return plot_y1 - (elo - y_lo) / (y_hi - y_lo) * (plot_y1 - plot_y0)

    front = frontier(entries)
    band_names = ", ".join(c["name"] for c in cells) or "none"
    parts = [
        f'<svg class="scatter" viewBox="0 0 {W} {height}" role="img" aria-labelledby="panel-{board["id"]}-title panel-{board["id"]}-desc">',
        f'<title id="panel-{board["id"]}-title">{board["name"]}: Elo against price</title>',
        f'<desc id="panel-{board["id"]}-desc">{len(entries)} engines rated on {board["name"]}, read {board["read"]}. '
        f'Price per million characters across, this board\'s own Elo up. The dashed line is its Pareto frontier: '
        f'{" and ".join(e["label"] for e in front)}. Above the axis break, and outside the plotted range, sit the '
        f'engines this board does not rate: {band_names}. No rating is not a low score.</desc>',
    ]

    band(parts, rows)
    axis_break(parts, band_bottom, plot_y1)

    for i in range(3):
        elo = y_lo + (y_hi - y_lo) * i / 2
        y = y_for(elo)
        parts.append(f'<line x1="{PLOT_X0}" y1="{y:.1f}" x2="{PLOT_X1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="0.5"/>')
        parts.append(f'<text x="{PLOT_X0 - 6}" y="{y + 3:.1f}" font-size="8" fill="{FAINT}" text-anchor="end">{int(round(elo))}</text>')

    for price in (0.5, 2, 10, 100):
        x = log_x(price, PRICE_MIN, PRICE_MAX)
        parts.append(f'<line x1="{x:.1f}" y1="{plot_y0}" x2="{x:.1f}" y2="{plot_y1}" stroke="{GRID}" stroke-width="0.5"/>')
        parts.append(f'<text x="{x:.1f}" y="{plot_y1 + 11}" font-size="8" fill="{FAINT}" text-anchor="middle">${price:g}</text>')
    parts.append(f'<text x="{(PLOT_X0 + PLOT_X1) / 2:.0f}" y="{height - 6}" font-size="7.6" fill="{FAINT}" text-anchor="middle">cost per million characters, log scale</text>')

    if len(front) > 1:
        pts = " ".join(f"{log_x(e['price'], PRICE_MIN, PRICE_MAX):.1f},{y_for(e['rating']['elo']):.1f}" for e in front)
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{FRONTIER}" stroke-width="1.2" stroke-dasharray="4 3"/>')
        for e in front:
            parts.append(f'<circle cx="{log_x(e["price"], PRICE_MIN, PRICE_MAX):.1f}" cy="{y_for(e["rating"]["elo"]):.1f}" r="4.6" fill="none" stroke="{FRONTIER}" stroke-width="1"/>')

    placed = []
    points = []
    for e in sorted(entries, key=lambda e: (-e["rating"]["elo"], e["price"])):
        x, y = log_x(e["price"], PRICE_MIN, PRICE_MAX), y_for(e["rating"]["elo"])
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{KIND_COLOURS[e["kind"]]}"/>')
        points.append((x, y, e["label"]))
    label_points(parts, placed, points)

    parts.append("</svg>")
    return "\n".join(parts)


def join_words(items):
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def band_cost_line(data, cells):
    """One line under a band: the cost to run where it was measured, the published price where
    the engine is hosted, and 'not measured' for the rest, with the status of every number."""
    rate = data["compute"]["rate_per_hour"]
    measured = {m["label"]: cost_per_million(m["throughput"], rate) for m in data["open_models"] if m.get("throughput")}
    published = {e["label"]: e["price"] for e in data["engines"]}
    timed, priced, untimed = [], [], []
    for cell in cells:
        name = cell["name"]
        if name in measured:
            timed.append(f'{name} {money(measured[name])}')
        elif name in published:
            priced.append(f'{name} ${published[name]:g}')
        else:
            untimed.append(name)
    groups = []
    if timed:
        groups.append(f'{join_words(timed)}, measured here on one rented vCPU')
    if priced:
        groups.append(f'{join_words(priced)}, the published price per million characters')
    if untimed:
        groups.append(f'{join_words(untimed)} not measured')
    return f'<p class="note">Cost of a million characters, for the engines in the band above: {"; ".join(groups)}.</p>'


def panels(data, engines, boards):
    out = [legend(data)]
    for board in boards:
        entries = [
            {"label": e["label"], "price": e["price"], "kind": e["kind"], "rating": e["ratings"][board["id"]]}
            for e in engines
            if board["id"] in e["ratings"]
        ]
        if not entries:
            continue
        cells = band_cells(data, board["id"])
        out.append(f'<p class="panel-title">{board["name"]} <span class="meta">({board["note"]}, read {board["read"]})</span></p>')
        out.append(panel(board, entries, cells))
        if cells:
            out.append(band_cost_line(data, cells))
    if data["missing"]:
        names = ", ".join(m["name"] for m in data["missing"])
        out.append(
            f'<p class="note">On none of these three boards: {names}. It carries no score rather than a rating borrowed from '
            f'somewhere else, so it sits in every band above with no rating at all, and the panel below measures what it costs to run instead.</p>'
        )
    return "\n".join(out)


def strip(models, kokoro_cost):
    piper = next(m for m in models if m["score"] is None)
    claims = [
        "a small dedicated voice model that turns text into sound,",
        "not a large model trained on speech; it runs on a phone or a cheap CPU,",
        "and there is nothing to pay per character.",
    ]
    parts = [
        '<p class="panel-title">Piper is not really an LLM <span class="meta">(a small dedicated voice model, not a large speech model)</span></p>',
        f'<svg class="scatter" viewBox="0 0 {W} 74" role="img" aria-labelledby="strip-title strip-desc">',
        '<title id="strip-title">Piper is not really an LLM: a small dedicated voice model</title>',
        '<desc id="strip-desc">A line with Piper marked at one end. It is a small VITS model rather than a large speech model, which is why it runs on a phone and costs nothing per character. No leaderboard scores it, so it is on no vertical axis and it is not a rating.</desc>',
        f'<line x1="14" y1="26" x2="{PLOT_X1}" y2="26" stroke="{GRID}" stroke-width="1" stroke-dasharray="2 4"/>',
        f'<rect x="10" y="22" width="8" height="8" fill="none" stroke="{KIND_COLOURS[piper["kind"]]}" stroke-width="1.2"/>',
        f'<text x="26" y="18" font-size="9.6" fill="{TEXT}">Piper</text>',
        f'<text x="{PLOT_X1}" y="18" font-size="8.4" fill="{FAINT}" text-anchor="end">the other engines here are large models trained on speech</text>',
    ]
    for i, line in enumerate(claims):
        parts.append(f'<text x="14" y="{46 + i * 12}" font-size="8.4" fill="{FAINT}">{line}</text>')
    parts.append("</svg>")
    parts.append(
        f'<p class="note">Most of the others here are large models trained on speech, and Piper is a small VITS model, '
        f'which is why it runs on a phone and costs {money(piper["cost"])} a million characters against '
        f'{money(kokoro_cost)} for the next cheapest measured here.</p>'
    )
    return "\n".join(parts)


def open_costs(data):
    rate = data["compute"]["rate_per_hour"]
    measured = {m["name"]: cost_per_million(m["throughput"], rate) for m in data["open_models"] if m.get("throughput")}
    assumed = measured[data["compute"]["assumed_from"]]
    out = []
    for model in data["open_models"]:
        cost = measured.get(model["name"], assumed)
        out.append({**model, "cost": cost, "timed": bool(model.get("throughput"))})
    return out, assumed


def open_panel(board, models, assumed):
    scored = [m for m in models if m["score"] is not None]
    scores = [m["score"] for m in scored]
    lo, hi = min(scores), max(scores)
    pad = max(12, (hi - lo) * 0.12)
    y_lo, y_hi = lo - pad, hi + pad

    rows = layout_band([{"name": m["label"], "sub": PIPER_LINE if m["score"] is None else None, "kind": m["kind"]} for m in models if m["score"] is None])
    band_bottom, plot_y0, plot_y1, height = geometry(rows)

    def y_for(score):
        return plot_y1 - (score - y_lo) / (y_hi - y_lo) * (plot_y1 - plot_y0)

    unscored = [m for m in models if m["score"] is None]
    parts = [
        f'<svg class="scatter" viewBox="0 0 {W} {height}" role="img" aria-labelledby="panel-open-title panel-open-desc">',
        f'<title id="panel-open-title">{board["name"]}: score against rented compute</title>',
        f'<desc id="panel-open-desc">{len(scored)} open models scored on {board["name"]}, read {board["read"]}, against what a '
        f'million characters cost to run on one rented vCPU. 1000 is the average voice on that board. A filled dot was timed '
        f'here, a hollow one sits at the rate measured for Kokoro. Above the axis break, outside the plotted range, '
        f'{" and ".join(m["name"] for m in unscored)} has no score on this board: no rating is not a low score.</desc>',
    ]

    band(parts, rows)
    axis_break(parts, band_bottom, plot_y1)

    for i in range(3):
        score = y_lo + (y_hi - y_lo) * i / 2
        y = y_for(score)
        parts.append(f'<line x1="{PLOT_X0}" y1="{y:.1f}" x2="{PLOT_X1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="0.5"/>')
        parts.append(f'<text x="{PLOT_X0 - 6}" y="{y + 3:.1f}" font-size="8" fill="{FAINT}" text-anchor="end">{int(round(score))}</text>')

    for cost in (0.005, 0.02, 0.08):
        x = log_x(cost, COST_MIN, COST_MAX)
        parts.append(f'<line x1="{x:.1f}" y1="{plot_y0}" x2="{x:.1f}" y2="{plot_y1}" stroke="{GRID}" stroke-width="0.5"/>')
        parts.append(f'<text x="{x:.1f}" y="{plot_y1 + 11}" font-size="8" fill="{FAINT}" text-anchor="middle">${cost:g}</text>')
    parts.append(f'<text x="{(PLOT_X0 + PLOT_X1) / 2:.0f}" y="{height - 6}" font-size="7.6" fill="{FAINT}" text-anchor="middle">rented compute cost per million characters, log scale</text>')

    x_assumed = log_x(assumed, COST_MIN, COST_MAX)
    parts.append(f'<line x1="{x_assumed:.1f}" y1="{plot_y0}" x2="{x_assumed:.1f}" y2="{plot_y1}" stroke="{FRONTIER}" stroke-width="1" stroke-dasharray="3 3"/>')
    parts.append(f'<text x="{x_assumed - 4:.1f}" y="{plot_y0 + 8}" font-size="7.2" fill="{FRONTIER}" text-anchor="end">assumed: Kokoro\'s measured rate</text>')

    placed = []
    piper = unscored[0]
    x_piper = log_x(piper["cost"], COST_MIN, COST_MAX)
    parts.append(f'<rect x="{x_piper - 3.5:.1f}" y="{plot_y1 - 3.5:.1f}" width="7" height="7" fill="none" stroke="{KIND_COLOURS[piper["kind"]]}" stroke-width="1.2"/>')
    piper_label = f'Piper {money(piper["cost"])}, no score'
    parts.append(f'<text x="{x_piper + 7:.1f}" y="{plot_y1 - 6:.1f}" font-size="7.4" fill="{TEXT}">{piper_label}</text>')
    placed.append((x_piper + 7, plot_y1 - 12, x_piper + 7 + len(piper_label) * 3.8, plot_y1 - 2))

    points = []
    for m in sorted(scored, key=lambda m: (-m["score"], m["cost"])):
        x, y = log_x(m["cost"], COST_MIN, COST_MAX), y_for(m["score"])
        colour = KIND_COLOURS[m["kind"]]
        if m["timed"]:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{colour}"/>')
        else:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="none" stroke="{colour}" stroke-width="1.1"/>')
        points.append((x, y, f'{m["label"]} {m["score"]}'))
    label_points(parts, placed, points)

    parts.append("</svg>")
    return "\n".join(parts)


def open_section(data, board):
    models, assumed = open_costs(data)
    rate = data["compute"]["rate_per_hour"]
    timed = {m["name"]: m for m in models if m["timed"]}
    piper = next(m for m in models if m["score"] is None)
    kokoro = next(m for m in models if m["name"] == data["compute"]["assumed_from"])
    untimed = [m["name"] for m in models if not m["timed"]]
    parts = [
        f'<p class="panel-title">{board["name"]} <span class="meta">({board["note"]}, read {board["read"]})</span></p>',
        open_panel(board, models, assumed),
        f'<p class="note">FreeLLMArena scores open-weight models only, from blind votes fitted with Bradley-Terry: '
        f'{board["average"]}, and {board["gap"]}. The votes are {board["source"]}. Its F5 entry is mrfakename\'s E2 F5 TTS '
        f'demo. This is its own scale, so it is its own panel, and nothing here is converted into an Elo from the three above.</p>',
        f'<p class="note">Across is not a published price, because none of these has one: it is what a million characters cost to '
        f'run on {data["compute"]["rate_note"]}. Piper and Kokoro were timed here, Piper at {timed["Piper"]["throughput"]} characters a '
        f'second ({money(timed["Piper"]["cost"])} a million) and Kokoro at {timed["Kokoro-82M"]["throughput"]} '
        f'({money(kokoro["cost"])} a million). The other {WORDS[len(untimed)]} were not timed, so they sit at Kokoro\'s measured rate and '
        f'their place across the axis is an assumption, not a measurement, which is why their dots are hollow and the two timed ones are filled. Piper has no score on this board and is given none: '
        f'it is the cheapest on this page, nobody has scored how it sounds, and it is marked on the axis at what it costs without a '
        f'rating rather than with an invented one. FreeLLMArena also lists TTS Arena V2\'s own scores for open models on a different '
        f'scale, Kokoro v1.0 at 1,473 there against 1,476 in panel three\'s snapshot, and the two are never converted into each other.</p>',
    ]
    return "\n".join(parts)


def compare(engines, boards):
    head = ["<div class=\"table-scroll\">", "<table class=\"boards\">", "<thead><tr><th>Engine</th>"]
    for board in boards:
        head.append(f'<th>{board["name"]}</th>')
    head.append("<th>Boards</th></tr></thead>")
    rows = ["<tbody>"]
    for e in engines:
        cells = []
        for board in boards:
            r = e["ratings"].get(board["id"])
            cells.append(f'<td>{r["model"]}: {r["elo"]}</td>' if r else '<td class="no">not rated</td>')
        rows.append(
            "<tr>"
            f'<td>{e["name"]}</td>'
            + "".join(cells)
            + f'<td>{len(e["ratings"])} of {len(boards)}</td>'
            "</tr>"
        )
    rows += ["</tbody>", "</table>", "</div>"]
    return "\n".join(head + rows)


def levers(engines):
    tick = "&#10003;"
    dash = "&middot;"
    rows = [
        '<div class="table-scroll">',
        '<table class="levers">',
        "<thead><tr><th>Engine</th><th>Direction</th><th>Pitch, rate, pause</th><th>Reference clip</th>"
        "<th>Sampling</th><th>Score</th><th>What it rests on</th></tr></thead>",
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
            + "".join(cells)
            + f'<td>{score} of 4</td>'
            f'<td>{e["evidence"]}</td>'
            "</tr>"
        )
    rows += ["</tbody>", "</table>", "</div>"]
    return "\n".join(rows)


def blocks():
    data, engines, boards = load()
    models, _ = open_costs(data)
    return {
        "strip": strip(models, next(m for m in models if m["name"] == data["compute"]["assumed_from"])["cost"]),
        "panels": panels(data, engines, boards),
        "open": open_section(data, data["open_board"]),
        "compare": compare(engines, boards),
        "levers": levers(engines),
    }


def replace(text, start, end, body):
    i = text.index(start) + len(start)
    j = text.index(end)
    k = j
    while k > 0 and text[k - 1] in " \t":
        k -= 1
    return text[:i] + "\n" + body + "\n" + text[k:]


def main():
    b = blocks()
    page = PAGE.read_text(encoding="utf-8")
    page = replace(page, STRIP_START, STRIP_END, b["strip"])
    page = replace(page, PANELS_START, PANELS_END, b["panels"])
    page = replace(page, OPEN_START, OPEN_END, b["open"])
    page = replace(page, COMPARE_START, COMPARE_END, b["compare"])
    page = replace(page, TABLE_START, TABLE_END, b["levers"])
    PAGE.write_text(page, encoding="utf-8")
    print(f"ok: strip, panels, open panel, comparison and levers table written to {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
