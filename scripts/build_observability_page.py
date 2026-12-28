#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build /observability/ from the announcements the site already holds.

    python scripts/build_observability_page.py

WHY THIS IS NOT A LIST OF TOOLS
-------------------------------
The web has thousands of "top 10 observability tools" pages and none of them
can tell you what the clouds actually shipped. This one counts: every number
on the page comes from the same announcement store /intelligence/ is built
from, and anything that is a judgement says so.

THE TWO TRAPS THIS MAPPING EXISTS TO AVOID
------------------------------------------
1. "Ops Agent" means opposite things on two clouds. AWS Ops Agent, launched
   at re:Invent 2026, is an AI agent that analyses code-change risk and does
   FinOps. Google's Ops Agent is a TELEMETRY COLLECTOR for Compute Engine --
   version 2.72, logging pipelines, Go CVE patches -- and has been since
   2020. A keyword count merges them and reports Google as a leader in
   agentic operations on the strength of version bumps to a log shipper.

2. A keyword near a keyword is not a measurement. Matching /agent/ within
   eighty characters of /remediat|incident|ops/ scored Azure at three and
   would have shipped a page implying Microsoft is absent from this race.
   Microsoft ships Azure SRE Agent, with Slack and Teams integrations and
   native AWS and Google Cloud support -- arguably the closest competitor
   AWS Ops Agent has.

So the mapping below is NAMED SERVICES, taken from the tags the store
actually carries, and check_observability_page.py fails the build when a
name here can never match anything. That check is not decoration: the same
one on /data/ caught "Glue Data Catalog" and "MSK" this week, both of which
had silently stopped counting after a re-tag.
"""
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEWS = os.path.join(ROOT, "intelligence", "news.json")
PYPI = os.path.join(ROOT, "data", "pypi-observability.json")
OUT = os.path.join(ROOT, "observability", "index.html")

WINDOW_DAYS = 365
CLOUDS = [("aws", "AWS"), ("azure", "Azure"), ("gcp", "Google Cloud")]

# Five stages, not six. An earlier draft had "instrument" as its own stage
# and every cell was empty: the store tags the SERVICE, not the SDK, so
# X-Ray, the CloudWatch agent and Application Insights carry no tag at all.
# A stage that cannot be measured does not belong on a page whose claim is
# that it measures things.
STAGES = [
    ("collect", "Collect",
     "Getting the signal off the machine and into something that keeps it.",
     {"aws": ["CloudWatch", "CloudWatch Logs"],
      "azure": ["Azure Monitor"],
      "gcp": ["Cloud Logging"]}),

    ("store", "Store and search",
     "Keeping it long enough to be useful, and finding one line in a billion.",
     {"aws": ["OpenSearch", "OpenSearch Ingestion"],
      "azure": ["Log Analytics"],
      "gcp": ["Cloud Monitoring"]}),

    ("see", "See",
     "Traces, profiles and dashboards -- the part a human actually looks at.",
     {"aws": ["Managed Grafana", "Prometheus"],
      "azure": [],
      "gcp": ["Cloud Trace", "Cloud Profiler"]}),

    ("unify", "Unify",
     "One pane over signals that arrived from different places.",
     {"aws": ["CloudWatch Omni"],
      "azure": [],
      "gcp": []}),

    ("respond", "Respond",
     "The newest stage, and the only one where software is trusted to act.",
     {"aws": ["AWS Ops Agent", "DevOps Agent", "AWS FinOps Agent",
              "Systems Manager"],
      "azure": ["Azure SRE Agent", "Azure SRE Agent VNet Integration",
                "Azure Automation"],
      "gcp": ["Error Reporting"]}),
]


def load(path, default=None):
    try:
        with io.open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def norm(title):
    """Roll up on the normalised headline, so one note repeated counts once."""
    return re.sub(r"[^a-z0-9 ]", " ", (title or "").lower())[:70].strip()


def esc(s):
    return (str(s if s is not None else "")
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def measure(items, today):
    cut = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    win = [i for i in items if (i.get("d") or "") >= cut]
    totals = {}
    for i in win:
        totals[i.get("c")] = totals.get(i.get("c"), 0) + 1

    table, newest = {}, {}
    for key, _t, _m, svc in STAGES:
        for cloud, _label in CLOUDS:
            names = set(svc.get(cloud) or [])
            hits = [i for i in win if i.get("c") == cloud
                    and names & set(i.get("s") or [])]
            rolled = {norm(h.get("t")) for h in hits}
            table[(key, cloud)] = {"n": len(rolled), "raw": len(hits)}
            if hits:
                newest[(key, cloud)] = max(hits, key=lambda h: h.get("d") or "")
    return table, newest, totals, len(win)


def agent_gap(items, today):
    """How many agents were announced, and how many are trusted to act.

    The finding this page leads with. Both numbers come from the same store
    and the same window, so the ratio is a measurement rather than a mood.
    """
    cut = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    win = [i for i in items if (i.get("d") or "") >= cut]
    broad = re.compile(r"\bagent|agentic|copilot\b", re.I)

    operating = set()
    for _k, _t, _m, svc in STAGES:
        for names in svc.values():
            operating.update(names or [])

    announced, acting = set(), set()
    for i in win:
        hay = (i.get("t") or "") + " " + (i.get("st") or "")
        if broad.search(hay):
            announced.add((i.get("c"), norm(i.get("t"))))
        tags = set(i.get("s") or [])
        # An agent that OPERATES something: tagged with one of the named
        # operational agents above, not merely mentioning the word.
        if tags & {"AWS Ops Agent", "DevOps Agent", "AWS FinOps Agent",
                   "Azure SRE Agent", "Azure SRE Agent VNet Integration"}:
            acting.add((i.get("c"), norm(i.get("t"))))
    return len(announced), len(acting)


CSS = """<style>
.ob-wrap { max-width: 780px; margin: 0 auto; padding: 4rem 20px 72px; }
@media(max-width:640px){.ob-wrap{padding-top:2.5rem}}
.ob-sub { font-size: 14.5px; line-height: 1.7; color: var(--text-muted);
  margin: 0 0 22px; max-width: 64ch; }
