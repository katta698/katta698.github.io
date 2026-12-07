#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Observability Series architecture diagrams.

    python scripts/build_obs_diagrams.py            # print to stdout
    python scripts/build_obs_diagrams.py --write    # swap into the post

Same convention as the AWS lab diagrams: official service icons, an AWS Cloud
boundary, account groupings and numbered steps. install() in
build_mid_diagrams.py only accepts AWS Weekly Lab posts, so this writes into
the obs- post itself by replacing the largest <svg> in it.

Third-party services (ServiceNow, Datadog, Teams) have no AWS icon and are
drawn with component(), outside the cloud boundary where they actually sit.
"""
from __future__ import annotations

import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aws_arch import Diagram  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POST = os.path.join(ROOT, "posts",
                    "obs-001-ops-agent-autonomous-investigations.html")

DESC = ("A failing AWS Lambda function fills an Amazon SQS dead-letter queue "
        "in a spoke account. An Amazon CloudWatch alarm fires, an Amazon "
        "EventBridge rule invokes a bridge Lambda function, and that opens an "
        "investigation in the Ops Agent space in the hub account. The agent "
        "reads CloudWatch logs and metrics and queries Datadog through an MCP "
        "capability provider, then writes an incident and RCA to ServiceNow "
        "and posts findings to a Microsoft Teams channel. A directed action "
        "runs only after a named human approves it, and AWS CloudTrail "
        "records that person through sts:SetSourceIdentity.")


def lab01():
    d = Diagram(1020, 650, DESC)
    d.cloud(14, 14, 992, 528)

    # ---- spoke: the workload and the injected fault -------------------
    d.group(40, 56, 288, 172, "Spoke account - workload")
    d.icon(68, 100, "lambda", "AWS Lambda", "dlq-validator fails", size=44)
    d.arrow(124, 122, 204, 122)
    d.step(164, 92, "1")
    d.icon(212, 100, "sqs", "Amazon SQS", "dead-letter queue", size=44)

    # ---- hub: alarm to investigation ----------------------------------
    d.group(350, 56, 634, 462, "Hub account - Ops Agent")
    d.icon(382, 100, "cloudwatch", "Amazon CloudWatch", "alarm: DLQ not empty",
           size=44)
    d.arrow(268, 122, 376, 122)
    d.step(322, 92, "2")

    d.icon(540, 100, "eventbridge", "Amazon EventBridge", "rule, scoped",
           size=44)
    d.arrow(438, 122, 534, 122)
    d.step(486, 92, "3")

    d.icon(698, 100, "lambda", "AWS Lambda", "alarm bridge", size=44)
    d.arrow(596, 122, 692, 122)
    d.step(644, 92, "4")

    d.component(720, 250, 240, 66, "Ops Agent space", "opens the investigation")
    d.arrow(722, 150, 790, 244)
    d.step(756, 197, "5")

    # ---- what it reads: one boundary, one connector --------------------
    d.group(382, 230, 286, 122, "What the agent reads", dashed=True)
    d.icon(404, 252, "cloudwatch", "CloudWatch", "logs, metrics", size=40)
    d.component(508, 260, 142, 52, "Datadog", "MCP provider")
    d.arrow(654, 288, 714, 288)
    d.step(684, 258, "6")

    # ---- approval, and who gets named ----------------------------------
    d.icon(430, 400, "user", "Approver", "single-use, pinned", size=44)
    d.arrow(490, 422, 578, 422)
    d.step(534, 392, "9")
    d.icon(590, 400, "cloudtrail", "AWS CloudTrail", "sts:SetSourceIdentity",
           size=44)
    d.arrow(780, 322, 452, 394)
    d.step(700, 349, "8")

    # ---- SaaS, outside the cloud boundary ------------------------------
    d.component(596, 564, 190, 62, "ServiceNow", "incident + RCA note")
    d.component(808, 564, 190, 62, "Microsoft Teams", "on-call channel")
    d.arrow(800, 322, 706, 558)
    d.arrow(910, 322, 920, 558)
    d.step(915, 440, "7")

    d.assert_clean()
    return d


def main():
    d = lab01()
    svg = d.render()
    if "--write" not in sys.argv:
        print(svg)
        return 0
    t = io.open(POST, encoding="utf-8").read()
    start = end = None
    depth = 0
    i = 0
    while i < len(t):
        if t.startswith("<svg", i):
            if depth == 0:
                open_at = i
            depth += 1
        elif t.startswith("</svg>", i):
            depth -= 1
            if depth == 0 and (start is None or (i + 6 - open_at) > (end - start)):
                start, end = open_at, i + 6
        i += 1
    if start is None:
        raise SystemExit("no <svg> found in the post")
    io.open(POST, "w", encoding="utf-8", newline="\n").write(
        t[:start] + svg + t[end:])
    print("  wrote %s (%d chars of SVG)" % (os.path.basename(POST), len(svg)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
