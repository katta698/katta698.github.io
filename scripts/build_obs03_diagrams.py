#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Observability Series #3 diagrams.

    python scripts/build_obs03_diagrams.py            # write the SVG files
    python scripts/build_obs03_diagrams.py --post     # also swap them into the post

Two diagrams. The first is the routing decision on its own, because that is
the only part of the lab worth copying. The second is the whole chain, with
both branches drawn to the same scale so the difference is visible rather
than stated.

assert_clean() catches text over text, not connectors over text, so every
diagram is still checked by eye in a rendered PNG.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aws_arch import Diagram, MUTED, RED, GREEN  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POST = os.path.join(ROOT, "posts", "obs-003-runbook-vs-agent-remediation.html")
OUT = os.path.join(ROOT, "blog", "assets", "diagrams")


# ---------------------------------------------------------------- A
def decision():
    """The routing rule. Twelve lines of JSON, and the lab's only output."""
    d = Diagram(1020, 340,
                "The routing decision. An alarm arrives on a central event "
                "bus. If a rule matches a fault that already has a runbook, "
                "the event goes to Systems Manager Automation and is charged "
                "per step. If nothing matches, it goes to the Ops Agent and "
                "is charged per agent-hour.")
    d.component(40, 40, 230, 64, "Alarm arrives", "central event bus")
    d.component(400, 40, 240, 64, "Does a rule match?",
                "is this fault already known?")
    d.arrow(274, 72, 396, 72)

    d.component(210, 190, 320, 86, "SSM Automation",
                "AWS-ExtendEbsVolume, behind an approval", accent=GREEN)
    d.component(610, 190, 320, 86, "Ops Agent",
                "investigates, and may conclude: do nothing")

    d.arrow(480, 108, 380, 186)
    d.arrow(560, 108, 760, 186)
    d.note(345, 150, "yes", size=12, colour=GREEN)
    d.note(600, 150, "no", size=12)

    d.note(210, 292, "$0.004 measured, 41 seconds", size=12.5,
           weight="600", colour=GREEN)
    d.note(610, 292, "$1.68 measured, 3m 23s", size=12.5, weight="600")
    d.note(40, 318, "Same bus, same event shape.", size=11, colour=MUTED)
    d.assert_clean()
    return d


# ---------------------------------------------------------------- B
def endtoend():
    """Detection, ticket, notification, routing, both branches, close."""
    d = Diagram(1020, 700,
                "End to end. An alarm in a workload account reaches a "
                "central bus, where a Lambda opens a Jira issue and posts to "
                "Teams, and a rule sends known faults to an Automation "
                "runbook and the rest to the Ops Agent.")
    d.cloud(10, 18, 1000, 508)

    # ---- workload account
    d.group(34, 52, 290, 450, "Workload account")
    d.icon(58, 86, "ec2", "Instance", "CloudWatch agent")
    d.component(170, 82, 136, 58, "/data", "tagged", accent=RED)
    d.component(170, 154, 136, 54, "/data-unmanaged", "no tag")
    d.icon(58, 230, "cloudwatch", "Alarms", "disk, memory")
    d.icon(58, 325, "systems-manager", "Automation")
    d.icon(58, 412, "eventbridge", "Rule", "forward to hub")

    # ---- monitoring account
    d.group(356, 52, 630, 450, "Monitoring account")
    d.icon(380, 86, "eventbridge", "Central bus", "cross-account")
    d.icon(380, 186, "lambda", "Ticket", "Jira lifecycle")
    d.component(520, 80, 200, 60, "Routing rule",
                "known fault, or not?")
    d.arrow(460, 110, 516, 110)

    d.component(520, 180, 200, 58, "Jira + Teams",
                "issue opens, card posts", accent=GREEN)
    d.arrow(460, 209, 516, 209)

    d.icon(380, 300, "lambda", "Bridge", "HMAC signed")
    d.component(520, 294, 200, 62, "Ops Agent",
                "investigates, may decline")
    d.arrow(460, 325, 516, 325)

    d.arrow(620, 144, 620, 176)
    d.arrow(700, 112, 820, 112)
    d.icon(830, 86, "cloudtrail", "CloudTrail", "both branches")

    # branch A reaches back into the workload account to act
    d.arrow(560, 240, 560, 268)
    d.note(566, 252, "known", size=10.5, colour=GREEN)
    d.arrow(348, 345, 150, 345, colour=GREEN)
    d.arrow(150, 345, 150, 118, colour=GREEN)
    d.arrow(150, 118, 166, 118, colour=GREEN)
    d.note(170, 338, "grows the tagged volume only", size=10.5, colour=GREEN)

    # the forward hop
    d.arrow(110, 441, 340, 441)
    d.arrow(340, 441, 340, 110)
    d.arrow(340, 110, 376, 110)

    y = 556
    for text, colour in (
        ("Forwarding is two permissions and one rule per event type. The "
         "spoke rule needs events:PutEvents, the hub bus needs a resource", None),
        ("policy naming the spoke, and an alarm rule carries alarm events "
         "only. Each gap fails silently with the sender reporting success.", None),
        ("Branch A. AWS-ExtendEbsVolume snapshots, resizes and extends the "
         "filesystem in 41 seconds, behind one approval.", GREEN),
        ("Branch B. No native EventBridge target exists for an agent space, "
         "so this branch needs the signing bridge.", None),
        ("The issue closes on the alarm returning to OK. Closing on the "
         "runbook's own status marks unfixed faults as resolved.", None),
    ):
        d.note(34, y, text, size=11.5, colour=colour)
        y += 24

    d.note(34, y + 12,
           "Datadog could detect into the same bus; its trial had expired, so "
           "it is designed and not built.", size=11, colour=MUTED)
    d.assert_clean()
    return d


def main():
    os.makedirs(OUT, exist_ok=True)
    built = {}
    for name, fn in (("obs03-decision", decision),
                     ("obs03-endtoend", endtoend)):
        d = fn()
        built[name] = d.render()
        with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as fh:
            fh.write(built[name])
        print("  wrote %s.svg" % name)

    if "--post" in sys.argv:
        alts = {
            "obs03-decision":
                "Diagram: an alarm arrives on a central event bus. If a rule "
                "matches a fault that already has a runbook it goes to Systems "
                "Manager Automation, measured at $0.004 and 41 seconds. If "
                "nothing matches it goes to the Ops Agent, measured at $1.68 "
                "and three minutes twenty-three seconds.",
            "obs03-endtoend":
                "Diagram: a CloudWatch alarm in the workload account forwards "
                "to a central event bus, where a ticket Lambda opens a Jira "
                "issue and posts to Teams, then a routing rule sends known "
                "faults to an Automation runbook behind an approval and "
                "everything else to a bridge Lambda that wakes the Ops Agent. "
                "The issue is closed by the alarm returning to OK.",
        }
        if not os.path.exists(POST):
            print("  post does not exist yet; SVGs written, nothing swapped")
            return
        with open(POST, encoding="utf-8") as fh:
            html = fh.read()
        for name in built:
            marker = "<!-- %s -->" % name
            pat = re.compile(re.escape(marker) + r".*?" + re.escape(marker), re.S)
            if not pat.search(html):
                print("  WARN no marker for %s" % name)
                continue
            tag = ('<img src="/blog/assets/diagrams/%s.svg" alt="%s" '
                   'style="width:100%%;max-width:1020px">' % (name, alts[name]))
            html = pat.sub(marker + chr(10) + tag + chr(10) + marker, html)
        with open(POST, "w", encoding="utf-8") as fh:
            fh.write(html)
        print("  post updated")


if __name__ == "__main__":
    main()
