#!/usr/bin/env python3
"""Flag absolute claims in prose that no verified_claim backs.

Why this exists
---------------
Every check in this repo verifies the parts of a post that are already right.
verify_claims.py confirms each `claim:` appears on its cited page, and a
verbatim pass confirms each quoted sentence is quoted exactly. Those come back
clean run after run.

Every correction Jay has sent has been about the sentence written AROUND the
quote. The quote is accurate; the inference built on top of it over-reaches.
Reading the correction history, three shapes repeat:

  "only"/"never"    A true fact sharpened into an absolute the docs never
                    stated. Arch #110, #111, #113, #124, #127, #132.
  recommended->must A strong recommendation read as a service-enforced
                    requirement. Arch #123, and again at #132 nine posts later.
  asserted mechanism  Stating why or how something works internally when the
                    documentation only states that it does. Arch #107, #118,
                    #120, #131.

All three are invisible to a quotation checker, because the defect is in the
unquoted prose. This check reads only that prose.

What it does
------------
Strips front matter, then removes every quoted span -- text inside
&ldquo;...&rdquo; is sourced and is not this check's business. In what remains
it looks for absolute and modal language, and reports a sentence when no
verified_claim in the same post plausibly supports it.

Backing is deliberately generous: a sentence passes if it carries a quotation
itself, or if some claim shares enough substantive words with it. The aim is a
short list worth reading, not proof.

ADVISORY. New rules are advisory first here -- the other windows did not opt
into this mid-series, and a gate that fails every run from day one is a gate
people learn to skip. Promote it only once the finding count on a clean post is
near zero.

Usage
-----
    python scripts/check_unbacked_absolutes.py                 # every post
    python scripts/check_unbacked_absolutes.py arch-132        # one post
    python scripts/check_unbacked_absolutes.py --series arch
    python scripts/check_unbacked_absolutes.py --selftest      # canaries only
"""

import argparse
import glob
import html
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POSTS = os.path.join(ROOT, "posts")

SERIES_PREFIX = {
    "arch": "arch-", "daily": "daily-", "weekly": "weekly-",
    "az": "az-", "azweekly": "azw-", "gcp": "gcp-", "gcpweekly": "gcpweekly-",
    "awslab": "week-", "azlab": "azlab-", "gcplab": "gcplab-",
}

# Phrases that turn a sourced fact into an unsourced absolute. Each one is here
# because it appeared in a correction, not because it reads badly.
TRIGGERS = [
    (r"\bthe only\b", "the only"),
    (r"\bonly (?:mechanism|way|thing|path|option|route|signal)\b", "only X"),
    # arch-124 read "compares only AMI IDs" off a page that said no such thing.
    # A bare "only" is too common to flag, so this wants a verb in front of it.
    (r"\b(?:compares?|checks?|reads?|sees?|covers?|tracks?|evaluates?|reports?|"
     r"detects?|applies? to|works? (?:on|with)|affects?) only\b", "verb + only"),
    (r"\bnever\b", "never"),
    (r"\balways\b", "always"),
    (r"\bno way to\b", "no way to"),
    (r"\bthere (?:is|are|was|were) no\b", "there is no"),
    (r"\bnothing (?:else )?(?:can|does|will|stops|prevents)\b", "nothing does"),
    (r"\bis impossible\b", "impossible"),
    (r"\bguarantee[sd]?\b", "guarantee"),
    (r"\bprove[sd]?\b|\bproof that\b", "proves"),
    # the recommended -> required confusion, twice in the record
    (r"\brequired\b|\brequires you to\b", "required"),
    (r"\bnot recommended\b", "not recommended"),
    (r"\bmandatory\b", "mandatory"),
    (r"\bnot optional\b", "not optional"),
    (r"\bmust (?:be|have|carry|hold|run|size|set)\b", "must"),
    (r"\bcannot\b|\bcan't\b", "cannot"),
]

