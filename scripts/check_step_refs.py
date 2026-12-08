#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every in-prose "Step N" reference must point at the step it names.

    python scripts/check_step_refs.py                 # every lab-week post
    python scripts/check_step_refs.py week-16          # one post
    python scripts/check_step_refs.py --self-test      # prove it can fail

Why this exists
---------------
GCP Week 16 renumbered its figures at publication, which moved the HCP apply
from one step to another. A cross-reference reading "the apply at Step 4 is
what actually created everything, and Step 5 onwards is the result" was left
behind. Both halves were then false: the apply figure had become Step 5, and
"created everything" skipped the apply at Step 1. A reader asked whether the
first four steps were manual -- which is what that sentence says.

Nothing caught it. The figures ascended, every figure had a note, the deploy
step existed, and the numbers inside the prose were never compared against the
headings they referred to.

What it checks
--------------
1. A prose "Step N" resolves to an <h3>Step N heading that exists.
2. A reference that CLAIMS A DEPLOY at some step -- "the apply at Step 4",
   "applies at Steps 1, 5 and 8" -- lands on a heading that names an apply or
   a deploy. A sentence asserting where infrastructure gets built is the one
   most worth being right, and the one a renumber breaks silently.

Rule 2 is the point. Rule 1 alone would have passed the defect above: Step 4
existed, it just was not the apply.
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(HERE, "posts")

LAB = re.compile(r"week-\d+", re.I)
STEP_H3 = re.compile(
    r"<h3>\s*Step\s+(\d+)\s*(?:&mdash;|&ndash;|-|—)?\s*([^<]*)</h3>", re.I)
NUMS = r"(?:\d+)(?:\s*(?:,|and|&amp;)\s*\d+)*"
PROSE_STEP = re.compile(r"Steps?\s+(%s)" % NUMS, re.I)
DEPLOY_WORD = re.compile(r"appl(?:y|ies|ied)|deploy\w*", re.I)

# A deploy CLAIM is a verb grammatically bound to the number, not merely near
# it. The first version scored a 160-character window and was wrong on all five
# posts it flagged: it picked the verb out of a neighbouring clause, out of a
# figure caption two tags away, and once out of the service-account name
# "tf-apply". A rule wrong five times out of five teaches people to ignore red.
#
# Three constructions, all requiring the verb to attach to the reference, and
# none of them crossing a tag or a clause boundary ([^.;<]):
CLAIMS = (
    # "the apply at Step 4", "that deploy in Step 7"
    re.compile(r"(?:the|that|this)\s+(?:%s)\s+(?:at|in|of)\s+Steps?\s+(%s)"
               % (DEPLOY_WORD.pattern, NUMS), re.I),
    # "built by three applies, at Steps 1, 5 and 8"
    re.compile(r"(?:%s)[^.;<]{0,25}?\bat\s+Steps?\s+(%s)"
               % (DEPLOY_WORD.pattern, NUMS), re.I),
    # "Step 5 is the apply"
    re.compile(r"\bSteps?\s+(%s)\s+(?:is|was)\s+(?:the\s+)?(?:%s)"
               % (NUMS, DEPLOY_WORD.pattern), re.I),
)


def step_headings(html):
    """{number: heading text} for every <h3>Step N heading in the post."""
    out = {}
    for m in STEP_H3.finditer(html):
        out[int(m.group(1))] = m.group(2).strip()
    return out


def strip_headings(html):
    """The post with step headings blanked, so a heading is not its own ref."""
    return STEP_H3.sub(lambda m: " " * len(m.group(0)), html)


def _nums(blob):
    return [int(n) for n in re.findall(r"\d+", blob)]


def bad_refs(html):
    """[(kind, number, detail)] for references that do not hold.

    kind is 'missing' (no such step) or 'not-a-deploy' (the sentence says a
    deploy happens there and the heading does not name one).
    """
    heads = step_headings(html)
    if not heads:
        return []
    body = strip_headings(html)
    out = []
    # Rule 1: every mention must resolve to a step that exists.
    for m in PROSE_STEP.finditer(body):
        for n in _nums(m.group(1)):
            if n not in heads:
                out.append(("missing", n, "no <h3>Step %d in the post" % n))
    # Rule 2: a mention that claims a deploy must land on one.
    for rx in CLAIMS:
        for m in rx.finditer(body):
            for n in _nums(m.group(1)):
                if n in heads and not DEPLOY_WORD.search(heads[n]):
                    out.append(("not-a-deploy", n,
                                'claimed as an apply/deploy, but Step %d is "%s"'
                                % (n, heads[n][:60])))
    seen, uniq = set(), []
    for item in out:
        if item not in seen:
            seen.add(item)
            uniq.append(item)
    return uniq


