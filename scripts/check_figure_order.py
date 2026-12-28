#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No screenshot of live state may appear before the step that deploys it.

    python scripts/check_figure_order.py                 # every lab-week post
    python scripts/check_figure_order.py week-18         # one post
    python scripts/check_figure_order.py --self-test     # prove it can fail

Why this exists
---------------
A reader following "How We Built It" in order hits a console screenshot showing
a resource that, at that point in the post, does not exist yet. Week 6 learned
this and wrote it down. Week 18 shipped it twice in one day -- a Pod Identity
console page under Step 2, before the Step 3 that creates the cluster, then a
kubectl listing of live namespaces under Step 1, which is an authoring step.
Week 17 shipped it too: live server output under "Step 3 - Write four tools",
before Step 4 deploys anything. Jay found every one of them by reading.

What it checks, and why not the obvious thing
---------------------------------------------
The first version required capture numbers to ascend through the narrative, on
the theory that captures are numbered in build order. Run across the archive it
flagged 12 posts and 11 of them were fine: a figure captured eighth can
legitimately be discussed tenth, and "Cap the query spend" belongs at the end of
a post no matter when its screenshot was taken. A rule that is wrong eleven
times out of twelve teaches people to ignore red, and then it catches nothing.

So this encodes the real invariant instead. Everything in these posts becomes
real at the deploy step, so a figure ABOVE that step is showing state that does
not exist yet. Below it, order carries no such claim and is left alone.

The escape hatch, which has to be used deliberately
---------------------------------------------------
Some steps genuinely precede the deploy and have console state of their own --
enabling Organizations trusted access, reading an org policy, registering an
OAuth client. Mark those figures explicitly:

    <figure class="screenshot" data-prereq>

