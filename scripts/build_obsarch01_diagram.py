#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Observability Architecture Series #1 diagram.

    python scripts/build_obsarch01_diagram.py

One timeline per cloud, drawn to a shared log-ish axis, so the bands line up
and the question the post asks -- at what resolution, how far back -- is
readable without the numbers.

assert_clean() catches text over text, not bands over text, so check the
rendered PNG by eye before publishing.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aws_arch import Diagram, MUTED, RED, GREEN  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "blog", "assets", "diagrams")

# x positions for a log-ish time axis: 3h, 1d, 1w, 6w, 93d, 15mo, 24mo
X0, X1 = 150, 960
TICKS = [("3h", 150), ("1d", 240), ("1w", 350), ("6w", 500),
         ("93d", 600), ("15mo", 800), ("24mo", 940)]


def retention():
    d = Diagram(1020, 430,
                "Metric retention and resolution across the three clouds. "
                "CloudWatch keeps data for 15 months but rolls it up to "
                "5-minute resolution after 15 days and 1-hour after 63 days. "
                "Azure Monitor keeps platform metrics a flat 93 days with no "
                "rollup, but a single chart can only span 30 days. Cloud "
                "Monitoring keeps 6 weeks for most metrics and 24 months for "
                "custom, Prometheus, agent and external ones, down-sampled to "
                "10-minute intervals after 6 weeks.")

    for label, x in TICKS:
        d.note(x - 10, 46, label, size=10.5, colour=MUTED)
        d.box(x, 54, 1, 306, fill="#E3E6E8", stroke="#E3E6E8")

    rows = [
        (86, "Amazon", [
            (150, 420, "1 min", GREEN),
            (420, 555, "5 min", None),
            (555, 800, "1 hour", RED),
        ]),
        (186, "Azure", [
            (150, 600, "1 min, no rollup", GREEN),
        ]),
        (286, "Cloud", [
            (150, 500, "as sampled", GREEN),
            (500, 940, "10 min", RED),
        ]),
    ]
    subs = {86: "CloudWatch", 186: "Monitor", 286: "Monitoring"}

    for y, name, bands in rows:
        d.note(20, y + 20, name, size=12.5, weight="600")
        d.note(20, y + 36, subs[y], size=12.5, weight="600")
        for x1, x2, text, accent in bands:
            d.component(x1, y, x2 - x1 - 6, 44, text, None, accent=accent)

    d.note(20, 392,
           "Every band is what the vendor documents, not a measurement. The "
           "axis is log-ish and the widths are illustrative; the figures are "
           "in the table.", size=10.5, colour=MUTED)
    d.assert_clean()
    return d


def main():
    os.makedirs(OUT, exist_ok=True)
    d = retention()
    path = os.path.join(OUT, "obsarch01-retention.svg")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(d.render())
    print("  wrote obsarch01-retention.svg")


if __name__ == "__main__":
    main()
