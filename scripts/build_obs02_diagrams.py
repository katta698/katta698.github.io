#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Observability Series #2 architecture diagrams.

    python scripts/build_obs02_diagrams.py            # write the SVG files
    python scripts/build_obs02_diagrams.py --post     # also swap them into the post

Lab 02 is not lab 01 with a different fault. The alarm is in the spoke rather
than the hub, so the event has to cross an account boundary before anything
can read it; the webhook is HMAC rather than a bearer token; and the thing the
lab is actually about -- an approved action reaching real infrastructure --
only exists here. So these are its own diagrams, not a redraw.

    A  conceptual     the loop lab 01 left open, closed
    B  technical      what was deployed and where the account boundary falls
    C  authorisation  the two layers that decide, and the three places it stopped

Rules carried over from lab 01's diagrams:
  * Nothing appears that was not implemented.
  * Anything refused is drawn in RED and labelled with what refused it.
  * assert_clean() catches text colliding with text, not connectors crossing
    text, so every diagram is still checked by eye once rendered.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aws_arch import Diagram, MUTED, RED, GREEN  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POST = os.path.join(ROOT, "posts",
                    "obs-002-ops-agent-directed-remediation.html")
OUT = os.path.join(ROOT, "blog", "assets", "diagrams")


# ---------------------------------------------------------------- A
def conceptual():
    """The loop, closed. Six stages, no services, survives phone width."""
    d = Diagram(1020, 250,
                "Conceptual flow: a disk fills and raises a monitoring alarm, "
                "which starts an agent investigation with no human involved. "
                "The agent finds the cause and proposes a repair. A human "
                "approves each stage, the repair runs against real "
                "infrastructure, and recovery is confirmed from the metric "
                "rather than assumed.")
    stages = [
        ("Disk fills", "90% of 8 GiB", RED),
        ("Alarm", "crosses 85%", None),
        ("Agent", "investigates", None),
        ("Proposal", "grow the volume", None),
        ("Human", "approves each stage", GREEN),
        ("Repair", "volume and filesystem", GREEN),
    ]
    x, w, gap = 20, 146, 20
    for i, (title, sub, accent) in enumerate(stages):
        cx = x + i * (w + gap)
        d.component(cx, 80, w, 64, title, sub, accent=accent)
        if i:
            d.arrow(cx - gap - 2, 112, cx - 4, 112)
    d.note(20, 190,
           "Lab 01 stopped at the proposal. The last two boxes are what this "
           "lab adds, and the only ones that touch infrastructure.",
           size=12, colour=MUTED)
    d.assert_clean()
    return d


# ---------------------------------------------------------------- B
def technical():
    """What was deployed, and where the account boundary falls."""
    d = Diagram(1020, 620,
                "Technical architecture across two accounts. In the workload "
                "account an EC2 instance has two identical EBS volumes, one "
                "tagged for agent management and one not, and a CloudWatch "
                "alarm watches the tagged one. An EventBridge rule forwards "
                "the alarm to the monitoring account's event bus, where a "
                "bridge Lambda signs it with HMAC and posts it to the agent "
                "space webhook. The agent assumes roles back into the "
                "workload account to read, and to act once approved.")
    d.cloud(10, 10, 1000, 350)

    # ---- workload account
    d.group(34, 46, 420, 296, "Workload account (spoke)")
    d.icon(58, 86, "ec2", "obs02-app", "t3.small")
    d.component(186, 82, 118, 60, "/data", "8 GiB, tagged", accent=RED)
    d.component(318, 82, 122, 60, "/data-unmanaged", "8 GiB, no tag")

    d.icon(58, 206, "cloudwatch", "Alarm", "over 85%")
    d.icon(198, 206, "eventbridge", "Rule", "forward to hub")
    d.icon(338, 206, "systems-manager", "SSM", "xfs_growfs")
    d.arrow(134, 230, 192, 230)

    # ---- monitoring account
    d.group(486, 46, 500, 296, "Monitoring account (hub)")
    d.icon(510, 86, "eventbridge", "Default bus", "cross-account")
    d.icon(658, 86, "lambda", "Bridge", "HMAC-SHA256")
    d.icon(806, 86, "secrets-manager", "Secret", "signing key")
    d.arrow(586, 110, 652, 110)
    d.arrow(734, 110, 800, 110)

    d.component(510, 212, 286, 74, "Ops Agent space",
                "investigates, proposes, executes on approval")
    d.icon(846, 206, "user", "Approver", "per stage")
    d.arrow(690, 150, 690, 206)
    d.arrow(800, 248, 840, 248)

    # ---- the hop, and the way back
    #
    # The return path was two long elbows from the agent space back into the
    # spoke. Rendered, both ran straight through the "forward to hub" and
    # "xfs_growfs" labels, and one ended in empty space. Connectors crossing
    # text is the thing assert_clean cannot see. One short arrow in the gap
    # between the accounts says the same thing, and steps 4 and 5 below carry
    # the detail.
    # Routed by hand rather than with elbow(): every automatic route either
    # ran through the SSM icon or through the hub's "cross-account" sub-label.
    # This goes down into the clear band under the volumes, right through the
    # gap between the two accounts, then up and into the bus from the left.
    d.arrow(234, 202, 234, 192)
    d.arrow(234, 192, 470, 192)
    d.arrow(470, 192, 470, 112)
    d.arrow(470, 112, 506, 112)
    d.arrow(502, 318, 458, 318, colour=GREEN)
    d.note(462, 336, "assumes the elevated role", size=10.5, colour=GREEN)

    y = 386
    for text, colour in (
        ("1  The alarm state change leaves the workload account. CloudWatch "
         "emits it onto the local bus only, so without this rule nothing "
         "downstream ever sees it.", None),
        ("2  The hub bus invokes the bridge, which reshapes the alarm into the "
         "agent's incident schema and signs it with the key from Secrets "
         "Manager.", None),
        ("3  The agent opens an investigation on its own, reaches a root cause, "
         "and proposes a four-stage repair that waits for a human.", None),
        ("4  On approval it assumes the elevated role back into the workload "
         "account and resizes the tagged volume.", GREEN),
        ("5  Then it extends the filesystem over SSM, because a larger volume "
         "on its own still reports full.", GREEN),
    ):
        d.note(34, y, text, size=11.5, colour=colour)
        y += 26

    d.note(34, y + 10,
           "Nothing reaches the untagged volume at any point. Why that holds "
           "is the next diagram.",
           size=11, colour=MUTED)
    d.assert_clean()
    return d


