#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Drive the navigation on every page at every width and check it holds.

    python scripts/check_nav.py

Why this exists
---------------
The nav has now broken four separate ways in one evening, each time from a
change that was correct for the page it was written against and wrong for one
of the others:

  the five links wrapped onto two and three rows, differently at every width
  the palette panel hung 160px off the left edge once the bar wrapped
  two orphan braces killed the brand mark rule on two pages, so the favicon
    rendered as a stretched square while the other three showed a circle
  the collapse matched links by href, and the brand mark is a link to "/",
    so the favicon disappeared from every page below 1080px

Every one of those was found by a reader looking at a phone, which is the
worst possible detector: it only fires on the pages someone happens to open,
and only after the change is live.

So this asserts the four things the bar has to do, on five page types at six
widths, and fails the build when one of them stops being true.
"""
import argparse
import base64
import http.server
import os
import re
import socketserver
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8941

PAGES = [
    ("portfolio", "/"),
    ("blog", "/blog/"),
    ("hub", "/intelligence/"),
    ("status", "/intelligence/status/"),
    ("whats-new", "/intelligence/whats-new/"),
]
WIDTHS = [320, 390, 768, 920, 1100, 1440]

DESTINATIONS = ["/", "/blog/", "/intelligence/",
                "/intelligence/whats-new/", "/intelligence/status/"]

PROBE = """() => {
  const nav = document.querySelector('nav') || document.querySelector('.nav');
  if (!nav) return { fatal: 'no nav' };

  // Nothing may stick out of the window, and the page must not scroll sideways.
  let edge = 0;
  nav.querySelectorAll('*').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && r.right > edge) edge = r.right;
  });
  window.scrollTo(300, 0);
  const sideways = window.scrollX;
  window.scrollTo(0, 0);

  const mark = document.querySelector('.brand-mark');
  const mr = mark ? mark.getBoundingClientRect() : null;
  // How much bigger the FILE is than the box it is drawn in.
  //
  // The bar pointed at favicon-transparent.png, which is 512x512 and 398KB,
  // to draw a 30-pixel circle -- on all five pages and 219 blog posts. Nothing
  // looked wrong, because a browser downscaling an image looks exactly like an
  // image that was the right size. It was found by measuring why moving
  // between two pages felt slow, not by looking at them.
  // 4x allows for a 3x-density screen and a little headroom.
  const markScale = (mark && mr && mr.width)
    ? +(mark.naturalWidth / mr.width).toFixed(1) : null;

  // The wordmark's typography, so five pages cannot set the same two words
  // three different ways again.
  const word = document.querySelector('.brand-name');
  const ws = word ? getComputedStyle(word) : null;
  // Colour is in here too: the two families agreed on the light-mode ink and
  // not the dark one -- #EDEBE6 on three pages, pure #FFFFFF on the other two,
  // which reads as one being warm and the other cold.
  const wordFace = ws
    ? [ws.fontFamily.split(',')[0].replace(/['"]/g, '').trim(),
       ws.fontWeight, ws.letterSpacing, ws.color].join('/')
    : null;

  // Every destination reachable, whether in the bar or behind the mark.
  const sheet = document.querySelector('.ck-sheet');
  const inBar = [...nav.querySelectorAll('a[href]')]
    .filter(a => a.getBoundingClientRect().width > 0)
    .map(a => a.getAttribute('href'));
  // The panel only counts when the mark that opens it is actually on screen.
  //
  // This counted the panel's links unconditionally, and the panel exists in
  // the DOM at every width -- so a bar with no links AND no mark still scored
  // five reachable destinations. That is exactly the state an iPad in
  // landscape was in, and this check passed it at 1440 without noticing.
  const ck = document.querySelector('.ck-btn');
  const markUsable = !!ck && getComputedStyle(ck).display !== 'none'
                     && ck.getBoundingClientRect().width > 0;
  const inSheet = (sheet && markUsable)
    ? [...sheet.querySelectorAll('a[href]')].map(a => a.getAttribute('href')) : [];

  // And the current page said out loud, one way or the other.
  const here = document.querySelector('.ck-here');
  const active = document.querySelector('.nav-links a.active, .ck-sheet a.is-here');

  // The mark in the BAR, and whether it actually drew.
  //
  // The blog carried a correct .nav-links a.active::after rule that had been
  // dead for weeks: a later change made the links inline-flex, which turns a
  // display:block ::after into a zero-width flex item beside the word instead
  // of a rule under it. The CSS was present, the class was on the right
  // anchor, and nothing was visible -- so this measures the pixels rather than
  // asking whether the rule exists.
  const cur = [...nav.querySelectorAll('a[aria-current="page"]')]
    .filter(a => !a.closest('.ck-sheet') && a.getBoundingClientRect().width > 0);
  // The bar's own colour and the marked link's, for the contrast check.
  // The header's own geometry, to the pixel.
  //
  // Reported as "the wordmark expands on some pages and shrinks on others,
  // and the instrument is bigger on the portfolio than on the blog". The
  // wordmark's WIDTH was identical on all five all along -- x88 w97 at 16px --
  // so every check that looked at family, weight, spacing and colour passed.
  // What differed was everything around it: four line-heights, three control
  // heights, two glyph sizes. This measures the boxes.
  const box = s => {
    const e = nav.querySelector(s);
    if (!e) return null;
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    // Appearance as well as geometry.
    //
    // The instrument button was added to three pages and rendered as a raw
    // browser button there -- grey fill, 2px outset border, square corners --
    // while this check reported the header identical, because it was
    // measuring position and size and those matched exactly. A control can be
    // the right size in the right place and still look nothing like the one
    // beside it.
    return [s, Math.round(r.x), Math.round(r.width), Math.round(r.height),
            c.fontSize, c.lineHeight,
            c.backgroundColor, c.borderStyle, c.borderWidth, c.borderRadius,
            c.color].join(' ');
  };
  // Only the parts every page carries. The instrument is on two of the five
  // by design, so it is compared separately.
  const header = ['.brand-mark', '.brand-name', '.pal-nav-btn', '.theme-toggle']
    .map(box).filter(Boolean).join(' | ');
  const instrument = box('.audio-toggle');

  const navBg = getComputedStyle(nav).backgroundColor;
  if (cur.length) cur[0].setAttribute("data-nav-current-probe", "");
  const curColour = cur.length ? getComputedStyle(cur[0]).color : null;
  // The links you are NOT on. Three values had grown here -- pure white on two
  // pages, the warm off-white on two, a third grey on the fifth -- and the
  // current-page check could not see it, because it only ever looked at the one
  // link that was marked.
  const idleEl = [...nav.querySelectorAll('.nav-links a')]
    .filter(a => !a.hasAttribute('aria-current') &&
                 a.getBoundingClientRect().width > 0)[0];
  const idleColour = idleEl ? getComputedStyle(idleEl).color : null;
  // Tag it so the check can hover exactly this link from outside.
  if (idleEl) idleEl.setAttribute('data-nav-probe', '');
  let rule = null;
  if (cur.length) {
    const a = getComputedStyle(cur[0], '::after');
    rule = { w: parseFloat(a.width) || 0, h: parseFloat(a.height) || 0,
             content: a.content };
  }
  const marked = cur.length;

  // Where the five site links actually SIT, measured from the right edge.
  //
  // Same order and same gap is not the same bar: the portfolio bought its link
  // spacing with padding while the others used the list's gap, so with one gap
  // rule applied the same five words still sat 5px further apart there. Three
  // pages looking right individually is how every one of these drifts started,
  // so the comparison is between pages, not against a number.
  //
  // Measured from the first link rather than from the window edge: the
  // Intelligence pages carry no beach-audio button, so their row genuinely
  // ends 25px further right and always will until that control exists on all
  // five. This asks whether the five words are laid out the same way, which is
  // the thing one stylesheet can promise.
  const SITE = ['/', '/blog/', '/intelligence/',
                '/intelligence/whats-new/', '/intelligence/status/'];
  const row = [...nav.querySelectorAll('.nav-links a[href]')]
    .filter(a => SITE.indexOf(a.getAttribute('href')) >= 0)
    .filter(a => a.getBoundingClientRect().width > 0)
    .map((a, i, all) => a.getAttribute('href') + '@' +
         Math.round(a.getBoundingClientRect().left -
                    all[0].getBoundingClientRect().left))
    .join(' ');

  // The bar's own order, left to right, so five pages cannot drift into five
  // different arrangements again.
  const seen = [];
  const walk = el => { [...el.children].forEach(c => {
    const r = c.getBoundingClientRect(); if (r.width < 1) return;
    if (c.matches('button,a,img,span,div.pal-nav') || !c.children.length) {
      seen.push([(c.className||'').toString().split(' ')[0] || c.tagName.toLowerCase(),
                 Math.round(r.x)]);
    } else walk(c); }); };
  walk(nav);
  seen.sort((a,b)=>a[1]-b[1]);
  const order = seen.map(x => x[0]);

  return {
    order, marked, rule, row, navBg, curColour, idleColour, header, instrument,
    edge: Math.round(edge), vw: window.innerWidth, sideways,
    wordFace,
    markScale, markSrc: mark ? mark.getAttribute('src') : null,
    markW: mr ? Math.round(mr.width) : 0,
    markVisible: !!(mr && mr.width > 0 && mr.height > 0),
    markRadius: mark ? getComputedStyle(mark).borderRadius : null,
    reach: [...new Set(inBar.concat(inSheet))],
    saysWhere: !!((here && here.textContent.trim()) || active)
  };
}"""


def hover_look(pg):
    """Colour and background of a link under the pointer.

    Hover is invisible to anything that reads the settled page, and it had
    quietly grown three behaviours: the portfolio drew a grey rectangle behind
    the word, the Intelligence pages did nothing at all, and the blog changed
    to the dark-mode tan. The rectangle survived a first fix because the rule
    drawing it only applies in light mode, so dark mode looked correct.
    """
    el = pg.query_selector("[data-nav-probe]")
    if not el:
        return None
    el.hover()
    pg.wait_for_timeout(350)
    look = pg.evaluate(
        "() => { const a = document.querySelector('[data-nav-probe]');"
        " if (!a) return null; const c = getComputedStyle(a);"
        " return c.color + ' on ' + c.backgroundColor; }")
    # Take the pointer off it again.
    #
    # It was left sitting on the link, so the NEXT reading of an unselected
    # link's colour was a reading of a hovered one -- the check reported the
    # hover colour on all five pages and called it agreement. Two measurements
    # agreeing because both are wrong in the same way is the failure this whole
    # file exists to avoid.
    pg.mouse.move(4, 400)
    pg.wait_for_timeout(250)
    return look


def _rgb(text):
    """The three channels of any colour string CSS hands back, 0-1."""
    if not text:
        return None
    nums = re.findall(r"[\d.]+", text)
    if len(nums) < 3:
        return None
    v = [float(n) for n in nums[:3]]
    # color(srgb 0.98 0.94 0.94) is already 0-1; rgb(250, 242, 242) is 0-255.
    if "srgb" not in text:
        v = [c / 255.0 for c in v]
    return v


def rendered_background(page, foreground):
    """Measure the painted bar, including gradients and material images.

    A transparent CSS backgroundColor is not black. Hide only the current
    label without changing layout and sample the pixels underneath it.
    """
    link = page.locator("[data-nav-current-probe]").first
    box = link.bounding_box()
    assert box and box["width"] and box["height"], "current link is not visible"
    png = page.screenshot(clip=box, scale="css", style="""
        [data-nav-current-probe] { visibility: hidden !important; }
    """)
    samples = page.evaluate("""async encoded => {
        const image = new Image();
        image.src = 'data:image/png;base64,' + encoded;
        await image.decode();
        const canvas = document.createElement('canvas');
        canvas.width = image.width;
        canvas.height = image.height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(image, 0, 0);
        const pixels = ctx.getImageData(0, 0, image.width, image.height).data;
        const colors = new Set();
        for (let i = 0; i < pixels.length; i += 4)
            colors.add('rgb(' + pixels.slice(i, i + 3).join(',') + ')');
        return [...colors];
    }""", base64.b64encode(png).decode("ascii"))
    return min(samples, key=lambda color: contrast(foreground, color))


def contrast(fg, bg):
    a, b = _rgb(fg), _rgb(bg)
    if not a or not b:
        return None

    def lum(v):
        f = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
             for c in v]
        return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]

    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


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
    ap.add_argument("--engine", default="webkit",
                    choices=["webkit", "chromium", "firefox"])
    args = ap.parse_args()

    os.chdir(ROOT)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv, PORT_USED = _serve(Quiet, PORT)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    from playwright.sync_api import sync_playwright

    problems = []
    faces = {}
    rows = {}
    marks = {}
    with sync_playwright() as pw:
        browser = getattr(pw, args.engine).launch()
        for name, path in PAGES:
            notes = []
            for w in WIDTHS:
                pg = browser.new_page(viewport={"width": w, "height": 820})
                pg.goto("http://127.0.0.1:%d%s" % (PORT_USED, path),
                        wait_until="networkidle", timeout=60000)
                pg.wait_for_timeout(900)
                r = pg.evaluate(PROBE)
                tag = "%s@%d" % (name, w)

                if r.get("fatal"):
                    problems.append("%s: %s" % (tag, r["fatal"]))
                    pg.close()
                    continue
                if r["edge"] > r["vw"] + 1:
                    problems.append("%s: the bar is %dpx wide in a %dpx window"
                                    % (tag, r["edge"], r["vw"]))
                if r["sideways"]:
                    problems.append("%s: the page scrolls sideways" % tag)
                if not r["markVisible"]:
                    problems.append("%s: the brand mark is not visible" % tag)
                elif r.get("markScale") and r["markScale"] > 4:
                    problems.append(
                        "%s: the brand mark is a %.0fx-oversized image (%s "
                        "drawn at %dpx)" % (tag, r["markScale"], r["markSrc"],
                                            r.get("markW") or 0))
                elif r["markRadius"] != "50%":
                    problems.append("%s: the brand mark is not round (%s)"
                                    % (tag, r["markRadius"]))
                missing = [d for d in DESTINATIONS if d not in r["reach"]]
                if missing:
                    problems.append("%s: cannot reach %s"
                                    % (tag, ", ".join(missing)))
                if not r["saysWhere"]:
                    problems.append("%s: nothing says which page this is" % tag)
                # Above the breakpoint the links are in the bar, so exactly one
                # of them has to be marked and the mark has to be visible.
                if w > 1080:
                    if r.get("marked") != 1:
                        problems.append(
                            "%s: %d link(s) in the bar marked as the current "
                            "page, expected 1" % (tag, r.get("marked") or 0))
                    else:
                        rule = r.get("rule") or {}
                        if rule.get("h", 0) < 1 or rule.get("w", 0) < 20:
                            problems.append(
                                "%s: the current page's underline measures "
                                "%.0fx%.0f -- the rule is there and nothing "
                                "draws" % (tag, rule.get("w", 0),
                                           rule.get("h", 0)))
                # Same arrangement on every page: the mark first, the cairn
                # last, the page's name immediately before it. Five pages grew
                # five different bars once -- controls hard left on three,
                # floated to the middle on one, and one missing its theme
                # control entirely -- and every one of them looked reasonable
                # on its own page.
                order = r.get("order") or []
                if order:
                    if order[0] != "nav-logo":
                        problems.append("%s: the bar does not start with the "
                                        "brand mark (%s)" % (tag, order[0]))
                    if order[-1] != "ck-btn" and "ck-btn" in order:
                        problems.append("%s: the menu mark is not last (%s)"
                                        % (tag, order[-1]))
                    if "ck-here" in order and "ck-btn" in order:
                        if order.index("ck-here") != order.index("ck-btn") - 1:
                            problems.append(
                                "%s: the page name is not beside the mark (%s)"
                                % (tag, " ".join(order)))
                # The marked link has to be READABLE on the bar it sits on,
                # in both themes.
                #
                # The colour is chosen in JS by measuring the bar, because the
                # five pages signal "light" with three different conventions.
                # That measurement was taken 60ms after the toggle, and the
                # blog ANIMATES its background -- so it read a bar still mostly
                # dark, picked the dark-mode tan, and never looked again. Live,
                # in light mode, the current page and the "you are here" label
                # were both about 2:1 on cream. Nothing in the DOM was wrong;
                # the reading was taken too early.
                if w == 1440 and r.get("curColour"):
                    r["navBg"] = rendered_background(pg, r["curColour"])
                    c = contrast(r["curColour"], r["navBg"])
                    if c is not None and c < 4.5:
                        problems.append(
                            "%s: the current page's link is %.1f:1 on the bar "
                            "(%s on %s)" % (tag, c, r["curColour"],
                                            r.get("navBg")))
                # The link row, compared against one width.
                if w == 1440 and r.get("row"):
                    rows[name] = [(h, int(x)) for h, x in
                                  (part.split("@") for part in r["row"].split())]
                if r.get("wordFace"):
                    faces.setdefault(r["wordFace"], []).append(name)
                # ...and again in the OTHER theme, which is where it failed.
                # A reader who switches the theme is the only one who ever saw
                # this, and no check had ever switched it.
                if w == 1440:
                    if r.get("curColour"):
                        marks.setdefault("as loaded", {})[name] = r["curColour"]
                    if r.get("idleColour"):
                        marks.setdefault("as loaded, unselected links",
                                         {})[name] = r["idleColour"]
                    if r.get("header"):
                        marks.setdefault("the header's geometry",
                                         {})[name] = r["header"]
                    if r.get("instrument"):
                        marks.setdefault("the instrument button",
                                         {})[name] = r["instrument"]
                    hov = hover_look(pg)
                    if hov:
                        marks.setdefault("hovered", {})[name] = hov
                    pg.evaluate("() => { const t = "
                                "document.querySelector('.theme-toggle'); "
                                "if (t) t.click(); }")
                    pg.wait_for_timeout(1800)
                    r2 = pg.evaluate(PROBE)
                    if r2.get("curColour"):
                        marks.setdefault("switched", {})[name] = r2["curColour"]
                    if r2.get("idleColour"):
                        marks.setdefault("switched, unselected links",
                                         {})[name] = r2["idleColour"]
                    hov2 = hover_look(pg)
                    if hov2:
                        marks.setdefault("switched, hovered", {})[name] = hov2
                    if r2.get("curColour"):
                        r2["navBg"] = rendered_background(pg, r2["curColour"])
                        c = contrast(r2["curColour"], r2.get("navBg"))
                        if c is not None and c < 4.5:
                            problems.append(
                                "%s: after switching the theme the current "
                                "page's link is %.1f:1 on the bar (%s on %s)"
                                % (tag, c, r2["curColour"], r2.get("navBg")))
                notes.append("%d:%d" % (w, r["edge"]))
                pg.close()
            print("  %-10s widths ok, bar width by viewport: %s"
                  % (name, " ".join(notes)))
        # And the way a reader actually meets the site: choose a theme once,
        # then walk the pages.
        #
        # Every assertion above opens each page in its own browser, so each one
        # loads in the theme it ships with and the choice never persists. The
        # bug that prompted this check could not appear that way: the blog
        # applies a remembered theme in its own script AFTER this one runs, and
        # the bar transitions to the new colour, so every reading -- including
        # the load event -- saw a bar still mid-fade. It kept the dark-mode tan
        # while the other four used the light-mode brown, on the one page a
        # reader reaches by clicking "Blog".
        walk = browser.new_context(viewport={"width": 1440, "height": 900})
        wp = walk.new_page()
        wp.goto("http://127.0.0.1:%d/" % PORT_USED, wait_until="networkidle",
                timeout=60000)
        wp.wait_for_timeout(1200)
        wp.evaluate("() => { const t = document.querySelector('.theme-toggle');"
                    " if (t) t.click(); }")
        wp.wait_for_timeout(900)
        walked = {}
        for name, path in PAGES:
            wp.goto("http://127.0.0.1:%d%s" % (PORT_USED, path),
                    wait_until="networkidle", timeout=60000)
            wp.wait_for_timeout(2200)
            got = wp.evaluate(PROBE)
            if got.get("curColour"):
                walked[name] = got["curColour"]
        walk.close()
        if len(set(walked.values())) > 1:
            by = {}
            for page, colour in walked.items():
                by.setdefault(colour, []).append(page)
            for colour, pages in sorted(by.items(), key=lambda kv: -len(kv[1])):
                problems.append(
                    "after choosing a theme and walking the site, the current "
                    "page is marked %s on %s" % (colour, ", ".join(sorted(pages))))
        elif walked:
            print("  after choosing a theme and walking the site: %s on all %d"
                  % (list(walked.values())[0], len(walked)))

        browser.close()
    srv.shutdown()

    # Same wordmark everywhere, or nowhere. Three pages set it in Playfair
    # at 600 while the portfolio and the blog used DM Sans at 700, with
    # different letter spacing from each other -- three renderings of the
    # same two words in a bar that is otherwise identical.
    if len(faces) > 1:
        for face, where in sorted(faces.items(), key=lambda kv: -len(kv[1])):
            problems.append("the wordmark is %s on %s"
                            % (face, ", ".join(sorted(set(where)))))
    elif faces:
        print("  wordmark: %s on every page" % list(faces)[0])

    # Compared against the middle of the five, with 6px of slack.
    #
    # Not exact equality: the current page's link is set at 600 where the rest
    # are 500, so whichever word is bold is a couple of pixels wider and
    # everything after it shifts -- on a different word on every page. That is
    # the marking working, not the bar drifting. Six pixels is under half a
    # character and well below the 25px that a missing control moves things,
    # or the 99px that a wrapped label did.
    if rows:
        cols = {}
        for name, offs in rows.items():
            for href, x in offs:
                cols.setdefault(href, []).append((name, x))
        worst = 0
        for href, seen in cols.items():
            mid = sorted(x for _, x in seen)[len(seen) // 2]
            for name, x in seen:
                if abs(x - mid) > 6:
                    problems.append(
                        "at 1440 %s sits %+dpx from where the other pages put "
                        "it, on %s" % (href, x - mid, name))
                worst = max(worst, abs(x - mid))
        if worst <= 6:
            print("  the five links are laid out the same way on every page "
                  "(worst disagreement %dpx)" % worst)

    # The SAME colour on every page, not merely a readable one.
    #
    # Contrast alone passed a bar where the blog marked the current page
    # in the dark-mode tan while the other four used the light-mode brown:
    # 4.5:1 is a floor, and two different colours can both clear it. What a
    # reader sees is one page not matching the other four, which is the
    # complaint that has come back more times than any other.
    for when, seen in sorted(marks.items()):
        if len(set(seen.values())) > 1:
            by = {}
            for page, colour in seen.items():
                by.setdefault(colour, []).append(page)
            for colour, pages in sorted(by.items(), key=lambda kv: -len(kv[1])):
                problems.append("%s: %s on %s"
                                % (when, colour, ", ".join(sorted(pages))))
        elif seen:
            print("  %s: %s on all %d pages"
                  % (when, list(seen.values())[0], len(seen)))

    if problems:
        print("\n  %d NAVIGATION PROBLEM(S)\n" % len(problems))
        for p in problems:
            print("  - %s" % p)
        return 1
    print("\n  the bar fits, the mark shows, every page is reachable, and each")
    print("  page says which one it is -- on %d pages at %d widths."
          % (len(PAGES), len(WIDTHS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
