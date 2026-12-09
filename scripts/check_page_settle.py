#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page must not rebuild its own header in front of the reader.

    python scripts/check_page_settle.py
    python scripts/check_page_settle.py --live

Why this exists
---------------
Reported as: every other page is "static and seamless", but the blog "gets
refreshed" on every visit. It was not a reload -- the HTML came from the
service worker in 5ms and the blog painted FASTEST of the five pages. What
moved was the page's own furniture, inserted by JavaScript a few hundred
milliseconds after paint and shoving the whole post list down:

    .filter-stack   the year and month rows, 102-183px depending on width
    .sort-btn       the "Newest" toggle, 27px

Measured at 1440px before the fix: at 498ms there was no .filter-stack at all;
by 639ms it was 183px and the first card had moved from y=734 to y=863. At
390px the first card moved 666px.

All of it was avoidable. The data was already server-side -- the years come
from data-years on the grid -- and only the DOM building was not. Those rows
are rendered by sync_blog.py now and blog.js reuses them when it finds them,
falling back to building its own for pages built before this.

Reserving space instead was the obvious alternative and the wrong tool: the
stack is 102px at 640, 112px at 1024, 183px at 1440 and 147px at 1920. It does
not ladder, because the topic row wraps differently at each, and it would move
again the day a topic is added. Markup that is simply present is correct at
every width for free.

