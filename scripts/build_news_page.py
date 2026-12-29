#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build /intelligence/whats-new/ from the announcement store.

A STATIC page, on purpose. The obvious way to put this in front of readers is an
API and a Lambda, and it is the wrong first move: it costs money per question,
it needs a schema locked in before the data model has settled, and it puts a
model between the reader and a set of facts that are already exact.

Everything a reader actually asks -- which cloud, which service, how recently --
is a filter over a few hundred rows. The blog index already proves the pattern
works: pills, a text box, and client-side filtering over cards. This is that,
over announcements instead of posts.

So: no API, no Bedrock call, no per-question cost, works offline through the
service worker, and it cannot invent an announcement that does not exist.

Emits two files:
    intelligence/news.json          the data, trimmed to what the page shows
    intelligence/whats-new/index.html
"""
import io
import json
import os
import sys
import collections
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import news_store as store          # noqa: E402
import news_tag                     # noqa: E402
from feedback_star import star_html, STAR_CSS  # noqa: E402
from back_to_top import TOP_HTML, TOP_CSS, TOP_JS, SRC_HTML  # noqa: E402

OUT_DIR = os.path.join(ROOT, "intelligence", "whats-new")
JSON_OUT = os.path.join(ROOT, "intelligence", "news.json")
MORE_OUT = os.path.join(ROOT, "intelligence", "news-more.json")

# Announcements and releases are the default view. Blogs are marketing and CVEs
# are a different question -- showing them by default is what buried the Azure
# results under 4,353 MSRC notices.
KEEP_CLASSES = ("announcement", "release")

# ...but they are NOT excluded from the site. Searching SSM on the page returned
# "Nothing matches. Try a wider date range" while the AWS Systems Manager agent
# CVE sat in the store classed `security` and an Amazon Linux SSM item sat there
# classed `blog`. Neither was in news.json at all, so no date range and no
# filter change could ever have found them, and the page said the opposite.
#
# They go in a SECOND file, fetched only when the reader asks for them. All
# 6,810 records in one payload is roughly 1.5 MB, which is not a thing to send
# to a phone on the chance it is wanted; the default view stays ~300 KB.
MORE_CLASSES = ("blog", "security")

CLOUD_NAME = {"aws": "AWS", "azure": "Azure", "gcp": "Google Cloud"}


def sources_table():
    """Where every row on this page came from, derived from the rows themselves.

    The status page has always named its three endpoints; this page reads 65
    feeds and named none of them. It asks a reader to trust a few thousand
    announcements with no way to see what was watched -- and "we read the
    vendors' feeds" is the kind of claim that sounds like sourcing without
    being it.

    Nothing here is a hand-kept list, because a hand-kept list of 65 feeds
    goes stale the first time one is added and does so silently, in the
    direction of overstating coverage. Each source's host is the one its own
    stored items actually link to, its count is how many are held, and its
    date is the most recent thing seen from it. A feed that stops publishing
    shows as a stale date rather than vanishing.
    """
    agg = {}
    for cloud in store.CLOUDS:
        for ym in store.all_months(cloud):
            for r in store.load_month(cloud, ym).values():
                key = (cloud, r.get("source") or "unnamed")
                a = agg.setdefault(key, {"n": 0, "hosts": {}, "last": ""})
                a["n"] += 1
                u = r.get("url") or ""
                if u.startswith("http"):
                    host = u.split("/")[2]
                    a["hosts"][host] = a["hosts"].get(host, 0) + 1
                if (r.get("date") or "") > a["last"]:
                    a["last"] = r.get("date") or ""

    # ONE ROW PER DOMAIN, not one per feed.
    #
    # Sixty-five rows is not a sources table, it is the feed list printed out.
    # A reader asking "where does this come from" wants the places, and there
    # are nine of them; the sixty-five names underneath were breadth for its
    # own sake. The count of feeds is kept as a number, because "65 feeds
    # across 9 domains" is the fact worth having and it fits in a sentence.
    dom = {}
    for (cloud, src), a in agg.items():
        host = max(a["hosts"], key=a["hosts"].get) if a["hosts"] else "unknown"
        d = dom.setdefault(host, {"clouds": set(), "feeds": 0, "n": 0, "last": ""})
        d["clouds"].add(CLOUD_NAME.get(cloud, cloud))
        d["feeds"] += 1
        d["n"] += a["n"]
        if a["last"] > d["last"]:
            d["last"] = a["last"]

    rows = ""
    for host, d in sorted(dom.items(), key=lambda kv: -kv[1]["n"]):
        rows += ('<tr><td>%s</td>'
                 '<td class="host"><a href="https://%s/" target="_blank" '
                 'rel="noopener">%s</a></td>'
                 '<td class="num">%d</td><td class="num">%d</td><td>%s</td></tr>'
                 % (", ".join(sorted(d["clouds"])), host, host,
                    d["feeds"], d["n"], d["last"] or "&mdash;"))

    return ('<p class="note">%d feed%s across %d domain%s.</p>'
            '<div class="tw"><table class="src-tbl"><thead><tr><th>Cloud</th>'
            '<th>Domain</th><th class="num">Feeds</th><th class="num">Held</th>'
            '<th>Latest</th></tr></thead><tbody>%s</tbody></table></div>'
            % (len(agg), "" if len(agg) == 1 else "s",
               len(dom), "" if len(dom) == 1 else "s", rows))


def collect(classes):
    rows = []
    for cloud in store.CLOUDS:
        for ym in store.all_months(cloud):
            for r in store.load_month(cloud, ym).values():
                if r.get("class") not in classes:
                    continue
                headline = r["headline"]
                status = ""
                if cloud == "gcp" and r.get("summary"):
                    # The stored headline is "product: summary", and Google's own
                    # note text usually opens with the product again -- so the
                    # page rendered "VPC Service Controls: VPC Service Controls
                    # feature ... : VPC Service Controls supports ...", naming it
                    # three times in one line. The product is already shown as
                    # the service label underneath, so the body alone is enough.
                    headline = r["summary"]
                if cloud == "azure" and r.get("class") == "release":
                    # A GitHub release feed's title is a bare tag: "v5.4.0" on
                    # its own says nothing about what was released.
                    src = r.get("source", "").replace(" releases", "")
                    if src and not headline.lower().startswith(src.lower()):
                        headline = "%s %s" % (src, headline)
                if cloud == "azure":
                    # The lifecycle state is worth showing as a badge, and the
                    # prefix is worth removing: "[Launched] Generally Available:"
                    # in front of every Azure row is noise a reader has to read
                    # past on all 200 of them.
                    headline, status = news_tag.azure_strip(headline)
                rows.append({
                    "d": r["date"],
                    "c": cloud,
                    "t": headline,
                    "u": r.get("url", ""),
                    "s": r.get("services") or [],
                    "st": status,
                    "k": r.get("class", ""),
                })
    rows = merge_cross_posted(rows)
    rows.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
    return rows


def merge_cross_posted(rows):
    """Collapse one announcement that a vendor filed under several products.

    Google and Microsoft publish the same note in every product release-note
    section it touches. "Privileged Access Manager is generally available"
    arrived twice on 7 September 2026, once under Access Approval and once
    under Access Transparency, and the page showed two rows whose visible text
    was character-for-character identical -- the only difference being the
    small service label underneath, which is exactly where a reader is not
    looking when deciding whether they have already read a line.

    249 of 6,900 rows are redundant this way (3.6%), and it clusters: one GCP
    day carried the same sentence thirteen times and an Azure day twelve. A
    reader scrolling that sees a broken page, not a busy release day.

    The services are unioned rather than one row being dropped, so filtering by
    either product still finds the announcement. Merging on the rendered text
    and not on the stored headline is deliberate: the stored form carries a
    "Product: " prefix that the page has already moved into the label, so the
    duplicates are only identical after that transformation.
    """
    by_key = {}
    order = []
    for r in rows:
        key = (r["c"], r["d"], r["t"], r["u"])
        if key in by_key:
            seen = by_key[key]["s"]
            for svc in r["s"]:
                if svc not in seen:
                    seen.append(svc)
        else:
            by_key[key] = r
            order.append(key)
    return [by_key[k] for k in order]


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>What's new in the cloud &mdash; AWS, Azure and Google Cloud | Jayanth Katta</title>
<meta name="description" content="Browse AWS, Azure and Google Cloud announcements by service and date, with links to original releases and historical trends."/>
<meta property="og:type" content="website"/>
<meta property="og:title" content="What's new in the cloud &mdash; AWS, Azure and Google Cloud"/>
<meta property="og:description" content="Browse AWS, Azure and Google Cloud announcements by service and date, with links to original releases and historical trends."/>
<meta property="og:url" content="https://jayanthkatta.com/intelligence/whats-new/"/>
<meta property="og:image" content="https://jayanthkatta.com/blog/assets/intelligence-card.png"/>
<meta name="twitter:card" content="summary_large_image"/>
<link rel="canonical" href="https://jayanthkatta.com/intelligence/whats-new/"/>
<link rel="alternate" type="application/atom+xml" title="Cloud incidents — all three clouds" href="/intelligence/status/feed.xml"/>
<link rel="alternate" type="application/rss+xml" title="Jayanth Katta — blog" href="/blog/rss.xml"/>
<link rel="icon" href="/brand-mark-96.png" type="image/png">
<link rel="apple-touch-icon" href="/blog/assets/icons/apple-touch-icon.png"/>
<link rel="manifest" href="/manifest.webmanifest"/>
<meta name="theme-color" content="#1D2322"/>
<link rel="preload" as="font" type="font/woff2" crossorigin href="/blog/assets/fonts/dm-sans-latin.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin href="/blog/assets/fonts/playfair-latin.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin href="/blog/assets/fonts/dm-mono-400-latin.woff2">
<link rel="stylesheet" href="/blog/assets/fonts.css">
<script>
/* Byte-identical to the setter in index.html, now.html and ../index.html. */
(function(){var D=['sun','mon','tue','wed','thu','fri','sat'],p;
try{p=new URLSearchParams(location.search).get('palette')||localStorage.getItem('paletteDay');}catch(e){p=null;}
if(D.indexOf(p)===-1)p=D[new Date().getDay()];
document.documentElement.setAttribute('data-palette',p);})();
</script>
<style>
  :root{
    --ink:#1D2322; --accent:#C4A484; --accent-dim:#B09173;
    --bg:#1F1D1B; --card:#262421; --text:#EDEBE6; --text-muted:#9C9A94; --border:#2F3131;
    --aws:#C4A484; --azure:#5B7B9A; --gcp:#8A9A5B;
    --serif:'Playfair Display',Georgia,serif;
    --sans:'DM Sans',system-ui,-apple-system,sans-serif;
    --mono:'DM Mono','Cascadia Code',monospace;
  }
  html[data-palette="mon"]{--bg:#191E20;--card:#1F2528}
  html[data-palette="tue"]{--bg:#1F1D1B;--card:#262421}
  html[data-palette="wed"]{--bg:#191F1E;--card:#1F2625}
  html[data-palette="thu"]{--bg:#211C1C;--card:#292323}
  html[data-palette="fri"]{--bg:#1B1E1B;--card:#212622}
  html[data-palette="sat"]{--bg:#1D1D21;--card:#242429}
  html[data-palette="sun"]{--bg:#1D1E1B;--card:#232521}
  body.light .chip.aws{color:#705539}
  body.light .chip.azure{color:#3C5570}
  body.light .chip.gcp{color:#515C32}
  body.light{--text:#2C2A29;--text-muted:#6B6A66;--border:#CFCFCE;--bg:#F7F4EF;--card:#E9E6E0}
  html[data-palette="mon"] body.light{--bg:#EFF7FB;--card:#E0E9ED}
  html[data-palette="tue"] body.light{--bg:#F7F4EF;--card:#E9E6E0}
  html[data-palette="wed"] body.light{--bg:#EFF8F7;--card:#DFEAE9}
  html[data-palette="thu"] body.light{--bg:#FAF2F2;--card:#EDE4E3}
  html[data-palette="fri"] body.light{--bg:#F2F8F3;--card:#E3EAE4}
  html[data-palette="sat"] body.light{--bg:#F4F4FA;--card:#E6E6ED}
  html[data-palette="sun"] body.light{--bg:#F5F7F2;--card:#E7E9E3}

  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--text);font-family:var(--sans);
       -webkit-font-smoothing:antialiased;transition:background .25s,color .25s}
  a{color:inherit}
  nav{display:flex;align-items:center;justify-content:space-between;padding:0 3rem;height:64px;box-sizing:border-box;
      position:sticky;top:0;z-index:100;background:var(--ink);color:#EDEBE6}
  /* .65rem, matching blog.css and index.html. The bar carried two
   different values -- .65rem on the portfolio and the blog, .6rem on the
   three Intelligence pages -- so the wordmark sat 0.8px further from the
   mark on two tabs than on the other three. Reported as the mark and name
   'shrinking a little' on one tab and 'changing' on another. Everything
   else about them was already identical: same file, same 96x96 source at
   30x30, same radius, same Playfair face at 96.6px wide, no font swap. */
.nav-logo{display:flex;align-items:center;gap:.65rem;text-decoration:none;color:#EDEBE6}
  .brand-name{font-family:var(--serif);font-weight:600;font-size:1rem}
  .nav-links{display:flex;gap:1.5rem;list-style:none;align-items:center;margin:0;padding:0}
  .nav-links a{font-size:14px;font-weight:500;color:rgba(237,235,230,.72);text-decoration:none;transition:color .2s}
  .nav-links a:hover{color:var(--accent)}
  /* You are here. Three signals, not one: colour, weight and a rule under
     the word. Colour alone is what the blog had, and it is the signal that
     fails for a reader who cannot separate the accent from the grey. */
  .nav-links a.active{color:var(--accent);font-weight:600}
  .nav-links a.active::after{content:"";display:block;height:2px;
    margin-top:3px;border-radius:2px;background:currentColor;opacity:.85}
  .theme-toggle{display:flex;align-items:center;justify-content:center;background:transparent;
    border:none;border-radius:50%;padding:0;width:32px;height:32px;flex-shrink:0;line-height:1;
    color:rgba(237,235,230,.72);font-family:var(--sans);opacity:.85;cursor:pointer;
    transition:opacity .15s,transform .15s}
  .theme-toggle:hover{opacity:1;transform:scale(1.1)}
  #theme-label{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
  #theme-icon{font-size:1.25rem;line-height:1}
  /* Do not delete the navigation on a phone.
     This used to be `.nav-links li:not(:last-child){display:none}`, which hid
     EVERY item except the last -- so Portfolio, Blog, Intelligence and the
     palette control all vanished and the only thing left in the bar was the
     theme toggle. The blog and home page solve this with a hamburger; these two
     pages just had no navigation at all below 720px.
     Measured: the links need 319px, and the whole bar fits in 390 once the
     brand NAME is dropped and the gaps tighten -- the mark still carries the
     link home, so nothing is lost but the wordmark. */
  @media(max-width:720px){
    nav{padding:.9rem 1rem}
    .nav-logo .brand-name{display:none}
    .nav-links{gap:.8rem}
    .nav-links a{font-size:13px}
    /* Five links, not three. The measurement above was taken when this bar
       held Portfolio, Blog and Intelligence. What's new and Live status were
       added so that every page is one click from every other, and at 390px
       the row stopped fitting -- so the whole PAGE scrolled sideways, which
       is a worse problem than the one the extra links solved.
       The row scrolls inside itself instead: nothing is hidden, nothing is
       collapsed behind a menu, and the page holds still. The scrollbar is
       suppressed because a grey trough under a nav bar reads as damage. */
    /* The row wraps rather than scrolling.
       Scrolling it was the first attempt and it was wrong twice over: the
       theme and palette controls are list items in this same row, so they
       scrolled out of initial view, and the page still gained 66px of
       sideways scroll. Wrapping cannot overflow and cannot hide a control.
       The bar grows to two lines on a phone, which costs a little height and
       keeps every destination and every control on screen. */
    nav{flex-wrap:nowrap}
    .nav-links{flex-wrap:nowrap;min-width:0}
    /* No forced break: the cairn holds the links, so the bar is a mark, a
       page name and the controls -- one row at every phone width. */
    .nav-links a{white-space:nowrap}
  }
  @media(max-width:360px){
    .nav-links{gap:.55rem}
    .nav-links a{font-size:12px}
  }

  /* The nav follows the theme. It was fixed dark in both, while home, blog
     and now all theme theirs -- so switching to light mode left a black slab
     above a cream page, and moving between sections looked like moving
     between sites. Derived from --bg the same way blog.css derives --nav-bg
     from --surface, so it tracks the daily palette too. */
  /* Opaque, in both themes, deliberately.
     This bar has been reported see-through twice. It was 94% with no blur at
     all, then 88% WITH a blur -- and a blur softens what scrolls behind it
     without hiding it, so in light mode dark body text still read straight
     through the bar. Frosted glass only works when what is behind it is
     low-contrast, and a page of black-on-cream text never is.
     So: no alpha. The bar is the page background, solid. */
  nav{background:rgb(29,35,34);
      background:var(--bg);
      color:var(--text);border-bottom:1px solid var(--border)}
  .nav-logo{color:var(--text)}
  .nav-links a{color:var(--text-muted)}
  .nav-links a:hover{color:var(--accent)}
  body.light nav{color:#1C2120}
  body.light .nav-logo{color:#1C2120}
  body.light .nav-links a{color:rgba(28,33,32,.78)}
  body.light .theme-toggle,
  body.light #theme-icon,
  body.light #theme-label{color:#1C2120}
  header.hero{background:var(--ink);color:#EDEBE6;padding:4rem 2rem 2.4rem}
  /* Hero video, matching the portfolio and the blog.
     The header already held the heading, so the clip goes behind what is there
     rather than replacing it. min-height is what gives it room: without it the
     hero is sized by its own text and the video crops to a letterbox. Both
     layers are pointer-events:none so neither can swallow a click. Copied from
     blog.css rather than reinvented, so all five pages crop and tint alike. */
  header.hero{position:relative;overflow:hidden;
    min-height:clamp(260px,34vh,380px);display:flex;flex-direction:column;
    justify-content:flex-start}
  /* flex-start, not center. With min-height set, centring means a page
     whose hero text is shorter than the minimum floats in the leftover
     space -- so the first line of text sits at a different height on
     every page, according to how much text it happens to have. Live
     status had 195px of content in a 306px band and sat 10.3px below
     What's new, which has 272px and overflows the minimum. That is the
     'the screen goes up and down when I switch pages' report. */
  .hero-video{position:absolute;inset:0;width:100%;height:100%;
    object-fit:cover;z-index:0;pointer-events:none}
  .hero-overlay{position:absolute;inset:0;z-index:1;pointer-events:none;
    background:linear-gradient(180deg,rgba(29,35,34,.45) 0%,rgba(29,35,34,.88) 100%)}
  body.light .hero-overlay{
    background:linear-gradient(180deg,rgba(29,35,34,.35) 0%,rgba(29,35,34,.75) 100%)}
  header.hero > *:not(.hero-video):not(.hero-overlay){position:relative;z-index:2}
  /* Reduce Motion stops the clip; the poster still shows. Motion nobody asked
     for is an accessibility problem, not a taste one. */
  @media (prefers-reduced-motion: reduce){ .hero-video{display:none} }
  .inner{max-width:1000px;margin:0 auto}

  /* Canonical hero band, part two. Matching the hero's own padding was not
     enough: with identical padding the first line of text still landed at 149,
     159.9 and 159.3 on the three pages, and at x=212.5, 358 and 212.5.

     Two causes, both here:
     - the eyebrow carries a top margin on What's new, and on Live status that
       same margin COLLAPSES out through .inner and moves the whole block down
       instead. Zeroing the first child's top margin settles both, and the
       hero's padding becomes the only thing that sets the distance.
     - header.hero is a flex container, so an .inner with auto width is sized
       by its content and centred at that width -- which is why What's new sat
       145px right of the other two despite the same max-width. width:100% lets
       max-width do the job it was written for.


     Part three, and the real cause of the vertical difference. The hero is a
     column flex container with justify-content:center and min-height:306px, so
     a page whose hero text is SHORTER than that minimum gets centred in the
     leftover space. Live status has 195px of content in the 306px band and was
     pushed down 10.3px; What's new has 272px, overflows the minimum, and sat
     at the padding edge. The first line's position depended on how much text
     the page happened to have, which is precisely the reported symptom.
     flex-start makes the padding the only thing that decides it.

     Keep these identical in build_news_page.py, intelligence/index.html and
     intelligence/status/status.css. check_shell_consistency.py measures it. */
  header.hero{justify-content:flex-start}
  header.hero .inner{width:100%}
  header.hero .inner > :first-child{margin-top:0}
  .eyebrow{font-family:var(--mono);font-size:.68rem;letter-spacing:.22em;text-transform:uppercase;
           color:var(--accent);margin-bottom:.9rem;display:flex;align-items:center;gap:.5rem}
  /* A slow pulse on the eyebrow dot. The page is rebuilt every morning by the
     ingest workflow, and nothing on it said so -- a reader could not tell a
     live feed from a static list. The dot is the only thing here that moves
     continuously, which is what makes it read as "still running" rather than
     as decoration. */
  .eyebrow .live{width:6px;height:6px;border-radius:50%;background:var(--accent);
                 flex-shrink:0;animation:livePulse 2.6s ease-in-out infinite}
  @keyframes livePulse{
    0%,100%{opacity:.35;box-shadow:0 0 0 0 rgba(196,164,132,.45)}
    50%    {opacity:1;  box-shadow:0 0 0 4px rgba(196,164,132,0)}
  }
  /* Static, as on /intelligence/status/. This was a one-shot gradient sweep
     over the label on every load. It is the state the reduced-motion branch
     below always resolved to, made unconditional: see the note on the header
     above for why this page no longer animates itself into place.
     The dot still pulses -- that is continuous and identical to the one on
     the status page, so it is not something a refresh reveals. */
  .eyebrow .label{color:var(--accent)}
  @media(prefers-reduced-motion:reduce){
    .eyebrow .live{animation:none;opacity:.85}
  }
  h1{font-family:var(--serif);font-size:2.1rem;line-height:1.16;margin:0 0 1.4rem;font-weight:600}
  .lede-links{margin:.85rem 0 0;display:flex;flex-wrap:wrap;align-items:center;
  gap:.35rem 1.15rem;line-height:1.6}
.lede-links .lede-go{color:var(--accent);font-weight:600;white-space:nowrap}
/* The separator disappears when the two wrap onto separate lines, where a
   middot floating at the end of a line reads as a typo rather than a divider. */
.lede-sep{opacity:.45}
@media (max-width:560px){ .lede-sep{display:none} .lede-links{gap:.5rem 0;flex-direction:column;align-items:flex-start} }
.lede{font-size:.98rem;line-height:1.7;color:rgba(237,235,230,.76);max-width:66ch;margin:0}

  /* The count, pulled out of the sentence and made the largest thing in the
     hero. It is the whole proposition of the page -- how much is actually in
     here -- and as body text it read as a footnote to the headline. */
  .tally{display:flex;align-items:baseline;gap:.7rem;margin:0 0 1.1rem;flex-wrap:wrap}
  .tally .n{font-family:var(--serif);font-size:3.1rem;line-height:1;font-weight:600;
            color:var(--accent);font-variant-numeric:tabular-nums;
            letter-spacing:-.01em}
  /* Quiet: it is a provenance line, not a headline. But present, because its
     absence is what turned "is there a delay?" into an investigation. */
  .nw-fresh{margin:.35rem 0 0;font-size:.78rem;opacity:.72;
    font-family:var(--mono, ui-monospace, monospace)}
  .tally .of{font-size:.95rem;color:rgba(237,235,230,.7);line-height:1.4;max-width:26ch}
  @media(max-width:640px){
    h1{font-size:1.65rem}header.hero{padding:2.5rem 1.2rem 1.8rem}
    .tally .n{font-size:2.5rem}
  }

  /* There was a staggered arrival here: the heading, the count, the lede and
     the lede links each started transparent and 14px low, with delays of
     .05s, .18s and .31s on top of a .7s animation. Reported from a phone as
     the header blinking on every refresh, and it is -- the last element did
     not settle until a full second after the page was otherwise readable.
     /intelligence/status/ never had it, which is why that page was the one
     that "doesn't blink". The header is now final at first paint, as it is
     there. check_entrance_blink.py keeps it that way.*/

  main{max-width:1000px;margin:0 auto;padding:1.6rem 2rem 4rem}
  @media(max-width:640px){main{padding:1.2rem 1.1rem 3rem}}

  /* Sticks BELOW the header, whatever the header currently is.
     ------------------------------------------------------------------------
     Reported from a desktop: scrolling on What's New leaves the filter row
     half hidden -- "I just see parts of it". It was pinned at a flat 56px
     while the nav is 64px tall, so eight pixels of the row sat behind the nav
     from the day it was written, which reads as a slightly clipped edge. Then
     the occasion banner started showing on this page and put the nav at 33px
     rather than 0, which turned eight pixels into forty-one and hid every one
     of All clouds / AWS / Azure / Google Cloud / 7 days / 30 days completely.

     Measured at 1440px: nav bottom 97, controls top 56, overlap 41px, all six
     pills reporting the nav as the element at their own centre point.

     Both terms are variables with fallbacks, so this follows the header
     instead of restating its size: --occasion-banner-h is 0px on the days
     with no banner and the sum is just the nav height. Same expression
     blog.css already uses for the filter stack, which is why the blog did not
     have this bug. */
  .controls{position:sticky;
            top:calc(var(--nav-h, 64px) + var(--occasion-banner-h, 0px));
            z-index:50;background:var(--bg);
            padding:.9rem 0 .7rem;border-bottom:1px solid var(--border);margin-bottom:1.2rem}
  .row{display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin-bottom:.55rem}
  .row:last-child{margin-bottom:0}
  /* The toolbar: one line of controls instead of seventeen buttons.
     Each <select> is styled as a pill so the bar reads as one object, and
     the whole thing wraps to two lines on a phone rather than four. */
  .toolbar{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin:0 0 .5rem}
  .tb-f{display:inline-flex;align-items:center;gap:.3rem;min-width:0}
  .tb-f>span{font-family:var(--mono,monospace);font-size:.6rem;letter-spacing:.08em;
    text-transform:uppercase;opacity:.5;white-space:nowrap}
  /* The arrow is drawn here, not by the browser.

     A <select> with no color-scheme declared gets the OS light-mode
     indicator -- a dark grey chevron, which on the dark theme is a dark
     mark on a dark pill. Reported from a phone: "it's dark, I couldn't
     see." Declaring color-scheme would fix the arrow and also hand the
     whole control to the OS; drawing it keeps the pill shape and makes the
     arrow follow the text colour in both themes.

     The glyph is a chevron in an SVG data URI with stroke=currentColor,
     which is why no colour is named twice. */
  .tb-f select{font-family:var(--sans);font-size:.78rem;font-weight:500;
    padding:.3rem 1.5rem .3rem .6rem;border-radius:999px;cursor:pointer;
    border:1px solid var(--border);background:var(--card);color:inherit;
    max-width:11rem;text-overflow:ellipsis;
    -webkit-appearance:none;-moz-appearance:none;appearance:none;
    background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round'/%3E%3C/svg%3E");
    background-repeat:no-repeat;background-position:right .55rem center;
    background-size:.55rem auto}
  /* The options list itself is still the OS widget, so it needs to be told
     which way round the page is or it opens as white-on-white. */
  .tb-f select option{background:var(--card);color:inherit}
  /* Chips: what has actually been chosen, each removing itself. Absent on an
     untouched page, so the default view carries no furniture at all.

     Named fchip, not chip: .chip is already the per-row cloud badge, and
     sharing the name meant "Clear all" matched 60 badges in the list. */
  .fchips{display:flex;flex-wrap:wrap;gap:.35rem;margin:0 0 .6rem}
  .fchip{font-family:var(--sans);font-size:.72rem;padding:.22rem .6rem;
    border-radius:999px;cursor:pointer;border:1px solid var(--accent,#c4a484);
    background:transparent;color:inherit}
  .fchip span{opacity:.6;margin-left:.15rem}
  .fchip-all{border-style:dashed;opacity:.75}
  @media (max-width:560px){
    .tb-f>span{display:none}
    .tb-f select{max-width:none}
  }
  /* The service list is a second way to ask what the search box above it
     already asks, so it is closed until wanted. Open, it wraps. */
  .svcbox{margin:.1rem 0 .6rem}
  .svcbox>summary{font-family:var(--mono,monospace);font-size:.7rem;
    letter-spacing:.04em;opacity:.6;cursor:pointer;list-style:none;
    padding:.15rem 0;user-select:none}
  .svcbox>summary::-webkit-details-marker{display:none}
  .svcbox>summary::before{content:"▸ ";opacity:.7}
  .svcbox[open]>summary::before{content:"▾ "}
  .svcbox>summary:hover{opacity:.9}
  .pill{font-family:var(--sans);font-size:.78rem;font-weight:500;padding:.3rem .72rem;
        border-radius:20px;border:1px solid var(--border);background:transparent;
        color:var(--text-muted);cursor:pointer;transition:all .15s;white-space:nowrap}
  .pill:hover{color:var(--text);border-color:var(--text-muted)}
  .pill.on{color:var(--text);border-color:transparent}
  .pill.on[data-cloud="aws"]{background:rgba(196,164,132,.22);color:var(--aws)}
  .pill.on[data-cloud="azure"]{background:rgba(91,123,154,.22);color:var(--azure)}
  .pill.on[data-cloud="gcp"]{background:rgba(138,154,91,.22);color:var(--gcp)}
  .pill.on[data-cloud="all"],.pill.on[data-days]{background:rgba(196,164,132,.2);color:var(--accent)}
  .pill.on[data-svc]{background:var(--card);color:var(--text);border-color:var(--border)}
  #q{flex:1;min-width:180px;font-family:var(--sans);font-size:.85rem;padding:.42rem .8rem;
     border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--text)}
  #news-filters .filter-title button:focus{
    outline:2px solid #dfbc87;
    outline-offset:2px;
  }
  body.light #news-filters .filter-title button:focus{outline-color:#794b28}
  #news-filters .filter-title button.pointer-open:focus{outline:none}
  #q:focus{outline:none;border-color:var(--accent)}
  .count{font-family:var(--mono);font-size:.72rem;color:var(--text-muted);margin-left:auto;white-space:nowrap}

  /* The control block is sticky, which is right on a desktop and wrong on a
     phone. Measured on 2026-09-04: 574px tall on an iPhone 14, eating 75% of
     the viewport and leaving THREE results visible while scrolling. On a
     1280px desktop the same block is 234px, 32%, and eleven results.
     Two causes, both fixed here.

     One: it stops being sticky on a narrow screen. Scrolling back to the top
     for the filters is the normal phone gesture, and it is a far smaller cost
     than surrendering three quarters of every screenful.

     Two: nineteen service pills wrap to about thirteen rows at 390px. They
     become a single horizontally-scrollable row, which is the usual mobile
     pattern and keeps the block short when you do scroll up to it. */
  @media(max-width:820px){
    .controls{position:static;top:auto;padding-bottom:.5rem}
    /* The search box and the count stop sharing a line. Fighting for one row
       cost both: the input squeezed to 242px of a 390 screen and truncated its
       own placeholder to "Filter by service or words in t", while the count ran
       flush to the edge with its last letter against the boundary. Stacked,
       the input gets the full width and the count gets a line it fits on. */
    .controls .row:has(#q){flex-direction:column;align-items:stretch;gap:.4rem}
    #q{width:100%;min-width:0}
    .count{margin-left:0;text-align:left}
    /* Wrap. This was a 2,848px horizontal scroller inside a 340px box:
       18 of 19 service pills sat off-screen and the 19th was clipped
       mid-word, with nothing to suggest the row scrolled at all. */
    #svcs{flex-wrap:wrap;overflow-x:visible;padding-bottom:.3rem}
    .count{margin-left:0}
  }

  /* A button now, not a <p>: it minimises its own day. Styled to stay the
     quiet date rule it has always been -- the affordance is the chevron and
     the count, not a change of weight. */
  .day{display:flex;align-items:center;gap:.5rem;width:100%;
       font-family:var(--mono);font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;
       color:var(--text-muted);margin:1.4rem 0 .5rem;padding:.35rem 0 .3rem;
       border:0;border-bottom:1px solid var(--border);background:none;
       text-align:left;cursor:pointer;min-height:38px}
  .day:hover{color:var(--text)}
  .day .day-t{flex:1}
  .day .day-n{font-size:.68rem;opacity:.75;font-variant-numeric:tabular-nums}
  .day .day-c{width:0;height:0;border-left:4px solid transparent;
       border-right:4px solid transparent;border-top:5px solid currentColor;
       transition:transform .15s;flex:0 0 auto}
  .day.shut .day-c{transform:rotate(-90deg)}
  .day.shut{color:var(--accent);border-bottom-style:dashed}
  /* Hold the space the announcements will fill.
     Reported from an iPhone: opening or refreshing scrolls quickly, then
     settles. The cause is measured and identical in every engine -- the
     document arrives 1,549px tall and becomes 7,990px when the script renders
     the list, 500-750ms later. A page that is a fifth of its height for half a
     second is one the browser has to correct: the address bar un-collapses and
     re-collapses, and a restored scroll position is clamped to a short
     document and then re-applied to a long one. Either reads as the page
     moving by itself.
     Not reproducible in headless Chromium or WebKit, both of which restore
     differently from Safari on a phone, so this fixes the measurable cause
     rather than the symptom I could not see.
     The two numbers are measured: a row is 107px where titles wrap and 69px
     where they do not, and a day heading is 20px. The class is dropped after
     the first render, so a filtered view is free to be shorter. */
  .list-reserved{min-height:__RESERVE_WIDE__px}
  @media (max-width:640px){.list-reserved{min-height:__RESERVE_NARROW__px}}
  .item{display:flex;gap:.7rem;padding:.55rem 0;border-bottom:1px solid transparent}
  .item:hover{border-bottom-color:var(--border)}
  .chip{flex:0 0 auto;font-family:var(--mono);font-size:.6rem;letter-spacing:.06em;
        text-transform:uppercase;padding:.2rem .45rem;border-radius:4px;height:fit-content;margin-top:.15rem}
  /* Chip text, solved per theme rather than shared. One colour cannot sit on
     both a dark card and a light one: AWS measured 1.87:1 in light and Azure
     3.04:1 in dark. The hue is kept -- the chips are how a reader tells the
     clouds apart at a glance -- and only the lightness moves, to the first
     value clearing 5:1 against the chip's own translucent layer composited
     over the card beneath it.

     Set HERE rather than in a later block: an added `.chip.azure{color}` rule
     has the same specificity as this one, so source order decides, and a rule
     placed above this lost silently. */
  .chip.aws{background:rgba(196,164,132,.18);color:#D6B896}
  .chip.azure{background:rgba(91,123,154,.2);color:#9DB6CE}
  .chip.gcp{background:rgba(138,154,91,.2);color:#BCC98E}
  .body{min-width:0}
  .title{font-size:.92rem;line-height:1.45;text-decoration:none;color:var(--text)}
  .title:hover{color:var(--accent);text-decoration:underline}
  .meta{font-family:var(--mono);font-size:.66rem;color:var(--text-muted);margin-top:.2rem}
  /* --accent is #C4A484 in BOTH themes, a light tan chosen against the dark
     ground. On the light card it measures 2.16:1 -- the lifecycle badge
     ("Generally Available") was effectively unreadable in light mode since it
     shipped, and no check saw it because contrast was advisory. #705539 is the
     same hue at 6.38:1, and is already the site's light-mode AWS text colour,
     so it introduces no new value. */
  .status{color:var(--accent);font-weight:500}
  body.light .status{color:#705539}
  .kind{color:var(--text-muted);border:1px solid var(--border);border-radius:3px;
        padding:0 .3rem;margin-right:.15rem}
  .empty{padding:2.5rem 0;color:var(--text-muted);font-size:.9rem}

  /* The shape of a service's year, above the list of individual rows.
     Appears only once a filter has narrowed the view to something a shape
     can be read from -- on the unfiltered 5,000-row view it would be noise. */
  #story{border:1px solid var(--border);border-radius:6px;padding:.95rem 1rem;
         margin:0 0 1rem;background:var(--card)}
  #story h3{margin:0 0 .2rem;font-size:1rem;font-weight:600}
  #story .sub{margin:0 0 .75rem;font-size:.8rem;color:var(--text-muted)}
  #story .sub.limit{border-left:2px solid var(--border);padding-left:.6rem;
         margin:-.3rem 0 .8rem;font-size:.76rem}
  #story .kinds{display:flex;flex-wrap:wrap;gap:.35rem;margin:0 0 .8rem}
  #story .kind-pill{font-size:.72rem;border:1px solid var(--border);
         border-radius:999px;padding:.22rem .55rem;color:var(--text-muted);
         white-space:nowrap}
  #story .kind-pill b{color:var(--text);font-weight:600}
  #story .spark{display:flex;align-items:flex-end;gap:2px;height:30px;margin:0 0 .3rem}
  #story .spark i{flex:1 1 0;background:var(--border);border-radius:1px;min-height:2px}
  #story .spark i.on{background:var(--accent)}
  #story .axis{display:flex;justify-content:space-between;font-size:.66rem;
         color:var(--text-muted);font-family:var(--mono);margin:0 0 .85rem}
  #story .ask{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center}
  #story .ask button{font:inherit;font-size:.78rem;padding:.45rem .8rem;
         border:1px solid var(--border);border-radius:6px;background:var(--bg);
         color:var(--text);cursor:pointer;min-height:38px}
  #story .ask button.primary{border-color:var(--accent);color:var(--accent)}
  #story .ask .hint{font-size:.72rem;color:var(--text-muted)}
  .note{margin-top:2rem;padding-top:1rem;border-top:1px solid var(--border);
        font-size:.78rem;line-height:1.7;color:var(--text-muted)}
  .note code{font-family:var(--mono);font-size:.72rem}
  #more{display:block;margin:1.6rem auto 0;padding:.5rem 1.4rem;font-family:var(--sans);
        font-size:.82rem;border-radius:20px;border:1px solid var(--border);
        background:transparent;color:var(--text-muted);cursor:pointer}
  #more:hover{color:var(--text);border-color:var(--text-muted)}

/* Android Chrome paints a translucent blue rectangle over anything tappable
   while a finger is down. Nothing on this site ever set
   -webkit-tap-highlight-color, so that default applied to every card, nav
   link and timeline cell -- a blue flash in a palette that has no blue in it.
   Suppressed here, and replaced rather than simply removed: taking the
   highlight away with nothing in its place makes a tap feel like it did not
   register, which is a worse bug than the flash. */
html{-webkit-tap-highlight-color:transparent}
a:active,button:active{opacity:.72}

/* Feedback star. Copied from the portfolio with every var() given a literal
   fallback -- the Intelligence pages define almost none of the eight tokens
   these rules originally relied on, and an undefined property takes the whole
   declaration with it. */
.fb-btn{--fb-star:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round' stroke-linecap='round'%3E%3Cpolygon points='12 2.8 14.95 9.05 21.6 9.95 16.75 14.5 17.95 21.2 12 18 6.05 21.2 7.25 14.5 2.4 9.95 9.05 9.05'/%3E%3C/svg%3E");
  position:fixed;right:14px;top:50%;transform:translateY(-50%);z-index:900;
  width:40px;height:40px;border-radius:11px;
  background:var(--surface, var(--card, #1E2422));
  color:var(--text, var(--tx, #EDEBE6));
  border:1px solid var(--icon-border, var(--bd, rgba(128,128,128,.32)));
  box-shadow:0 2px 10px rgba(0,0,0,.28);
  display:flex;align-items:center;justify-content:center;cursor:pointer;
  font-size:0;transition:border-color .2s,color .2s,background .2s}
.fb-btn::before{content:'';width:19px;height:19px;background:currentColor;
  -webkit-mask:var(--fb-star) center / contain no-repeat;
  mask:var(--fb-star) center / contain no-repeat}
/* A 44px thumb target without a 44px block of paint. The button is 34px on a
   phone, already past the 24px WCAG 2.5.8 floor, and growing it would put
   more opaque square over the body text it floats above. The touch area is
   extended past the edge instead: invisible, no layout, nothing moves. */
.fb-btn::after{content:'';position:absolute;top:50%;left:50%;
  transform:translate(-50%,-50%);width:44px;height:44px}
.fb-btn:hover,.fb-btn:focus-visible{
  border-color:var(--accent-gold, #C4A484);color:var(--accent-gold, #C4A484);
  box-shadow:0 3px 14px rgba(0,0,0,.34)}
.fb-overlay{display:none;position:fixed;inset:0;z-index:1200;
  background:rgba(0,0,0,.55);align-items:flex-end;justify-content:flex-start;
  padding:1.75rem}
.fb-overlay.open{display:flex}
.fb-modal{background:var(--bg-dark, #1D2322);
  border:1px solid rgba(196,164,132,.25);border-radius:16px;padding:1.5rem;
  width:300px;max-width:100%;color:var(--text-light, #EDEBE6)}
.fb-title{color:var(--text-light, #EDEBE6);font-size:15px;font-weight:600;
  margin-bottom:.35rem}
.fb-sub{color:#A7B0B4;font-size:12px;margin-bottom:1.25rem}
.fb-stars{display:flex;gap:8px;margin-bottom:.5rem}
.fb-star{width:42px;height:42px;border-radius:50%;
  border:1.5px solid rgba(196,164,132,.3);background:transparent;
  display:flex;align-items:center;justify-content:center;cursor:pointer;
  color:#A7B0B4;font-size:18px;line-height:1}
.fb-star.on{border-color:var(--accent-gold, #C4A484);
  color:var(--accent-gold, #C4A484);background:rgba(196,164,132,.1)}
.fb-labels{display:flex;justify-content:space-between;font-size:11px;
  color:#A7B0B4;margin-bottom:1rem}
.fb-textarea{width:100%;box-sizing:border-box;
  background:var(--border-dark, #2A312F);
  border:1px solid rgba(196,164,132,.2);border-radius:8px;
  color:var(--text-light, #EDEBE6);font-size:13px;padding:.6rem .7rem;
  font-family:inherit;margin-bottom:1rem;min-height:70px}
.fb-textarea::placeholder{color:#A7B0B4}
.fb-textarea:focus{outline:none;border-color:rgba(196,164,132,.5)}
.fb-footer{display:flex;justify-content:space-between;align-items:center}
.fb-skip{background:transparent;border:none;color:#A7B0B4;font-size:13px;
  cursor:pointer}
.fb-send{background:var(--accent-gold, #C4A484);color:#1D2322;border:none;
  border-radius:8px;padding:.45rem 1.1rem;font-size:13px;font-weight:700;
  cursor:pointer}
.fb-send:hover{background:#B09173}
.fb-thanks{text-align:center;padding:1rem 0;
  color:var(--text-light, #EDEBE6);font-size:14px}
.fb-thanks span{display:block;color:var(--accent-gold, #C4A484);font-size:28px;
  margin-bottom:.5rem}
.fb-thanks p{color:#A7B0B4;font-size:13px;margin-top:.35rem}
@media (max-width:640px){
  .fb-btn{width:34px;height:34px;border-radius:10px}
  .fb-btn::before{width:16px;height:16px}
  .fb-overlay{padding:.75rem}
  .fb-modal{width:100%}
}

/* Back to top. Copied from blog.css because the status page does not load it,
   with a literal fallback on every var() -- --orange, --ink and --shadow-md
   are undefined here, and an undefined token takes the whole declaration with
   it rather than falling back. */
.back-top{position:fixed;bottom:1.5rem;left:1.5rem;right:auto;
  width:40px;height:40px;border-radius:50%;
  background:var(--orange, var(--acc, #C4A484));
  color:var(--ink, #1D2322);
  border:none;cursor:pointer;display:flex;align-items:center;
  justify-content:center;opacity:0;transform:translateY(8px);
  transition:opacity .2s, transform .2s;
  box-shadow:var(--shadow-md, 0 4px 16px rgba(0,0,0,.28));
  font-size:1rem;line-height:1;z-index:200;
  touch-action:manipulation;-webkit-tap-highlight-color:transparent;
  pointer-events:none}
.back-top.show{opacity:1;transform:translateY(0);pointer-events:auto}
@media (hover:hover){
  .back-top:hover{filter:brightness(1.06)}
}
.back-top:focus-visible{filter:brightness(1.06)}
.back-top:active{filter:brightness(.94)}
@media (prefers-reduced-motion:reduce){
  .back-top{transition:none}
}
/* The jump to the sources, stacked above the back-to-top. Outlined rather
   than filled so it reads as secondary to it -- one is where you were, the
   other is where the evidence is. Every var() carries a literal for the same
   reason the button above does: an undefined token takes the whole
   declaration with it. */
.to-src{position:fixed;bottom:1.5rem;left:50%;right:auto;
  display:inline-flex;align-items:center;justify-content:center;
  min-height:44px;padding:0 1.05rem;
  /* 44px, not the 32 it was. Apple's own minimum is 44 and this sat well
     under it, which is most of why it took two goes to hit.
     touch-action:manipulation drops the 300ms wait Safari holds in case the
     tap turns into a double-tap zoom -- that delay reads as a press that did
     not register, so the finger comes down again. */
  touch-action:manipulation;-webkit-tap-highlight-color:transparent;
  border-radius:999px;text-decoration:none;
  font-family:var(--mono, ui-monospace, monospace);
  font-size:.66rem;letter-spacing:.08em;text-transform:uppercase;
  color:var(--orange, var(--acc, #C4A484));
  background:var(--card, #171A19);
  border:1px solid var(--orange, var(--acc, #C4A484));
  opacity:0;transform:translate(-50%,8px);
  transition:opacity .2s, transform .2s;
  box-shadow:var(--shadow-md, 0 4px 16px rgba(0,0,0,.28));
  z-index:200;pointer-events:none}
/* Centred on the bottom edge, level with the back-to-top rather than stacked
   over it: the two are peers -- one goes up, one goes down -- and a stack read
   as one control with a label above it. translate carries the centring, so
   both states have to restate it or the pill jumps left as it fades in. */
.to-src.show{opacity:1;transform:translate(-50%,0);pointer-events:auto}
/* Hover only where hovering exists.
   On a touch screen the first tap on an element carrying :hover styles is
   often spent applying that hover rather than following the link, and the
   second tap is the one that works. Gating it behind a hover-capable pointer
   removes the phantom first press without costing a mouse anything. */
@media (hover:hover){
  .to-src:hover{filter:brightness(1.12)}
}
.to-src:focus-visible{filter:brightness(1.12);outline:2px solid currentColor;
  outline-offset:2px}
.to-src:active{filter:brightness(.94)}
@media (prefers-reduced-motion:reduce){
  .to-src{transition:none}
}

/* The brand mark, matching the portfolio and blog exactly.
   These pages rendered a bare <img> with no class, so nothing styled it: it
   came out square with object-fit:fill, i.e. the round mark cropped to a box
   and stretched, while every other page shows a circle. --surface is not
   defined here, so it carries a fallback -- an undefined token would take the
   whole background declaration with it. */
.nav-logo .brand-mark{width:30px;height:30px;border-radius:50%;
  object-fit:contain;display:block;flex:0 0 30px;padding:1px;
  background:var(--nav-mark, rgb(41,35,35))} /* --nav-mark, not this page's own tokens: site-footer.js pins it so the circle matches the other four pages. */

/* Below 820px, the portfolio's breakpoint. Matching the number matters as
   much as matching the value: a nav that reflows at 720 on one page and 820
   on another shifts under a reader turning a phone sideways. */
@media (max-width: 820px){
  nav, .nav{padding:0 1rem}
}

/* Sources table. Scrolls sideways on a phone rather than crushing five
   columns into 360px -- the endpoint column is the one worth reading and it
   is the first thing squeezing would take. */
.src-h{margin-top:2.4rem}
.customer-sources{margin-top:1.75rem;border-top:1px solid var(--border);padding-top:1.25rem}
.customer-sources h3{font-size:1.2rem;margin:0 0 .6rem}
.customer-sources dt{font-weight:700;margin-top:.85rem}
.customer-sources dd{margin:.2rem 0 0;font-size:.92rem;line-height:1.65}
.customer-sources a{color:inherit;text-decoration:underline;text-underline-offset:.18em}
.src-tbl{width:100%;border-collapse:collapse;font-size:.8rem;min-width:33rem}
.src-tbl th,.src-tbl td{text-align:left;padding:.45rem .6rem;
  border-bottom:1px solid var(--border);vertical-align:top}
.src-tbl th{font-family:var(--mono);font-size:.66rem;letter-spacing:.06em;
  text-transform:uppercase;color:var(--text-muted);font-weight:500}
.src-tbl td:nth-child(3){font-family:var(--mono);font-size:.74rem}
.src-tbl .num{text-align:right;font-family:var(--mono)}
.src-tbl a{color:inherit;text-decoration:underline;text-underline-offset:2px}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
</style>
<!-- The shared bar's stylesheet, linked rather than injected.
     site-footer.js appended this <link> at runtime, so on every load the
     navigation was laid out twice: once by the page's own rules and again,
     visibly, when the shared file arrived. Filmed at 200ms into a hard
     refresh the icons were still in the pre-shared order and jumped into
     place afterwards -- which is what "shaky on refresh" is. In the head it
     is render-blocking, which is the point: the bar is painted once, right.
     ensureStyles() finds this and skips, so nothing is loaded twice. -->
<!-- Marks that JavaScript is running, before anything is painted, so the
     stylesheet can hide the five site links on a phone from the FIRST
     frame rather than after the cairn is built. Without this the blog --
     the largest document on the site, so the slowest to reach its
     scripts -- rendered all five overflowing the bar and overlapping the
     icons for four seconds, which reads as garbled characters.
     A class rather than a plain CSS rule so that a reader with no
     JavaScript keeps the links: the cairn that replaces them is built in
     JS, and hiding them unconditionally would leave that reader with no
     navigation at all. -->
<!-- Paint the ground before anything can block on a font.
     Six of the seven pages load the Google Fonts stylesheet in the head,
     and a remote stylesheet blocks first paint. Until it answered, the
     browser had no background to draw and painted its own white -- caught
     as a single frame at brightness 221 between two pages that are both
     dark, on a phone, which is the flash reported when moving between
     tabs. The blog self-hosts its fonts and is the one page that never
     did it.
     Reading the saved theme here rather than guessing means the first
     frame is already the right colour instead of the wrong one; the real
     stylesheet then refines it to the day's palette, which is a shade,
     not a flash. -->
<script>(function(){var d=document.documentElement;d.className+=' ck-js';try{d.style.backgroundColor=localStorage.getItem('theme')==='light'?'#F7F4EF':'#1F1D1B';}catch(e){}var I=['🎻','🎸','🥁','🎺','🎷','🎹'],n=Math.floor((Date.now()-new Date().getTimezoneOffset()*60000)/86400000);d.style.setProperty('--jk-ins',"'"+I[((n%6)+6)%6]+"'");})();</script>
<!-- Before first paint, not injected after load.
     The banner is position:fixed and the nav offsets itself by its
     height, so arriving late moved the whole header down 37px about
     790ms in -- long after the page looked finished and settled. A
     click aimed at a nav link in that window lands where the link no
     longer is, which is one of the ways "I have to click a couple of
     times" happens. Blocking and ~10KB, against a header that stops
     moving under the reader.
     data-occasion-banner is the marker blog.js and site-footer.js
     both guard on, so neither injects a second copy. -->
<script defer src="/blog/assets/occasion-banner.js?v=__JSV__" data-occasion-banner></script>
<link rel="preload" as="font" type="font/woff2" crossorigin
      href="/blog/assets/fonts/dm-sans-latin.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin
      href="/blog/assets/fonts/playfair-latin.woff2">
<link rel="stylesheet" data-site-footer-style href="/blog/assets/site-footer.css?v=__JSV__">
</head>
<body>
<nav>
  <!-- The logo stays in its own section, the way the blog's does
       (/blog/ there, /intelligence/ here). It used to jump to the
       portfolio, which is what the Portfolio tab beside it is for --
       so clicking the mark threw the reader out of the section they
       were reading. -->
  <a class="nav-logo" href="/intelligence/" aria-label="Cloud intelligence home">
    <img class="brand-mark" src="/brand-mark-96.png" alt="" width="30" height="30" aria-hidden="true">
    <span class="brand-name">Jayanth Katta</span>
  </a>
  <ul class="nav-links">
    <li><a href="/">Portfolio</a></li>
    <li><a href="/blog/">Blog</a></li>
    <li><a href="/data/">Data</a></li>
    <li><a href="/observability/">Observability</a></li>
    <li><a href="/intelligence/">Intelligence</a></li>
    <li><a href="/intelligence/whats-new/" class="active" aria-current="page">What&rsquo;s new</a></li>
    <li><a href="/intelligence/status/">Live status</a></li>
    <!-- In the markup, not built by script.
         It was created by site-footer.js on every load, so it appeared after
         the bar had painted -- which reads as the icons blinking on every
         navigation -- and it landed 10px further left on the three pages that
         wrap each control in an <li>. Here it is in the same place on every
         page from the first frame. site-footer.js finds it and skips. -->
    <li class="nav-ctl"><button class="subnav-btn" id="subnav-btn" type="button" aria-label="Subscribe" title="Subscribe" aria-expanded="false"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="3.5" cy="12.5" r="1.8" fill="currentColor"/><path d="M2 7.5a6.5 6.5 0 0 1 6.5 6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M2 3a11 11 0 0 1 11 11" fill="none" stroke="currentColor" stroke-width="2"/></svg></button></li>
    <li class="nav-ctl"><button class="audio-toggle" id="audio-toggle" type="button"
        title="Toggle beach sounds" aria-label="Toggle beach sounds">&#127907;</button></li>
    <!-- The palette control, in the markup rather than injected.
         site-footer.js created it about three seconds into every load, and the
         stylesheet reserved 44px for it in the meantime -- so the bar jumped
         TWICE: 44px left when the reservation applied, then 39px back right
         when the real button arrived. Measured in a real Chrome window on the
         reporter's own machine, which is the only place it was ever visible:
         headless browsers hid it, and I spent hours fixing smaller things.
         Here from the first frame, nothing moves. site-footer.js finds it. -->
    <li class="nav-ctl"><div class="pal-nav"><button type="button" class="pal-nav-btn" aria-expanded="false" aria-haspopup="true" aria-label="Today's colour"><span class="pal-nav-dot"></span></button><div class="pal-menu" hidden></div></div></li>
    <li class="nav-ctl">
      <button class="theme-toggle" onclick="toggleTheme()" id="theme-btn" type="button">
        <span id="theme-icon">&#9681;</span><span id="theme-label">Light</span>
      </button>
    </li>
  </ul>
</nav>

<header class="hero">
  <!-- Hero video, the same one the portfolio and the blog carry.
       Asked for as "just mimic the same for other 3 as portfolio and
       blog" -- these three were the pages WITHOUT it.
       hero-media.js is already loaded at the foot of this page for the
       audio control; it looks for #hero-video and, until now, found
       none. It is left exactly where it is rather than moved up here:
       it also wires #beach-audio, which lives at the bottom, and a
       script that runs before that element would silently leave the
       music button dead. The clip therefore arrives a little later
       here than on the blog, which is the safe trade. -->
  <video id="hero-video" class="hero-video" autoplay muted loop playsinline></video>
  <div class="hero-overlay"></div>
  <div class="inner">
    <p class="eyebrow"><span class="live" aria-hidden="true"></span><span class="label">What's new</span></p>
    <h1>What's new across AWS, Azure and Google Cloud</h1>
    <div class="tally">
      <span class="n" id="news-count" data-n="__COUNT__">__COUNT_FMT__</span>
      <span class="of">announcements from AWS, Azure and Google Cloud</span>
    </div>
    <p class="nw-fresh">__FRESH__</p>
    <p class="lede">__LEDE__</p>
    <a class="lede-go status-link" href="/intelligence/status/">Live status &rarr;</a>
  </div>
</header>

<main>
  <div class="controls" id="filters">
    <div class="row" id="clouds"></div>
    <button id="filter-summary" type="button" aria-haspopup="dialog" hidden></button>
    <div class="row">
      <input id="q" type="search" aria-label="Search updates by service or title" placeholder="Search updates by service or title&hellip;" autocomplete="off">
      <span class="count" id="count"></span>
    </div>
    <details class="svcbox"><summary id="svcsum">Filter by service</summary>
      <input type="search" id="service-search" placeholder="Search services" aria-label="Search services">
      <div class="row" id="svcs"></div>
      <p id="service-empty" role="status" hidden>No services match this search.</p>
    </details>
  </div>
  <dialog id="news-filters" aria-labelledby="filter-heading">
    <div class="filter-title"><strong id="filter-heading">Filters</strong><button type="button" autofocus>Done</button></div>
  </dialog>
  <section id="updates"><h2>Latest updates</h2>
  <p id="coverage-note" hidden aria-live="polite"></p>
  <section id="story" hidden aria-live="polite"></section>
  <div id="list" class="list-reserved"></div>
  <button id="more" hidden>Show more</button>
  <p class="note">__NOTE__</p>
  </section>
  <h2 class="src-h" id="sources">Where this comes from</h2>
  <p class="note">The table covers the news feeds indexed here. <a href="#customer-sources">Customer story sources</a> are listed separately below.</p>
  __SOURCES__
  <section aria-labelledby="customer-sources" class="customer-sources">
    <h3 id="customer-sources">Customer story sources</h3>
    <p class="note" id="story-refresh">The archive checks public English-language sources twice a day. Provider directories can omit older stories or publication dates.</p>
    <dl>
      <dt>AWS</dt>
      <dd><a href="https://aws.amazon.com/solutions/case-studies/">AWS Customer Success Stories</a> · We combine the case study cards, customer references and case studies directories.</dd>
      <dt>Azure</dt>
      <dd>We search <a href="https://www.microsoft.com/en-us/customers/search?filters=product%3Aazure">Microsoft Customer Stories for Azure</a> and check individual stories for dates. You can also browse <a href="https://azure.microsoft.com/en-us/resources/customer-stories/">Azure customer and partner stories</a>.</dd>
      <dt>Google Cloud</dt>
      <dd>We combine the <a href="https://cloud.google.com/customers">Google Cloud customer directory</a> with the <a href="https://cloud.google.com/blog/topics/customers/">customer blog</a> through its <a href="https://cloudblog.withgoogle.com/topics/customers/rss/">RSS feed</a>.</dd>
    </dl>
    <p class="note">Choose <b>Customer stories</b> and <b>All time</b> to include undated entries. We group year-only records by year and put unverified dates last.</p>
  </section>
</main><link rel="stylesheet" href="/intelligence/sections.css?v=6"><script defer src="/intelligence/sections.js?v=6"></script>

<script>
/* The headline number used to count up from 55% of itself over 1.1s on
   every load, so a refresh showed 1,900 and then 2,216. The figure ships
   correct and formatted in the HTML; nothing now overwrites it, so what you
   read first is the answer. Removed with the header's arrival animation --
   same report, same reason: a page that assembles itself in front of the
   reader reads as a blink, and /intelligence/status/ does not do it. */

function applyTheme(dark){
  document.body.classList.toggle('light', !dark);
  var i=document.getElementById('theme-icon'), l=document.getElementById('theme-label');
  if(i) i.textContent = dark ? '\\u25D1' : '\\u25D0';
  if(l) l.textContent = dark ? 'Light' : 'Dark';
}
function toggleTheme(){
  var goingDark = document.body.classList.contains('light');
  localStorage.setItem('theme', goingDark ? 'dark' : 'light');
  applyTheme(goingDark);
}
applyTheme(localStorage.getItem('theme') !== 'light');

var DATA = [], cloud = 'all', days = 30, svc = '', shown = 5;
/* Which day headers the reader has shut. Outside render() on
   purpose: re-filtering must not re-open them. */
var collapsedDays = {};
var allSvcs = false;   // is the service pill row expanded?
var more = false, MORE = null, moreLoading = false;
/* Which record kinds the reader asked for. 'news' is the default and the
   only one that needs no extra download; the other three pull news-more.json.
   This replaced an additive 'Blogs & bulletins' toggle that CONCATENATED
   15,352 records onto the announcements -- so asking for blogs gave you
   announcements plus 12,143 CVE notices plus blogs, and there was no way
   to see blogs on their own. */
var kind = 'news';
/* The AWS blog archive, 2004 onward, one file per year.

   What's New is built from RSS, and a feed only carries its recent window --
   so blogs here reached 2026 and 14 posts of 2025, while 38,000 older posts
   existed in the repository and could not be seen from this page. They are
   fetched a year at a time, because the whole set is 18.6 MB and a reader
   asking for "blogs this month" must not pay for 2004. */
var ARCH = {}, archLoading = 0, ARCHYEARS = null;

// The first year each archive actually holds. Blogs reach 2004; customer
// stories only 2013, and asking for 2004-2012 was ten 404s per load.
var ARCH_FIRST_BY = { blogs: 2004, stories: 2013 };
var ARCH_FIRST = 2004;
/* Newest first unless asked otherwise, plus an explicit year and month.

   The list never sorted: DATA arrives from the builder already in date order,
   so for years nothing here had to. Appending the 2004 archive broke that
   silently -- "Blogs, all time" opened on 2004 and a reader looking for this
   week's posts met twenty-year-old ones, with no control to say otherwise. */
var order = 'new', year = '', month = '';

function archDir(){ return kind === 'story' ? 'stories' : 'blogs'; }

function archWanted(dir){
  // Only the views that show blogs, and only when the date range reaches
  // back past what the feeds themselves carry.
  if(kind !== 'blog' && kind !== 'all' && kind !== 'story') return [];
  var lo = cutoff(), hi = new Date().getFullYear(), from;
  if(lo === '0000-00-00'){
    // "All time". cutoff() spells it '0000-00-00', which parseInt turns into
    // 0 -- and 0 is falsy, so the first version of this fell through to "this
    // year" and fetched 2026 alone. All time asked for everything and got
    // 5,986 of 39,559 posts, with nothing to say it had.
    from = ARCH_FIRST_BY[dir] || ARCH_FIRST;
  } else {
    from = parseInt(lo.slice(0, 4), 10) || hi;
  }
  var floor = ARCH_FIRST_BY[dir] || ARCH_FIRST;
  if(from < floor) from = floor;
  var out = [];
  for(var y = from; y <= hi; y++) out.push(String(y));
  if(dir === 'stories' && !days) out.push('undated');
  return out;
}

var missingStories = {};
function archiveResponse(r){
  if(!r.ok) throw Error('Archive unavailable');
  return r.json();
}
function archiveError(key){
  if(key.indexOf('stories:') === 0){
    missingStories[key] = true;
    delete ARCH[key]; // Retry on the next filter change.
  } else ARCH[key] = [];
}
function ensureArch(then){
  var dirs = kind === 'all' ? ['blogs','stories'] : [archDir()];
  var want = [];
  dirs.forEach(function(dir){
    archWanted(dir).forEach(function(y){
      var key = dir + ':' + y;
      if(!ARCH[key]) want.push(key);
    });
  });
  if(!want.length) return then && then();
  archLoading += want.length; buildPills();
  var left = want.length;
  want.forEach(function(key){
    ARCH[key] = [];                     // claim it, so it is asked for once
    fetch('/intelligence/' + key.replace(':','/') + '.json')
      .then(archiveResponse)
      .then(function(d){ delete missingStories[key]; ARCH[key] = d.items || []; })
      .catch(function(){ archiveError(key); })
      .then(function(){
        archLoading--; if(--left === 0){ buildPills(); then && then(); }
      });
  });
}

function yearsAvailable(){
  var seen = {};
  pool().forEach(function(r){ if(r.d) seen[r.d.slice(0,4)] = 1; });
  return Object.keys(seen).sort().reverse();
}

function ensureArchYear(y, then){
  if(kind === 'all') return ensureArch(then);
  if(!y || (kind !== 'story' && kind !== 'blog' && kind !== 'all')) return then && then();
  var key = archDir() + ':' + y;
  if(ARCH[key] && ARCH[key].length) return then && then();
  archLoading++; buildPills();
  fetch('/intelligence/' + archDir() + '/' + y + '.json')
    .then(archiveResponse)
    .then(function(d){ delete missingStories[key]; ARCH[key] = d.items || []; })
    .catch(function(){ archiveError(key); })
    .then(function(){ archLoading--; buildPills(); then && then(); });
}

function archRows(){
  if(kind !== 'blog' && kind !== 'all' && kind !== 'story') return [];
  var out = [];
  var pre = archDir() + ':';
  for(var k in ARCH)
    if(ARCH.hasOwnProperty(k) && ARCH[k] && (kind === 'all' || k.indexOf(pre) === 0))
      out = out.concat(ARCH[k]);
  return out;
}
var NAMES = {aws:'AWS', azure:'Azure', gcp:'Google Cloud'};
// Short form for the per-row chip only. "GOOGLE CLOUD" spelled out is
// ~180px of a 390px phone screen on EVERY row, forcing the headline to
// wrap harder for no information -- the filter pill above still says the
// full name, so nothing is lost.
var SHORT = {aws:'AWS', azure:'Azure', gcp:'GCP'};

function esc(s){return String(s).replace(/[&<>"]/g,function(c){
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}

function cutoff(){
  if(days === 0) return '0000-00-00';
  var d = new Date(); d.setDate(d.getDate() - days);
  return d.toISOString().slice(0,10);
}

/* Whole-word containment, done WITHOUT building a regex from the query.
   Two layers of escaping (Python template -> JS source -> RegExp) turned the
   boundary into a literal backspace and mangled the character class -- the
   escaping trap this repo keeps hitting. Scanning by hand needs no escaping at
   all, cannot be broken by a query containing regex metacharacters, and treats
   a hyphen as a boundary: "ssm" still finds "amazon-ssm-agent" while refusing
   "assessments", which is what indexOf was matching. */
function hasWord(hay, w){
  if(!w) return true;
  var H = hay.toLowerCase(), W = w.toLowerCase(), i = -1;
  while((i = H.indexOf(W, i + 1)) !== -1){
    var before = i === 0 ? '' : H.charAt(i - 1);
    var after = H.charAt(i + W.length);
    /* The boundaries are not symmetric, and the asymmetry is the point.

       BEFORE must be a non-word character. That is what stops a search for
       SSM answering with "a-s-s-e-SSM-ents", which is why this function
       exists at all.

       AFTER may be a DIGIT. Rejecting digits too was hiding every versioned
       product name: "graviton" found 110 posts while the archive holds 187,
       because Graviton2 (99), Graviton4 (33), Graviton3 (28), Graviton5 and
       Graviton3e were all treated as different words. Nobody searching
       "graviton" means "not Graviton3". Trailing LETTERS are still refused,
       so "lambda" does not match "lambdas" and the SSM case is untouched. */
    if(!/[a-z0-9]/.test(before) && !/[a-z]/.test(after)) return true;
  }
  return false;
}

function qWords(q){ return q.split(/\s+/).filter(Boolean); }

function pool(){
  if(kind === 'story') return archRows();
  var base = (kind !== 'news' && MORE) ? DATA.concat(MORE) : DATA;
  var a = archRows();
  if(kind === 'all'){
    var links = new Set(base.map(function(r){ return r.u; }));
    a = a.filter(function(r){
      if(links.has(r.u)) return false;
      links.add(r.u); return true;
    });
  }
  return a.length ? base.concat(a) : base;
}

function filtered(){
  var lo = cutoff(), q = document.getElementById('q').value.trim().toLowerCase();
  return pool().filter(function(r){
    if(!r.d && (days || year || month)) return false;
    if(r.d && r.d < lo && !(kind === 'story' && year)) return false;
    if(year && r.d.slice(0,4) !== year) return false;
    if(month && r.d.slice(5,7) !== month) return false;
    if(kind === 'news'  && r.k !== 'announcement' && r.k !== 'release') return false;
    if(kind === 'blog'  && r.k !== 'blog') return false;
    if(kind === 'sec'   && r.k !== 'security') return false;
    if(kind === 'story' && r.k !== 'story') return false;
    if(r.approx && (month || (days && !year))) return false;
    if(cloud !== 'all' && r.c !== cloud) return false;
    if(svc && r.s.indexOf(svc) === -1) return false;
    if(q){
      // Whole words, not substrings. indexOf matched INSIDE words, so a search
      // for SSM answered with "Use assessments (Preview) in Database Center"
      // -- a-s-s-e-S-S-M-ents. \\b is the right tool here where Python needed a
      // lookbehind: JavaScript counts a hyphen as a non-word character, so
      // \\bssm\\b still finds "amazon-ssm-agent" while refusing "assessments".
      var hay = [r.t, r.s.join(' '), r.st, r.customer, r.industry].join(' ');
      if(!qWords(q).every(function(w){ return hasWord(hay, w); })) return false;
    }
    return true;
  }).sort(function(a, b){
    // Keep year-only references together after the dated stories for that year.
    if(!a.d || !b.d) return !a.d && !b.d ? a.t.localeCompare(b.t) : !a.d ? 1 : -1;
    var ay = a.d.slice(0,4), by = b.d.slice(0,4);
    if(ay === by && !!a.approx !== !!b.approx) return a.approx ? 1 : -1;
    var ad = a.approx ? ay : a.d, bd = b.approx ? by : b.d;
    if(ad === bd) return a.approx ? a.t.localeCompare(b.t) : 0;
    return (ad < bd) === (order === 'new') ? 1 : -1;
  });
}

/* filtered() minus the date cutoff. "What is new with EBS" is a question
   about the service, not about the last thirty days -- the list below stays
   governed by the date control, but the shape and the prompt should not be. */
function allMatching(){
  var q = document.getElementById('q').value.trim().toLowerCase();
  return pool().filter(function(r){
    if(cloud !== 'all' && r.c !== cloud) return false;
    if(svc && r.s.indexOf(svc) === -1) return false;
    if(q){
      var hay = [r.t, r.s.join(' '), r.st, r.customer, r.industry].join(' ');
      if(!qWords(q).every(function(w){ return hasWord(hay, w); })) return false;
    }
    return true;
  });
}

/* One row. Lifted out of render() when days became collapsible, so the
   markup has one definition rather than one per layout. */
function itemHtml(r){
  var meta = [];
  if(r.k === 'blog' || r.k === 'security')
    meta.push('<span class="kind">' + esc(r.k === 'blog' ? 'blog post'
                                          : 'security bulletin') + '</span>');
  if(r.k === 'story' && r.industry) meta.push(esc(r.industry));
  if(r.st) meta.push('<span class="status">' + esc(r.st) + '</span>');
  if(r.s.length) meta.push(esc(r.s.join(' · ')));
  return '<div class="item">'
    + '<span class="chip ' + r.c + '">' + esc(SHORT[r.c] || r.c) + '</span>'
    + '<div class="body">'
    + (r.unavailable ? '<span class="title">' + esc(r.t) + ' · Source unavailable</span>'
        : '<a class="title" href="' + esc(r.u) + '" target="_blank" rel="noopener">' + esc(r.t) + '</a>')
    + (meta.length ? '<div class="meta">' + meta.join(' &middot; ') + '</div>' : '')
    + '</div></div>';
}

var storyIndex, storyRequest;
function archiveAge(index){
  var stamp = Date.parse(index.generated);
  if(!Number.isFinite(stamp)) return 'Refresh date unavailable';
  var overdue = Date.now() - stamp > 36 * 3600000;
  return (overdue ? 'Refresh overdue · Last successful archive build ' : 'Archive refreshed ')
    + index.generated.slice(0,16).replace('T',' ') + ' UTC';
}
function loadStoryIndex(){
  if(storyRequest) return;
  var footer = document.getElementById('story-refresh');
  storyRequest = fetch('/intelligence/stories/index.json', {cache:'no-cache'}).then(archiveResponse)
    .then(function(index){
      storyIndex = index;
      footer.textContent = archiveAge(index) + '. ' + footer.textContent;
      storyCoverage();
    })
    .catch(function(){
      footer.textContent = 'Refresh status unavailable. ' + footer.textContent;
      document.getElementById('coverage-note').textContent = 'Archive coverage unavailable.';
    });
}
function storyCoverage(){
  var note = document.getElementById('coverage-note');
  note.hidden = kind !== 'story';
  var q = document.getElementById('q');
  if(!q.dataset.original) q.dataset.original = q.placeholder;
  q.placeholder = note.hidden ? q.dataset.original : 'Search by customer, industry, service or title';
  if(note.hidden) return;
  loadStoryIndex();
  if(!storyIndex || !storyIndex.coverage) return;
  var info = storyIndex.coverage[cloud];
  var parts = [info ? NAMES[cloud] + ' · ' + info.count.toLocaleString() + ' indexed' :
    storyIndex.count.toLocaleString() + ' indexed across three clouds'];
  if(info){
    parts.push('Dated coverage ' + info.earliest + ' to ' + info.newest);
    if(info.undated) parts.push(info.undated.toLocaleString() + ' without a verified date, listed last under All time');
    if(info.unavailable) parts.push(info.unavailable + ' source pages unavailable');
    if(info.stale) parts.push('Coverage may be out of date');
  }
  parts.push(archiveAge(storyIndex));
  if(Object.keys(missingStories).length) parts.push('Some years failed to load. Refresh to retry');
  note.textContent = parts.join(' · ');
}

function render(){
  storyCoverage();
  var rows = filtered(), list = document.getElementById('list');
  document.getElementById('count').textContent =
    rows.length + ' ' + (function(){
      // Name what is being counted. It said "announcements" under every view,
      // so the Blogs filter reported "980 announcements" about 980 blog posts.
      var one = rows.length === 1;
      if(kind === 'blog') return one ? 'blog post' : 'blog posts';
      if(kind === 'sec')  return one ? 'security bulletin' : 'security bulletins';
      if(kind === 'story') return one ? 'customer story' : 'customer stories';
      if(kind === 'all')  return one ? 'record' : 'records';
      return one ? 'announcement' : 'announcements';
    })();
  if(!rows.length){
    // Say what is NOT being searched. "Try a wider date range" was actively
    // misleading for SSM: the records existed but were blog and security, so no
    // date range could ever have reached them.
    list.innerHTML = '<p class="empty">Nothing matches.'
      + (kind === 'story'
          ? ' Try All time or clear the service and search filters. Year-only stories are excluded from month and recent views.'
        : kind !== 'news'
            ? ' Try a wider date range, or clear the service filter.'
            : ' This view covers announcements and releases only &mdash; try'
              + ' <b>Blogs</b>, <b>Bulletins</b> or <b>Everything</b> above,'
              + ' or a wider date range.')
      + '</p>';
    list.classList.remove("list-reserved");
    document.getElementById('more').hidden = true;
    document.getElementById('story').hidden = true;
    return;
  }
  /* Grouped by day, and every day can be minimised.
     ---------------------------------------------------------------------
     On 1 December AWS published 115 announcements. With a flat list and a
     budget of five rows, the whole first page was that one day -- reaching
     30 November meant Show more, then scrolling past all of it.

     So a collapsed day costs NO budget. Minimise today and the available rows
     go to the days behind it, which is the point of minimising it. The
     collapsed set is kept outside render() so filtering or paging does not
     silently re-open what the reader shut. */
  var budget = shown, html = '', shownCount = 0, total = rows.length;
  var byDay = [], order = [];
  rows.forEach(function(r){
    var dayKey = r.approx ? r.d.slice(0,4) : r.d || 'undated';
    if(!byDay.length || byDay[byDay.length - 1].d !== dayKey){
      byDay.push({ d: dayKey, items: [] });
    }
    byDay[byDay.length - 1].items.push(r);
  });

  byDay.forEach(function(group){
    if(budget <= 0 && !collapsedDays[group.d]) return;
    var dt = new Date(group.d + 'T00:00:00');
    var label = group.d === 'undated' ? 'Publication date unverified' : group.d.length === 4 ? group.d + ' · Year only' : dt.toLocaleDateString('en-GB',
      {weekday:'short', day:'numeric', month:'long', year:'numeric'});
    var shut = !!collapsedDays[group.d];
    html += '<button type="button" class="day' + (shut ? ' shut' : '') + '"'
         + ' data-day="' + esc(group.d) + '" aria-expanded="' + (!shut) + '">'
         + '<span class="day-t">' + esc(label) + '</span>'
         + '<span class="day-n">' + group.items.length + '</span>'
         + '<span class="day-c" aria-hidden="true"></span></button>';
    if(shut) return;
    var take = group.items.slice(0, Math.max(0, budget));
    budget -= take.length;
    shownCount += take.length;
    take.forEach(function(r){ html += itemHtml(r); });
  });
  list.innerHTML = html;
  renderStory(rows);
  /* More is offered when rows exist that no open day has shown yet.
     Comparing rows.length against shown would keep offering it after
     everything open had already been drawn. */
  var hiddenByCollapse = 0;
  byDay.forEach(function(g){ if(collapsedDays[g.d]) hiddenByCollapse += g.items.length; });
  document.getElementById('more').hidden =
    (shownCount + hiddenByCollapse) >= total;
  // The reservation has done its job once the list has content; a
  // filtered view is usually shorter and should not sit on a tall blank.
  list.classList.remove('list-reserved');
}

/* ------------------------------------------------------------------ story
 *
 * What a service's year looked like, computed in the browser from the rows
 * already on the page. No model is involved and nothing is generated: every
 * number here is a count of announcements you can click through to.
 *
 * The categories come from the vendors' own announcement language. They are
 * a reading aid, not a taxonomy -- a title can legitimately be two of these
 * and the first match wins, so the counts answer "roughly what kind of year
 * was this" and not "exactly how many GAs were there".
 */
/* When each cloud’s archive starts. Load-bearing: a service with four
   announcements looks quiet, and the honest reason may be that the archive
   is three months old rather than that the service is. A gap in the
   instrument must never read as a fact about the subject. */
var COVERAGE = __COVERAGE__;

var KINDS = [
  ['Ending',      /deprecat|\\bretir|end[- ]of[- ](?:support|life|sale)\\b|\\beol\\b|will be removed\\b|no longer (?:supported|available)\\b|discontinu|sunset/i],
  ['Preview',     /\\b(?:public |private |limited |gated )?preview\\b|\\bbeta\\b|\\balpha\\b|early access/i],
  ['Now GA',      /generally available|\\bGA\\b|now available(?! in)|general availability|now supports|now offers/i],
  ['New regions', /available in .{0,40}\\b(?:region|regions)\\b|additional regions|expands? to|more regions/i],
  ['Pricing',     /\\bpric|\\bcost\\b|\\bfree tier\\b|price reduction|savings plan|\\bdiscount/i],
  ['Performance', /\\bfaster\\b|\\bperformance\\b|\\bthroughput\\b|\\blatency\\b|\\bincreas(?:e|ed|es)\\b|\\bimproved?\\b|\\bup to \\d/i],
  ['Integration', /\\bintegrat|\\bsupport for\\b|\\bconnector\\b|\\binterop/i],
  ['Security',    /\\bencrypt|\\bIAM\\b|\\bKMS\\b|\\bcompliance\\b|\\bFedRAMP\\b|\\bHIPAA\\b|\\baudit\\b|\\bpermission/i]
];

function kindOf(r){
  var hay = r.t + ' ' + (r.st || '');
  for(var i = 0; i < KINDS.length; i++) if(KINDS[i][1].test(hay)) return KINDS[i][0];
  return 'Other';
}

/* A canary, run once on load. A classifier that cannot fail is worse than no
   classifier, and these are real titles from the store. */
function kindCanary(){
  var cases = [
    ['Amazon EBS now supports associating additional KMS keys with snapshots', 'Now GA'],
    ['Policy Controller is deprecated as of November 12, 2026', 'Ending'],
    ['Private Preview: Managed Service for Apache Spark on GKE v2', 'Preview']
  ];
  for(var i = 0; i < cases.length; i++){
    if(kindOf({t: cases[i][0], st: ''}) !== cases[i][1]){
      if(window.console) console.warn('kindOf canary failed:', cases[i][0],
                                      'got', kindOf({t: cases[i][0], st: ''}));
      return false;
    }
  }
  return true;
}

function addDays(iso, n){
  var d = new Date(iso + 'T00:00:00');
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}

function monthsBack(n){
  var out = [], now = new Date();
  for(var i = n - 1; i >= 0; i--){
    var m = new Date(now.getFullYear(), now.getMonth() - i, 1);
    out.push(m.getFullYear() + '-' + ('0' + (m.getMonth() + 1)).slice(-2));
  }
  return out;
}

/* The prompt. This page does retrieval; whichever assistant you already use
   does the reading. That split is deliberate: everything handed over can be
   proved from the store, and nothing here invents a "previously it was X". */
var PROMPT_CAP = 80;

function buildPrompt(rows, label){
  var use = rows.slice(0, PROMPT_CAP);
  var newest = use[0], oldest = use[use.length - 1];
  var L = [];
  L.push('I want to understand what has actually changed with ' + label + '.');
  L.push('');
  L.push('Below are ' + use.length + ' announcements taken from the vendors’ own');
  L.push('release feeds, newest first, covering ' + (oldest ? oldest.d : '?') +
         ' to ' + (newest ? newest.d : '?') + '.');
  L.push('Each line is: date | cloud | title | link');
  L.push('');
  use.forEach(function(r){
    L.push(r.d + ' | ' + (SHORT[r.c] || r.c) + ' | ' + r.t + ' | ' + r.u);
  });
  if(rows.length > use.length){
    L.push('');
    L.push('(' + (rows.length - use.length) + ' older items omitted to keep this pasteable.)');
  }
  L.push('');
  L.push('Please:');
  L.push('1. Group these into themes and explain what each one actually changed.');
  L.push('2. For each theme, say what the situation was BEFORE and what it is now.');
  L.push('3. Call out anything that is a deprecation, a breaking change, or a');
  L.push('   migration someone has to plan for, with its date.');
  L.push('4. Say what a team already running this at scale should consider doing,');
  L.push('   and what they can safely ignore.');
  L.push('');
  L.push('Work only from the announcements above. Where a title is too thin to tell');
  L.push('what changed, say so and point me at the link rather than guessing. If you');
  L.push('can open the links, read them before answering.');
  return L.join('\\n');
}

function currentLabel(){
  var bits = [], q = document.getElementById('q').value.trim();
  if(svc) bits.push(svc);
  if(q && !svc) bits.push('"' + q + '"');
  if(cloud !== 'all') bits.push('on ' + (SHORT[cloud] || cloud));
  return bits.length ? bits.join(' ') : 'these cloud services';
}

function renderStory(shownRows){
  var box = document.getElementById('story');
  var q = document.getElementById('q').value.trim();
  /* Only once the view is actually about something. An unfiltered 5,000-row
     page has no story to tell, and a panel there would be decoration. */
  if(kind === 'story' || (!svc && !q)){ box.hidden = true; return; }
  var rows = allMatching().filter(function(r){ return r.d && !r.approx; });
  if(rows.length < 2){ box.hidden = true; return; }
  rows.sort(function(a, b){ return a.d < b.d ? 1 : (a.d > b.d ? -1 : 0); });
  var hiddenByDate = rows.length - shownRows.length;

  var counts = {}, order = [];
  rows.forEach(function(r){
    var k = kindOf(r);
    if(counts[k] === undefined){ counts[k] = 0; order.push(k); }
    counts[k]++;
  });
  order.sort(function(a, b){ return counts[b] - counts[a]; });

  var months = monthsBack(12), per = {};
  months.forEach(function(m){ per[m] = 0; });
  rows.forEach(function(r){ var m = r.d.slice(0, 7); if(per[m] !== undefined) per[m]++; });
  var peak = 1;
  months.forEach(function(m){ if(per[m] > peak) peak = per[m]; });

  var newest = rows[0], oldest = rows[rows.length - 1], label = currentLabel();

  var seen = {};
  rows.forEach(function(r){ seen[r.c] = 1; });
  var starts = Object.keys(seen).map(function(c){ return COVERAGE[c] || ''; })
                     .filter(Boolean).sort();
  var archiveFrom = starts.length ? starts[starts.length - 1] : '';

  var h = '<h3>' + esc(label) + '</h3>';
  h += '<p class="sub"><b>Latest ' + esc(newest.d) + '</b> · '
     + rows.length + ' announcement' + (rows.length === 1 ? '' : 's')
     + ' back to ' + esc(oldest.d)
     + '. Counted here, not summarised.'
     + (hiddenByDate > 0
         ? ' <b>' + hiddenByDate + '</b> of them are older than the date range below,'
           + ' so the list does not show them — the prompt does.'
         : ' Every one is in the list below.')
     + '</p>';

  /* Only when the oldest row sits near the start of the archive -- that is
     when "four announcements" is at risk of being read as "four ever". */
  if(archiveFrom && oldest.d <= addDays(archiveFrom, 45)){
    h += '<p class="sub limit">This archive begins <b>' + esc(archiveFrom)
       + '</b> for the cloud' + (starts.length > 1 ? 's' : '') + ' shown. A low count '
       + 'means little news since then, not little news ever — anything earlier '
       + 'was already off the vendor’s feed when the archive started.</p>';
  }

  h += '<div class="kinds">';
  order.forEach(function(k){
    h += '<span class="kind-pill"><b>' + counts[k] + '</b> ' + esc(k.toLowerCase()) + '</span>';
  });
  h += '</div>';

  h += '<div class="spark">';
  months.forEach(function(m){
    var v = per[m], pct = Math.round(v / peak * 100);
    h += '<i class="' + (v ? 'on' : '') + '" style="height:' + Math.max(pct, 4) + '%"'
       + ' title="' + esc(m) + ': ' + v + '"></i>';
  });
  h += '</div><div class="axis"><span>' + esc(months[0]) + '</span><span>'
     + esc(months[months.length - 1]) + '</span></div>';

  h += '<div class="ask">'
     + '<button type="button" class="primary" id="ask-copy">Copy as a prompt</button>'
     + '<span class="hint">Paste into ChatGPT, Claude or Gemini to have it explain '
     + 'the change. Nothing leaves this page.</span></div>';

  box.innerHTML = h;
  box.hidden = false;

  document.getElementById('ask-copy').addEventListener('click', function(){
    var text = buildPrompt(rows, label), btn = this;
    function done(ok){
      btn.textContent = ok ? 'Copied — now paste it' : 'Could not copy';
      setTimeout(function(){ btn.textContent = 'Copy as a prompt'; }, 2600);
    }
    if(navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(text).then(function(){ done(true); },
                                               function(){ fallbackCopy(text, done); });
    } else { fallbackCopy(text, done); }
  });
}

function fallbackCopy(text, done){
  var ta = document.createElement('textarea');
  ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
  document.body.appendChild(ta); ta.select();
  var ok = false;
  try { ok = document.execCommand('copy'); } catch(e) { ok = false; }
  document.body.removeChild(ta);
  done(ok);
}

/* One delegated listener, because the day headers are rebuilt on every
   render and per-element listeners would leak with them. */
document.addEventListener('click', function(e){
  var b = e.target.closest ? e.target.closest('.day') : null;
  if(!b || !b.getAttribute('data-day')) return;
  var d = b.getAttribute('data-day');
  if(collapsedDays[d]) { delete collapsedDays[d]; } else { collapsedDays[d] = 1; }
  render();
});

function chips(){
  /* Only what has been chosen. An empty chip row on an untouched page is
     decoration; a full one is the answer to "why am I seeing these rows". */
  var out = [];
  if(cloud !== 'all') out.push(['cloud', NAMES[cloud]]);
  if(kind !== 'news') out.push(['kind', ({blog:'Blogs',sec:'Bulletins',
                                 story:'Customer stories',all:'Everything'})[kind]]);
  if(year)  out.push(['year', year]);
  if(month) out.push(['month', ['January','February','March','April','May','June',
      'July','August','September','October','November','December'][+month-1]]);
  if(!year && days !== 30) out.push(['days', days === 0 ? 'All time' : 'Last ' + days + ' days']);
  if(order !== 'new') out.push(['order', 'Oldest first']);
  if(svc)   out.push(['svc', svc]);
  if(!out.length) return '';
  return '<div class="fchips">' + out.map(function(c){
      return '<button class="fchip" data-clear="' + c[0] + '">' + esc(c[1])
           + ' <span aria-hidden="true">&times;</span></button>';
    }).join('')
    + '<button class="fchip fchip-all" data-clear="all">Clear all</button></div>';
}

const serviceSearch = document.getElementById('service-search');
serviceSearch.addEventListener('input',function(){
  buildPills();
});
(function(){
  const compact = matchMedia('(max-width:820px), (any-pointer:coarse)');
  const sheet = document.getElementById('news-filters');
  const summary = document.getElementById('filter-summary');
  const toolbar = document.getElementById('clouds');
  const services = document.querySelector('#filters .svcbox');
  const home = document.getElementById('filters');
  function layout(){
    if (sheet.open) sheet.close();
    summary.hidden = !compact.matches;
    if (compact.matches) {
      sheet.append(toolbar,services);
      services.open = true;
    } else {
      home.prepend(toolbar);
      home.append(services);
      services.open = false;
    }
  }
  layout();
  compact.addEventListener('change',layout);
  const done = sheet.querySelector('.filter-title button');
  // WebKit can show a focus ring even on touch-triggered dialog autofocus.
  done.addEventListener('blur',()=>done.classList.remove('pointer-open'));
  done.addEventListener('keydown',()=>done.classList.remove('pointer-open'));
  function showFilters(event){
    done.classList.toggle('pointer-open', event.detail > 0);
    sheet.showModal();
    sheet.scrollTop = 0;
  }
  summary.onclick = showFilters;
  document.addEventListener('click',function(e){
    if (!compact.matches || !e.target.closest('.section-strip a[href="#filters"]') ||
        e.ctrlKey || e.shiftKey || e.metaKey || e.altKey) return;
    e.preventDefault();
    e.stopPropagation();
    showFilters(e);
  }, true);
  done.onclick = ()=>sheet.close();
  sheet.addEventListener('click',e=>{
    const rect = sheet.getBoundingClientRect();
    if (e.target === sheet && (e.clientY < rect.top || e.clientY > rect.bottom ||
        e.clientX < rect.left || e.clientX > rect.right)) sheet.close();
  });
  let start;
  sheet.addEventListener('touchstart',e=>{
    start = sheet.scrollTop <= 0 && e.touches.length === 1 ? e.touches[0].clientY : null;
  },{passive:true});
  sheet.addEventListener('touchend',e=>{
    if (start != null && e.changedTouches[0].clientY - start > 70) sheet.close();
    start = null;
  });
  sheet.addEventListener('close',()=>{
    if (serviceSearch.value) {
      serviceSearch.value = '';
      buildPills();
    }
  });
})();

function buildPills(){
  /* A TOOLBAR, NOT A WALL.

     This rendered four labelled rows of buttons -- 17 controls on screen
     before a reader had done anything -- and before that, one flat run of
     them separated by spacer spans that collapsed the moment the row
     wrapped. Reported twice, the second time as "too clumsy across 3
     clouds".

     Four dropdowns and a chip row instead. The options live inside the
     controls, so the default view shows the news rather than the machinery,
     and whatever has been chosen is stated in one line of chips that each
     remove themselves. It also scales: an industry filter or a fourth cloud
     is another option, not another row.

     Service pills stay below. 208 services with counts is a thing to browse,
     not a thing to pick blind from a list. */
  var sel = function(id, label, opts){
    return '<label class="tb-f"><span>' + label + '</span><select id="' + id
      + '" aria-label="' + label + '">' + opts + '</select></label>';
  };
  var opt = function(v, t, on){
    return '<option value="' + v + '"' + (on ? ' selected' : '') + '>' + t + '</option>';
  };

  var whenVal = year ? 'y' + year : 'd' + days;
  var whenOpts = [[7,'Last 7 days'],[30,'Last 30 days'],[90,'Last 90 days'],
                  [0,'All time']].map(function(p){
      return opt('d' + p[0], p[1], !year && p[0] === days); }).join('')
    + yearsAvailable().map(function(y){
        return opt('y' + y, y, year === y); }).join('');

  var kinds = [['news','Announcements'],['blog','Blogs'],['sec','Bulletins'],
               ['story','Customer stories'],['all','Everything']];
  var busy = (moreLoading || archLoading);

  document.getElementById('clouds').innerHTML =
    '<div class="toolbar">'
    + sel('f-cloud','Cloud',
        ['all','aws','azure','gcp'].map(function(c){
          return opt(c, c==='all' ? 'All clouds' : NAMES[c], c===cloud); }).join(''))
    + sel('f-kind', busy ? 'Show (loading…)' : 'Show',
        kinds.map(function(k){ return opt(k[0], k[1], k[0]===kind); }).join(''))
    + sel('f-when','When', whenOpts)
    + (year ? sel('f-month','Month',
        opt('','Any month', !month)
        + ['01','02','03','04','05','06','07','08','09','10','11','12']
          .map(function(m,i){ return opt(m,
            ['January','February','March','April','May','June','July','August',
             'September','October','November','December'][i], m===month); }).join('')) : '')
    + sel('f-order','Sort', opt('new','Newest first', order==='new')
                          + opt('old','Oldest first', order==='old'))
    + '</div>'
    + chips();

  var counts = {};
  filtered().forEach(function(r){ r.s.forEach(function(s){ counts[s]=(counts[s]||0)+1; }); });
  var names = Object.keys(counts).sort(function(a,b){
    return counts[b]-counts[a] || a.localeCompare(b); });

  // Showing the busiest 18 and stopping silently made the row read as the
  // complete list of services. It was not close: AWS over 7 days has 52, and
  // all three clouds over 30 days have 208 -- so 190 were hidden with nothing
  // on the page admitting it. A reader filtering by service would conclude
  // their service had no news, which is the confidently-incomplete answer this
  // whole thing exists to avoid.
  var CAP = 18;
  document.getElementById('filter-summary').textContent =
    ['f-cloud','f-when','f-month','f-kind','f-order'].map(function(id){
      const field = document.getElementById(id);
      if (!field || (id==='f-kind' && kind==='news') || (id==='f-order' && order==='new')) return '';
      return field.selectedOptions[0].textContent;
    }).concat(svc).filter(Boolean).join(' · ');
  const term = serviceSearch.value.trim().toLowerCase();
  if (term) names = names.filter(name=>name.toLowerCase().includes(term));
  document.getElementById('service-empty').hidden = !term || names.length > 0;
  var shownNames = allSvcs || term ? names : names.slice(0, CAP);
  var rest = names.length - shownNames.length;

  var sum = document.getElementById('svcsum');
  if(sum) sum.textContent = names.length
      ? 'Filter by service (' + names.length + ')' : 'No services in this view';
  document.getElementById('svcs').innerHTML =
    (svc ? '<button class="pill on" data-svc="">&times; ' + esc(svc) + '</button>' : '')
    + shownNames.filter(function(s){return s!==svc;}).map(function(s){
        return '<button class="pill" data-svc="' + esc(s) + '">' + esc(s)
             + ' <span style="opacity:.55">' + counts[s] + '</span></button>';}).join('')
    + (rest > 0
        ? '<button class="pill" data-more="1">+' + rest + ' more service'
          + (rest === 1 ? '' : 's') + '</button>'
        : (!term && allSvcs && names.length > CAP
            ? '<button class="pill" data-more="0">show fewer</button>' : ''));
}

/* The filters live in the URL, so that leaving the page does not clear them.
 *
 * Reported as: filter to AWS, last 7 days, one service, open an announcement,
 * come back -- and it is showing all clouds and 30 days again. Every row links
 * out with target="_blank", so "coming back" can mean a tab the browser threw
 * away and reloaded while the reader was reading. State held only in these
 * five variables cannot survive that; state held in the URL does, whether the
 * page comes back from the back/forward cache or is reloaded from scratch.
 *
 * It also makes a filtered view something you can send to somebody:
 * /intelligence/whats-new/?cloud=aws&days=7 is a link to what AWS shipped this
 * week, not to a page somebody else then has to filter themselves.
 *
 * replaceState rather than pushState, for the same reason as the events page:
 * tapping four filters should not put four entries in the back stack for a
 * reader to walk out through.
 *
 * `shown` is deliberately NOT carried. Restoring a reader to row 300 means
 * building 300 rows before first paint, which is the cost this page was
 * rebuilt to avoid; the back/forward cache restores scroll position when it
 * can, and that is the right mechanism for it.
 */
var DAY_OPTS = [7, 30, 90, 0];
function toUrl(){
  var p = [], qv = document.getElementById('q').value.trim();
  if(cloud !== 'all') p.push('cloud=' + encodeURIComponent(cloud));
  if(days !== 30) p.push('days=' + days);
  if(svc) p.push('svc=' + encodeURIComponent(svc));
  if(qv) p.push('q=' + encodeURIComponent(qv));
  if(kind !== 'news') p.push('kind=' + kind);
  var url = location.pathname + (p.length ? '?' + p.join('&') : '');
  try{ history.replaceState(null, '', url + location.hash); }catch(e){}
}
/* Returns true when the blog and bulletin records are wanted, which the caller
   has to fetch before it can show them. */
function fromUrl(){
  var p;
  try{ p = new URLSearchParams(location.search); }catch(e){ return false; }
  // Only values this page actually offers. A hand-edited ?cloud=oracle or
  // ?days=4000 should land on the default view, not on an empty one.
  var c = p.get('cloud');
  if(c && ['all','aws','azure','gcp'].indexOf(c) !== -1) cloud = c;
  var d = p.get('days');
  if(d !== null && DAY_OPTS.indexOf(parseInt(d, 10)) !== -1)
    days = parseInt(d, 10);
  var s = p.get('svc');
  if(s) svc = s;
  var q = p.get('q');
  if(q) document.getElementById('q').value = q;
  // view=more is the old spelling and still arrives from saved links; it
  // meant "announcements plus everything else", which is now 'all'.
  var k = p.get('kind');
  if(k && ['news','blog','sec','story','all'].indexOf(k) !== -1) kind = k;
  else if(p.get('view') === 'more') kind = 'all';
  if(kind === 'story' && d === null) days = 0;
  return kind !== 'news' && kind !== 'story';
}

function apply(){ shown = 5; buildPills(); render(); toUrl(); }

document.addEventListener('click', function(e){
  var chip = e.target.closest('.fchip');
  if(chip){
    var w = chip.dataset.clear;
    if(w === 'all'){ cloud='all'; kind='news'; days=30; year=''; month='';
                     order='new'; svc=''; allSvcs=false;
                     document.getElementById('q').value=''; }
    else if(w === 'cloud') cloud='all';
    else if(w === 'kind')  kind='news';
    else if(w === 'year'){ year=''; month=''; }
    else if(w === 'month') month='';
    else if(w === 'days')  days=30;
    else if(w === 'order') order='new';
    else if(w === 'svc')   svc='';
    apply();
    return;
  }
  var b = e.target.closest('.pill'); if(!b) return;
  if(b.dataset.kind !== undefined){
    var k = b.dataset.kind;
    // Show historical and year-only references on first selection.
    if(k === 'story' && days !== 0 && days < 366) days = 0;
    // Announcements is the default view and needs nothing extra. The other
    // three live in news-more.json, which is 3.4 MB and is not pushed at a
    // phone until it has been asked for.
    if(k !== 'news' && k !== 'story' && !MORE){
      if(moreLoading) return;
      kind = k; moreLoading = true; buildPills();
      fetch('/intelligence/news-more.json').then(function(r){return r.json();})
        .then(function(d){ MORE = d.items || []; })
        .catch(function(){ MORE = []; })
        .then(function(){ moreLoading = false; shown = 5;
                          buildPills(); render(); toUrl();
                          // The year archives too: this path returns before
                          // the ensureArch below, so without this the first
                          // press of Blogs or Customer stories loaded
                          // news-more.json and nothing else.
                          ensureArch(function(){ shown = 5; render(); }); });
      return;
    }
    kind = k; shown = 5; buildPills(); render(); toUrl();
    ensureArch(function(){ shown = 5; render(); });
    return;
  }
  if(b.dataset.more !== undefined){
    // Expand/collapse only -- must not reset the result list or the reader
    // loses their place just for looking at what else is available.
    allSvcs = b.dataset.more === '1';
    buildPills();
    return;
  }
  if(b.dataset.order !== undefined){
    order = b.dataset.order; shown = 5; buildPills(); render(); toUrl();
    return;
  }
  if(b.dataset.cloud) { cloud = b.dataset.cloud; svc = ''; allSvcs = false; }
  else if(b.dataset.days !== undefined) days = parseInt(b.dataset.days, 10);
  else if(b.dataset.svc !== undefined) svc = b.dataset.svc;
  shown = 5; buildPills(); render(); toUrl();
  // Widening the date range is what reaches past the feed window, so the
  // archive has to be consulted here as well as on the kind pills.
  ensureArch(function(){ shown = 5; render(); });
});
document.addEventListener('change', function(e){
  var id = e.target.id, v = e.target.value;
  if(id === 'f-cloud'){ cloud = v; svc = ''; allSvcs = false; apply(); return; }
  if(id === 'f-order'){ order = v; apply(); return; }
  if(id === 'f-month'){ month = v; apply(); return; }
  if(id === 'f-when'){
    if(v.charAt(0) === 'y'){ year = v.slice(1); days = 0; }
    else { year = ''; month = ''; days = parseInt(v.slice(1), 10); }
    apply();
    if(year) ensureArchYear(year, function(){ shown = 5; render(); });
    else ensureArch(function(){ shown = 5; render(); });
    return;
  }
  if(id === 'f-kind'){
    if(v === 'story'){ svc = ''; allSvcs = false; }
    if(v === 'story' && !year && days !== 0 && days < 366) days = 0;
    kind = v;
    if(!MORE && v !== 'news' && v !== 'story'){
      if(moreLoading) return;
      moreLoading = true; buildPills();
      fetch('/intelligence/news-more.json').then(function(r){return r.json();})
        .then(function(d){ MORE = d.items || []; })
        .catch(function(){ MORE = []; })
        .then(function(){ moreLoading = false; apply();
                          ensureArch(function(){ shown = 5; render(); }); });
      return;
    }
    apply(); ensureArch(function(){ shown = 5; render(); });
    return;
  }
  if(e.target.id === 'yearsel'){
    year = e.target.value;
    // Picking a year has to reach for that year's file; without this the
    // selection narrowed the rows already in memory and showed nothing.
    if(year){ var y = parseInt(year,10);
      if(y >= ARCH_FIRST) ARCH[archDir()+':'+year] = ARCH[archDir()+':'+year] || null; }
    shown = 5; buildPills(); render(); toUrl();
    ensureArchYear(year, function(){ shown = 5; render(); });
    return;
  }
  if(e.target.id === 'monthsel'){
    month = e.target.value; shown = 5; buildPills(); render(); toUrl();
  }
});

document.getElementById('q').addEventListener('input', function(){
  shown = 5; buildPills(); render(); toUrl(); });
document.getElementById('more').addEventListener('click', function(){
  shown += 25; render(); });

loadStoryIndex();
fetch('/intelligence/news.json').then(function(r){return r.json();}).then(function(d){
  DATA = d.items || [];
  var wantMore = fromUrl();
  // A restored ?svc= is only honoured if the data actually carries that
  // service. Services come and go from the feeds, and a stale link should
  // show the cloud it asked for rather than an empty list with a pill on it.
  if(svc && !DATA.some(function(r){ return r.s.indexOf(svc) !== -1; })){
    if(!wantMore && kind !== 'story') svc = '';
  }
  if(wantMore){
    // Restoring the blog and bulletin view means the 1.2 MB record set has to
    // be here before anything is rendered, or the reader gets their filters
    // back over the wrong pool and watches the list change under them.
    moreLoading = true; buildPills(); render();
    fetch('/intelligence/news-more.json').then(function(r){return r.json();})
      .then(function(d2){ MORE = d2.items || []; more = true; })
      .catch(function(){ MORE = []; })
      .then(function(){
        moreLoading = false;
        if(svc && !pool().some(function(r){ return r.s.indexOf(svc) !== -1; }))
          svc = '';
        buildPills(); render(); toUrl();
        // The year archives too. A link carrying ?kind=blog restored the
        // filters and the 3.4 MB record set and stopped -- so arriving on
        // "AWS blogs, all time" showed 0 of 39,559, which is what the
        // retired Blog Brief redirects to.
        ensureArch(function(){ shown = 5; render(); });
      });
    return;
  }
  buildPills(); render();
  ensureArch(function(){ shown = 5; render(); });
}).catch(function(){
  document.getElementById('list').innerHTML =
    '<p class="empty">Could not load the announcement data.</p>';
});
</script>
<script src="/blog/assets/site-footer.js?v=__JSV__" data-site-footer></script>
__STAR__
__TOP__
<!-- Beach sounds, the same control the portfolio and the blog carry.
     This used to say "these pages have no hero video and are not getting
     one". They have one now -- the same clip, from the same file, so the
     five surfaces cannot drift apart. This tag stays at the foot because
     it also wires #beach-audio just above it. -->
<audio id="beach-audio" loop preload="none"></audio>
<script src="/blog/assets/hero-media.js?v=__JSV__"></script>
</body>
</html>
"""


