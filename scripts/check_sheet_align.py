#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Each phone menu column aligns its labels and pebbles.

    python scripts/check_sheet_align.py
    python scripts/check_sheet_align.py --live

Why this exists
---------------
Reported from a phone, about the open menu: the subscribe row "seems to be
off... not in sync with what we currently have at the top". It was, by 38px.

Measured in the open sheet at 390px:

    Portfolio     stone x=21   label x=41
    Blog (here)   stone x=21   label x=44
    Intelligence  stone x=21   label x=41
    Live status   stone x=21   label x=41
    Subscribe     no stone     label x=3

Three separate faults, one of which nobody had reported:

  - .ck-sub-open declared `padding: 0`, directly under a comment saying the
    row "needs the same look the links beside it already have". It inherited
    the colour and none of the box, so it was a block button at zero padding
    with its text against the edge of the screen.
  - the current row's stone grows from 9px to 12px to say "you are here",
    which also pushed its label 3px right -- so the one line meant to read as
    here was the one line out of column.
  - on the portfolio, the page's own section links (About, Writing, Skills,
    Contact, Tools) carry no stone and so sat at x=21, a second list that
    looked like it had lost its indent.

The phone menu now has two columns. Group rows by their position in
the grid, including the full-width subscribe action in the left column.

Opening the sheet is part of it. Everything here is inside a max-width:1080px
block behind a button, so nothing that only loads a page can see any of it.
"""
import argparse
import http.server
import os
import random
import socketserver
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = [("portfolio", "/"), ("blog", "/blog/"), ("hub", "/intelligence/"),
         ("whats-new", "/intelligence/whats-new/"),
         ("status", "/intelligence/status/")]

ROWS = r"""() => {
  const sheet = document.querySelector('.ck-sheet');
  if (!sheet) return null;
  return [].slice.call(sheet.querySelectorAll('a, button.ck-sub-open'))
    .filter(function (e) { const r = e.getBoundingClientRect();
                           return r.width > 0 && r.height > 0; })
    .map(function (e) {
      const lab = e.querySelector('.ck-label');
      const dot = e.querySelector('.ck-dot');
      const t = (lab || e).getBoundingClientRect();
      return {
        text: ((lab || e).textContent || '').trim().slice(0, 18),
        labelX: Math.round(t.x),
        primary: e.closest('ul') === sheet.firstElementChild,
        dotX: dot ? Math.round(dot.getBoundingClientRect().x) : null
      };
    });
}"""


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
    for port in range(9961, 9999):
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
            for name, path in PAGES:
                ctx = b.new_context(**pw.devices["iPhone 13"])
                pg = ctx.new_page()
                url = base + path
                if args.live:
                    url += "?n=%d" % random.randint(1, 999999)
                pg.goto(url, wait_until="load", timeout=90000)
                pg.wait_for_timeout(2200)
                try:
                    pg.click("#ck-btn", timeout=8000)
                    pg.wait_for_timeout(700)
                except Exception as exc:                        # noqa: BLE001
                    problems.append("%s: could not open the menu (%s)"
                                    % (name, str(exc)[:45]))
                    ctx.close()
                    continue
                rows = pg.evaluate(ROWS)
                ctx.close()

                if not rows:
                    problems.append("%s: the menu opened with no rows in it"
                                    % name)
                    continue
                primary = [row for row in rows if row["primary"]]
                columns = [primary[::2], primary[1::2]]
                if not all(columns) or columns[0][0]["labelX"] >= columns[1][0]["labelX"]:
                    problems.append(f"{name}: missing two-column navigation")
                columns[0].extend(row for row in rows if not row["primary"])
                for col in columns:
                    for key in ("labelX", "dotX"):
                        edges = {r[key] for r in col if r[key] is not None}
                        if len(edges) > 1:
                            problems.append(f"{name}: misaligned {key} edges {edges}")
            b.close()
    finally:
        if srv:
            srv.shutdown()

    print()
    if problems:
        print("  %d PAGE(S) WHERE THE MENU DOES NOT LINE UP\n" % len(problems))
        for x in problems[:10]:
            print("  - %s" % x)
        print("\n  A row that starts 38px left of the ones above it reads as")
        print("  loose text, not as another line of the same list.")
        return 1
    print("  Labels and stones align within each menu column, on %d pages."
          % len(PAGES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
