#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check playback on Portfolio and the absence of active media on reading pages."""
import argparse
import http.server
import os
import socketserver
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["/", "/blog/", "/intelligence/", "/intelligence/whats-new/",
         "/intelligence/status/", "/data/", "/observability/"]

STATE = """() => {
  const a = document.getElementById('beach-audio');
  if (!a) return {missing: true};
  return {
    src: (a.getAttribute('src') || a.src || '').split('/').pop(),
    paused: a.paused,
    ready: a.readyState,
    time: +(a.currentTime || 0).toFixed(2),
    err: a.error ? a.error.code : null
  };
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
    for port in range(9301, 9351):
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
            # Without this a headless browser refuses to start audio at all and
            # every page would look broken for a reason that is not the site's.
            b = pw.chromium.launch(
                args=["--autoplay-policy=no-user-gesture-required"])
            for p in PAGES:
                ctx = b.new_context(viewport={"width": 1440, "height": 900})
                pg = ctx.new_page()
                errors = []
                pg.on("pageerror", lambda e: errors.append(str(e)[:70]))
                pg.goto(base + p, wait_until="load", timeout=60000)
                pg.wait_for_timeout(2600)

                if p != "/":
                    if pg.locator("#audio-toggle:visible").count() or pg.evaluate(
                        "() => [...document.querySelectorAll('#hero-video,#beach-audio')].some(m => !m.paused || m.currentSrc || m.getAttribute('src'))"
                    ):
                        problems.append("%s: unexpected Portfolio media" % p)
                    ctx.close()
                    continue
                if pg.locator("#audio-toggle").count() == 0:
                    problems.append("%s: no music button on the page" % p)
                    ctx.close()
                    continue
                try:
                    pg.click("#audio-toggle", timeout=5000)
                except Exception as exc:                       # noqa: BLE001
                    problems.append("%s: the button could not be clicked (%s)"
                                    % (p, str(exc)[:50]))
                    ctx.close()
                    continue
                # Wait for the clock to MOVE, rather than for a guess at how
                # long that takes.
                #
                # This was a flat 2.5s, and it began failing on three pages
                # while the music worked perfectly. Measured: the track is a
                # ~1MB mp3 and the browser buffers 78 SECONDS of audio before
                # the clock starts. readyState went 1 -> 4 at about five
                # seconds in, and currentTime first moved at eight:
                #
                #     2.5s  readyState 1, buffered 10.9, t=0
                #     5.0s  readyState 4, buffered 78,   t=0
                #     8.0s  readyState 4, buffered 78,   t=1.66
                #
                # So the check was calling a working button silent because a
                # local server took longer than the number someone typed. The
                # assertion is unchanged -- the clock must move, because
                # paused=false proves nothing -- only the patience is.
                try:
                    pg.wait_for_function(
                        "() => { const a = document.getElementById("
                        "'beach-audio'); return a && a.currentTime > 0; }",
                        timeout=20000)
                except Exception:                              # noqa: BLE001
                    pass                 # report it below, from the state
                s = pg.evaluate(STATE)
                ctx.close()

                if s.get("missing"):
                    problems.append("%s: no audio element to play" % p)
                    continue
                if not s["src"]:
                    problems.append(
                        "%s: the button was pressed and the audio element "
                        "still has no source -- nothing was ever wired to it, "
                        "and nothing reports that" % p)
                elif s["time"] <= 0:
                    problems.append(
                        "%s: source %s is set but the clock never moved, "
                        "after waiting 20s (paused=%s, readyState=%s, "
                        "error=%s)"
                        % (p, s["src"], s["paused"], s["ready"], s["err"]))
                # Two decimals, not one. The wait above returns the moment
                # the clock ticks past zero, so a pass often reads 0.01s --
                # and "played 0.0s" beside a PASS is the kind of line that
                # gets read as a failure and then ignored when it is not one.
                print("    %-26s %-16s readyState %s, played %.2fs"
                      % (p, s["src"] or "NO SOURCE", s["ready"], s["time"]))
                if errors:
                    problems.append("%s: script error -- %s" % (p, errors[0]))
            b.close()
    finally:
        if srv:
            srv.shutdown()

    print()
    if problems:
        print("  %d PROBLEM(S)\n" % len(problems))
        for x in problems[:10]:
            print("  - %s" % x)
        print("\n  A button that presses, changes its glyph and makes no sound")
        print("  looks like it worked. Nothing else here reports it.")
        return 1
    print("  Portfolio plays and %d reading pages stay silent." % (len(PAGES)-1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
