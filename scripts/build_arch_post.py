#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the served page for an Architecture Series post.

    python scripts/build_arch_post.py posts/arch-021-discovery-wave-planning.html

sync_blog.py treats arch-* as read-only pass-through, so these pages are built
once from _templates/arch-post-template.html and edited in place afterwards.
This script exists because each post used to get its own throwaway build
script, and each one reintroduced the same defects:

  * a hardcoded VERIFIED date, which stamped the accuracy badge on whatever it
    built. Five consecutive posts were badged that way with nothing checked,
    and one shipped a factual error under it. The badge here is rendered from
    the front matter that validate_arch_post.py enforces, or omitted entirely.

  * the template wraps each content slot in <p>...</p>, which is right for a
    sentence and wrong for a section body full of cards and tables. arch-020
    shipped with <p><p> and a table inside a paragraph.

  * the reference list was patched in by matching "the first </li> before a
    </ul>", and the first list on the page is the site nav. arch-020 shipped
    with four AWS documentation links in its header.

Every one of those is now handled once, here, instead of being re-derived.
"""
import glob
import hashlib
import io
import math
import os
import json
from html import escape, unescape
import re
import sys
from datetime import datetime

import yaml
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "_templates", "arch-post-template.html")

SECTIONS = ["challenge", "architecture", "why", "decisions", "closing"]

# One template, three series. _templates/arch-post-template.html is written in
# AWS terms because it predates the Azure series; rather than fork it -- three
# copies of the same page chrome drift, and the chrome is the part
# validate_arch_post.py checks hardest -- a non-AWS build rewrites the handful of
# literals that name the cloud. Order matters within each list: the longest
# string is replaced first, so "AWS Architecture Series" is not left as
# "Azure Architecture Series" by an earlier bare "AWS" -> "Azure" pass.
#
# Keyed on the source filename prefix, which is also what sync_blog.py's
# externally_built check and validate_arch_post.py's SERIES key off. A prefix
# absent here builds as AWS, which is the correct default for arch-*.
CLOUD_SERIES = {
    "az-": {
        "tag": "Azure",
        "ref_heading": "Official Azure Reference",
        "docs_description": "Microsoft's own documentation for this post's claims.",
    },
    "gcp-": {
        "tag": "GCP",
        "ref_heading": "Official Google Cloud Reference",
        "docs_description": "Google's own documentation for this post's claims.",
    },
}


def cloud_literals(spec):
    """The template rewrites for one non-AWS series, longest string first."""
    return [
        ("AWS Architecture Series", "%s Architecture Series" % spec["tag"]),
        ("Official AWS Reference", spec["ref_heading"]),
        ('<span class="tag-badge">AWS</span>',
         '<span class="tag-badge">%s</span>' % spec["tag"]),
        ('data-topics="AWS,Architecture,',
         'data-topics="%s,Architecture,' % spec["tag"]),
    ]


def previous_post(src_path):
    """Return (slug, short_title) of the post this one follows, or (None, None).

    Derived from the filename rather than passed in. The predecessor of
    arch-024 can only be the highest-numbered arch- post below 024, so it was
    never information a caller needed to supply -- and supplying it optionally
    meant forgetting it produced a page that still passed validation.

    That is not hypothetical: arch-022 and arch-024 both shipped with
    <nav class="post-nav"></nav> because this script was run with the source
    path alone. validate_arch_post.py could not catch it, because a missing
    Previous link is correct for the first post of a series and indistinguishable
    from a forgotten argument.

    Returns (None, None) for the genuine first post, which is the only case that
    should drop the Previous half of the nav.
    """
    name = os.path.basename(src_path)
    m = re.match(r"([a-z]+-)(\d+)-", name)
    if not m:
        return None, None
    prefix, num = m.group(1), int(m.group(2))

    best = None
    for cand in glob.glob(os.path.join(ROOT, "posts", "%s*.html" % prefix)):
        cm = re.match(r"%s(\d+)-" % re.escape(prefix), os.path.basename(cand))
        if not cm:
            continue
        n = int(cm.group(1))
        if n < num and (best is None or n > best[0]):
            best = (n, cand)

    if best is None:
        return None, None

    fm = yaml.safe_load(io.open(best[1], encoding="utf-8").read().split("---", 2)[1])
    title = fm["title"]
    short = title.split("—", 1)[1].strip() if "—" in title else title
    return fm["slug"], short


def build(src_path, prev_slug=None, prev_title=None, *, defer_nav=False):
    # Derive the predecessor unless a caller deliberately overrode it.
    if prev_slug is None:
        prev_slug, prev_title = previous_post(src_path)

    raw = io.open(src_path, encoding="utf-8").read()
    _, fm_text, body = raw.split("---", 2)
    fm = yaml.safe_load(fm_text)
    slug = fm["slug"]

    def section(sid):
        m = re.search(r'<div class="section" id="%s">(.*?)\n  </div>' % sid, body, re.S)
        if not m:
            raise SystemExit("section %s missing from %s" % (sid, src_path))
        # the template supplies the <h2>
        return re.sub(r"\s*<h2>.*?</h2>", "", m.group(1), count=1).strip()

    content = {s: section(s) for s in SECTIONS}

    # Posts #1-#7 predate this builder and carry sections it does not know
    # about -- "tradeoffs", "snippet", "terraform" -- all of which sit between
    # decisions and closing. Extracting only SECTIONS and rendering the
    # template would drop them, which on an already-published post means
    # silently deleting a Tradeoffs and Alternatives table from a live page.
    # So carry any unrecognised section through verbatim, in source order,
    # into the slot the template exposes between decisions and closing.
    known = set(SECTIONS) | {"reference"}
    extras = [m.group(0) for m in
              re.finditer(r'  <div class="section" id="([a-z-]+)">.*?\n  </div>',
                          body, re.S)
              if m.group(1) not in known]
    extra_sections = ("\n" + "\n\n".join(extras) + "\n") if extras else ""

    refs_block = re.search(r'<div class="section" id="reference">(.*?)\n  </div>', body, re.S)
    if not refs_block:
        raise SystemExit("no reference section in %s" % src_path)
    ref_links = re.findall(r'<li><a href="([^"]+)"[^>]*>(.*?)</a></li>', refs_block.group(1))
    if not ref_links:
        raise SystemExit("reference section has no links")

    title = fm["title"]
    number = re.search(r"#(\d+)", title).group(1)
    short_title = title.split("—", 1)[1].strip()
    plain = BeautifulSoup(body, "html.parser").get_text()
    read_time = "%d min read" % max(1, math.ceil(len(plain.split()) / 200))
    # Accept both 'YYYY-MM-DD' and the 'YYYY-MM-DDTHH:MM:SS' form CLAUDE.md now
    # requires. Posts carry a time so that same-day posts from four windows sort
    # by when they were actually published rather than by file-read order; this
    # script parsed date-only and raised ValueError on the first post that
    # followed the new rule. Only the date part is rendered on the page.
    date = datetime.strptime(str(fm["date"])[:10], "%Y-%m-%d")
    date_display = "%s %d, %d" % (date.strftime("%b"), date.day, date.year)

    css = io.open(os.path.join(ROOT, "blog", "assets", "blog.css"), encoding="utf-8").read()
    css_version = hashlib.md5(css.encode("utf-8")).hexdigest()[:8]

    tpl = io.open(TPL, encoding="utf-8").read()

    basename = os.path.basename(src_path)
    spec = next((s for pfx, s in CLOUD_SERIES.items()
                 if basename.startswith(pfx)), None)
    if spec:
        for old, new in cloud_literals(spec):
            tpl = tpl.replace(old, new)

    # Strip the template's instruction comment, which is for whoever is reading
    # the template and has no business in a served page.
    if "<!DOCTYPE html>" in tpl:
        tpl = tpl[tpl.index("<!DOCTYPE html>"):]

    # Unwrap the slots: the bodies carry their own block markup.
    for slot in ("CHALLENGE_CONTENT", "ARCHITECTURE_CONTENT", "WHY_CONTENT",
                 "DECISIONS_CONTENT", "CLOSING_CONTENT"):
        tpl = tpl.replace("<p>{{%s}}</p>" % slot, "{{%s}}" % slot)

    # A search snippet can differ from the lead paragraph readers see.
    with open(os.path.join(ROOT, "scripts", "architecture_descriptions.json"),
              encoding="utf-8") as descriptions:
        overrides = json.load(descriptions)
    snippet = fm.get("seo_description") or overrides.get(slug) or fm.get("problem")
    if not snippet or not snippet.strip():
        raise SystemExit(f"{slug}: supply seo_description or problem in front matter")

    repl = {
        "{{META_DESCRIPTION}}": escape(unescape(snippet.strip())),
        "{{FULL_TITLE}}": title,
        "{{SHORT_TITLE}}": short_title,
        "{{DESCRIPTION}}": fm.get("problem", ""),
        "{{SLUG}}": slug,
        "{{POST_NUMBER}}": number,
        "{{DATE_DISPLAY}}": date_display,
        "{{READ_TIME}}": read_time,
        "{{CSS_VERSION}}": css_version,
        "{{DISQUS_ID}}": slug,
        "{{CHALLENGE_CONTENT}}": content["challenge"],
        "{{ARCHITECTURE_CONTENT}}": content["architecture"],
        "{{WHY_CONTENT}}": content["why"],
        "{{DECISIONS_CONTENT}}": content["decisions"],
        "{{EXTRA_SECTIONS}}": extra_sections,
        "{{CLOSING_CONTENT}}": content["closing"],
        "{{AWS_DOCS_URL}}": ref_links[0][0],
        "{{AWS_DOCS_LINK_TEXT}}": ref_links[0][1],
        "{{AWS_DOCS_DESCRIPTION}}": (
            spec["docs_description"] if spec
            else "AWS's own guidance for this post's claims."),
        "{{PREV_SLUG}}": prev_slug or "",
        "{{PREV_TITLE}}": prev_title or "",
    }
    # First post of a series: drop the previous half of the post-nav rather than
    # substituting empty strings into it. This has to happen BEFORE the
    # substitution loop below, which would otherwise turn the placeholders into
    # `href="/blog//"` around an empty title — both of which
    # validate_arch_post.py rejects. Until the Azure series started, every post
    # this script built had a predecessor, so the case had never arisen.
    if not prev_slug:
        tpl = re.sub(r'<a href="/blog/\{\{PREV_SLUG\}\}/" class="post-nav-link prev">.*?</a>',
                     "", tpl, flags=re.S)

    for k, v in repl.items():
        tpl = tpl.replace(k, v)

    # Reference list: replace the <ul> INSIDE the reference section, anchored on
    # its own heading. Never on "the first list", which is the nav.
    items = "\n".join(
        '      <li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (u, t)
        for u, t in ref_links)
    ref_heading = spec["ref_heading"] if spec else "Official AWS Reference"
    m = re.search(r'(<h2>%s</h2>\s*<ul>)(.*?)(</ul>)' % ref_heading, tpl, re.S)
    if not m:
        raise SystemExit("reference <ul> not found in the template")
    tpl = tpl[:m.start(2)] + "\n" + items + "\n    " + tpl[m.end(2):]

    # Latest post: drop the next half of the nav rather than leaving it blank.
    tpl = re.sub(r'<a href="/blog/\{\{NEXT_SLUG\}\}/" class="post-nav-link next">.*?</a>',
                 "", tpl, flags=re.S)

    # The "Next in this series" callout: the post body may carry its own. If it
    # does, that content wins; if not, remove the whole callout instead of
    # leaving a heading over an empty paragraph.
    teaser = re.search(r'<strong>Next in this series</strong>\s*<p>(.*?)</p>',
                       content["closing"], re.S)
    if teaser:
        # already inside CLOSING_CONTENT, so drop the template's empty one
        tpl = re.sub(r'\s*<div class="callout">\s*<strong>Next in this series</strong>\s*'
                     r'<p>\{\{NEXT_TOPIC_TEASER\}\}</p>\s*</div>', "", tpl, count=1, flags=re.S)
    else:
        tpl = re.sub(r'\s*<div class="callout">\s*<strong>Next in this series</strong>.*?</div>',
                     "", tpl, count=1, flags=re.S)
    tpl = tpl.replace("{{NEXT_TOPIC_TEASER}}", "")

    # Accuracy badge, from the front matter or not at all.
    if fm.get("verified") and len(fm.get("verified_claims") or []) >= 2:
        d = datetime.strptime(str(fm["verified"]), "%Y-%m-%d")
        shown = "%d %s %d" % (d.day, d.strftime("%B"), d.year)
        badge = ('<div class="verified-badge">'
                 '<span class="verified-check" aria-hidden="true">&#10003;</span>'
                 '<span class="verified-text"><strong>Verified against current vendor '
                 'documentation on %s.</strong> Pricing, limits and API behaviour were checked '
                 'against the official docs on that date. Cloud services change fast &mdash; if '
                 'you are reading this much later, treat the specifics as a starting point and '
                 're-check the linked sources.</span></div>' % shown)
        tpl = tpl.replace("</header>", "</header>\n    " + badge, 1)

    out_dir = os.path.join(ROOT, "blog", slug)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "index.html")
    io.open(out_path, "w", encoding="utf-8", newline="\n").write(tpl)

    left = sorted(set(re.findall(r"\{\{[A-Z_0-9]+\}\}", tpl)))
    nav = re.search(r'<ul class="nav-links">(.*?)</ul>', tpl, re.S)
    nav_items = len(re.findall(r"<li>", nav.group(1))) if nav else 0

    # Point the previous post forward at this one. This page's own next link was
    # just dropped because nothing follows it yet, which is correct -- but the
    # post before it now has a successor, and nothing else will ever tell it so:
    # these pages are externally_built, so sync_blog.py never regenerates them.
    # Without this step a series can only be read backwards, which is how 15
    # pages across the three clouds ended up with no forward link at all.
    if not defer_nav:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import fix_series_nav
            fix_series_nav.backfill_all(quiet=True)
        except Exception as exc:                                  # noqa: BLE001
            print("  WARNING: could not back-fill the previous post's next link (%s)."
                  "  Run scripts/fix_series_nav.py by hand." % exc)

    print("wrote %s" % out_path)
    print("  %s | %s | css v=%s" % (date_display, read_time, css_version))
    print("  references: %d | nav items: %d | placeholders left: %s"
          % (len(ref_links), nav_items, left or "none"))
    # nav_items was == 3 until the site nav grew to five links on 2026-09-10,
    # at which point every arch build in every cloud window raised here after
    # already writing the page. The exact count is the site's business and has
    # changed four times; what a build can usefully assert is that the chrome
    # is present at all. validate_arch_post.py owns the real check, and it no
    # longer matches on labels either -- it looks for external links and
    # over-long labels, which is what a page-content leak into the header
    # actually looks like.
    if left or nav_items < 2:
        raise SystemExit("build produced a page that would fail validation")
    return out_path


if __name__ == "__main__":
    if sys.argv[1:2] == ["--batch"]:
        if len(sys.argv) < 3:
            raise SystemExit("Supply architecture sources after --batch")
        # The queue performs one checked navigation pass after sync.
        for source in sys.argv[2:]:
            build(source, defer_nav=True)
        raise SystemExit(0)
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    build(sys.argv[1],
          prev_slug=sys.argv[2] if len(sys.argv) > 2 else None,
          prev_title=sys.argv[3] if len(sys.argv) > 3 else None)
