# -*- coding: utf-8 -*-
"""Set the per-page head metadata on a borrowed head template.

Seven pages take build_news_page.PAGE as their head and then rewrite the
title, the description and the canonical. Each did it with three re.sub
calls of its own, and the description pattern was:

    r'<meta name="description" content=".*?">'   with flags=re.S

Every meta tag in that template is self-closing -- content="..."/> -- so
".*?" cannot stop at the end of its own tag. With re.S it keeps going to
the first '">' in the rest of the head, which is the favicon:

    <link rel="icon" href="/favicon-transparent.png" type="image/png">

So the replacement swallowed everything in between. Measured on the built
pages: five og tags, twitter:card, the canonical, both rel="alternate"
feed links and the favicon were absent from all seven, and present on the
template they were copied from. There is no favicon.ico at the root, so
those pages had no tab icon at all.

Nothing reported it. re.sub returns the string unchanged when it does not
match, so the canonical substitution that followed was a silent no-op on
a canonical that had already been deleted, and a head missing tags still
renders perfectly.

Every pattern here uses [^"]* so a match cannot leave its own attribute,
and every one asserts it matched. check_head_meta.py checks the output.
"""
import re

SITE = "https://jayanthkatta.com"
SUFFIX = " | Jayanth Katta"

# Group 1 is the value to replace in each. [^"]* is the whole point: it
# cannot cross the closing quote, with or without re.S, self-closing or not.
_TITLE = r"<title>([^<]*)</title>"
_DESC = r'<meta name="description" content="([^"]*)"'
_OG_TITLE = r'<meta property="og:title" content="([^"]*)"'
_OG_DESC = r'<meta property="og:description" content="([^"]*)"'
_OG_URL = r'<meta property="og:url" content="([^"]*)"'
_CANON = r'<link rel="canonical" href="([^"]*)"'


def _set(head, pattern, value, what):
    m = re.search(pattern, head)
    assert m, ("no %s in this head template -- it changed shape, and a "
               "silent miss here is how the tags went missing before" % what)
    return head[:m.start(1)] + value + head[m.end(1):]


def set_head_meta(head, title, desc, path, og_title=None, og_desc=None):
    """Point a borrowed head at this page.

    title  full <title>, including the site suffix
    desc   meta description
    path   absolute path with both slashes, e.g. "/intelligence/ai/"
    """
    assert path.startswith("/") and path.endswith("/") or path.endswith(
        ".html"), path
    url = SITE + path
    # CLAUDE.md: og:title drops the suffix that belongs in <title>.
    if og_title is None:
        og_title = title[:-len(SUFFIX)] if title.endswith(SUFFIX) else title
    head = _set(head, _TITLE, title, "<title>")
    head = _set(head, _DESC, desc, "meta description")
    head = _set(head, _OG_TITLE, og_title, "og:title")
    head = _set(head, _OG_DESC, og_desc or desc, "og:description")
    head = _set(head, _OG_URL, url, "og:url")
    head = _set(head, _CANON, url, "canonical")
    return head


def canary():
    """A helper that cannot fail is worse than no helper.

    The sample reproduces the shape that broke: self-closing tags, and a
    favicon carrying the '">' the old pattern ran to.
    """
    sample = (
        '<head>\n<title>Old | Jayanth Katta</title>\n'
        '<meta name="description" content="old desc"/>\n'
        '<meta property="og:type" content="website"/>\n'
        '<meta property="og:title" content="Old"/>\n'
        '<meta property="og:description" content="old og"/>\n'
        '<meta property="og:url" content="https://jayanthkatta.com/x/"/>\n'
        '<meta property="og:image" content="%s/blog/assets/x.png"/>\n'
        '<meta name="twitter:card" content="summary_large_image"/>\n'
        '<link rel="canonical" href="https://jayanthkatta.com/x/"/>\n'
        '<link rel="alternate" type="application/rss+xml" href="/r.xml"/>\n'
        '<link rel="icon" href="/favicon-transparent.png" '
        'type="image/png">\n' % SITE)

    out = set_head_meta(sample, "New | Jayanth Katta", "new desc", "/new/")

    assert "<title>New | Jayanth Katta</title>" in out
    assert 'name="description" content="new desc"' in out
    # the suffix is dropped for og:title and kept for <title>
    assert 'og:title" content="New"' in out
    assert 'og:description" content="new desc"' in out
    assert 'og:url" content="%s/new/"' % SITE in out
    assert 'rel="canonical" href="%s/new/"' % SITE in out
    # and nothing between the description and the favicon was eaten
    for keep in ('og:type', 'og:image', 'twitter:card', 'rel="alternate"',
                 'rel="icon"'):
        assert keep in out, keep
    # the old pattern, proving the bug this replaces is real
    broken = re.sub(r'<meta name="description" content=".*?">',
                    '<meta name="description" content="new">',
                    sample, count=1, flags=re.S)
    assert 'og:title' not in broken and 'rel="icon"' not in broken, (
        "the original pattern no longer reproduces the fault -- re-read "
        "this module before trusting it")
    return True


if __name__ == "__main__":
    canary()
    print("page_head: canary passed")
