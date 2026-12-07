#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Observability Series architecture diagrams.

    python scripts/build_obs_diagrams.py            # write the SVG files
    python scripts/build_obs_diagrams.py --post     # also swap them into the post

Three diagrams, progressively detailed, because one picture carrying hub and
spoke accounts, the trigger chain, IAM trust, three SaaS integrations and the
approval gate was unreadable at any size.

    A  conceptual   what the solution does, in a few seconds
    B  technical    the components that exist, and the trust boundaries
    C  lifecycle    what ran on its own, what needed a human, what never ran

Same convention as the AWS lab diagrams: official service icons, an AWS Cloud
boundary, account groupings and numbered steps, via aws_arch.py.

Three rules this file keeps, because the first version broke all three:
  * Nothing appears that was not implemented. Proposed paths are drawn dashed
    in RED and labelled as proposed.
  * Datadog is drawn as registered-but-unused. The agent did not query it
    during either investigation -- see docs/LAB_REPORT.md.
  * assert_clean() catches text colliding with text, not lines crossing text,
    so every connector is checked by eye in a rendered PNG before shipping.
"""
from __future__ import annotations

import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aws_arch import Diagram, MUTED, RED, GREEN  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POST = os.path.join(ROOT, "posts",
                    "obs-001-ops-agent-autonomous-investigations.html")
LAB = os.path.join(os.path.dirname(ROOT), "AWS-Infrastructure-Projects",
                   "AWS-Platform-Engineering-Lab", "observability",
                   "01-ops-agent-autonomous-investigations", "docs", "blog")


# ---------------------------------------------------------------- A
def conceptual():
    """Six stages, no services. Has to survive phone width."""
    d = Diagram(1020, 250,
                "Conceptual flow: an infrastructure failure raises a monitoring "
                "alarm, which starts an agent investigation. The agent produces "
                "a root cause analysis, records it in incident management, and "
                "a human decides what action to take.")
    stages = [
        ("Infrastructure", "fails", RED),
        ("Monitoring", "raises an alarm", None),
        ("Agent", "investigates, read-only", None),
        ("Root cause", "evidence and analysis", None),
        ("Incident record", "ServiceNow, Teams", None),
        ("Human", "decides the action", GREEN),
    ]
    x, w, gap = 20, 146, 20
    for i, (title, sub, accent) in enumerate(stages):
        cx = x + i * (w + gap)
        d.component(cx, 80, w, 64, title, sub, accent=accent)
        if i:
            d.arrow(cx - gap - 2, 112, cx - 4, 112)
    d.note(20, 190, "Everything left of the human is read-only. No "
                    "infrastructure changed at any point in this lab.",
           size=12, colour=MUTED)
    d.assert_clean()
    return d


# ---------------------------------------------------------------- B
def technical():
    """What was deployed, and the trust boundaries between the pieces."""
    d = Diagram(1020, 640,
                "Technical architecture. In the spoke account a Lambda function "
                "fails and fills an SQS dead-letter queue, and a CloudWatch "
                "alarm fires. In the hub account an EventBridge rule invokes a "
                "bridge Lambda that posts to the agent space webhook. The agent "
                "assumes two separate cross-account roles in the spoke, one "
                "read-only and one for approved actions, both constrained by "
                "SourceAccount and SourceArn. It writes to ServiceNow and "
                "Microsoft Teams. Datadog is registered as an MCP capability "
                "provider but was not queried during the investigations.")
    d.cloud(14, 14, 992, 486)

    # --- spoke -------------------------------------------------------
    d.group(36, 52, 300, 252, "Spoke account - workload")
    d.icon(60, 92, "lambda", "AWS Lambda", "dlq-validator", size=40)
    d.arrow(112, 112, 188, 112)
    d.step(150, 84, "1")
    d.icon(196, 92, "sqs", "Amazon SQS", "dead-letter queue", size=40)
    d.icon(60, 208, "dynamodb", "DynamoDB", "1 WCU provisioned", size=40)
    d.icon(196, 208, "cloudwatch", "CloudWatch", "alarm: DLQ not empty", size=40)
    d.arrow(216, 172, 216, 202)

    # --- hub ---------------------------------------------------------
    d.group(368, 52, 616, 252, "Hub account - agent space")
    d.icon(398, 208, "eventbridge", "EventBridge", "rule, scoped", size=40)
    d.arrow(296, 228, 390, 228)
    d.step(343, 200, "2")
    d.icon(556, 208, "lambda", "AWS Lambda", "alarm bridge", size=40)
    d.arrow(450, 228, 548, 228)
    d.step(499, 200, "3")
    d.component(660, 198, 302, 60, "Agent space webhook",
                "bearer token, schema-validated")
    d.arrow(608, 228, 654, 228)
    d.step(631, 200, "4")
    d.component(660, 86, 302, 62, "AWS DevOps Agent",
                "investigates; proposes; executes only on approval")
    d.arrow(811, 192, 811, 154)

    # --- the trust boundary that actually matters --------------------
    d.group(368, 330, 616, 150,
            "Cross-account trust: sts:AssumeRole + sts:SetSourceIdentity",
            dashed=True)
    d.component(392, 370, 272, 76, "DevOpsAgent-ReadOnly-Spoke",
                "logs, metrics, tags, CloudTrail")
    d.component(692, 370, 268, 76, "DevOpsAgent-ElevatedAction-Spoke",
                "tag-gated; approval required", accent=GREEN)
    d.arrow(760, 264, 760, 364)
    d.step(760, 314, "5")
    d.note(392, 466, "Both roles pin aws:SourceAccount and aws:SourceArn to the "
                     "agent space - confused-deputy protection.",
           size=10.5, colour=MUTED)

    # --- outside the cloud ------------------------------------------
    d.component(36, 526, 206, 60, "ServiceNow", "incident + RCA work note")
    d.component(260, 526, 206, 60, "Microsoft Teams", "on-call channel")
    d.component(484, 526, 262, 60, "Datadog (MCP provider)",
                "registered; not used in investigations")
    d.arrow(368, 300, 162, 518)
    d.step(265, 409, "6")
    d.note(36, 610, "Datadog is not an independent source here: its AWS "
                    "integration forwards CloudWatch and CloudTrail data.",
           size=10.5, colour=MUTED)
    d.assert_clean()
    return d


# ---------------------------------------------------------------- C
def lifecycle():
    """Autonomous vs approved vs never executed. The honest picture."""
    d = Diagram(1020, 450,
                "Investigation and action lifecycle. Receiving the alarm, "
                "gathering evidence, correlating it across accounts and "
                "producing the root cause ran autonomously and read-only. "
                "Writing the ServiceNow note and posting to Teams each required "
                "a separate human approval, and did execute. Infrastructure "
                "remediation was proposed by the agent but never approved or "
                "executed in this lab.")

    d.group(20, 40, 470, 200, "Autonomous - read-only, no human", dashed=True)
    d.component(44, 80, 196, 56, "Alarm received", "schema-validated webhook")
    d.component(268, 80, 196, 56, "Evidence gathered", "logs, metrics, CloudTrail")
    d.arrow(244, 108, 262, 108)
    d.component(44, 162, 196, 56, "Correlated", "across 3 accounts")
    d.component(268, 162, 196, 56, "Root cause", "independently verified")
    d.arrow(244, 190, 262, 190)
    d.note(44, 262, "4m 46s unattended, 114 journal records.", size=11,
           colour=MUTED)

    d.group(530, 40, 470, 200, "Human approval required", dashed=True)
    d.component(554, 80, 190, 56, "Approval card", "tool, arguments, blast radius")
    d.icon(792, 72, "user", "Approver", "named in CloudTrail", size=40)
    d.arrow(748, 108, 784, 108)
    d.component(554, 162, 420, 56, "Executed: ServiceNow note, Teams post",
                "single-use, argument-pinned", accent=GREEN)
    d.arrow(650, 140, 650, 156)
    d.arrow(290, 140, 226, 158)
    d.arrow(468, 190, 548, 126)

    d.component(268, 322, 470, 60, "Proposed: DLQ purge, DynamoDB capacity change",
                "never approved, never executed", accent=RED)
    d.arrow(650, 224, 650, 316, colour=RED, dashed=True)
    d.note(268, 406, "The elevated role and its tag-gated policy were deployed. "
                     "No directed action ever ran against infrastructure.",
           size=11, colour=RED)
    d.assert_clean()
    return d


BUILDERS = [("conceptual", conceptual), ("technical", technical),
            ("lifecycle", lifecycle)]


def main():
    out = {}
    for name, fn in BUILDERS:
        svg = fn().render()
        out[name] = svg
        if os.path.isdir(LAB):
            p = os.path.join(LAB, "architecture-%s.svg" % name)
            io.open(p, "w", encoding="utf-8", newline="\n").write(svg)
            print("  wrote %-30s %6d chars" % (os.path.basename(p), len(svg)))
    if "--post" in sys.argv:
        t = io.open(POST, encoding="utf-8").read()
        n = 0
        for name, _ in BUILDERS:
            a, b = "<!--diagram:%s-->" % name, "<!--/diagram:%s-->" % name
            if a not in t or b not in t:
                print("  no marker pair for %s" % name)
                continue
            t = t[:t.index(a) + len(a)] + "\n" + out[name] + "\n" + t[t.index(b):]
            n += 1
        io.open(POST, "w", encoding="utf-8", newline="\n").write(t)
        print("  swapped %d diagram(s) into the post" % n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