def _post(steps, prose):
    """Minimal post: steps is [(n, heading)], prose is appended text."""
    html = ""
    for n, h in steps:
        html += "<h3>Step %d &mdash; %s</h3>\n<p>filler</p>\n" % (n, h)
    return html + "<p>%s</p>" % prose


def self_test():
    """Prove each rule rejects a known-bad page before any result is trusted."""
    cases = []

    steps = [(1, "Apply one: just the probe"),
             (4, "The gateway form, and the choices it asks for"),
             (5, "Apply two, and the run history for all three")]
    cases.append((
        "an apply claimed at a step that is a form",
        _post(steps, "The apply at Step 4 is what actually created everything."),
        True))
    cases.append((
        "the same sentence pointing at the real apply step",
        _post(steps, "The apply at Step 5 is what created the gateway."),
        False))

    cases.append((
        "a reference to a step that does not exist",
        _post([(1, "Apply one")], "See Step 9 for the teardown."),
        True))

    cases.append((
        "a plain cross-reference to a form step",
        _post([(1, "Apply one"), (4, "The gateway form")],
              "The field is the one shown at Step 4."),
        False))

    steps2 = [(1, "Apply one: just the probe"),
              (5, "Apply two, and the run history"),
              (7, "The gap")]
    cases.append((
        "a list of apply steps including one that is not an apply",
        _post(steps2, "Everything is built by three applies, at Steps 1, 5 and 7."),
        True))
    cases.append((
        "the same list with every number an apply",
        _post([(1, "Apply one"), (5, "Apply two"), (8, "Apply three")],
              "Everything is built by three applies, at Steps 1, 5 and 8."),
        False))

    cases.append((
        "a post with no step headings at all",
        "<p>Prose mentioning Step 3 with no steps anywhere.</p>",
        False))

    # The two false positives the proximity version produced. Both are correct
    # prose and must stay green, or the check gets ignored.
    cases.append((
        "a negated claim: these steps deploy NOTHING",
        _post([(1, "Apply one"), (2, "Confirm it has no way out"),
               (3, "The router form"), (4, "The gateway form"), (5, "Apply two")],
              "Built by applies at Steps 1 and 5; Steps 2, 3 and 4 deploy nothing."),
        False))
    cases.append((
        "a deploy verb in a neighbouring tag, not bound to the number",
        _post([(4, "Two identities, split by run phase")],
              'page showing tf-apply, both enabled.</figcaption></figure>'
              '<p><strong>Validates Step 4:</strong> both identities.'),
        False))
    cases.append((
        "a validation sentence whose apply belongs to a different clause",
        _post([(5, "What came up")],
              "all four report ESTABLISHED once this is applied &mdash; Step 5."),
        False))

    failures = 0
    for name, html, should_fail in cases:
        got = bool(bad_refs(html))
        ok = got == should_fail
        if not ok:
            failures += 1
        print("  %s %-58s %s" % ("[ ok ]" if ok else "[DEAD]", name,
                                 "rejected" if got else "accepted"))
    print()
    if failures:
        print("%d self-test(s) did not behave as written. The check is not "
              "trustworthy until they do." % failures)
        return 1
    print("%d self-test(s) passed; every rule was shown rejecting a real "
          "defect." % len(cases))
    return 0


def self_test_quiet():
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = self_test()
    if rc:
        sys.stdout.write(buf.getvalue())
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("post", nargs="?", help="substring of the post filename")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if self_test_quiet():
        print("Refusing to report: the check's own self-test failed.")
        return 1

    paths = sorted(glob.glob(os.path.join(POSTS, "*.html")))
    paths = [p for p in paths if LAB.search(os.path.basename(p))]
    if args.post:
        want = [p for p in paths if args.post in os.path.basename(p)]
        if not want:
            print('No lab post filename contains "%s".' % args.post)
            return 1
        paths = want

    failures, checked = [], 0
    for path in paths:
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as fh:
            html = fh.read()
        if not step_headings(html):
            continue          # no numbered steps; nothing to cross-reference
        checked += 1
        bad = bad_refs(html)
        if bad:
            failures.append(name)
            print("  [FAIL] %s" % name)
            for kind, num, detail in bad:
                print("           %-13s %s" % (kind, detail))
        else:
            print("  [ ok ] %s" % name)

    print()
    if failures:
        print("%d post(s) carry a step reference that does not hold." % len(failures))
        print("Renumbering a step does not renumber the sentences about it.")
        return 1
    if not checked:
        print("0 posts with numbered steps examined. That is not a pass.")
        return 1
    print("%d post(s) checked; every step reference resolves, and every "
          "claimed apply is one." % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
