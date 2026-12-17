#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the three-cloud customer archive. Use --audit for read-only checks."""
import customer_sources as sources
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
DIRS = (sources.AWS, "customer-references", "case-studies")

# AWS's own data has one broken year: "Onoko Limited" carries publishedDate
# 1905 and sortDate 1905-07-06. One record in 4,313, and without a floor it
# would stretch the year picker across twelve empty decades.
YEAR_MIN = 2004


def search(directory, page=0, size=SIZE):
    params = {"item.directoryId": directory, "item.locale": "en_US",
              "sort_by": "item.additionalFields." + ("date" if directory == sources.AWS else "sortDate"),
              "sort_order": "desc", "size": size, "page": page}
    if directory == "case-studies":
        del params["sort_by"], params["sort_order"]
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
    url = sources.link(f.get("headlineUrl") or "")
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
        "s": [],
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

    rows, totals, seen, audit = [], {}, set(), {}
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
        if len(items) != total:
            raise ValueError("Incomplete AWS directory: " + d)
        kept = 0
        for it in items:
            rec = sources.aws_card(it) if d == sources.AWS else record(it)
            if not rec:
                f = it['item']['additionalFields']
                href = f.get('headlineUrl') or f.get('ctaUrl')
                if href and f.get('headline'):
                    rec = sources.story('aws', '', f['headline'], href, f.get('description'),
                                        industry=text(f.get('Industry')))
            if not rec or rec["u"] in seen:
                continue
            seen.add(rec["u"])
            rows.append(rec)
            kept += 1
        audit[d] = dict(reported=total, returned=len(items), added=kept)
        print("  %-20s %5d reported, %5d fetched, %5d kept"
              % (d, total, len(items), kept))

    rows, coverage = sources.combine(rows, OUT, audit)
    years = collections.Counter(r["d"][:4] for r in rows if r["d"])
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
        by_year[r["d"][:4] or "undated"].append(r)
    by_year.setdefault("undated", [])
    for y, recs in by_year.items():
        recs.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
        with io.open(os.path.join(OUT, "%s.json" % y), "w",
                     encoding="utf-8", newline="\n") as f:
            json.dump({"items": recs}, f, ensure_ascii=False,
                      separators=(",", ":"))
            f.write("\n")
    undated = by_year.pop("undated", [])
    index = {
        "undated": len(undated),
        "generated": datetime.datetime.now(datetime.timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": [API + "item.directoryId=" + d for d in DIRS] + [sources.MS, sources.GOOGLE, sources.directory.DIRECTORY],
        "coverage": coverage, "kind": "story",
        "count": len(rows),
        "reported": totals, "directories": audit,
        "years": sorted(by_year, reverse=True),
        "per_year": {y: len(v) for y, v in by_year.items()},
        "note": "Selected stories. Approximate AWS records have only a year.",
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
