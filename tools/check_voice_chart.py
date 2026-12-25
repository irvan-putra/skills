#!/usr/bin/env python3
"""Check that the voice page's chart and levers table match voice/engines.json.

The page is generated, so a hand edit to either block is a page that no longer says what the
data says. This fails when:

  * the chart or table block differs from what tools/build_voice_chart.py would write;
  * an engine in the data has no card on the page, or a card has no row in the data, so the
    two lists cannot drift apart either.

Run from the repository root: python3 tools/check_voice_chart.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_voice_chart as build  # noqa: E402


def block(text, start, end):
    i = text.index(start) + len(start)
    j = text.index(end)
    return text[i:j].strip("\n")


def main():
    page = build.PAGE.read_text(encoding="utf-8")
    expected = build.blocks()
    problems = []

    for name, start, end in (
        ("chart", build.CHART_START, build.CHART_END),
        ("levers table", build.TABLE_START, build.TABLE_END),
    ):
        if block(page, start, end) != expected["chart" if name == "chart" else "table"]:
            problems.append(f"the {name} does not match voice/engines.json: run python3 tools/build_voice_chart.py")

    data, engines = build.load()
    for engine in engines:
        if f'>{engine["name"]}</a>' not in page:
            problems.append(f'{engine["name"]} has a row in voice/engines.json but no card on the page')
    for missing in data["missing"]:
        if f'>{missing["name"]}</a>' not in page:
            problems.append(f'{missing["name"]} is listed as not rated but has no card on the page')

    if problems:
        print("voice chart check failed:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        sys.exit(1)
    print(f"ok: chart and levers table match voice/engines.json, {len(engines)} rated engines, {len(data['missing'])} not rated")


if __name__ == "__main__":
    main()