# ---------------------------------------------------------------- C
def authorisation():
    """Two layers decide, and the three places this actually stopped."""
    d = Diagram(1020, 480,
                "Authorisation model. An organization service control policy "
                "sits above the identity policy. A call has to pass both. The "
                "tag-gated identity policy allowed the resize; the service "
                "control policy denied it outright, and the service control "
                "policy wins. Three separate permissions were missing when the "
                "repair first ran.")

    d.group(34, 40, 952, 118, "Organization (SCP)", dashed=False)
    d.icon(60, 72, "organizations", "SCP", "cost guardrail")
    d.component(230, 68, 360, 56, "Deny ec2:ModifyVolume",
                "Resource *, no tag condition", accent=RED)
    d.note(610, 78, "Evaluated first. An explicit Deny here", size=11.5)
    d.note(610, 96, "cannot be overridden by any identity policy.", size=11.5)

    d.group(34, 184, 952, 118, "Workload account (IAM)")
    d.icon(60, 216, "iam", "Elevated role", "tag-gated")
    d.component(230, 212, 360, 56, "Allow ec2:ModifyVolume",
                "where ops-agent-managed = true", accent=GREEN)
    d.note(610, 222, "Correctly configured, and not what", size=11.5)
    d.note(610, 240, "stopped anything.", size=11.5)

    d.arrow(410, 130, 410, 206, colour=RED)

    d.note(34, 330, "Where the repair actually stopped, three times:",
           size=12.5, weight="600")
    d.component(34, 356, 300, 62, "1  ec2:CreateSnapshot",
                "missing from the role entirely", accent=RED)
    d.component(360, 356, 300, 62, "2  ec2:ModifyVolume",
                "allowed by IAM, denied by the SCP", accent=RED)
    d.component(686, 356, 300, 62, "3  ssm:SendCommand",
                "missing from the role entirely", accent=RED)
    d.note(34, 436,
           "The role could perform the step that cannot be undone and not the "
           "one that undoes it. An unused permission looks exactly like a "
           "correct one.",
           size=11.5, colour=MUTED)
    d.assert_clean()
    return d


def main():
    os.makedirs(OUT, exist_ok=True)
    built = {}
    for name, fn in (("obs02-conceptual", conceptual),
                     ("obs02-technical", technical),
                     ("obs02-authorisation", authorisation)):
        d = fn()
        svg = d.render()
        built[name] = svg
        with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as fh:
            fh.write(svg)
        print("  wrote %s.svg" % name)

    if "--post" in sys.argv:
        # The series standard is a standalone SVG referenced with <img>, not
        # inline <svg>. Inlining passed every other diagram check and still
        # failed the one that asks whether a diagram exists at all.
        #
        # The style attribute below survives in posts/ and is stripped by
        # sync_blog.py when the page is rebuilt, so validate_arch_post still
        # warns that the diagram "should use style=width:100%". Architecture
        # posts keep theirs only because that series is externally_built and
        # never re-rendered. Leaving the attribute in: it is correct at source,
        # and the warning is about the pipeline rather than the post.
        alts = {
            "obs02-conceptual":
                "Diagram: a disk fills and raises an alarm, an agent "
                "investigates with no human involved, proposes a repair, a "
                "human approves each stage, and the repair runs.",
            "obs02-technical":
                "Diagram: an alarm in the workload account is forwarded to the "
                "monitoring account's event bus, where a bridge Lambda signs it "
                "and posts it to the agent space webhook. The agent assumes a "
                "role back into the workload account to resize the tagged "
                "volume and extend its filesystem over SSM.",
            "obs02-authorisation":
                "Diagram: an organization service control policy is evaluated "
                "above the tag-gated identity policy. The identity policy "
                "allows the volume resize and the service control policy denies "
                "it. Three permissions were missing when the repair first ran.",
        }
        widths = {"obs02-conceptual": 1020, "obs02-technical": 1020,
                  "obs02-authorisation": 1020}
        with open(POST, encoding="utf-8") as fh:
            html = fh.read()
        for name in built:
            marker = "<!-- %s -->" % name
            pat = re.compile(re.escape(marker) + r".*?" + re.escape(marker),
                             re.S)
            if not pat.search(html):
                print("  WARN no marker for %s in the post" % name)
                continue
            tag = ('<img src="/blog/assets/diagrams/%s.svg" alt="%s" '
                   'style="width:100%%;max-width:%dpx">'
                   % (name, alts[name], widths[name]))
            html = pat.sub(marker + chr(10) + tag + chr(10) + marker, html)
        with open(POST, "w", encoding="utf-8") as fh:
            fh.write(html)
        print("  post updated with <img> references")


if __name__ == "__main__":
    main()