def last_fetch():
    """When news_store.py last actually read the vendors' feeds.

    Not now(). This value is what /data/ shows as its own age, and stamping
    it here -- in a page builder -- meant any rebuild reset the clock while
    no feed had been read. Running build_news_page.py by hand reported the
    data as minutes old when the last real fetch was eighteen hours back.

    Returns None when the marker is absent, and the page then falls back to
    the build date: an older, more pessimistic answer, which is the right
    direction for a staleness warning to be wrong in.
    """
    path = os.path.join(ROOT, "intelligence", "data", "last_ingest.json")
    try:
        with io.open(path, encoding="utf-8") as fh:
            return (json.load(fh) or {}).get("fetched_at") or None
    except (OSError, ValueError):
        return None


def build():
    rows = collect(KEEP_CLASSES)
    more = collect(MORE_CLASSES)
    # AWS blog posts are served from intelligence/blogs/, which carries the
    # whole run from 2004 rather than the few months the RSS window reaches.
    # Keeping them here too put the same 1,298 posts in two files with two
    # refresh paths and nothing reconciling them, which is a drift waiting to
    # be discovered by a reader rather than by us.
    before = len(more)
    more = [r for r in more if not (r["c"] == "aws" and r["k"] == "blog")]
    print("  %d AWS blog record(s) left to intelligence/blogs/, not duplicated here"
          % (before - len(more)))
    per = collections.Counter(r["c"] for r in rows)
    earliest = {c: min((r["d"] for r in rows if r["c"] == c), default="-")
                for c in store.CLOUDS}

    os.makedirs(OUT_DIR, exist_ok=True)
    for path, payload in ((JSON_OUT, rows), (MORE_OUT, more)):
        io.open(path, "w", encoding="utf-8", newline="\n").write(
            json.dumps({"generated": datetime.date.today().isoformat(),
                        # A date cannot answer "how old is this". /data/
                        # shows the age of its own feed, and a bare date
                        # parses as midnight -- so at 20:00 a store read
                        # minutes ago reported itself twenty hours stale.
                        # Added alongside rather than replacing: five
                        # scripts read "generated" expecting a date.
                        # Now read from the ingest marker rather than
                        # stamped here: a page builder saying when the
                        # feeds were read is a claim it cannot make.
                        "checked_at": last_fetch(),
                        "items": payload},
                       ensure_ascii=False, separators=(",", ":")))

    # data-n carries the raw value beside the formatted text. It is no longer
    # read by this page -- the count-up that used it is gone -- but
    # health_report.py parses it out of the served HTML to check the page
    # against the store, so it is load-bearing and must keep shipping.
    # The count moved into its own element above this, so the sentence no
    # longer opens with it.
    lede = ("Explore cloud announcements directly from AWS, Azure and "
            "Google Cloud. Filter by service and date, follow the original "
            "release, and see how each service has evolved over time. There "
            "is also a button that copies the whole run as a prompt for "
            "whichever AI assistant you already use.")

    note = ("Built from the three clouds' own release feeds, not from a summary "
            "of them. Coverage begins %s for AWS, %s for Azure and %s for Google "
            "Cloud &mdash; anything earlier was already off the vendors' feeds "
            "before this archive existed. Blog posts and CVE bulletins are "
            "collected too but deliberately kept out of this view: they answer a "
            "different question. Service labels come from each vendor's own "
            "naming, so a few will be imprecise; the link is always the "
            "authority."
            % (earliest["aws"], earliest["azure"], earliest["gcp"]))

    # The shared token, from the one module that has no dependencies.
    #
    # This used to import sync_blog and fall back to the literal "1" if that
    # raised, on the reasoning that a literal "keeps the page valid". It does
    # not: a constant is not a cache-buster. sync_blog imports markdown, yaml
    # and BeautifulSoup at module level and the hourly workflow installs none
    # of them, so in CI the import raised EVERY time and this page shipped
    #
    #     site-footer.css?v=1   site-footer.js?v=1   hero-media.js?v=1
    #
    # once an hour, for everyone. A returning reader kept running whatever copy
    # of the shared script and stylesheet their browser already had, no matter
    # what was fixed in them -- on the one page that rebuilds most often.
    #
    # It hid behind the clock rather than behind silence: check_asset_stamps.py
    # flags it correctly, but it runs when I run it and the hourly job re-pins
    # the page afterwards, so a green check and a broken page were the normal
    # state. Found only by reading the stamps on disk while chasing something
    # else. build_status_page.py had the identical fault with "0"; this was the
    # copy that was missed when that one was fixed.
    #
    # asset_version imports hashlib and pathlib and nothing else, so there is
    # no import left to fail and no reason for a fallback. If the assets cannot
    # be read the checkout is broken and this should stop, not paper over it.
    from asset_version import JS_VERSION
    jsv = JS_VERSION

    # How much room the default view needs: all clouds, the last 30 days, the
    # first five rows -- the state the page opens in. Row heights are measured
    # constants (a phone wraps titles, a tablet and up does not); the counts
    # are real, so the reservation tracks the content rather than a guess made
    # once.
    ROW_NARROW, ROW_WIDE, DAY_HEAD = 107, 69, 20
    cutoff = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    opening = [r for r in rows if r["d"] >= cutoff][:5]
    day_heads = len({r["d"] for r in opening})
    reserve_narrow = len(opening) * ROW_NARROW + day_heads * DAY_HEAD
    reserve_wide = len(opening) * ROW_WIDE + day_heads * DAY_HEAD
    print("  holding %dpx (phone) / %dpx (wider) for %d opening row(s)"
          % (reserve_narrow, reserve_wide, len(opening)))

    # When it was last fetched, and what the newest thing in it is. The two
    # together separate the only two explanations for a quiet page: "fetched
    # today, newest Friday" means the clouds were quiet, "fetched Friday"
    # means nothing fetched. Without it, telling those apart took the vendor
    # feed, the commit log and the cron schedule.
    _newest = max((r["d"] for r in rows), default="")
    def _pretty(iso):
        try:
            return datetime.date.fromisoformat(iso).strftime(
                "%-d %b").replace(" 0", " ")
        except (ValueError, TypeError):
            try:
                return datetime.date.fromisoformat(iso).strftime("%d %b")
            except (ValueError, TypeError):
                return iso or "unknown"
    fresh = ("Fetched %s &middot; newest announcement %s"
             % (_pretty(datetime.date.today().isoformat()), _pretty(_newest)))

    html = (PAGE.replace("__FRESH__", fresh)
                .replace("__LEDE__", lede)
                .replace("__COUNT_FMT__", "{:,}".format(len(rows)))
                .replace("__COUNT__", str(len(rows)))
                .replace("__RESERVE_WIDE__", str(reserve_wide))
                .replace("__RESERVE_NARROW__", str(reserve_narrow))
                .replace("__NOTE__", note)
                .replace("__SOURCES__", sources_table())
                .replace("__STAR__", star_html("intelligence-whats-new"))
                .replace("__TOP__", TOP_HTML + SRC_HTML + TOP_JS)
                .replace("__COVERAGE__",
                         json.dumps(earliest, separators=(",", ":")))
                .replace("__JSV__", jsv))
    io.open(os.path.join(OUT_DIR, "index.html"), "w",
            encoding="utf-8", newline="\n").write(html)

    print("  %d announcements -> intelligence/news.json (%.0f KB)"
          % (len(rows), os.path.getsize(JSON_OUT) / 1024.0))
    print("  %d blog/security -> intelligence/news-more.json (%.0f KB, lazy)"
          % (len(more), os.path.getsize(MORE_OUT) / 1024.0))
    for c in store.CLOUDS:
        print("     %-6s %5d  from %s" % (c, per[c], earliest[c]))
    print("  page -> intelligence/whats-new/index.html")


if __name__ == "__main__":
    build()
