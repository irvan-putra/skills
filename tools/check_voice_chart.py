#!/usr/bin/env python3
"""Check that the voice page's strip, panels, open-model panel, board comparison and levers table match the data.

The page is generated, so a hand edit to any block is a page that no longer says what the
data says. This fails when:

  * a block differs from what tools/build_voice_chart.py would write;
  * an engine in the data has no card on the page, or a listed-but-unrated engine has none,
    so the page and the data cannot drift apart either.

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
    return text[i:j].strip()


def main():
    page = build.PAGE.read_text(encoding="utf-8")
    expected = build.blocks()
    problems = []

    for name, start, end, key in (
        ("offline strip", build.STRIP_START, build.STRIP_END, "strip"),
        ("panels", build.PANELS_START, build.PANELS_END, "panels"),
        ("board comparison", build.COMPARE_START, build.COMPARE_END, "compare"),
        ("levers table", build.TABLE_START, build.TABLE_END, "levers"),
        ("open-model panel", build.OPEN_START, build.OPEN_END, "open"),
    ):
        if block(page, start, end) != expected[key]:
            problems.append(f"the {name} does not match voice/engines.json: run python3 tools/build_voice_chart.py")

    data, engines, boards = build.load()
    for engine in engines:
        if f'>{engine["name"]}</a>' not in page:
            problems.append(f'{engine["name"]} has ratings in voice/engines.json but no card on the page')
    for model in data["open_models"]:
        if f'>{model["name"]}</a>' not in page:
            problems.append(f'{model["name"]} is in the open-model panel but has no card on the page')
    for missing in data["missing"]:
        if f'>{missing["name"]}</a>' not in page:
            problems.append(f'{missing["name"]} is listed as not rated but has no card on the page')

    if problems:
        print("voice chart check failed:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        sys.exit(1)
    print(
        f"ok: strip, panels, open-model panel, board comparison and levers table match voice/engines.json, "
        f"{len(engines)} rated engines on {len(boards)} boards, {len(data['open_models'])} open models, "
        f"{len(data['missing'])} on none"
    )


if __name__ == "__main__":
    main()
