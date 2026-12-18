#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refuse a /data/ page whose editorial mapping has rotted.

    python scripts/check_data_page.py

The six stages on /data/ map cloud service names onto a lifecycle. That
mapping is a judgement, and judgements written in a list rot silently: a
service gets renamed, its cell empties, and an empty cell on that page reads
as "this cloud does not do that". Nothing else on the site would notice.

WHAT THIS SEPARATES, BECAUSE THEY LOOK THE SAME AND ARE NOT
-----------------------------------------------------------
  DEAD      the name can never match: it is not in that cloud's service
            catalogue AND it has never appeared as a tag on any stored
            announcement. This fails the build.
  QUIET     the name resolves, but no announcement in the window carried it.
            That is a real measurement and is reported, not failed -- a quiet
            quarter is information.

Both halves of the "can it ever match" test are needed, and the catalogue
alone is not enough. news_tag.py's first tier is GCP-only and authoritative:
it tags from the release note's own product heading and never consults the
catalogue, so "Looker" and "Managed Service for Apache Spark" are real tags
that appear in no catalogue. Testing against the catalogue alone called 34
working names dead.

The distinction is the whole point. check_services_jobs.py, the equivalent
for /intelligence/services/, found five dead aliases the first time it ran.
"""
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

DIAGRAM = os.path.join(ROOT, "blog", "assets", "diagrams", "data-lifecycle.svg")
PAGE = os.path.join(ROOT, "data", "index.html")


def catalogue(cloud):
    p = os.path.join(ROOT, "scripts", "%s_services.json" % cloud)
    with io.open(p, encoding="utf-8") as f:
        return set(json.load(f).get("services", {}))


def tagged(items, cloud, days=None):
    """Tags seen for a cloud -- in the window if days is given, else ever."""
    cut = None
    if days is not None:
        cut = (datetime.date.today()
               - datetime.timedelta(days=days - 1)).isoformat()
    seen = set()
    for i in items:
        if i.get("c") != cloud:
            continue
        if cut and not cut <= (i.get("d") or "") <= datetime.date.today().isoformat():
            continue
        seen.update(i.get("s") or [])
    return seen


def audit(stages, items, window_days):
    """Returns (dead, quiet). Dead is fatal; quiet is reported."""
    dead, quiet = [], []
    for cloud in ("aws", "azure", "gcp"):
        resolvable = catalogue(cloud) | tagged(items, cloud)
        live = tagged(items, cloud, window_days)
        for key, title, _m, _w, svc in stages:
            for name in svc.get(cloud) or []:
                if name not in resolvable:
                    dead.append((title, cloud, name))
                elif name not in live:
                    quiet.append((title, cloud, name))
    return dead, quiet


def canary(stages, items, window_days):
    """A check that cannot fail is worse than no check.

    Injects a service name that is in no catalogue and asserts the audit
    reports it as dead rather than as quiet.
    """
    fake = ("ingest", "Ingest", "", "",
            {"aws": ["Amazon Definitely Not A Service"], "azure": [],
             "gcp": []})
    dead, _quiet = audit([fake], items, window_days)
    assert dead, "canary: a nonexistent service was not reported as dead"
    assert dead[0][2] == "Amazon Definitely Not A Service", dead


def check_graveyard(bdp, items):
    """The graveyard's n/a is an editorial claim, so it has to stay true.

    The page says in prose that one cloud's feeds have never carried a
    retirement notice. The moment that cloud announces one, the paragraph is
    a false statement sitting under a correct number -- which is exactly how
    the Azure govern/decide blanks came to be explained wrongly on this same
    page. So: assert the page's n/a cells and the data agree, in both
    directions.
    """
    bdp.graveyard_canary()
    today = datetime.date.today()
    totals = bdp.measure(items, today)[3]
    g = bdp.graveyard(items, today, totals)

    html = ""
    if os.path.exists(PAGE):
        with io.open(PAGE, encoding="utf-8") as f:
            html = f.read()

    problems = 0
    print("graveyard: " + ", ".join(
        "%s %s" % (c, ("n/a" if not g[c]["announced"] else g[c]["n"]))
        for c, _l in bdp.CLOUDS))
    for cloud, label in bdp.CLOUDS:
        row = g[cloud]
        claim = ("%s reads n/a" % label) in html
        if claim and row["announced"]:
            print("\nFAIL: the page states %s has never announced an ending, "
                  "and %d stored %s announcements now say otherwise. The "
                  "paragraph is false, not the number."
                  % (label, row["ever"], label))
            problems += 1
        if not row["announced"] and not claim and html:
            print("\nFAIL: %s has no ending ever announced in its feeds, and "
                  "the page does not explain the n/a. An unexplained n/a "
                  "beside two real numbers reads as zero." % label)
            problems += 1
    return problems


def main():
    import build_data_page as bdp

    news = bdp.load(bdp.NEWS, {"items": []})
    items = news.get("items", [])
    if not items:
        print("FAIL: intelligence/news.json holds no items")
        return 1

    canary(bdp.STAGES, items, bdp.WINDOW_DAYS)
    dead, quiet = audit(bdp.STAGES, items, bdp.WINDOW_DAYS)

    mapped = sum(len(v or []) for _k, _t, _m, _w, s in bdp.STAGES
                 for v in s.values())
    print("stage mapping: %d service names across %d stages, %d-day window"
          % (mapped, len(bdp.STAGES), bdp.WINDOW_DAYS))

    if quiet:
        print("\nQUIET -- in the catalogue, no announcement in the window "
              "(%d). This is a measurement, not a fault:" % len(quiet))
        for title, cloud, name in quiet[:40]:
            print("    %-10s %-6s %s" % (title, cloud, name))
        if len(quiet) > 40:
            print("    ... and %d more" % (len(quiet) - 40))

    problems = 0
    if dead:
        print("\nDEAD -- not in that cloud's service catalogue, so this cell "
              "can never fill (%d):" % len(dead))
        for title, cloud, name in dead:
            print("    %-10s %-6s %s" % (title, cloud, name))
        problems += len(dead)

    # A support date that has already passed is not a fault -- old versions
    # go out of support, that is the point of the table. A table where EVERY
    # date has passed is a fetcher that stopped updating, which looks the same
    # on the page and is not.
    life = bdp.load(bdp.LIFECYCLE, {"products": []})
    prods = life.get("products") or []
    if prods:
        future = [p for p in prods if p.get("next_eol")]
        print("lifecycle: %d engine(s), %d with a future end-of-support date"
              % (len(prods), len(future)))
        if not future:
            print("\nFAIL: not one engine has an end-of-support date "
                  "still ahead of it. Either every tracked version is "
                  "dead, which it is not, or the fetch has stopped.")
            problems += 1

    problems += check_graveyard(bdp, items)
    # A successful HTML build must also leave usable reader archives.
    seen, coverage = set(), set()
    for filename in ("platform-cloud.json", "platform-news.json"):
        with io.open(os.path.join(ROOT, "data", filename), encoding="utf-8") as stream:
            archive = json.load(stream)
        for row in archive["items"]:
            key = row["platform"], row["title"], row["url"]
            if (key in seen or not row["url"].startswith("https://")
                    or row["source"] not in archive["sources"] or not row["title"].strip()):
                print("FAIL: invalid or duplicate update", key)
                problems += 1
            if row["date"]:
                datetime.date.fromisoformat(row["date"])
            coverage.add((row["platform"], row["kind"]))
            seen.add(key)
    for platform in ("Databricks", "Snowflake", "Microsoft Fabric", "BigQuery", "Amazon Redshift"):
        for kind in ("Releases", "Customers", "Blogs"):
            if (platform, kind) not in coverage:
                print("FAIL: missing platform coverage", platform, kind)
                problems += 1
    print("Platform reader: %d distinct records" % len(seen))

    if not os.path.exists(DIAGRAM):
        print("\nFAIL: %s is missing and the page links it"
              % os.path.relpath(DIAGRAM, ROOT))
        problems += 1
    elif os.path.exists(PAGE):
        with io.open(PAGE, encoding="utf-8") as f:
            html = f.read()
        if "data-lifecycle.svg" not in html:
            print("\nFAIL: the page no longer references the diagram")
            problems += 1

    financials = bdp.load(bdp.ECONOMICS, {})
    for firm in financials.get("firms", []):
        prior = firm.get("prior_usd")
        growth = firm.get("yoy_pct")
        if (not prior or growth is None or
                abs((firm["revenue_usd"]/prior - 1)*100 - growth) > 0.0001 or
                not firm["quarter_end"] <= firm["filed"] <= financials["generated"][:10]):
            print("FAIL: inconsistent SEC comparison", firm["name"])
            problems += 1
    for row in bdp.load(os.path.join(bdp.ROOT, "data", "platform-news.json"), {})["items"]:
        if (row["platform"] == "Databricks" and row["date"] > financials["databricks"]["announced"]
                and re.search(r"valuation|funding round|revenue run.rate", row["title"], re.I)
                and row["source"] == "Databricks newsroom"):
            print("::warning::Review newer Databricks disclosure", row["url"])
            break

    for path, what in ((bdp.RELEASES, "engine releases"),
                       (bdp.ECONOMICS, "vendor economics"),
                       (bdp.LIFECYCLE, "database lifecycle")):
        if not os.path.exists(path):
            print("\nFAIL: %s is missing (%s)"
                  % (os.path.relpath(path, ROOT), what))
            problems += 1
            continue
        doc = bdp.load(path, {})
        gen = (doc.get("generated") or "")[:10]
        if gen:
            age = (datetime.date.today()
                   - datetime.date.fromisoformat(gen)).days
            flag = "  <-- STALE" if age > 21 else ""
            print("%-22s generated %s (%d days ago)%s"
                  % (what, gen, age, flag))

    if problems:
        print("\n%d problem(s). The mapping or its inputs need fixing."
              % problems)
        return 1
    print("\nEverything the page claims it can measure, it can.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