.ob-hero { border: 1px solid var(--border); border-left: 3px solid var(--accent);
  border-radius: 6px; background: var(--card-bg); padding: 18px 18px; margin: 0 0 26px; }
.ob-hero .kick { font-size: 11px; letter-spacing: .16em; text-transform: uppercase;
  color: var(--accent); margin: 0 0 8px; font-weight: 600; }
.ob-hero .num { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap;
  margin: 0 0 8px; font-family: var(--serif, Georgia, serif); }
.ob-hero .num b { font-size: 34px; line-height: 1; }
.ob-hero .num i { font-style: normal; font-size: 14px; color: var(--text-muted);
  font-family: inherit; }
.ob-hero .num .pair { display: inline-flex; align-items: baseline; gap: 9px;
  white-space: nowrap; }
.ob-hero p { margin: 0; font-size: 14.5px; line-height: 1.7; }
h2.ob-h { font-family: var(--serif, Georgia, serif); font-size: 21px;
  margin: 32px 0 4px; font-weight: 600; }
table.ob { width: 100%; border-collapse: collapse; font-size: 14px; margin: 6px 0 0; }
table.ob th { text-align: left; font-size: 10.5px; letter-spacing: .1em;
  text-transform: uppercase; color: var(--text-muted); font-weight: 600;
  padding: 0 8px 8px 0; border-bottom: 1px solid var(--border); }
table.ob th.n, table.ob td.n { text-align: right; font-variant-numeric: tabular-nums; }
table.ob td { padding: 10px 8px 10px 0; border-bottom: 1px solid var(--border);
  vertical-align: top; }
table.ob td b { font-weight: 600; }
table.ob td span { display: block; color: var(--text-muted); font-size: 12.5px;
  margin-top: 2px; }
table.ob td.z { color: var(--text-muted); }
.ob-note { border-left: 2px solid var(--border); padding: 2px 0 2px 12px;
  color: var(--text-muted); font-size: 13px; margin: 14px 0 0; }
.ob-gap { border: 1px solid var(--border); border-left: 3px solid var(--accent);
  border-radius: 4px; background: var(--card-bg); padding: 14px 15px;
  margin: 16px 0 0; font-size: 14px; line-height: 1.7; }
.ob-gap b { font-weight: 600; }
.ob-bar { display: flex; align-items: center; gap: 8px; margin: 5px 0; font-size: 13px; }
.ob-bar i { font-style: normal; width: 128px; flex: 0 0 auto; color: var(--text-muted); }
.ob-bar .t { flex: 1; height: 8px; background: var(--border); border-radius: 4px; }
.ob-bar .t > span { display: block; height: 100%; border-radius: 4px;
  background: var(--accent); }
.ob-bar b { width: 74px; text-align: right; font-variant-numeric: tabular-nums;
  font-weight: 600; }
