#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refuse an /observability/ page whose service mapping has rotted.

    python scripts/check_observability_page.py

The five stages map named cloud services onto a lifecycle. That mapping is
a judgement, and judgements written in a list rot silently: a service is
renamed, the tagger emits a different string, the cell empties, and an empty
cell on that page reads as "this cloud does not do that".

This is not theoretical. The equivalent check on /data/ caught two dead
names this week -- "MSK" after the tagger began emitting "Amazon MSK", and
"Glue Data Catalog" after it collapsed to a bare "Glue". Both cells had
stopped counting and the page looked fine.

DEAD vs QUIET, because they look identical and are not
------------------------------------------------------
  DEAD   the name can never match: it is in neither the cloud's service
         catalogue nor any tag the store has ever carried. Fails the build.
  QUIET  the name resolves but nothing in the window carried it. Reported,
         never failed -- a quiet quarter is a measurement.

THE PAGE'S OWN CLAIM IS CHECKED TOO
-----------------------------------
The page tells the reader a dash means "not measurable here" rather than
"absent". That sentence must stay on the page: without it, the Azure dash
under See reads as Microsoft not shipping dashboards, when the truth is
that Managed Grafana carries no tag in this store.
"""
import datetime
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

PAGE = os.path.join(ROOT, "observability", "index.html")


def catalogue(cloud):
    p = os.path.join(ROOT, "scripts", "%s_services.json" % cloud)
    try:
        with io.open(p, encoding="utf-8") as f:
            return set(json.load(f).get("services", {}))
    except (OSError, ValueError):
        return set()


def tagged(items, cloud, days=None):
    """Tags seen for a cloud -- in the window if days is given, else ever."""
    cut = None
    if days is not None:
        cut = (datetime.date.today()
               - datetime.timedelta(days=days)).isoformat()
    seen = set()
    for i in items:
        if i.get("c") != cloud:
            continue
        if cut and (i.get("d") or "") < cut:
            continue
        seen.update(i.get("s") or [])
    return seen


def audit(stages, items, window_days):
    dead, quiet = [], []
    for cloud in ("aws", "azure", "gcp"):
        resolvable = catalogue(cloud) | tagged(items, cloud)
        live = tagged(items, cloud, window_days)
        for _key, title, _meaning, svc in stages:
            for name in svc.get(cloud) or []:
                if name not in resolvable:
                    dead.append((title, cloud, name))
                elif name not in live:
                    quiet.append((title, cloud, name))
    return dead, quiet


def canary(stages, items, window_days):
    """A check that cannot fail is worse than no check."""
    fake = ("x", "Canary", "", {"aws": ["Amazon Definitely Not A Service"],
                                "azure": [], "gcp": []})
    dead, _q = audit([fake], items, window_days)
    assert dead, "canary: a nonexistent service was not reported as dead"
    assert dead[0][2] == "Amazon Definitely Not A Service", dead
    return True


def main():
    import build_observability_page as bop

    news = bop.load(bop.NEWS, {"items": []})
    items = news.get("items", [])
    if not items:
        print("FAIL: intelligence/news.json holds no items")
        return 1

    canary(bop.STAGES, items, bop.WINDOW_DAYS)
    dead, quiet = audit(bop.STAGES, items, bop.WINDOW_DAYS)

    mapped = sum(len(v or []) for _k, _t, _m, s in bop.STAGES for v in s.values())
    print("stage mapping: %d service name(s) across %d stages, %d-day window"
          % (mapped, len(bop.STAGES), bop.WINDOW_DAYS))

    problems = 0
    if quiet:
        print("\nQUIET -- resolvable, nothing in the window (%d). This is a "
              "measurement, not a fault:" % len(quiet))
        for title, cloud, name in quiet[:20]:
            print("    %-18s %-6s %s" % (title, cloud, name))
    if dead:
        print("\nDEAD -- in no catalogue and never a tag, so this cell can "
              "never fill (%d):" % len(dead))
        for title, cloud, name in dead:
            print("    %-18s %-6s %s" % (title, cloud, name))
        problems += len(dead)

    # The headline must stay a measurement, not a slogan. If the ratio ever
    # reaches 1 the sentence "the gap between announcing and trusting" is
    # no longer describing anything and should be rewritten rather than
    # quietly printed.
    announced, acting = bop.agent_gap(items, datetime.date.today())
    print("agents: %d announced, %d operating" % (announced, acting))
    if acting == 0:
        print("\nFAIL: not one operational agent matched. The page's whole "
              "finding rests on that number, and a zero means the mapping "
              "broke rather than that the clouds stopped shipping.")
        problems += 1
    elif announced < acting:
        print("\nFAIL: more operating agents than announced ones, which is "
              "arithmetically impossible and means the two counts have "
              "drifted apart.")
        problems += 1

    if os.path.exists(PAGE):
        with io.open(PAGE, encoding="utf-8") as f:
            html = f.read()
        if "A dash is not a zero" not in html:
            print("\nFAIL: the page no longer explains that a dash means "
                  "'not measurable here'. Without that sentence the empty "
                  "Azure cell under See reads as Microsoft not shipping "
                  "dashboards, which is false.")
            problems += 1
        if "Ops Agent" in html and "telemetry collector" not in html:
            print("\nFAIL: the page names Ops Agent without recording that "
                  "it means opposite things on AWS and Google. That "
                  "collision is the reason this mapping is by named service.")
            problems += 1
    else:
        print("\nFAIL: %s has not been built" % os.path.relpath(PAGE, ROOT))
        problems += 1

    if problems:
        print("\n%d problem(s). The mapping or its inputs need fixing." % problems)
        return 1
    print("\nEvery stage this page measures, it can measure.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
