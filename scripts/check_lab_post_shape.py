#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A lab post must follow the documentation standard of 2026-10-25.

    python scripts/check_lab_post_shape.py                 # every lab-week post
    python scripts/check_lab_post_shape.py week-10         # one post
    python scripts/check_lab_post_shape.py --self-test     # prove it can fail

Why this exists
---------------
Two defects shipped in the GCP series and both were found by Jay reading the
rendered page: an "Architecture" heading with no diagram, and a "What You Need
to Know - Skills & Tools" heading with neither. A section whose heading names a
form should be checked for that form, or the heading is decoration.

What changed on 2026-10-25
--------------------------
Jay issued a full documentation standard. The section vocabulary changed, and
one rule inverted: the file-tree figure, required from Week 07 and enforced
here, is now FORBIDDEN - the standard says do not put repository trees in the
article, link to the GitHub file instead. Asked directly which rule won, Jay
chose the standard.

So this file now checks the new structure, and actively fails a post that still
carries the retired tree card.

The migration list
------------------
All ten GCP lab posts are being rewritten to the new structure, newest first.
Until a post is rewritten it cannot satisfy this check, so each unmigrated slug
is listed in MIGRATION_PENDING and skipped.

That list is a RATCHET, not an excuse: a post that is neither migrated nor
listed FAILS. Removing a slug is part of migrating it, and the list can only
shrink. An advisory warning would have been ignored - the account-id warning
was true and ignored for twelve days - so this blocks.
"""
import argparse
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POSTS = os.path.join(ROOT, "posts")

SERIES_LABEL = "GCP Weekly Lab"

# ALL THREE SERIES ARE IN SCOPE (2026-10-25)
# ------------------------------------------
# This file checked only the GCP series. Pointed at an AWS or Azure post it
# printed "0 GCP Weekly Lab post(s) checked / Every section contains the shape
# its heading promises" -- a pass, over nothing, on every post it never read.
#
# That is not hypothetical. Within hours of the master standard being issued,
# the GCP and AWS windows both migrated posts to it and chose DIFFERENT section
# ids for three of the nine sections (build/security/takeaways against
# implementation/security-cost/cleanup). Both believed they were compliant.
# Nothing caught it, because the check could only see one of them.
#
# Each series declares the ids it currently uses. The canonical list is in
# docs/MASTER_STANDARD.md; a series converges by changing its entry here when
# it next touches those posts.
SERIES = {
    # Converged on 2026-11-06. GCP used build/security/takeaways across all
    # twelve posts; every one was migrated to the canonical ids in the same
    # change that made this entry true. GCP and AWS are now identical, which
    # is what the comment above asks a series to do when it next touches its
    # posts. Azure, below, is still the odd one out.
    "GCP Weekly Lab": ["overview", "services", "architecture", "prerequisites",
                       "implementation", "validation", "security-cost",
                       "troubleshooting", "cleanup"],
    "AWS Weekly Lab": ["overview", "services", "architecture", "prerequisites",
                       "implementation", "validation", "security-cost",
                       "troubleshooting", "cleanup"],
    # Switched on 2026-10-30. All eleven Azure posts were migrated on
    # 2026-10-25 and every one uses this exact id set, verified by reading
    # the <h2 id> of each. Until now the entry was None, so pointing this
    # check at an Azure post inspected nothing and failed with "NOTHING
    # MATCHED" -- which is how the gap was finally noticed.
    # Note "prereqs" and "seccost": Azure diverges from both siblings, the
    # same drift the comment above describes. Converging the three is a
    # separate job; recording the truth here is not.
    # Converged on 2026-11-06, the same day as GCP. All eleven Azure posts
    # were migrated off prereqs/build/seccost in the change that made this
    # entry true. All three series now declare the SAME nine ids, so the
    # alias machinery above is an identity mapping and the drift the comment
    # at the top of this block describes is closed.
    "Azure Weekly Lab": ["overview", "services", "architecture", "prerequisites",
                         "implementation", "validation", "security-cost",
                         "troubleshooting", "cleanup"],
}

# Slugs not yet rewritten to the 2026-10-25 standard. Shrinks only.
#
# The AWS entries were added 2026-10-25 when this check first covered the
# AWS series. Weeks 20-24 are migrated; the rest are in progress. Remove a
# line as its post lands, never add one back.
MIGRATION_PENDING = {

    # Azure weeks 01-09, added 2026-10-30 when this check first covered the
    # Azure series. These are NOT a free pass: the check read them for the
    # first time and found twelve real deviations from the standard.
    #
    #   all nine   section 2 is a <ul>, not the compact TABLE the standard
    #              asks for (service / purpose / plain-English definition)
    #   07, 08, 09 still carry the retired file-tree card, the one with
    #              per-file line counts: "75-line main.tf", "144-line
    #              main.tf", "41-line versions.tf"
    #
    # Weeks 10 and 11 already satisfy the standard and are deliberately absent
    # from this list. Remove a line here by fixing its post, never by widening
    # a rule.
    #
    # Worth recording why this was invisible until now: the Azure lab's own
    # audit_standard.py reports all eleven weeks at 9/9, because it checks that
    # the nine HEADINGS exist. It never asked whether the content under a
    # heading takes the form the heading promises. That is the gap this check
    # exists to close, and it was switched off for Azure the whole time.
    "week-01-azure-landing-zone",
    "week-02-policy-as-code",
    "week-03-module-factory",
    "week-04-subscription-vending",
    "week-05-hub-network",
    "week-06-deployment-stacks",
    "week-07-workload-identity",
    "week-08-log-analytics",
    "week-09-container-apps",
}

# The standard's section order. Presence is checked; order is not, because the
# table of contents already makes order visible to a reader and reordering is a
# judgement the check should not make.
REQUIRED_SECTIONS = [
    "overview", "services", "architecture", "prerequisites", "build",
    "validation", "security", "troubleshooting", "takeaways",
]

# section id -> (what the heading promises, pattern that proves it is there)
SECTION_SHAPE = {
    # Inline <svg> only, never <img>. The original rule accepted either, which
    # let the exact failure this check exists for walk through in a different
    # costume: an ASCII schematic rendered to PNG arrived as an <img> of a
    # command prompt under an architecture heading.
    # An SVG counts whether it is inlined or referenced with <img src="....svg">.
    # A RASTER image does not, which is the costume above. This used to demand
    # an inline <svg> and so failed nine Azure posts that reference a perfectly
    # good SVG diagram by URL -- the lab repo holds the images, the blog links
    # them. The newer schema further down already drew this line correctly; the
    # two disagreed, and the stricter one was simply older.
    "architecture": ("an SVG diagram (a raster <img> does not count)",
                     re.compile(r"<svg|<img[^>]+\.svg", re.I)),
    # "compact table containing service name, purpose, definition"
    "services":      ("a services table", re.compile(r"<table", re.I)),
    # "Required accounts, permissions, software and version requirements..."
    # A table or a list - the standard asks for a LIST of what is actually
    # needed, and a short prerequisite set reads better as bullets than as a
    # two-column table. Either shape is scannable; prose alone is not.
    "prerequisites": ("a table or list of prerequisites",
                      re.compile(r"<table|<ul", re.I)),
    # "Test command, expected result, ACTUAL observed result, supporting
    # screenshot or output" - a claim of validation with no evidence is the
    # thing the standard most insists on.
    # The standard requires a Test | Expected | Actual | Status table, which is
    # the difference between claiming validation and showing it.
    "validation":    ("a Test/Expected/Actual/Status table",
                      re.compile(r"<th>\s*Status\s*</th>", re.I)),
    # "Problem -> Root cause -> Resolution -> Lesson learned"
    "troubleshooting": ("the Problem/Root cause/Resolution/Lesson form",
                        re.compile(r"Root cause", re.I)),
}

# Retired 2026-10-25. A post carrying this now fails.
# Retired 2026-09-30 rule: a tree WITH per-file line counts. The master
# standard permits a COMPACT structure figure and forbids line counts, so
# what is banned is the old card, not a structure figure as such.
#
# MATCHED ON LINE COUNTS, NOT ON A FILENAME (2026-10-30)
# ------------------------------------------------------
# This used to be `if "terraform-layout" in text`, which banned the figure by
# name. That contradicted the paragraph above it: the standard permits a
# compact structure figure, and several are named terraform-layout. Measured
# across the site, five posts carry such a figure and all five are Azure:
# weeks 07, 08 and 09 are the retired card -- their alt text reads "The
# Terraform file tree ... a 144-line main.tf" -- while weeks 10 and 11 are the
# compact form, "Repository structure ...", with no counts anywhere.
#
# The post HTML cannot see inside a PNG, but the alt text has to describe it,
# and a per-file line count is exactly the thing the retired rule demanded. So
# that is the signal: `\d+-line <file>`. A compact figure now passes, and a
# tree that still lists how big each file is still fails.
RETIRED_TREE_PATTERN = re.compile(r"\d+-line\s+[\w.-]+\.(tf|py|ya?ml|sh|tftpl)", re.I)

WEEK_RE = re.compile(r"week-(\d+)")


def front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else ""


def slug_of(text, filename):
    m = re.search(r"^slug:\s*(.+)$", front_matter(text), re.M)
    return m.group(1).strip() if m else os.path.splitext(filename)[0]


def section(text, sid):
    """A section's markup, located by id.

    TWO MARKUPS ARE IN PLAY, AND BOTH ARE LEGITIMATE (2026-10-30)
    ------------------------------------------------------------
    GCP and AWS wrap each section in <div class="section" id="...">. The Azure
    series does not: it writes a bare <h2 id="..."> and runs to the next <h2>.

    The div form is tried first, so GCP and AWS are untouched by this fallback.
    Without it, switching the Azure series on reported all nine sections
    missing on all eleven posts while their <h2 id>s sat right there -- the
    checker accusing a series whose markup it simply could not read.
    """
    m = re.search(r'<div class="section" id="%s".*?(?=<div class="section"|\Z)'
                  % re.escape(sid), text, re.S)
    if m:
        return m.group(0)
    m = re.search(r'<h2[^>]*id="%s"[^>]*>.*?(?=<h2|\Z)'
                  % re.escape(sid), text, re.S)
    return m.group(0) if m else None


# (stem used to match, canonical heading reported)
#
# Matched on a distinctive STEM rather than the exact string. GCP week-10 heads
# its section "Troubleshooting" where the standard says "Troubleshooting and
# Lessons" -- a one-word difference that is worth converging, and not worth
# failing another window's published post over. The canonical wording is in
# docs/MASTER_STANDARD.md.
HEADINGS = [
    ("Lab Overview", "Lab Overview"),
    ("Cloud Services", "Cloud Services and Concepts"),
    ("Architecture and Workflow", "Architecture and Workflow"),
    ("Prerequisites", "Prerequisites"),
    ("Implementation", "Implementation"),
    ("Validation and Evidence", "Validation and Evidence"),
    ("Security and Cost", "Security and Cost"),
    ("Troubleshooting", "Troubleshooting and Lessons"),
    ("Cleanup and Key Takeaways", "Cleanup and Key Takeaways"),
]

# Shape keyed on the HEADING, not the id -- see section_by_heading below.
SHAPE_BY_HEADING = {
    # An inline <svg>, OR an <img> pointing at a real .svg file.
    #
    # The original rule rejected every <img>, because the failure it was written
    # for was an ASCII schematic rendered to PNG -- a picture of a command prompt
    # under an architecture heading. A vector .svg referenced by <img> is not
    # that: it renders as a diagram, scales, and keeps the HTML small, which is
    # how the Azure series does it. Rejecting it would be crying wolf over an
    # embedding choice the standard does not make.
    "Architecture and Workflow": ("a diagram - inline <svg>, or an <img> of a .svg "
                                  "(a .png of text does not count)",
                                  re.compile(r"<svg|<img[^>]+\.svg", re.I)),
    "Cloud Services and Concepts": ("a services table", re.compile(r"<table", re.I)),
    "Prerequisites": ("a table or list of prerequisites",
                      re.compile(r"<table|<ul", re.I)),
    "Validation and Evidence": ("a Test/Expected/Actual/Status table",
                                re.compile(r"<th>\s*Status\s*</th>", re.I)),
    "Troubleshooting and Lessons": ("the Problem/Root cause/Resolution/Lesson form",
                                    re.compile(r"Root cause", re.I)),
}


def section_by_heading(text, heading):
    """A section's markup, from its <h2> to the next <h2>.

    WHY NOT BY id (2026-10-25)
    --------------------------
    The standard specifies section HEADINGS. It never specified the HTML `id`
    attribute, so all three series invented their own and diverged inside a
    day: AWS chose implementation/security-cost/cleanup, GCP chose
    build/security/takeaways, and Azure uses no section wrappers at all.

    All three were following the standard. Checking ids declared two of them
    broken over a detail the standard does not contain. Checking headings
    checks what was actually mandated, needs no series to rewrite its markup,
    and lets one gate cover all three clouds.
    """
    pat = re.compile(r"<h2[^>]*>(?:(?!</h2>).)*?" + re.escape(heading).replace(r"\ ", r"\s+")
                     + r".*?</h2>(.*?)(?=<h2|\Z)", re.S | re.I)
    m = pat.search(text)
    return m.group(0) if m else None


# THE SERVICES TABLE HAS ONE SHAPE (added 2026-10-30)
#
# Five different headers were in use across the AWS lab series at once:
# "Service | Purpose in this lab" (weeks 12-23), "Service | Purpose here |
# What it is" (week 24), "Service or concept | Its job here" (weeks 9-10),
# "Service | Its job here" (week 11) and, freshly invented the same morning,
# "Service | What it is, and what it does here" (week 25). Three of those were
# written within two days, by me, each time without looking at the last post.
#
# Jay asked the fair question: why is there no consistency? Because consistency
# was left to whoever was writing, and a standard that lives only in prose gets
# re-interpreted every time it is read. Week 24's shape wins because it is the
# one that answers both questions a reader has -- what IS this service, and why
# is it here.
SERVICES_HEADER = ["Service", "Purpose here", "What it is"]

# Posts written before the shape was fixed. Listed by name rather than skipped
# silently, so the backlog is visible and shrinks.
SERVICES_HEADER_PENDING = {
}

# Weeks 1-5 predate the References list. Named here so the rule can start
# green on everything written since, rather than failing from day one.
REFERENCES_PENDING = {
    "week-1-from-ticket-to-ec2-in-6-minutes-enterprise-self-servi.html",
    "week-2-automating-postgresql-provisioning-with-servicenow-an.html",
    "week-3-self-service-ec2-fleet-patching-with-aws-ssm.html",
    "week-4-building-a-fleet-intelligence-platform-with-aws-glue-.html",
    "week-5-cost-anomaly-detection-with-aws-cost-explorer-sns-and.html",
}


# THE REST OF THE SHAPE (added 2026-10-30)
#
# Jay's question was not "is this post wrong", it was "how do I know you will
# keep following the pattern?". The only answer that holds is a check that
# fails, because every variant so far was introduced by me believing I was
# following the standard. These rules were measured against all 17 restructured
# posts before being switched on, so the gate starts green and any future
# failure means something actually drifted -- a gate that fails from day one is
# one people learn to skip.
VALIDATION_HEADER = ["Test", "Expected", "Actual", "Status"]
CHROME = ('id="jk-post"', "post-header", "post-meta", 'class="toc"')
WORDS_MIN, WORDS_MAX = 1500, 2500
# Raised from 7 on 2026-12-01 for console-first figures. When every setting a
# reader has to choose is a console screenshot of the screen where they choose
# it, a lab runs to twenty-odd figures and all of them belong in the post --
# a post showing five of twenty has thrown the lesson away. The ceiling still
# exists to catch a runaway, it is no longer a budget to write to.
FIGS_MIN, FIGS_MAX = 4, 30

# Measured over-length when the rule was introduced. Named, not waived.
WORDS_PENDING = {"week-24-chaos-engineering-fis"}


def _body(text):
    return text.split("---", 2)[2] if text.count("---") >= 2 else text


def _words(body):
    """Prose only: not figure captions, not code.

    A caption belongs to its figure, which has its own budget. Counting
    captions as prose quietly pushes an author toward FEWER screenshots to
    stay under the limit, which is backwards once the screenshots are the
    teaching material. Code blocks are the same: a reader skims or runs them,
    they are not reading minutes.

    Measured across all 60 lab posts when this changed: every one stayed above
    WORDS_MIN, so nothing was silently pushed under the floor.
    """
    import re as _re
    b = _re.sub(r"<svg.*?</svg>", "", body, flags=_re.S)
    b = _re.sub(r"<figure.*?</figure>", " ", b, flags=_re.S)
    b = _re.sub(r"<pre>.*?</pre>", " ", b, flags=_re.S)
    return len(_re.sub(r"<[^>]+>", " ", b).split())


def _table_header(text, sid):
    sec = section(text, sid)
    if sec is None:
        return None
    m = re.search(r"<thead>(.*?)</thead>", sec, re.S)
    if not m:
        return None
    return [re.sub(r"<[^>]+>", "", h).strip()
            for h in re.findall(r"<th>(.*?)</th>", m.group(1), re.S)]


def _services_header(text, sid):
    sec = section(text, sid)
    if sec is None:
        return None
    m = re.search(r"<thead>(.*?)</thead>", sec, re.S)
    if not m:
        return None
    return [re.sub(r"<[^>]+>", "", h).strip()
            for h in re.findall(r"<th>(.*?)</th>", m.group(1), re.S)]


def check_text(text, name, report, slug=None, required=None, series=None):
    problems = []
    required = required or REQUIRED_SECTIONS

    retired = RETIRED_TREE_PATTERN.search(text)
    if retired:
        problems.append(
            f'carries the retired file-tree card (its alt text says '
            f'"{retired.group(0)}"). The master standard allows a COMPACT '
            "structure figure and forbids per-file line counts and exhaustive "
            "inventories")

    for sid in required:
        if section(text, sid) is None:
            problems.append(f'no "{sid}" section - the standard requires all '
                            f"{len(required)}")

    # SECTION_SHAPE is keyed on the GCP ids; translate to this series'.
    alias = dict(zip(REQUIRED_SECTIONS, required))
    for gcp_sid, (want, pattern) in SECTION_SHAPE.items():
        sid = alias.get(gcp_sid, gcp_sid)
        sec = section(text, sid)
        if sec is None:
            continue  # already reported as missing above
        if not pattern.search(sec):
            problems.append(f"#{sid} is missing {want}")

    # ---- rules below are the AWS series' own conventions -------------------
    # Scoped deliberately. Run unscoped they failed every GCP post, which uses
    # "Service or tool", a different figure class and its own length budget --
    # that series belongs to another window and converging it is a conversation,
    # not something to impose from here. docs/QA_HANDOFF.md is where that goes.
    if series != "AWS Weekly Lab":
        if problems:
            for p in problems:
                report.append(f"  [FAIL] {name}: {p}")
        else:
            report.append(f"  [ ok ] {name}")
        return len(problems)

    # the services table's columns, unless this post predates the rule
    if slug not in SERVICES_HEADER_PENDING:
        got = _services_header(text, alias.get("services", "services"))
        if got is not None and got != SERVICES_HEADER:
            problems.append(
                "services table header is %s; the series uses %s. Match the "
                "previous post rather than inventing a shape"
                % (" | ".join(got), " | ".join(SERVICES_HEADER)))

    # the validation table's columns
    got = _table_header(text, alias.get("validation", "validation"))
    if got is not None and got != VALIDATION_HEADER:
        problems.append("validation table header is %s; the series uses %s"
                        % (" | ".join(got), " | ".join(VALIDATION_HEADER)))

    # the post chrome a reader navigates by
    body = _body(text)
    missing = [c for c in CHROME if c not in body]
    if missing:
        problems.append("missing post chrome: %s" % ", ".join(missing))

    # length and figure budget
    if slug not in WORDS_PENDING:
        w = _words(body)
        if not (WORDS_MIN <= w <= WORDS_MAX):
            problems.append("%d words, outside the %d-%d the standard sets"
                            % (w, WORDS_MIN, WORDS_MAX))
    figs = body.count('class="screenshot"')
    if not (FIGS_MIN <= figs <= FIGS_MAX):
        problems.append("%d screenshots, outside the %d-%d the standard sets"
                        % (figs, FIGS_MIN, FIGS_MAX))

    # the lab guide is the first reference, so a reader who wants the repo
    # does not have to hunt for it
    rm = re.search(r"<h3>References</h3>\s*<ul>\s*<li>(.*?)</li>", body, re.S)
    if not rm:
        # Checking the order only when the section exists let a post with no
        # References at all through, sources living in frontmatter where no
        # reader sees them.
        if name not in REFERENCES_PENDING:
            problems.append("no References list -- the sources a reader can "
                            "follow, led by the lab guide")
    elif "lab guide" not in rm.group(1).lower() and "README" not in rm.group(1):
        problems.append("the first reference is not the full lab guide")

    if problems:
        for p in problems:
            report.append(f"  [FAIL] {name}: {p}")
    else:
        report.append(f"  [ ok ] {name}")
    return len(problems)


def self_test():
    STATUS_TABLE = ("<table><thead><tr><th>Test</th><th>Expected</th>"
                    "<th>Actual</th><th>Status</th></tr></thead></table>")

    def post(**kw):
        parts = []
        for sid in REQUIRED_SECTIONS:
            parts.append('<div class="section" id="%s"><h2>%s</h2>%s</div>'
                         % (sid, sid, kw.get(sid, "")))
        return "".join(parts)

    good = post(architecture="<svg></svg>", services="<table></table>",
                prerequisites="<table></table>", validation=STATUS_TABLE,
                troubleshooting="<p>Root cause: x</p>")

    cases = [
        (good, 0, "a post following the standard"),
        (good.replace('id="prerequisites"><h2>prerequisites</h2><table></table>',
                      'id="prerequisites"><h2>prerequisites</h2><p>prose</p>'),
         1, "prerequisites with no table"),
        # The standard's sharpest requirement: a Status column, so a claim of
        # validation cannot be made without saying what actually happened.
        (good.replace(STATUS_TABLE, "<figure><img src=x></figure>"),
         1, "validation with a figure but no Test/Expected/Actual/Status table"),
        (good.replace("<p>Root cause: x</p>", "<p>some things broke</p>"),
         1, "troubleshooting not in Problem/Root cause form"),
        # The fixture carries the thing that was retired -- a per-file line
        # count in the alt text -- not merely a figure called terraform-layout.
        # A compact structure figure with that same filename is permitted, and
        # the case below proves this check no longer confuses the two.
        (good + '<img src="05-terraform-layout.png" alt="The Terraform file '
                'tree: versions.tf, a 144-line main.tf holding the workspace">',
         1, "still carrying the retired line-count tree card"),
        (good + '<img src="05-terraform-layout.png" alt="Repository structure: '
                'a terraform directory split by the decision each file makes">',
         0, "a COMPACT structure figure, same filename, no line counts"),
        (good.replace('<div class="section" id="takeaways"><h2>takeaways</h2></div>', ""),
         1, "a missing section"),
        (good.replace("<svg></svg>", '<img src="arch.png">'),
         1, "architecture as an image rather than a diagram"),
    ]

    bad = 0
    for text, want, label in cases:
        r = []
        got = check_text(text, "synthetic", r)
        ok = got == want
        bad += not ok
        print("  [%s] %s: %d problem(s), want %d"
              % (" ok " if ok else "FAIL", label, got, want))
        if not ok:
            for line in r:
                print("        ", line.strip())
    if bad:
        print("\nSELF-TEST FAILED: the check cannot detect the defect it exists for.")
        return 1
    # The AWS-series rules. Built as a conforming AWS post, then broken one
    # way at a time -- a rule nobody has watched fail is a rule you are
    # trusting, not using.
    AWS_IDS = SERIES["AWS Weekly Lab"]
    SERV = ("<table><thead><tr><th>Service</th><th>Purpose here</th>"
            "<th>What it is</th></tr></thead></table>")
    VAL = ("<table><thead><tr><th>Test</th><th>Expected</th><th>Actual</th>"
           "<th>Status</th></tr></thead></table>")
    chrome = ('<div id="jk-post"><div class="post-header">'
              '<div class="post-meta">m</div></div><div class="toc"></div>')
    figs = '<figure class="screenshot"></figure>' * 5
    refs = "<h3>References</h3><ul><li>The full lab guide</li></ul>"

    def aws_post(**kw):
        parts = ["---", "fm", "---", chrome]
        for sid in AWS_IDS:
            extra = kw.get(sid, "")
            if sid == "architecture":
                extra += "<svg></svg>"
            if sid == "services":
                extra += kw.get("services_tbl", SERV)
            if sid == "validation":
                extra += kw.get("validation_tbl", VAL)
            if sid == "troubleshooting":
                extra += "<p>Root cause: x</p>"
            if sid == "prerequisites":
                extra += "<table></table>"
            if sid == "cleanup":
                extra += kw.get("refs", refs)
            parts.append('<div class="section" id="%s"><h2>%s</h2>%s</div>'
                         % (sid, sid, extra))
        parts.append(kw.get("figs", figs))
        parts.append("word " * 1600)
        return "".join(parts)

    aws_cases = [
        (aws_post(), 0, "a conforming AWS post"),
        (aws_post(services_tbl="<table><thead><tr><th>Service</th>"
                               "<th>Purpose in this lab</th></tr></thead></table>"),
         1, "the old two-column services header"),
        (aws_post(validation_tbl="<table><thead><tr><th>Test</th><th>Result</th>"
                                 "<th>Actual</th><th>Status</th></tr></thead></table>"),
         1, "a renamed validation column"),
        (aws_post().replace('<div class="toc"></div>', ""),
         1, "a post that lost its table of contents"),
        (aws_post(figs='<figure class="screenshot"></figure>' * (FIGS_MAX + 1)),
         1, "too many screenshots"),
        # The ceiling moved to 30 for console-first labs, so a figure count
        # that used to be "too many" must now PASS. Pinned at the old number
        # on purpose: it is the case the change was made for.
        (aws_post(figs='<figure class="screenshot"></figure>' * 20),
         0, "twenty screenshots, which console-first labs run to"),
        # Captions are not prose. A post padded past WORDS_MAX purely with
        # caption text must still pass, or the word budget quietly argues for
        # fewer screenshots.
        (aws_post(figs=('<figure class="screenshot"><figcaption>%s</figcaption>'
                        "</figure>" % (" caption" * 400)) * 5),
         0, "caption text does not count against the word budget"),
        (aws_post(refs="<h3>References</h3><ul><li>Some AWS doc</li></ul>"),
         1, "references not led by the lab guide"),
        (aws_post(refs=""), 1, "no References list at all"),
    ]
    for text, want, label in aws_cases:
        r = []
        got = check_text(text, "synthetic-aws", r, slug="synthetic-aws",
                         required=AWS_IDS, series="AWS Weekly Lab")
        ok = got == want
        bad += not ok
        print("  [%s] %s: %d problem(s), want %d"
              % (" ok " if ok else "FAIL", label, got, want))
        if not ok:
            for line in r:
                print("        ", line.strip())

    # The zero-match guard, exercised the only way it can be: by running this
    # script the way a caller does. check_text() cannot see it -- the defect
    # lives in main()'s exit path, not in any single post -- so three deletions
    # of that guard went unnoticed by a self-test that reported "passed".
    import subprocess
    probe = subprocess.run(
        [sys.executable, os.path.abspath(__file__), "no-such-post-xyzzy"],
        capture_output=True, text=True)
    ok = probe.returncode != 0
    bad += not ok
    print("  [%s] a filename substring that matches no post: exit %d, want nonzero"
          % (" ok " if ok else "FAIL", probe.returncode))
    if not ok:
        print("         it printed: %s" % probe.stdout.strip().splitlines()[-1:])
    if bad:
        print("\nSELF-TEST FAILED: the check cannot detect the defect it exists for.")
        return 1

    print("\nself-test passed: a missing section, a section missing the form its")
    print("heading promises, a validation claim with no Status column, the")
    print("retired line-count tree card, and a run that matched no post at all")
    print("are all detected.")
    return 0


def report_shapes():
    """One table showing the shape of every restructured AWS lab post.

    The point is not to find failures -- the gate does that. It is so a reader
    can SEE that twenty posts agree, without opening twenty posts. Drift shows
    up as a column that stops lining up.
    """
    rows = []
    for fn in sorted(os.listdir(POSTS)):
        if not (fn.startswith("week-") and fn.endswith(".html")):
            continue
        text = io.open(os.path.join(POSTS, fn), encoding="utf-8").read()
        if "AWS Weekly Lab" not in front_matter(text):
            continue
        body = _body(text)
        if 'id="overview"' not in body:
            continue
        sh = _services_header(text, "services") or []
        vh = _table_header(text, "validation") or []
        rows.append((
            fn.replace(".html", "")[:30],
            _words(body),
            body.count('class="screenshot"'),
            "yes" if all(c in body for c in CHROME) else "NO",
            " | ".join(sh)[:34] or "-",
            " | ".join(vh)[:30] or "-",
        ))

    if not rows:
        print("no restructured AWS lab posts found -- nothing to report")
        return 1

    print("%-32s %6s %5s %7s  %-34s %s"
          % ("post", "words", "figs", "chrome", "services header",
             "validation header"))
    for r in rows:
        print("%-32s %6d %5d %7s  %-34s %s" % r)

    uniq_s = {r[4] for r in rows}
    uniq_v = {r[5] for r in rows}
    print(chr(10) + "%d post(s). services header: %d distinct. "
          "validation header: %d distinct."
          % (len(rows), len(uniq_s), len(uniq_v)))
    if len(uniq_s) > 1:
        print("  services headers in use: %s" % "  /  ".join(sorted(uniq_s)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts", nargs="*", help="substring of a post filename")
    ap.add_argument("--series", help="accepted and ignored; scope is fixed")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--report", action="store_true",
                    help="print what every AWS lab post looks like, "
                         "side by side, so drift is visible at a glance")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    if args.report:
        return report_shapes()

    report, failures, checked, pending = [], 0, 0, 0
    named = 0          # requested substrings that matched a real file
    for fn in sorted(os.listdir(POSTS)):
        if not fn.endswith(".html"):
            continue
        if args.posts and not any(a in fn for a in args.posts):
            continue
        named += 1
        with open(os.path.join(POSTS, fn), encoding="utf-8") as fh:
            text = fh.read()
        fm = front_matter(text)
        series = next((lbl for lbl in SERIES if lbl in fm), None)
        if series is None:
            continue
        required = SERIES[series]
        if required is None:
            continue          # series not migrated yet; see SERIES above
        slug = slug_of(text, fn)
        if slug in MIGRATION_PENDING:
            pending += 1
            report.append(f"  [ -- ] {fn}: awaiting rewrite to the 2026-10-25 standard")
            continue
        checked += 1
        failures += check_text(text, fn, report, slug, required, series)

    print("\n".join(report))
    print(f"\n{checked} post(s) checked against the standard; "
          f"{pending} awaiting rewrite.")

    # A CHECK THAT INSPECTED NOTHING HAS NOT PASSED (restored 2026-10-29)
    #
    # Third time this guard has been written. It was added 2026-10-25, lost to a
    # `git reset --hard`, restored 2026-10-27, and lost again. Each time the
    # symptom was the same and entirely silent: a filename substring that matches
    # no post -- a typo, a renamed slug, a week whose file is not where the caller
    # thought -- walked the loop zero times, printed "0 post(s) checked", and
    # exited 0. The caller reads a green line and believes a post was vetted.
    #
    # Zero is only legitimate when nothing was asked for AND nothing is pending:
    # an empty posts/ directory is a different problem than a bad argument.
    # Two different zeros, and only one of them is a fault (2026-10-31).
    #
    # The guard above is right and stays: a substring matching NO file is a
    # typo or a renamed slug, and must never read as a pass. But prepublish.py
    # scopes every per-post check to the changed posts regardless of series, so
    # a push carrying only an architecture post hands this lab-only check an
    # arch slug. That matched a real file; the file simply is not in a series
    # this check covers, which is "not applicable", not "inspected nothing".
    #
    # Conflating the two blocked every non-lab push from all three cloud
    # windows. Distinguish them by whether the request matched a file at all.
    if checked == 0 and pending == 0:
        if args.posts and named == 0:
            print("NOTHING MATCHED %s. A check that inspected no post has not "
                  "passed -- fix the filename substring." % ", ".join(args.posts))
            return 1
        if args.posts:
            print("NOT APPLICABLE: %s matched %d post(s), none of them in a "
                  "series this check covers." % (", ".join(args.posts), named))
            return 0
        print("NO POSTS FOUND in %s. A check that inspected no post has "
              "not passed." % POSTS)
        return 1

    if failures:
        print(f"{failures} problem(s). See the documentation standard "
              "(CLAUDE.md in the lab repo).")
        return 1
    print("Every checked post follows the documentation standard.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