.ob-bar.commercial .t > span { background: var(--text-muted); }
@media (max-width: 480px) {
  .ob-bar i { width: 96px; font-size: 12px; }
  .ob-bar b { width: 62px; font-size: 12px; }
}
</style>"""


def bars(pkgs):
    rows = [p for p in pkgs if (p.get("last_month") or 0) > 0]
    if not rows:
        return ""
    peak = max(p["last_month"] for p in rows) or 1
    out = []
    for p in rows:
        pct = 100.0 * p["last_month"] / peak
        out.append('<div class="ob-bar %s"><i>%s</i>'
                   '<span class="t"><span style="width:%.1f%%"></span></span>'
                   '<b>%s</b></div>'
                   % ("commercial" if p.get("camp") == "commercial" else "open",
                      esc(p.get("name") or p["package"]), pct,
                      human(p["last_month"])))
    return "".join(out)


def human(n):
    if n >= 1000000:
        return "%.0fM" % (n / 1000000.0)
    if n >= 1000:
        return "%.0fK" % (n / 1000.0)
    return str(n)


def build():
    from asset_version import JS_VERSION
    from feedback_star import star_html
    import build_news_page as bnp

    today = datetime.date.today()
    news = load(NEWS, {"items": []})
    items = news.get("items", [])
    table, newest, totals, nwin = measure(items, today)
    announced, acting = agent_gap(items, today)
    pypi = load(PYPI, {"packages": []})

    head = bnp.PAGE[:bnp.PAGE.index("</head>")]
    import page_head as ph
    head = ph.set_head_meta(
        head,
        "Observability, measured &mdash; collect, store, see, unify, "
        "respond | Jayanth Katta",
        "Explore cloud observability, telemetry and AI-driven operations "
        "through 365 days of AWS, Azure and Google Cloud announcements.",
        "/observability/")
    head = head.replace("__JSV__", JS_VERSION)
    head = head.replace("__RESERVE_WIDE__", "0").replace("__RESERVE__", "0")
    head = re.sub(r"__[A-Z_]+__", "", head)

    nav = bnp.PAGE[bnp.PAGE.index("<nav>"):
                   bnp.PAGE.index("</nav>") + len("</nav>")]
    nav = nav.replace('<li><a href="/intelligence/whats-new/" class="active" '
                      'aria-current="page">What&rsquo;s new</a></li>',
                      '<li><a href="/intelligence/whats-new/">What&rsquo;s '
                      'new</a></li>')

    nav = nav.replace('<a href="/observability/">Observability</a>',
                      '<a href="/observability/" class="active" '
                      'aria-current="page">Observability</a>')

    b = [head, CSS, "</head>", "<body>", nav, '<main class="ob-wrap">']
    b.append('<p class="eyebrow" style="margin-top:0"><span class="label">'
             "Observability</span></p>")
    with io.open(os.path.join(ROOT, "scripts", "observability_playground.html"),
                 encoding="utf-8") as playground:
        b.append(playground.read())
    b.append('<h2 class="ob-h">From observability to autonomous operations</h2>')
    b.append('<p class="ob-sub">From collecting telemetry to automated '
             "remediation, explore five stages of observability through what "
             "AWS, Azure and Google Cloud shipped over the last %d days "
             "&mdash; and how far their AI agents are trusted to act.</p>"
             % WINDOW_DAYS)

    # ---- the finding ----------------------------------------------------
    ratio = (announced / float(acting)) if acting else 0
    b.append('<div class="ob-hero">')
    b.append('<p class="kick">The finding, from %s announcements across all '
             "three clouds</p>" % "{:,}".format(nwin))
    # Each number and its label are one unit. Without the wrapper the flex
    # row broke between them on a phone and "25" sat beside "agents
    # announced", which reads as a different and wrong claim.
    b.append('<p class="num">'
             '<span class="pair"><b>%d</b><i>agents announced</i></span>'
             '<span class="pair"><b>%d</b><i>trusted to operate</i></span>'
             "</p>" % (announced, acting))
    b.append("<p>Every cloud is shipping agents. Roughly one in %d of those "
             "announcements is about an agent that touches an operational "
             "system &mdash; a named service that investigates, remediates or "
             "runs a cost action, rather than a product that happens to have "
             "an agent in it. The gap is the distance between announcing an "
             "agent and trusting one.</p>" % max(1, int(round(ratio))))
    b.append("</div>")

    # ---- the stages -----------------------------------------------------
    b.append('<h2 class="ob-h">The loop, and who shipped into it</h2>')
    b.append('<p class="ob-sub">Announcements tagged to the named services in '
             "each stage, rolled up so one note repeated counts once.</p>")
    b.append('<table class="ob"><tr><th>Stage</th>')
    for _c, label in CLOUDS:
        b.append('<th class="n">%s</th>' % esc(label))
    b.append("</tr>")
    for key, title, meaning, _svc in STAGES:
        b.append("<tr><td><b>%s</b><span>%s</span></td>" % (esc(title), esc(meaning)))
        for cloud, _l in CLOUDS:
            n = table[(key, cloud)]["n"]
            b.append('<td class="n%s">%s</td>' % ("" if n else " z", n if n else "&mdash;"))
        b.append("</tr>")
    b.append("</table>")

    b.append('<div class="ob-gap"><b>A dash is not a zero.</b> This counts '
             "announcements carrying a service tag, and the clouds do not tag "
             "everything. Azure ships Managed Grafana and Application "
             "Insights; neither appears as a tag in this store, so Azure "
             "reads &mdash; under <i>See</i> while plainly doing it. Read a "
             "dash as &ldquo;not measurable here&rdquo;, never as "
             "&ldquo;absent&rdquo;. <code>check_observability_page.py</code> "
             "refuses a mapped service name that could never match "
             "anything, which is the other half of the same problem.</div>")

    # ---- the collision --------------------------------------------------
    b.append('<div class="ob-gap"><b>&ldquo;Ops Agent&rdquo; means opposite '
             "things on two clouds.</b> AWS Ops Agent, launched at re:Invent "
             "2026, analyses code-change risk and runs FinOps actions. "
             "Google&rsquo;s Ops Agent is a telemetry collector for Compute "
             "Engine and has been since 2020 &mdash; version 2.72, logging "
             "pipelines, Go CVE patches. Counting the phrase would have "
             "reported Google as a leader in agentic operations on the "
             "strength of version bumps to a log shipper, so this page counts "
             "named services instead.</div>")

    # ---- what people install -------------------------------------------
    pkgs = pypi.get("packages") or []
    if pkgs:
        b.append('<h2 class="ob-h">What gets installed</h2>')
        b.append('<p class="ob-sub">Every figure above counts what a vendor '
                 "said. This counts what somebody typed <code>pip install</code> "
                 "for, over the last 30 days.</p>")
        b.append(bars(pkgs))
        otel = next((p for p in pkgs if p["package"] == "opentelemetry-api"), None)
        comm = sum(p.get("last_month") or 0 for p in pkgs
                   if p.get("camp") == "commercial")
        if otel and comm:
            b.append('<div class="ob-gap"><b>The standard is installed %.0f '
                     "times more than the agents sold against it.</b> "
                     "OpenTelemetry at %s a month against %s for every "
                     "commercial agent here combined. That is not revenue and "
                     "not deployment &mdash; it is how many pipelines reach "
                     "for the neutral option first.</div>"
                     % ((otel["last_month"] / float(comm)),
                        human(otel["last_month"]), human(comm)))
        b.append('<p class="ob-note">Instrumentation reach in Python, and '
                 "nothing more. Grafana is not a Python library &mdash; "
                 "<code>grafana-client</code> is a thin API wrapper, so its "
                 "figure says nothing about how many dashboards exist. The "
                 "Prometheus server is a Go binary nobody pip-installs. A low "
                 "number here means &ldquo;not used from Python&rdquo;, never "
                 "&ldquo;not used&rdquo;. Counts are inflated by CI.</p>")

    b.append("</details></main>")
    # The news template no longer has a literal footer. Load the shared
    # mobile menu and controls without importing its news-specific scripts.
    theme = bnp.PAGE.index("function applyTheme(dark)")
    end = bnp.PAGE.index("var DATA =", theme)
    b.append("<footer></footer><script>" + bnp.PAGE[theme:end] + "</script>")
    b.append('<script src="/blog/assets/site-footer.js?v=%s" data-site-footer></script>'
             '<audio id="beach-audio" loop preload="none"></audio>'
             '<script src="/blog/assets/hero-media.js?v=%s"></script>'
             '<script defer src="/blog/assets/section-jumps.js?v=3"></script>'
             '%s</body></html>' % (JS_VERSION, JS_VERSION, star_html('observability')))
    html = "".join(b)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("wrote %s (%s bytes)" % (os.path.relpath(OUT, ROOT), "{:,}".format(len(html))))
    print("  %d rows in window | %d agents announced, %d operating"
          % (nwin, announced, acting))
    return 0


if __name__ == "__main__":
    sys.exit(build())
