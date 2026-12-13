#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that the HTML reader renders all five XML feeds in the saved theme.
The subscription URLs stay XML. Browser visits use the HTML reader because
some browsers no longer apply XSL stylesheets. Test both saved themes and
the default in Chromium and WebKit.
"""
import argparse
import datetime as dt
import http.server
import io
import os
import re
import socketserver
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEEDS = ["/intelligence/status/feed.xml", "/intelligence/status/feed-aws.xml",
         "/intelligence/status/feed-azure.xml", "/intelligence/status/feed-gcp.xml",
         "/blog/rss.xml"]

# (saved value, expected body class, expected to be the light ground)
CASES = [("light", "light", True), ("dark", "", False), (None, "", False)]

# The ground colour is not a constant. Every page on this site, the feeds
# included, shifts its background with the DAY OF THE WEEK, taken from the
# reader's own clock -- seven dark values and six light ones, in
# status.css and blog.css.
#
# This check was written with two of them hard-coded, so it asserted a
# Tuesday. It passed on the Tuesday it was written and has been reporting
# five feeds x three cases wrong on the other six days ever since, with a
# message about the site contradicting itself that was describing the
# check.
#
# So the expected colour is read out of the stylesheet that defines it,
# for whichever day it is now. That keeps every failure this check was
# built for -- a feed that ignores the saved theme, or whose stylesheet
# never ran -- and drops the one it invented.
_CSS = os.path.join(ROOT, "intelligence", "status", "status.css")
# JavaScript's getDay() is Sunday=0, which is what the feed's own script
# indexes with; Python's weekday() is Monday=0.
_DAY = ["sun", "mon", "tue", "wed", "thu", "fri",
        "sat"][dt.date.today().isoweekday() % 7]


def _rgb(hexcolour):
    h = hexcolour.lstrip("#")
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _ground(day, light):
    """The --bg the stylesheet gives this day, or the base when it has none.

    Six of the seven days override the light ground and all seven override
    the dark one, so a missing entry is normal and means the base value.
    """
    css = io.open(_CSS, encoding="utf-8", errors="replace").read()
    pat = (r'html\[data-palette="%s"\]%s\{--bg:(#[0-9A-Fa-f]{6})'
           % (day, r" body\.light" if light else ""))
    m = re.search(pat, css)
    if m:
        return _rgb(m.group(1))
    base = re.search(r"body\.light\{--bg:(#[0-9A-Fa-f]{6})" if light
                     else r"^:root\{--bg:(#[0-9A-Fa-f]{6})", css, re.M)
    return _rgb(base.group(1)) if base else "(no value in status.css)"


LIGHT_BG = _ground(_DAY, True)
DARK_BG = _ground(_DAY, False)

STATE = """() => ({
  transformed: !!document.querySelector('#intro h1') && !!document.querySelector('#source[href]'),
  cls: document.body ? document.body.className.trim() : '(no body)',
  bg: document.body ? getComputedStyle(document.body).backgroundColor : '-'
})"""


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

        # Served as XML, or the browser renders the markup as text and the
        # stylesheet never runs -- which would make this check pass on a
        # page no reader ever sees.
        def guess_type(self, path):
            if path.endswith(".xml"):
                return "application/xml"
            if path.endswith(".xsl"):
                return "application/xslt+xml"
            return http.server.SimpleHTTPRequestHandler.guess_type(self, path)

    socketserver.TCPServer.allow_reuse_address = True
    for port in range(9931, 9981):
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
            for engine in ("chromium", "webkit"):
                b = getattr(pw, engine).launch()
                print("  %s" % engine)
                for saved, want_cls, want_light in CASES:
                    bad = []
                    for f in FEEDS:
                        ctx = b.new_context(viewport={"width": 1440, "height": 900})
                        if saved:
                            ctx.add_init_script(
                                "try{localStorage.setItem('theme','%s');}"
                                "catch(e){}" % saved)
                        pg = ctx.new_page()
                        try:
                            pg.goto(base + "/feed-reader.html?feed=" + f, wait_until="domcontentloaded",
                                    timeout=60000)
                            pg.wait_for_timeout(1500)
                            s = pg.evaluate(STATE)
                            # One retry, for the cold start only.
                            #
                            # The very first request of a run raced the local
                            # server coming up and came back untransformed --
                            # once, on the first feed, and never again in the
                            # run or on a re-run. Reloading costs a second and
                            # keeps a real failure reportable; a gate that
                            # cries wolf on its first line is a gate nobody
                            # reads past.
                            if not s["transformed"]:
                                pg.reload(wait_until="domcontentloaded",
                                          timeout=60000)
                                pg.wait_for_timeout(2000)
                                s = pg.evaluate(STATE)
                        except Exception as exc:              # noqa: BLE001
                            problems.append("%s %s (saved=%s): could not load "
                                            "(%s)" % (engine, f, saved,
                                                      str(exc)[:40]))
                            ctx.close()
                            continue
                        ctx.close()
                        if not s["transformed"]:
                            problems.append(
                                "%s %s: feed reader failed to render "
                                "the XML feed" % (engine, f))
                            bad.append(f)
                            continue
                        want_bg = LIGHT_BG if want_light else DARK_BG
                        if s["cls"] != want_cls or s["bg"] != want_bg:
                            problems.append(
                                "%s %s (saved=%s): body class %r on %s, wanted "
                                "%r on %s" % (engine, f, saved, s["cls"],
                                              s["bg"], want_cls, want_bg))
                            bad.append(f)
                    print("     saved=%-5s %s"
                          % (str(saved),
                             "all %d feeds %s" % (len(FEEDS),
                                                  "light" if want_light else "dark")
                             if not bad else "%d WRONG" % len(bad)))
                b.close()
    finally:
        if srv:
            srv.shutdown()

    print()
    if problems:
        print("  %d PROBLEM(S)\n" % len(problems))
        for x in problems[:12]:
            print("  - %s" % x)
        print("\n  A feed that opens dark for a reader in light mode is the")
        print("  site contradicting itself one click outside itself.")
        return 1
    print("  Feeds follow the saved theme: %d feeds, %d states, 2 engines."
          % (len(FEEDS), len(CASES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