That is a claim that the state shown exists before any Terraform runs. It is one
word, it shows up in the diff, and it can be argued with -- which is the whole
difference between an exception and an oversight.
"""
import argparse
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB_POST = re.compile(r"week-\d+-")

# Posts that predate the master standard and use a demo-then-how-to shape:
# the opening figures show the finished product, and the build lives in a
# later "Phases" section. Named one by one, with the reason, because a
# pattern-based skip is exactly how this check came to read zero posts.
PRE_STANDARD = {
    "week-1-from-ticket-to-ec2-in-6-minutes-enterprise-self-servi.html":
        "AWS week 1: Steps 1-2 are a product demo, Phases 1-7 are the build. "
        "The ServiceNow figure is not pre-deploy state either - that item is "
        "configured in Phase 5 - so data-prereq would be a false claim. "
        "Re-check when the post is migrated.",
}

# Lab posts whose build section names no deploy or apply step at all.
#
# Measured 2026-12-08: 45 of 57. For every one of them `deploy_step` returns
# None, `premature_figures` returns [], and this check passes without having
# examined a single figure - while printing a line that reads as though it
# had. That is how a figure-order defect reached a published post on the very
# week this file was pointed at it.
#
# A lab post deploys something; if its build section never says where, the
# order this check exists to police is not expressible. So from now on that
# is a FAILURE for any post not named below. These are grandfathered because
# they are already published and retro-fitting a heading to 45 posts is a
# different job - but they are named, so the gap is a recorded fact rather
# than silence.
NO_DEPLOY_STEP = {
    "week-01-gcp-landing-zone.html",
    "week-02-keyless-ci.html",
    "week-03-org-policy-guardrails.html",
    "week-04-shared-vpc.html",
    "week-05-project-factory.html",
    "week-06-billing-export.html",
    "week-07-asset-inventory.html",
    "week-08-iam-deny.html",
    "week-09-ecs-fargate-self-service.html",
    "week-09-sa-lifecycle.html",
    "week-10-centralized-logging.html",
    "week-10-group-access.html",
    "week-10-opentelemetry.html",
    "week-11-jit-access.html",
    "week-11-managed-prometheus.html",
    "week-11-security-hub-guardduty.html",
    "week-12-config-compliance-automation.html",
    "week-12-detections-as-code.html",
    "week-12-secret-management.html",
    "week-13-diagnostic-settings-at-scale.html",
    "week-13-waf-shield-protection.html",
    "week-14-postgres-no-passwords.html",
    "week-14-vpc-flow-logs-intelligence.html",
    "week-15-cloudtrail-audit-forensics.html",
    "week-15-golden-path.html",
    "week-16-devops-agent-investigations.html",
    "week-16-sql-failover-group.html",
    "week-17-mcp-platform-ops.html",
    "week-18-eks-self-service.html",
    "week-19-gitops-argocd.html",
    "week-2-automating-postgresql-provisioning-with-servicenow-an.html",
    "week-20-eventbridge-accountable-bus.html",
    "week-21-bluegreen-ecs.html",
    "week-22-container-image-security.html",
    "week-23-service-networking-lattice.html",
    "week-24-chaos-engineering-fis.html",
    "week-25-serverless-microservices.html",
    "week-26-dynamodb-tenant-isolation.html",
    "week-27-elasticache-valkey.html",
    "week-28-rds-multi-region-failover.html",
    "week-29-dms-migration-validation.html",
    "week-3-self-service-ec2-fleet-patching-with-aws-ssm.html",
    "week-30-ebs-snapshot-protection.html",
    "week-4-building-a-fleet-intelligence-platform-with-aws-glue-.html",
    "week-7-iam-identity-center-sso-multi-account-permission-sets.html",
}

# The heading that turns a plan into infrastructure. Matching a bare "deploy"
# is not enough: Week 5 names its deploy step "Push to GitHub and apply via HCP"
# and its NEXT step "Test immediately after deploy", so a loose match picked the
# verification step as the boundary and flagged three innocent figures.
DEPLOY_H3 = re.compile(r"<h3>([^<]*(?:\bdeploy\w*\b|\bapply\b)[^<]*)</h3>", re.I)
# Headings that talk about the deploy without being it.
# "what" was added 2026-11-15: every lab post opens its build section with a
# "What was deployed" summary table, and that heading matched the deploy verb.
# The boundary landed at the top of the section, so no figure could ever sit
# above it and the check passed every post it was pointed at.
NOT_DEPLOY = re.compile(r"\b(what|test|verif\w*|confirm|watch|after|once)\b", re.I)
FIGURE = re.compile(r"<figure[^>]*>.*?</figure>", re.S)


def deploy_step(narrative):
    """Position of the heading where the infrastructure comes into existence."""
    for m in DEPLOY_H3.finditer(narrative):
        if not NOT_DEPLOY.search(m.group(1)):
            return m.start()
    # Some labs configure an existing service directly. Only fall back to
    # versioning activation when no explicit deployment heading was found.
    activation = re.search(
        r"<h3>(?:Step\s+)?(?:\d+[.)]\s+)?(?:turn (?:blob )?versioning on|enable (?:blob )?versioning)"
        r"(?: before anything else)?</h3>", narrative, re.I)
    return activation.start() if activation else None


def build_narrative(html):
    """The 'How We Built It' region, bounded by section ids.

    Bounded by ids and NOT by heading text: the first version split on the
    literal "Challenges &mdash;", which also appears in every post's table of
    contents, so it returned the region ABOVE the article, found no figures and
    passed the exact page it was written to reject.

    Returns "" when the section cannot be located. Callers must treat that as a
    failure, never as "nothing to check".
    """
    # "implementation" was added 2026-11-15: the master standard renamed this
    # section on 2026-10-25 and this pattern was not updated, so every migrated
    # post was skipped. The check reported green while examining ZERO posts.
    m_start = re.search(r'id="(?:how|build|how-we-built-it|implementation)"', html)
    if not m_start:
        return ""
    region = html[m_start.start():]
    m_end = re.search(r'id="(?:challenges|validation)"', region)
    return region[:m_end.start()] if m_end else region


def premature_figures(narrative):
    """Figures sitting above the deploy step without a data-prereq marker.

    Returns [(figure_number_or_'?', alt_text)]. Empty when the post has no
    deploy step, since then there is no boundary to violate.
    """
    pos = deploy_step(narrative)
    if pos is None:
        return []
    offenders = []
    for fig in FIGURE.finditer(narrative[:pos]):
        block = fig.group(0)
        if re.search(r"\bdata-prereq\b", block):
            continue
        num = re.search(r"screenshots/(\d+)", block)
        alt = re.search(r'alt="([^"]*)"', block)
        offenders.append((num.group(1) if num else "?",
                          (alt.group(1) if alt else "")[:70]))
    return offenders


# A walkthrough post numbers its figures in the order the reader acts, so inside
# the build section they must ASCEND. This rule is scoped, because the obvious
# unscoped version was tried and rejected: run across the archive it flagged 12
# posts and 11 were fine -- with four or five figures, one captured eighth can
# legitimately be discussed second.
#
# What changed is the shape of the posts. Under console-first (GCP from week 16)
# the figures ARE the walkthrough: one per choice the reader makes, twenty-odd
# per week, each tied to the step it belongs to. There, an inversion means the
# post shows an outcome before the step that produces it.
#
# The scope is measured, not declared. Figure counts in the build section across
# every lab post, 2026-12-17:
#
#     0-7 figures ..... 63 posts   (old 4-7 budget; ordering carries no claim)
#     8+ figures ......  2 posts   (week 16: 12, week 17: 19 -- console-first)
#
# Nothing sits between 7 and 12, so the threshold has a five-figure buffer on
# both sides. An opt-in list was rejected: that is exactly how this file came to
# examine zero posts for six weeks.
WALKTHROUGH_MIN_FIGURES = 8


def figure_sequence(narrative):
    """Capture numbers in document order, consecutive duplicates collapsed.

    A figure contributes its number twice -- once for the <img>, once for the
    "Full size" link to the same file -- so the raw list reads 1,1,2,2 and every
    comparison against the previous element is a tie. Collapsing runs is what
    makes an inversion detectable at all.
    """
    nums = []
    for fig in FIGURE.finditer(narrative):
        m = re.search(r"screenshots/(?:[\w-]+/)?(\d+)", fig.group(0))
        if m:
            n = int(m.group(1))
            if not nums or nums[-1] != n:
                nums.append(n)
    return nums


def out_of_order_figures(narrative):
    """[(higher, lower)] where a figure is followed by a lower-numbered one.

    Empty for posts below the walkthrough threshold: there, figure order is a
    presentation choice and this rule has nothing to say about it.
    """
    seq = figure_sequence(narrative)
    if len(seq) < WALKTHROUGH_MIN_FIGURES:
        return []
    return [(seq[i], seq[i + 1]) for i in range(len(seq) - 1)
            if seq[i + 1] < seq[i]]


def _fig(num, extra=""):
    return ('<figure class="screenshot"%s><img src="screenshots/%s-x.png" '
            'alt="a"></figure>' % (extra, num))


def self_test():
    """Prove each rule rejects a known-bad page before any result is trusted.

    Why: on 2026-09-12 the first version of this rule shipped in a form that
    could not fail -- it sliced the page on heading text that also appears in
    the table of contents, examined the region above the article, found nothing
    and passed. It passed the exact page it existed to reject, and the run that
    printed "all checks passed" was believed. A green from a rule nobody has
    seen fail is an assumption wearing a checkmark.
    """
    toc = '<nav><a href="#challenges">Challenges &mdash; What Went Wrong</a></nav>'
    tail = '<div id="challenges">' + _fig("99") + '</div>'
    deploy = "<h3>Step 3 &mdash; Deploy it</h3>"

    bad = toc + '<div id="how"><h3>Step 1</h3>' + _fig("09") + deploy + _fig("01") + '</div>' + tail
    good = toc + '<div id="how"><h3>Step 1</h3>' + deploy + _fig("09") + _fig("01") + '</div>' + tail
    excused = toc + '<div id="how"><h3>Step 1</h3>' + _fig("09", " data-prereq") + deploy + '</div>' + tail
    nodeploy = toc + '<div id="how"><h3>Step 1</h3>' + _fig("09") + '</div>' + tail

    activation = "<h3>1. Turn versioning on before anything else</h3>"
    cases = [
        ("versioning starts a configuration-only lab", deploy_step(activation) == 0),
        ("still rejects premature versioning evidence", bool(premature_figures(_fig("09") + activation))),
        ("explicit deployment takes precedence", deploy_step(activation + deploy) == len(activation)),
        ("rejects a figure above the deploy step",
         premature_figures(build_narrative(bad)) != []),
        ("is not fooled by the table of contents",
         "screenshots/09-x.png" in build_narrative(bad)),
        ("stops at the Challenges section",
         "99-x" not in build_narrative(good)),
        ("accepts figures below the deploy step, in any order",
         premature_figures(build_narrative(good)) == []),
        ("accepts a figure marked data-prereq",
         premature_figures(build_narrative(excused)) == []),
        ("says nothing when a post has no deploy step",
         premature_figures(build_narrative(nodeploy)) == []),
        # The gap that let a real defect through: premature_figures is silent
        # without a deploy step, so main() must refuse rather than pass.
        ("a post with no deploy step is detectable",
         deploy_step(build_narrative(nodeploy)) is None),
        ("a named deploy step is still found",
         deploy_step(build_narrative(good)) is not None),
        ("treats a missing build section as failure",
         build_narrative('<div id="other"><figure></figure></div>') == ""),
        ("finds the master-standard implementation section",
         "screenshots/09-x.png" in build_narrative(
             '<div id="implementation"><h3>Step 1</h3>' + _fig("09")
             + '<h3>Step 2 &mdash; Deploy it</h3></div>')),
        ("stops at the validation section",
         "99-x" not in build_narrative(
             '<div id="implementation"><h3>Step 1 &mdash; Deploy it</h3></div>'
             '<div id="validation">' + _fig("99") + '</div>')),
        # Week 5 calls its deploy "Push to GitHub and apply via HCP" and the
        # step after it "Test immediately after deploy". A loose match picked
        # the second one and flagged three innocent figures.
        ("does not mistake a verification step for the deploy",
         premature_figures(
             '<div id="how"><h3>Step 8 &mdash; Push to GitHub and apply via HCP</h3>'
             + _fig("01") +
             '<h3>Step 9 &mdash; Test immediately after deploy</h3>'
             + _fig("05") + '</div>') == []),
        ("is not fooled by a 'What was deployed' summary heading",
         premature_figures(
             '<div id="implementation"><h3>What was deployed</h3>'
             + _fig("02") +
             '<h3>Step 4 &mdash; Deploy it</h3></div>') != []),
        ("still finds the deploy when it is named plainly",
         premature_figures(
             '<div id="how"><h3>Step 1</h3>' + _fig("07") +
             '<h3>Step 2 &mdash; Deploy via HCP Terraform</h3></div>') != []),
    ]
    # --- the ascending rule, scoped to walkthrough posts -------------------
    def _walk(nums):
        """A build section with len(nums) figures in the given order."""
        return build_narrative(
            '<div id="implementation"><h3>Step 1 &mdash; Deploy it</h3>'
            + "".join(_fig("%02d" % n) for n in nums)
            + '</div><div id="validation"></div>')

    asc = list(range(1, 10))                    # 9 figures, ascending
    inv = [1, 2, 3, 8, 4, 5, 6, 7, 9]           # week 17's defect: 08 before 04
    small = [3, 1, 2]                           # 3 figures, out of order

    cases += [
        ("rejects an inversion in a walkthrough post",
         out_of_order_figures(_walk(inv)) == [(8, 4)]),
        ("accepts an ascending walkthrough",
         out_of_order_figures(_walk(asc)) == []),
        # The reason the unscoped version of this rule was rejected: with a
        # handful of figures, discussion order is not capture order and 11 of
        # the 12 posts it flagged were fine.
        ("says nothing about a short post out of order",
         out_of_order_figures(_walk(small)) == []),
        ("the threshold is the only thing separating those two",
         out_of_order_figures(_walk([1, 2, 3, 8, 4, 5, 6])) == []
         and out_of_order_figures(_walk([1, 2, 3, 8, 4, 5, 6, 7])) != []),
        # A figure contributes its number twice (img, then "Full size" link).
        # Without collapsing runs every comparison is a tie and no inversion is
        # ever visible -- the rule would pass everything.
        ("collapses the duplicate number each figure emits",
         figure_sequence(_walk([1, 2, 3])) == [1, 2, 3]),
        ("counts figures, not the repeats, against the threshold",
         len(figure_sequence(_walk(asc))) == 9),
    ]

    dead = [l for l, ok in cases if not ok]
    for label, ok in cases:
        print("  [%s] %s" % ("PASS" if ok else "DEAD", label))
    if dead:
        print("\n%d rule(s) DO NOT WORK. Their green means nothing." % len(dead))
        return 1
    print("\nAll %d self-tests passed - this check can actually fail." % len(cases))
    return 0


def self_test_quiet():
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        return self_test()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts", nargs="*", help="substring of a post filename")
    ap.add_argument("--series", help="ignored; accepted for prepublish.py")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    # A rule that cannot fail is worse than no rule, so prove it works first.
    if self_test_quiet():
        print("ABORTING: this check's own rules do not work. Run --self-test.")
        return 2

    paths = [p for p in sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")))
             if LAB_POST.search(os.path.basename(p))]
    if args.posts:
        wanted = paths
        paths = [p for p in paths if any(s in os.path.basename(p) for s in args.posts)]
        # An explicit filter that selects nothing is a typo, not a clean run.
        # Passing a PATH rather than a filename substring ("posts/week-15-x.html")
        # matches no basename, and the check then printed "0 lab post(s)
        # checked" over a zero exit - green from an empty population, which is
        # the failure this file already carries two scars from.
        unmatched = [s for s in args.posts
                     if not any(s in os.path.basename(p) for p in wanted)]
        if unmatched:
            print("No lab post matches: %s" % ", ".join(unmatched))
            print("Give a filename SUBSTRING, not a path - e.g. week-15-global.")
            return 1

    failures, checked = [], 0
    for path in paths:
        name = os.path.basename(path)
        if name in PRE_STANDARD:
            print("  [excl] %-52s %s" % (name, PRE_STANDARD[name][:60]))
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            narrative = build_narrative(fh.read())
        if not narrative:
            # Never a skip. A section this cannot locate is a section it cannot
            # police, and a silent skip is how it passed 53 posts while reading
            # none of them.
            failures.append(name)
            print('  [FAIL] %-52s no build section found (looked for how / '
                  'build / how-we-built-it / implementation)' % name)
            continue
        if deploy_step(narrative) is None and name not in NO_DEPLOY_STEP:
            # Not "nothing to check" - the thing this check measures against
            # does not exist. Silence here is how the rule stopped applying.
            failures.append(name)
            print('  [FAIL] %-52s build section names no deploy/apply step, '
                  'so figure order cannot be checked at all' % name)
            continue
        checked += 1
        bad = premature_figures(narrative)
        inverted = out_of_order_figures(narrative)
        if bad or inverted:
            failures.append(name)
            print("  [FAIL] %s" % name)
            for num, alt in bad:
                print("           figure %s above the deploy step: %s" % (num, alt))
            for hi, lo in inverted:
                print("           figure %02d appears before figure %02d - a "
                      "walkthrough must ascend" % (hi, lo))
        else:
            print("  [ ok ] %s" % name)

    print()
    if failures:
        print("%d post(s) show a figure out of place." % len(failures))
        print("Above the deploy step: move it below, or -- if the state really")
        print("does exist beforehand -- mark it <figure ... data-prereq>.")
        print("Out of ascending order: a reader meets the figures in the order")
        print("they are numbered, so renumber or re-place, never both silently.")
        return 1
    if not checked:
        print("0 lab posts checked. That is not a pass - nothing was examined.")
        return 1
    print("%d lab post(s) checked, no figure precedes its deploy step." % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
