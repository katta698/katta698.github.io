#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every reader-facing page carries its own head metadata.

    python scripts/check_head_meta.py

Why this exists
---------------
Eleven pages shipped without a social card, a canonical, feed discovery or
a FAVICON, and nothing reported it for as long as it had been true.

Seven of them borrowed build_news_page.PAGE as their head and re-pointed it
with three re.sub calls. The description pattern was

    r'<meta name="description" content=".*?">'   with flags=re.S

and every tag in that template is self-closing -- content="..."/> -- so
".*?" could not stop at the end of its own tag. With re.S it ran on to the
first '">' in the rest of the head, which was

    <link rel="icon" href="/favicon-transparent.png" type="image/png">

Everything in between was replaced by the new description: five og tags,
twitter:card, the canonical and both rel="alternate" feed links, plus the
favicon itself. There is no favicon.ico at the root, so those pages had no
tab icon at all.

Two things made it silent. re.sub returns the string unchanged when it does
not match, so the canonical substitution that followed each one was a no-op
on a canonical that had already been deleted. And a head missing tags
renders perfectly -- the page looks right, shares blank, and has no icon.

page_head.set_head_meta replaces all of it with [^"]* patterns that cannot
leave their own attribute and that assert they matched. This check is the
other half: it reads the BUILT pages, so a future builder that writes its
own head still has to carry the tags.
"""
import io
import os
import re
import sys
from urllib.parse import urljoin

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://jayanthkatta.com"

# Source and machinery, not pages. posts/ is the big one: 653 files of front
# matter and a body, with no <head> by design -- including them would report
# 653 failures for a thing that is correct.
SKIP_DIRS = {"posts", "_archive", "_templates", "admin", "node_modules",
             "scripts", "reports", "schedule", ".git", ".github"}

# Pages that are deliberately not reader-facing. Each one is a mockup or a
# harness kept in the repo on purpose; a social card on it would be noise.
SKIP_EXACT = {
    "offline.html",          # service worker fallback, styles inlined
    "palette-preview.html",
    "rag-diagram.html",
    "subtitle-demo.html",
}
SKIP_PAT = re.compile(r"(^|/)(.*-(demo|preview|mockup|mockups\d?)"
                      r"|card-match(-v2)?|matte-demo|nav-embed-preview)\.html$")

# Known gaps, named rather than silently passed -- and named PER PROBLEM,
# not per page. A page waved through for a missing description still fails
# if it loses its canonical, which is the whole point: a blanket exemption
# would have hidden the fault this check was written for.
#
# Each entry is (path pattern, the problems that are accepted on it).
KNOWN = [

    # Two stale copies of the connect page, dated 22 November, sitting in the
    # published tree and serving to anyone who finds them. They are backups,
    # not pages. They want deleting or moving out of the site, which is a
    # decision about someone's own files rather than a metadata fix.
    (re.compile(r"connect[\\/]index\.(before-iphone-fix|paper)\.html$"),
     ("a borrowed head was not re-pointed",)),

    # Written by the weekly digest Lambda, not by a builder in this repo.
    (re.compile(r"blog[\\/]digests[\\/]\d{4}-\d{2}-\d{2}[\\/]index\.html$"),
     ("no og:title", "no og:description", "no og:url", "no og:image",
      "no canonical")),

    # A redirect stub. Its canonical is the target on purpose, and nothing
    # should ever share it.
    (re.compile(r"intelligence[\\/]aws-daily[\\/]index\.html$"),
     ("no meta description", "no og:title", "no og:description", "no og:url",
      "no og:image", "no favicon", "a borrowed head was not re-pointed")),
]


def accepted(rel, bad):
    """True when every problem on this page is a named, accepted one."""
    allowed = []
    for pat, reasons in KNOWN:
        if pat.search(rel):
            allowed.extend(reasons)
    if not allowed:
        return False
    return all(any(a in b for a in allowed) for b in bad)

REQUIRED = [
    ("<title>", r"<title>[^<]+</title>"),
    ("meta description", r'<meta name="description" content="[^"]+"'),
    ("og:title", r'<meta property="og:title" content="[^"]+"'),
    ("og:description", r'<meta property="og:description" content="[^"]+"'),
    ("og:url", r'<meta property="og:url" content="[^"]+"'),
    ("og:image", r'<meta property="og:image" content="[^"]+"'),
    ("canonical", r'<link rel="canonical" href="[^"]+"'),
    ("favicon", r'<link rel="icon"'),
]
_OG_URL = re.compile(r'<meta property="og:url" content="([^"]+)"')
_CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')


def pages():
    out = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs
                   if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in files:
            if not fn.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(root, fn), ROOT)
            slashed = rel.replace("\\", "/")
            if slashed in SKIP_EXACT or SKIP_PAT.search(slashed):
                continue
            out.append(rel)
    return sorted(out)


def expected_url(rel):
    """The canonical this page should claim, from where it sits on disk."""
    slashed = rel.replace("\\", "/")
    if slashed.endswith("/index.html"):
        return SITE + "/" + slashed[:-len("index.html")]
    if slashed == "index.html":
        return SITE + "/"
    return SITE + "/" + slashed


def audit(rel):
    """Return a list of problems with this page, or an empty list."""
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8",
                errors="replace").read()
    head = s[:s.index("</head>")] if "</head>" in s else s
    bad = []
    for name, pat in REQUIRED:
        if not re.search(pat, head):
            bad.append("no %s" % name)
    if rel.replace(os.sep, "/").startswith("blog/azure-architecture-"):
        for field in ("description", "og:description", "twitter:description"):
            values = re.findall(r'<meta (?:name|property)="' + field + r'" content="([^"]*)"', head)
            if len(values) != 1 or not values[0].strip():
                bad.append(f"expected one nonempty {field}")
    og = _OG_URL.search(head)
    canon = _CANON.search(head)
    # Resolve site-root canonicals before comparing to absolute social URLs.
    canonical = canon.group(1) if canon else None
    if canonical and canonical.startswith("/") and not canonical.startswith("//"):
        canonical = urljoin(SITE, canonical)
    if og and canon and og.group(1) != canonical:
        bad.append("og:url %s disagrees with canonical %s"
                   % (og.group(1), canon.group(1)))
    if canon:
        want = expected_url(rel)
        if canonical.rstrip("/") != want.rstrip("/"):
            bad.append("canonical is %s but this file is served at %s -- a "
                       "borrowed head was not re-pointed"
                       % (canon.group(1), want))
    return bad


def canary():
    """A check that cannot fail is worse than no check."""
    good = ('<head><title>T</title>'
            '<meta name="description" content="d"/>'
            '<meta property="og:title" content="T"/>'
            '<meta property="og:description" content="d"/>'
            '<meta property="og:url" content="%s/x/"/>'
            '<meta property="og:image" content="%s/i.png"/>'
            '<link rel="canonical" href="%s/x/"/>'
            '<link rel="icon" href="/favicon-transparent.png">'
            '</head>' % (SITE, SITE, SITE))
    import tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "x"))
    p = os.path.join(d, "x", "index.html")
    io.open(p, "w", encoding="utf-8").write(good)

    global ROOT
    keep = ROOT
    try:
        ROOT = d
        assert audit(os.path.join("x", "index.html")) == [], "clean page failed"
        relative = good.replace('href="%s/x/"' % SITE, 'href="/x/"')
        io.open(p, "w", encoding="utf-8").write(relative)
        assert not audit(os.path.join("x", "index.html")), "root-relative canonical failed"
        io.open(p, "w", encoding="utf-8").write(relative.replace('href="/x/"', 'href="/other/"'))
        assert len(audit(os.path.join("x", "index.html"))) == 2, "wrong relative canonical passed"
        # the exact fault that shipped: description present, everything from
        # og:type to the favicon eaten
        broken = re.sub(r'<meta name="description" content=".*?">',
                        '<meta name="description" content="d">',
                        good.replace('"/>', '"/>'), count=1, flags=re.S)
        io.open(p, "w", encoding="utf-8").write(
            good.replace('<meta property="og:title" content="T"/>', "")
                .replace('<link rel="icon" href="/favicon-transparent.png">',
                         ""))
        bad = audit(os.path.join("x", "index.html"))
        assert "no og:title" in bad and "no favicon" in bad, bad
        # a borrowed head that was never re-pointed
        io.open(p, "w", encoding="utf-8").write(
            good.replace("%s/x/" % SITE, "%s/somewhere-else/" % SITE))
        bad = audit(os.path.join("x", "index.html"))
        assert any("served at" in b for b in bad), bad
    finally:
        ROOT = keep
    return True


def main():
    canary()
    found = pages()

    # A check that examined nothing is a failure, not a pass. If the walk
    # ever stops finding pages -- a renamed directory, a skip list that grew
    # too far -- this says so instead of printing a green line.
    if len(found) < 100:
        print("  only %d page(s) examined -- the walk or the skip list is "
              "wrong, and a green result here would mean nothing" % len(found))
        return 1

    problems, known = [], []
    for rel in found:
        bad = audit(rel)
        if not bad:
            continue
        if accepted(rel, bad):
            known.append((rel, bad))
        else:
            problems.append((rel, bad))

    print("    %d reader-facing page(s) examined" % len(found))
    if known:
        print("    %d known gap(s), not blocking:" % len(known))
        for rel, bad in known:
            print("      %s -- %s" % (rel, "; ".join(bad)))

    print()
    if problems:
        print("  %d PAGE(S) WITH HEAD METADATA MISSING\n" % len(problems))
        for rel, bad in problems[:20]:
            print("  - %s" % rel)
            for b in bad:
                print("      %s" % b)
        print("\n  Set these through page_head.set_head_meta in the page's")
        print("  builder. Do not hand-edit the built file -- it regenerates.")
        return 1
    print("  Every reader-facing page carries its own title, description,")
    print("  og tags, canonical and favicon.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
