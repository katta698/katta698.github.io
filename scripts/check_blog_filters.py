#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the blog index stays light AND still searches the whole archive.

    python scripts/check_blog_filters.py
    python scripts/check_blog_filters.py --url https://jayanthkatta.com/blog/

Why this exists
---------------
The blog index ships one page of cards and fetches the rest from cards.json.
That fetch used to run at idle on every visit -- requestIdleCallback with a
2500ms timeout, which on a phone fires whether the browser is idle or not --
building 199 extra cards into the page for a reader looking at 24. Traced on
an emulated phone, this page spent 3.35s painting and 3.34s in layout.

It is now fetched only when something needs it. That is strictly better for
the common case and it introduces a failure that is invisible from the page:
if any entry point forgets to wait for the fetch, filtering silently searches
the newest 24 posts and reports that as the archive. Nothing looks broken --
a search just returns fewer results than it should, and only someone who knew
the post existed would notice.

So this asserts both halves at once, which is the only way either is safe:
the page must be light on arrival, and every way in must still see all of it.
"""
import argparse
import http.server
import json
import os
import socketserver
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8961


# Serve the requests at once, not one after another.
#
# socketserver.TCPServer is single-threaded, and a browser asks for the HTML,
# the stylesheets, the scripts and the font files together. They queued -- and
# with six checks in parallel, behind each other's queues as well. That is why
# the wordmark measured 114.8px (the fallback serif) instead of 96.6px
# (Playfair) only ever during a full run. daemon_threads so a hung request
# cannot outlive the check.
def _serve(handler, port):
    """A local server on `port`, or the next free one after it.

    Every one of these checks hardcodes a port, and a run that is interrupted
    leaves the socket held -- so the next run dies with WinError 10048 and
    reports nothing at all. That is worse than a failure: a check that cannot
    start looks exactly like a check that was not run, and it cost several
    rounds today at exactly the moment the answer mattered.
    """
    import socketserver as _ss
    _ss.TCPServer.allow_reuse_address = True

    # Defined here, not at module level: _ss is imported inside this function,
    # so a class built on it outside cannot see the name. That crashed four
    # checks in 1.7s each -- which in a parallel run reads like a fast failure
    # rather than a file that does not import.
    class _Threaded(_ss.ThreadingTCPServer):
        daemon_threads = True
        allow_reuse_address = True
    for p in range(port, port + 40):
        try:
            return _Threaded(("127.0.0.1", p), handler), p
        except OSError:
            continue
    raise SystemExit("no free port in %d-%d" % (port, port + 40))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=None)
    args = ap.parse_args()

    os.chdir(ROOT)
    with open(os.path.join(ROOT, "blog", "cards.json"), encoding="utf-8") as fh:
        cards = json.load(fh)
    total = len(cards)
    oldest = sorted(cards, key=lambda c: c.get("date", ""))[0]

    srv = None
    base = args.url
    if not base:
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        srv, PORT_USED = _serve(Quiet, PORT)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/blog/" % PORT_USED
    base = base.rstrip("/") + "/"

    from playwright.sync_api import sync_playwright

    problems = []
    import archive_controls as archive
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})

        # 1. Light on arrival. Waited out well past the old idle timeout.
        pg.goto(base, wait_until="load", timeout=90000)
        pg.wait_for_timeout(4000)
        n = pg.eval_on_selector_all(".post-card", "els => els.length")
        nodes = pg.evaluate("() => document.getElementsByTagName('*').length")
        print("  on arrival: %d cards, %d DOM nodes (archive holds %d posts)"
              % (n, nodes, total))
        if n >= total:
            problems.append(
                "the whole archive is built on arrival (%d cards) -- the page "
                "is paying for %d posts nobody asked for" % (n, total - n + n))

        # 2. A filter still covers everything.
        #
        topic = pg.locator('#f-topic')
        if not topic.count():
            problems.append("missing topic selector")
        else:
            archive.topic(pg, "aws architecture series")
            pg.wait_for_timeout(3000)
            built = pg.eval_on_selector_all(".post-card", "els => els.length")
            shown = pg.evaluate(
                "() => [...document.querySelectorAll('.post-card')]"
                ".filter(e => getComputedStyle(e).display !== 'none').length")
            print("  after one filter click: %d cards built, %d shown"
                  % (built, shown))
            if built < total:
                problems.append(
                    "a filter searched %d of %d posts -- the rest were never "
                    "fetched, so the result is quietly short" % (built, total))

        # Validate every selectable count, including AI versus Daily.
        for opt in topic.locator("option").all():
            value = opt.get_attribute("value")
            if value == "all":
                continue
            expected = int(opt.inner_text().rsplit("(", 1)[1].rstrip(")"))
            archive.topic(pg, value)
            shown = pg.locator(".post-card:visible").count()
            if shown != expected:
                problems.append(f"{value}: label promises {expected}, got {shown}")
        # 3. Sorting oldest-first has to reach the actual oldest post.
        archive.topic(pg, "all")
        pg.wait_for_timeout(800)
        sort = pg.query_selector(".sort-btn")
        if sort:
            archive.oldest(pg)
            pg.wait_for_timeout(3000)
            first = pg.evaluate(
                """() => {
                     const c = [...document.querySelectorAll('.post-card')]
                       .find(e => getComputedStyle(e).display !== 'none');
                     return c ? c.dataset.date : null;
                   }""")
            print("  sorted oldest-first, first card is dated %s "
                  "(archive starts %s)" % (first, oldest["date"]))
            if not first or first > oldest["date"]:
                problems.append(
                    '"Oldest" shows %s when the archive starts at %s -- it '
                    "sorted the page, not the archive" % (first, oldest["date"]))

        # 4. A deep link filters with no click to hang the fetch off.
        pg2 = b.new_page(viewport={"width": 1280, "height": 900})
        pg2.goto(base + "?tag=aws+architecture+series",
                 wait_until="load", timeout=90000)
        pg2.wait_for_timeout(4000)
        built2 = pg2.eval_on_selector_all(".post-card", "els => els.length")
        print("  ?tag= deep link: %d cards built" % built2)
        if built2 < total:
            problems.append(
                "a ?tag= link filtered %d of %d posts -- a shared link returns "
                "matches from the newest page only" % (built2, total))
        if pg2.input_value('#f-topic') != 'aws architecture series':
            problems.append("the shared URL did not restore the visible topic")
        pg2.close()

        # 5. One year at a time.
        #
        # Reported as: a single year cannot be picked, every year lights up at
        # once. This check existed and passed throughout, because it only ever
        # exercised the TOPIC row -- the year row shares the .filter-pill
        # class and had never been clicked here.
        #
        # The cause was a query for every .filter-pill on the page, which gave
        # each year pill a setTag() handler as well. Clicking 2025 also ran
        # setTag(undefined), and `p.dataset.tag === tag` is undefined ===
        # undefined for all four year pills.
        #
        # Both halves are asserted, because the broken version still LOOKED
        # filtered: pills lit, and every post on screen.
        pg3 = b.new_page(viewport={"width": 1280, "height": 900})
        pg3.goto(base, wait_until="load", timeout=90000)
        pg3.wait_for_timeout(4000)
        years = pg3.eval_on_selector_all(
            "#f-year option",
            "els => els.map(e => e.value).filter(y => y !== 'all')")
        if not years:
            print("  no year pills to test")
        else:
            print("  year pills: %s" % ", ".join(years))
            counts = {}
            for y in years:
                archive.year(pg3, y)
                pg3.wait_for_timeout(1200)
                state = pg3.evaluate(
                    "() => ({lit: [document.querySelector('#f-year').value], shown: [].slice.call("
                    "document.querySelectorAll('.post-card')).filter("
                    "c => c.style.display !== 'none').length})")
                counts[y] = state["shown"]
                if state["lit"] != [y]:
                    problems.append(
                        "clicking year %s left %s lit -- a reader cannot "
                        "select one year" % (y, state["lit"] or "nothing"))
                    print("     FAIL %s -> lit %s" % (y, state["lit"]))
                elif state["shown"] >= total:
                    problems.append(
                        "year %s shows %d of %d posts -- the pill is lit and "
                        "nothing was filtered" % (y, state["shown"], total))
                    print("     FAIL %s -> %d posts (no filtering)"
                          % (y, state["shown"]))
                else:
                    print("     ok   %s -> %d post(s)" % (y, state["shown"]))
            if len(counts) > 1 and len(set(counts.values())) == 1:
                problems.append(
                    "every year shows the same %d posts -- the pills change "
                    "which one is lit and nothing else"
                    % list(counts.values())[0])
        # 6. The month row, which never once appeared on the live site.
        #
        # It is rendered into the HTML and hidden, and rebuildMonthRow() used
        # to run only on the 24 cards the page ships. Those all fall in the
        # newest month or two, so it found fewer than two months and hid
        # itself -- for every year, on every visit, with nothing to say so.
        # Picking a year simply looked like it did nothing further.
        #
        # This asserts the reader's sequence: pick the year with the most
        # posts, and a month row must appear and must narrow the list.
        pg4 = b.new_page(viewport={"width": 1280, "height": 900})
        pg4.goto(base, wait_until="load", timeout=90000)
        pg4.wait_for_timeout(4000)
        big = max(counts, key=counts.get) if counts else None
        if not big:
            print("  no year to test the month row against")
        else:
            archive.year(pg4, big)
            pg4.wait_for_timeout(3000)
            m = pg4.evaluate(
                """() => {
                     const r = document.querySelector('#river-panel .choices');
                     if (!r) return {row: false};
                     return {row: true,
                             shown: getComputedStyle(r).display !== 'none',
                             pills: [...r.querySelectorAll('button:enabled')]
                                      .map(p => p.textContent)};
                   }""")
            print("  year %s -> month row %s, pills: %s"
                  % (big, "visible" if m.get("shown") else "HIDDEN",
                     ",".join(m.get("pills") or []) or "none"))
            if not m.get("row"):
                problems.append("there is no month row in the page at all")
            elif not m.get("shown") or len(m.get("pills") or []) < 2:
                problems.append(
                    "picking year %s (%d posts) left the month row hidden "
                    "with %d pill(s) -- the control is in the HTML and a "
                    "reader can never reach it"
                    % (big, counts[big], len(m.get("pills") or [])))
            else:
                one = [x for x in m["pills"] if x != "all"][0]
                pg4.locator('#river-panel .choices').get_by_text(one, exact=True).click(timeout=8000)
                pg4.wait_for_timeout(1500)
                narrowed = pg4.evaluate(
                    "() => [...document.querySelectorAll('.post-card')]"
                    ".filter(c => getComputedStyle(c).display !== 'none')"
                    ".length")
                print("     month %s -> %d post(s) of the year's %d"
                      % (one, narrowed, counts[big]))
                if narrowed >= counts[big]:
                    problems.append(
                        "month %s shows %d of the year's %d posts -- the "
                        "pill lights and nothing is filtered"
                        % (one, narrowed, counts[big]))
                elif narrowed == 0:
                    problems.append(
                        "month %s shows nothing, though the row offered it"
                        % one)
        pg4.close()

        b.close()
    if srv:
        srv.shutdown()

    if problems:
        print("\n  %d PROBLEM(S)\n" % len(problems))
        for p in problems:
            print("  - %s" % p)
        return 1
    print("\n  the page arrives light and every way in still sees all %d posts."
          % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
