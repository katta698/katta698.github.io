#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch AWS customer stories into intelligence/stories/YYYY.json.

    python scripts/fetch_aws_customer_stories.py
    python scripts/fetch_aws_customer_stories.py --audit   # probe, write nothing

Reads the same directory API the blog archive uses, with a different
directoryId, and writes What's New records so the page needs no new reader:

    customer-references   4,313 reported, 4,143 usable

case-studies (197) is NOT read. It carries no date field at all, and this
page is indexed by date -- see the note on DIRS below.

THE DATE IS A YEAR, AND THE PAGE MUST NOT PRETEND OTHERWISE
-----------------------------------------------------------
These records carry `publishedDate: 2014` and a synthesised
`sortDate: 2014-01-01`. There is no day. Written into a list sorted by day,
every story in a year lands on 1 January -- so a reader filtering "January"
would meet four thousand stories that were not published in January.

So the day is kept as AWS gives it, and `approx: 1` marks the record. The
page shows the year alone for those, and the month filter excludes them
rather than answering with a date nobody published.

WHAT IS NOT CARRIED
-------------------
`industry` and `displayLocation` are real and useful -- Electronics, Gaming,
Taiwan -- and What's New has nowhere to put them. They are written into the
record anyway rather than dropped, so a later industry filter needs a page
change and not another fetch of 4,313 records.
"""
import argparse
import collections
import datetime
import io
import json
import os
import re
import sys
import time
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "intelligence", "stories")
API = "https://aws.amazon.com/api/dirs/items/search?"
SIZE = 500
UA = {"User-Agent": "jayanthkatta.com cloud intelligence; contact "
                    "katta.jayant@gmail.com"}
# customer-references only. case-studies reports 197 records and carries NO
# date field of any kind -- not publishedDate, not sortDate -- so sorting by
# sortDate returns totalHits 0 and a naive fetch reports success having read
# nothing. This page is indexed by date; a record with no date cannot sit in
# it honestly, and inventing one is worse than leaving it out.
DIRS = ("customer-references",)

# AWS's own data has one broken year: "Onoko Limited" carries publishedDate
# 1905 and sortDate 1905-07-06. One record in 4,313, and without a floor it
# would stretch the year picker across twelve empty decades.
YEAR_MIN = 2004


def search(directory, page=0, size=SIZE):
    params = {"item.directoryId": directory, "item.locale": "en_US",
              "sort_by": "item.additionalFields.sortDate",
              "sort_order": "desc", "size": size, "page": page}
    for attempt in range(3):
        try:
            req = Request(API + urlencode(params), headers=UA)
            with urlopen(req, timeout=45) as r:
                out = json.load(r)
            if "totalHits" not in out.get("metadata", {}):
                raise ValueError("response carries no result count")
            return out
        except HTTPError as e:
            if (e.code != 429 and e.code < 500) or attempt == 2:
                raise
        except (URLError, TimeoutError, ValueError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def text(v):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", v or "")).split())


def record(item):
    f = item.get("item", {}).get("additionalFields", {}) or {}
    url = (f.get("headlineUrl") or "").split("?")[0].strip()
    name = text(f.get("customer-name"))
    head = text(f.get("headline")) or name
    if not (url and head):
        return None
    day = (f.get("sortDate") or "")[:10]
    year = str(f.get("publishedDate") or day[:4] or "").strip()[:4]
    if not re.match(r"^20\d{2}$", year):
        return None
    if not (YEAR_MIN <= int(year) <= datetime.date.today().year + 1):
        return None
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
        day = year + "-01-01"
    return {
        "d": day,
        "c": "aws",
        "t": head,
        "u": url,
        "s": [],                       # no service tagging: see the note below
        "st": text(f.get("descriptionSummary") or f.get("description")),
        "k": "story",
        # The day is AWS's own synthesis, not a publication date. Marked so
        # the page can show the year alone and keep it out of month filters.
        "approx": 1,
        "customer": name,
        "industry": text(f.get("industry")),
        "location": text(f.get("displayLocation")),
    }


def canary():
    """A fetcher that cannot fail is worse than no fetcher."""
    good = {"item": {"additionalFields": {
        "headlineUrl": "https://aws.amazon.com/solutions/case-studies/zyxel/?did=cr_card",
        "customer-name": "ZyXel", "headline": "ZyXel Case Study",
        "publishedDate": "2014", "sortDate": "2014-01-01",
        "descriptionSummary": "ZyXEL is a networking company.",
        "industry": "Electronics", "displayLocation": "Taiwan"}}}
    r = record(good)
    assert r and r["k"] == "story" and r["c"] == "aws", r
    assert r["u"].endswith("/zyxel/"), r["u"]        # tracking params stripped
    assert r["d"] == "2014-01-01" and r["approx"] == 1, r
    assert r["industry"] == "Electronics", r
    # a record with no url is dropped rather than emitted half-formed
    assert record({"item": {"additionalFields": {"headline": "x"}}}) is None
    # a record with no usable year is dropped, not dated to this year
    assert record({"item": {"additionalFields": {
        "headlineUrl": "https://aws.amazon.com/x/", "headline": "x"}}}) is None
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args()
    canary()

    rows, totals, seen = [], {}, set()
    for d in DIRS:
        first = search(d)
        total = first["metadata"]["totalHits"]
        # A directory that reports nothing is a changed schema, not an empty
        # shelf: sorting by a field it does not have returns exactly this.
        if not total:
            raise SystemExit("%s reported 0 records -- the sort field or the "
                             "directoryId has changed" % d)
        totals[d] = total
        items = list(first["items"])
        pages = (total + SIZE - 1) // SIZE
        for p in range(1, pages):
            more = search(d, p)
            if not more["items"]:
                raise SystemExit("%s ended early at page %d of %d"
                                 % (d, p, pages))
            items.extend(more["items"])
            time.sleep(0.4)
        kept = 0
        for it in items:
            rec = record(it)
            if not rec or rec["u"] in seen:
                continue
            seen.add(rec["u"])
            rows.append(rec)
            kept += 1
        print("  %-20s %5d reported, %5d fetched, %5d kept"
              % (d, total, len(items), kept))

    years = collections.Counter(r["d"][:4] for r in rows)
    print("\n%d story(ies) across %d year(s): %s..%s"
          % (len(rows), len(years), min(years), max(years)))
    ind = collections.Counter(r["industry"] for r in rows if r["industry"])
    print("industries: %d distinct, top: %s"
          % (len(ind), ", ".join("%s %d" % kv for kv in ind.most_common(5))))
    nodate = sum(1 for r in rows if r["approx"])
    print("records carrying only a year: %d of %d" % (nodate, len(rows)))

    if args.audit:
        return 0
    if len(rows) < 1000:
        raise SystemExit("only %d stories; refusing to overwrite a good "
                         "capture with a thin one" % len(rows))

    os.makedirs(OUT, exist_ok=True)
    by_year = collections.defaultdict(list)
    for r in rows:
        by_year[r["d"][:4]].append(r)
    for y, recs in by_year.items():
        recs.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
        with io.open(os.path.join(OUT, "%s.json" % y), "w",
                     encoding="utf-8", newline="\n") as f:
            json.dump({"items": recs}, f, ensure_ascii=False,
                      separators=(",", ":"))
            f.write("\n")
    index = {
        "generated": datetime.datetime.now(datetime.timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": API + "item.directoryId=" + "|".join(DIRS),
        "cloud": "aws", "kind": "story",
        "count": len(rows),
        "reported": totals,
        "years": sorted(by_year, reverse=True),
        "per_year": {y: len(v) for y, v in by_year.items()},
        "note": ("AWS publishes a YEAR for these, not a date. The day shown "
                 "is AWS's own sortDate and every record is marked approx, "
                 "so the month filter leaves them out rather than claiming "
                 "a day nobody published."),
    }
    with io.open(os.path.join(OUT, "index.json"), "w",
                 encoding="utf-8", newline="\n") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    size = sum(os.path.getsize(os.path.join(OUT, f))
               for f in os.listdir(OUT)) / 1048576.0
    print("\nwrote %s -- %d year file(s) + index, %.1f MB"
          % (os.path.relpath(OUT, ROOT), len(by_year), size))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