STOP = set("""a an the and or but if then than that this these those of in on at to for from with
by as is are was were be been being it its their there here which who whom whose what when where
why how not no nor so such can cannot could would should may might will shall do does did done
you your yours we our ours they them i he she his her one two three about into over under between
more most less least very much many few own same other another each every all any both some only
just also even still yet while because since unless until after before during through against
above below up down out off again further once here there now then""".split())


def norm(t):
    t = html.unescape(t)
    for a, b in [("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'),
                 ("—", " - "), ("–", " - "), (" ", " ")]:
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


def words(t):
    return {w for w in re.findall(r"[a-z]{5,}", t.lower()) if w not in STOP}


def split_parts(src):
    """Return (frontmatter, body). Posts start with a --- fenced block."""
    if src.startswith("---"):
        bits = src.split("\n---\n", 1)
        if len(bits) == 2:
            return bits[0], bits[1]
    return "", src


def claims_of(fm):
    return [norm(c) for c in re.findall(r'-\s+claim:\s+"(.*?)"', fm, re.S)]


def sentences_with_quote_flag(body):
    """Yield (sentence_text, paragraph_is_sourced) over reader-facing prose.

    Backing is credited at PARAGRAPH level, not sentence level, and that choice
    is the difference between a usable list and 3,692 findings. These posts are
    written by quoting the documentation and then drawing a tight inference in
    the next sentence or two -- crediting only the sentence holding the quote
    flagged every one of those inferences, which is normal, sound writing.

    What survives is the paragraph that asserts an absolute while citing
    nothing, which is where every correction in the record actually lived.

    An <img alt="..."> is a copy of the diagram's aria-label rather than prose,
    so attributes go with the tags.
    """
    b = re.sub(r"(?is)<(script|style|svg)[^>]*>.*?</\1>", " ", body)
    # paragraph and list-item boundaries, before the tags are stripped
    chunks = re.split(r"(?is)</p>|</li>|</td>|</h[1-6]>", b)
    for chunk in chunks:
        sourced = bool(re.search(r"&ldquo;.*?&rdquo;", chunk, re.S)
                       or re.search(r"“.*?”", chunk, re.S))
        text = norm(re.sub(r"(?s)<[^>]+>", " ", chunk))
        if not text:
            continue
        for raw in re.split(r"(?<=[.!?])\s+", text):
            s = raw.strip()
            if len(s) < 25:
                continue
            yield s, sourced


def findings_for(fm, body, min_overlap=3):
    claims = claims_of(fm)
    claim_words = [words(c) for c in claims]
    out = []
    for sent, had_quote in sentences_with_quote_flag(body):
        hits = [label for pat, label in TRIGGERS if re.search(pat, sent, re.I)]
        if not hits:
            continue
        if had_quote:
            continue                      # the sentence shows its source
        sw = words(sent)
        best = max((len(sw & cw) for cw in claim_words), default=0)
        if best >= min_overlap:
            continue                      # some claim plausibly covers it
        out.append((sorted(set(hits)), sent, best))
    return out


# --- canaries -------------------------------------------------------------
# Real sentences from the correction history. A rule that passes the case it
# was written for is worse than no rule, so these run on every invocation.
MUST_FLAG = [
    # arch-131, the fencing claim the documentation never made
    "There is no quorum here, no fencing protocol, no application-level coordination.",
    # arch-132, all three of the corrections Jay sent on 2026-12-04
    "A mitigation that never expires is a permanent single-zone deployment nobody remembers creating.",
    "Not recommended - required, as a condition of enabling it.",
    "A run that fails is evidence that the application cannot currently operate without one zone.",
    # arch-127 and arch-129, the "only mechanism" shape
    "Activity history is the only mechanism that reports the discrepancy between desired and actual capacity.",
    "Comparing healthy host counts is the only way to detect an unregistered instance.",
    # arch-124
    "Skip matching compares only AMI IDs, so it cannot see anything else.",
]
MUST_NOT_FLAG = [
    "<p><em>&ldquo;Practice runs are required for zonal autoshift.&rdquo;</em> That is the condition.</p>",
    "<p>The group replaces the instance and the load balancer picks up the new target shortly after.</p>",
]


def selftest():
    fm = '---\nverified_claims:\n  - claim: "unrelated sourced sentence about pricing"\n    source: https://x\n'
    bad = 0
    for s in MUST_FLAG:
        if not findings_for(fm, "<p>%s</p>" % s):
            print("  CANARY FAILED (should flag): %s" % s[:78])
            bad += 1
    for s in MUST_NOT_FLAG:
        got = findings_for(fm, s)
        if got:
            print("  CANARY FAILED (should not flag): %s -> %s" % (s[:60], got[0][0]))
            bad += 1
    print("  canaries: %d/%d passed" % (len(MUST_FLAG) + len(MUST_NOT_FLAG) - bad,
                                        len(MUST_FLAG) + len(MUST_NOT_FLAG)))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts", nargs="*")
    ap.add_argument("--series")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--min-overlap", type=int, default=3)
    ap.add_argument("--top", type=int, default=0, help="show only the N noisiest posts")
    args = ap.parse_args()

    print("=" * 74)
    print("  UNBACKED ABSOLUTES  (advisory)")
    print("=" * 74)
    if selftest():
        print("\n  canary failure: the rule no longer catches what it was written for.")
        return 1
    if args.selftest:
        return 0

    files = sorted(glob.glob(os.path.join(POSTS, "*.html")))
    if args.series:
        pref = SERIES_PREFIX.get(args.series)
        if not pref:
            print("  unknown series %r" % args.series)
            return 2
        files = [f for f in files if os.path.basename(f).startswith(pref)]
    if args.posts:
        files = [f for f in files
                 if any(p.lower() in os.path.basename(f).lower() for p in args.posts)]
    if not files:
        print("  no posts matched.")
        return 0

    total, flagged = 0, []
    for f in files:
        src = io.open(f, encoding="utf-8").read()
        fm, body = split_parts(src)
        if not fm:
            continue
        found = findings_for(fm, body, args.min_overlap)
        if found:
            flagged.append((os.path.basename(f), found))
            total += len(found)

    flagged.sort(key=lambda kv: -len(kv[1]))
    show = flagged[:args.top] if args.top else flagged
    for name, found in show:
        print("\n  %s  (%d)" % (name, len(found)))
        for hits, sent, overlap in found:
            print("    [%s] overlap=%d" % (", ".join(hits), overlap))
            print("      %s" % sent[:200])

    print("\n" + "-" * 74)
    print("  %d post(s) checked, %d with findings, %d sentence(s) to re-read."
          % (len(files), len(flagged), total))
    print()
    print("  ADVISORY, AND LOW PRECISION BY DESIGN. This is a read-list, not a")
    print("  detector. It cannot tell an editorial absolute (\"a failover you have")
    print("  never exercised is a hypothesis\") from a vendor-fact absolute (\"skip")
    print("  matching compares only AMI IDs\") -- that needs judgement. Most")
    print("  findings on a sound post are the former, and that is expected.")
    print()
    print("  What it buys: roughly %.0f sentences per flagged post, and when a post"
          % (float(total) / max(len(flagged), 1)))
    print("  does carry an over-reach, it has historically been in this list. Read")
    print("  them once before publishing and ask of each: does a cited page say")
    print("  this, or did I infer it? Then source it, quote it, or soften it.")

    # Non-zero when there is something to read, so prepublish.py prints
    # "advisory findings (does not block)" rather than "pass". A read-list that
    # reports pass while holding seven items is a read-list nobody scrolls up
    # to. preflight.py globs every check_*.py in scripts/ and would treat this
    # as a blocking failure in all four windows, so the name is also in
    # preflight's ADVISORY set -- the two have to move together.
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