The budget is deliberately generous. This is not a layout-shift score; it is
"did the page visibly rebuild itself". A reader tolerates a banner settling
in; they do not tolerate the article list jumping half a screen.
"""
import argparse
import json
import http.server
import os
import socketserver
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The five this started with, plus the five that later moved while it was
# watching the other five. /now.html shifted 129px, /intelligence/events/
# 65px, /reinvent-2026/plan/ 28px, /resume.html 25px and
# /intelligence/clouds/ 3px -- all of it the webfont arriving after first
# paint and rewrapping text, and none of it on a page this check looked at.
PAGES = ["/", "/blog/", "/intelligence/", "/intelligence/whats-new/",
         "/intelligence/aws-daily/",
         "/intelligence/status/", "/now.html", "/resume.html",
         "/intelligence/events/", "/intelligence/clouds/",
         "/intelligence/services/",
         "/reinvent-2026/plan/"]
WIDTHS = [390, 1024, 1440]
# What the budget actually contains today, measured rather than guessed:
#
#   0px   everything except the blog
#   3px   blog
#
# It was 80 while the occasion banner still arrived after paint and cost every
# page ~37px; that banner is a blocking script in the head now and costs
# nothing. Then 50, which left room for the two real settles that remained:
# 18px on Live status and 31px on What's New.
#
# Both are 0 now. They were never "one real settle" -- they were the webfont
# swapping and rewrapping the text under it, and the fonts are self-hosted and
# preloaded with font-display:optional, so no swap happens at all. See
# scripts/fetch_fonts.py.
#
# So the budget comes down to 12. At 50 the worst page on the site used 6% of
# it, which is not a budget, it is a check that cannot fail: /now.html could
# move 129px -- and did -- on a page this did not look at, and would have been
# passed at 50 even if it had. 12 is four times the worst measured value,
# which leaves room for wrap noise and none for a returning fault.
BUDGET = 12

# An explicit anchor per page, and the shell on top of that.
#
# This has been wrong twice, both times by guessing at the element. It first
# called querySelector on every tick with a GROUP selector, so it could measure
# <main> early and a .post-card later -- two different elements -- and report
# the distance between them as movement. Pinning the element once fixed that
# and it still reported 512px on the portfolio and 545px on the blog at 390px,
# intermittently, while a direct measurement showed 3px.
#
# The reason: there is no <main> on those pages, so the group fell through to
# an <article> somewhere down the document, whose position legitimately moves
# when an image above it loads. That is a real shift, but it is not what this
# check is for, and reporting it as "the page rebuilt itself" cried wolf.
#
# So: name the anchor. HERO_BOTTOM is the shell -- if the header or the hero
# changes height, everything below moves, and that is the seamlessness being
# asked about. CONTENT is the first block a reader actually reads, named per
# page, which is what caught the filter stack being inserted after paint.
ANCHORS = {
    "/": ".about, .section, .panel",
    "/blog/": "#posts-grid, .posts-grid",
    "/intelligence/": ".wrap, .cards, .grid",
    "/intelligence/whats-new/": "#list, .controls",
    "/intelligence/status/": ".sum, .wrap",
}

INIT_TMPL = """window.__settle=[];window.__a=null;window.__h=null;
(function s(){
  if(!window.__a) window.__a=document.querySelector(%s);
  if(!window.__h) window.__h=document.querySelector('header.hero,section.hero,.hero,nav');
  var a=window.__a, h=window.__h;
  window.__settle.push({
    c: (a&&a.isConnected)?Math.round(a.getBoundingClientRect().top+window.scrollY):null,
    s: (h&&h.isConnected)?Math.round(h.getBoundingClientRect().bottom+window.scrollY):null});
  if(window.__settle.length<42)setTimeout(s,80);
})();"""


# One connection at a time was the whole problem.
#
# socketserver.TCPServer is single-threaded: it serves one request, then the
# next. A browser opening a page wants the HTML, two stylesheets, three
# scripts and two font files, and it asks for them at once -- so they queued,
# and with six checks running in parallel they queued behind each other's
# queues too.
#
# That is why check_brand reported the wordmark at 114.8px (the fallback
# serif) instead of 96.6px (Playfair) only during a full run, and why
# check_bar_settle saw the portfolio's bar slide 18px only during a full run.
# Neither was a fault in the site. Both were this line.
#
# ThreadingTCPServer serves them concurrently. daemon_threads so a hung
# request cannot keep the process alive after the check is done.
class _Threaded(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    for port in range(9001, 9051):
        try:
            srv = _Threaded(("127.0.0.1", port), H)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            return srv, port
        except OSError:
            continue
    raise SystemExit("no free port")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    os.chdir(ROOT)

    srv = None
    base = "https://jayanthkatta.com"
    if not args.live:
        srv, port = serve()
        base = "http://127.0.0.1:%d" % port

    from playwright.sync_api import sync_playwright

    problems = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            for p in PAGES:
                worst = 0
                for w in WIDTHS:
                    ctx = b.new_context(viewport={"width": w, "height": 900})
                    ctx.add_init_script(
                        INIT_TMPL % json.dumps(ANCHORS.get(p, "body")))
                    pg = ctx.new_page()
                    pg.goto(base + p, wait_until="load", timeout=60000)
                    # MEASURE AFTER PAINT, WHICH IS WHAT THIS CLAIMS.
                    #
                    # The sampler starts at document-start, so everything
                    # before load was being counted too -- and that is the
                    # page being BUILT, not a page moving. On /blog/ the grid
                    # sits wherever 612 unrendered cards leave it, so its
                    # early position has nothing to do with its final one.
                    #
                    # Measured 2026-12-04, same commit, same browser, only
                    # the PAGES list differing: /blog/ read 1px alone and
                    # 541px with "/" loaded first. A verdict that depends on
                    # which page was measured before it is not measuring this
                    # page. It had already reported 3px, 21px, 24px, 108px and
                    # 547px for one settled page, and sent a morning after a
                    # 523px regression that did not exist.
                    #
                    # Dropping the pre-load samples keeps the whole point: the
                    # defect this exists for -- content inserted or revealed
                    # after the page is up, which reads as the page refreshing
                    # itself -- happens after load by definition. The 39px
                    # news ticker that shipped hidden and appeared on a fetch
                    # is still caught, and the canary proves it every run.
                    pg.evaluate("() => { window.__settle = []; }")
                    pg.wait_for_timeout(3400)
                    rows = pg.evaluate("() => window.__settle")
                    ys = [r["c"] for r in rows if r["c"] is not None]
                    shell = [r["s"] for r in rows if r["s"] is not None]
                    ctx.close()
                    if not ys:
                        continue
                    moved = max(max(ys) - min(ys),
                                (max(shell) - min(shell)) if shell else 0)
                    worst = max(worst, moved)
                    if moved > BUDGET:
                        problems.append(
                            "%s at %dpx: the content moved %dpx after it was "
                            "painted (budget %dpx) -- something is being "
                            "inserted above it by script. Render it in the "
                            "HTML instead." % (p, w, moved, BUDGET))
                print("    %-26s worst movement after paint %3dpx" % (p, worst))
            b.close()
    finally:
        if srv:
            srv.shutdown()

    print()
    if problems:
        print("  %d PROBLEM(S)\n" % len(problems))
        for x in problems[:10]:
            print("  - %s" % x)
        print("\n  This is what 'the page refreshed itself' looks like from")
        print("  the outside. Nothing else reports it.")
        return 1
    print("  Every page settles within %dpx of where it first painted." % BUDGET)
    return 0


if __name__ == "__main__":
    sys.exit(main())
