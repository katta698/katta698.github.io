#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reshape the AWS blog archive into What's New records, one file per year.

    python scripts/build_blog_archive.py
    python scripts/build_blog_archive.py --audit   # report, write nothing

Reads intelligence/aws-daily/archive/YYYY.json (the backfill: 39,559 posts
from 2004) and writes intelligence/blogs/YYYY.json in the record shape
/intelligence/whats-new/ already understands, so one page can serve the whole
history instead of two pages serving halves of it.

WHY A CONVERSION RATHER THAN A SECOND READER
--------------------------------------------
The two datasets disagree about field names -- {url,title,date,source,summary,
tags} against {d,c,t,u,s,st,k} -- and about what a "tag" is. The archive's
tags are blog CATEGORIES (big-data, compute); What's New's `s` is a list of
AWS SERVICES (Redshift, VPC), which is what its filter pills count. Mapping
one onto the other in the browser would mean shipping the mapping to every
reader and doing it on every load.

SERVICE TAGS COME FROM THE TITLE ONLY, AND THAT IS DELIBERATE
-------------------------------------------------------------
news_tag.tag() is tuned for announcement titles, where "AWS X now supports Y"
means X is a service. Blog titles break that: it returned "AWS Military
Fellowship", "AWS Podcasts" and "AWS Part III" as services, which would have
gone straight into the filter pills.

Matching the service catalogue against title AND summary was worse in a
quieter way: a 2015 post about pgbouncer came back tagged EKS, a service that
did not exist until 2018, because the word appeared somewhere in 300
characters of prose. A filter that answers "EKS in 2015" has not found
something interesting, it has lied.

So: catalogue match, title only. It tags about 47% of posts, and the rest
carry no service -- which is honest, and still searchable by text.
"""
import argparse
import collections
import datetime
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

SRC = os.path.join(ROOT, "intelligence", "aws-daily", "archive")
OUT = os.path.join(ROOT, "intelligence", "blogs")

# Catalogue hits that are words before they are services. "Development
# Account" is not a product; neither is a post that merely says "console".
JUNK = {"Account", "Console", "Support", "Marketplace", "Partner", "Training"}


def services(title, tagger):
    hit = tagger._match_catalogue(title or "", "aws")
    if isinstance(hit, tuple):
        hit = hit[0]
    return sorted({s for s in (hit or []) if s not in JUNK})


def convert(rows, tagger):
    out = []
    for r in rows:
        d = (r.get("date") or "")[:10]
        t = (r.get("title") or "").strip()
        u = (r.get("url") or "").strip()
        if not (d and t and u):
            continue
        out.append({
            "d": d,
            "c": "aws",
            "t": t,
            "u": u,
            "s": services(t, tagger),
            # NOT trimmed. It was cut to 240 characters, which looked like
            # prudence and was a search bug: 94% of summaries are longer than
            # that (median 365), so any word past the cut became unfindable.
            # Measured against the page this replaces: "graviton" returned 97
            # here against 187 there, and nothing said half the matches were
            # missing. The vendor caps these at 420 characters, so keeping
            # them whole costs 4.6 MB across 23 files and buys back the
            # searchability that is the entire point of the archive.
            "st": (r.get("summary") or "").strip(),
            "k": "blog",
        })
    return out


def canary(tagger):
    """A converter that cannot fail is worse than no converter."""
    rows = [{"date": "2015-06-01", "title": "Amazon EMR launches in private subnets",
             "url": "https://aws.amazon.com/blogs/x/", "summary": "s"}]
    got = convert(rows, tagger)
    assert len(got) == 1 and got[0]["k"] == "blog" and got[0]["c"] == "aws", got
    assert "EMR" in got[0]["s"], got[0]["s"]
    # a record missing a url must be dropped, not emitted half-formed
    assert convert([{"date": "2015-01-01", "title": "x"}], tagger) == []
    # junk words must not reach the service pills
    assert "Account" not in services("Deploying from a Development Account", tagger)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args()

    import news_tag
    canary(news_tag)

    if not os.path.isdir(SRC):
        print("no archive at %s" % os.path.relpath(SRC, ROOT))
        return 1

    years, total, tagged = {}, 0, 0
    per_year = []
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith(".json"):
            continue
        year = fn[:-5]
        with io.open(os.path.join(SRC, fn), encoding="utf-8") as f:
            raw = json.load(f)
        rows = raw if isinstance(raw, list) else (raw.get("items")
                                                  or raw.get("posts") or [])
        recs = convert(rows, news_tag)
        years[year] = recs
        total += len(recs)
        tagged += sum(1 for r in recs if r["s"])
        per_year.append((year, len(rows), len(recs)))

    print("%-6s %8s %8s" % ("YEAR", "SOURCE", "KEPT"))
    for y, n_in, n_out in per_year:
        flag = "" if n_in == n_out else "   <- %d dropped (no date/title/url)" % (n_in - n_out)
        print("  %-4s %8d %8d%s" % (y, n_in, n_out, flag))
    print("\ntotal %d record(s), %d (%.0f%%) carry at least one service"
          % (total, tagged, 100.0 * tagged / max(total, 1)))

    svc = collections.Counter(s for recs in years.values() for r in recs for s in r["s"])
    print("most tagged services:", ", ".join("%s %d" % (k, v) for k, v in svc.most_common(6)))

    if args.audit:
        return 0

    os.makedirs(OUT, exist_ok=True)
    index = {
        "generated": datetime.datetime.now(datetime.timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "intelligence/aws-daily/archive",
        "cloud": "aws",
        "kind": "blog",
        "count": total,
        "years": sorted(years, reverse=True),
        "per_year": {y: len(r) for y, r in years.items()},
        "note": ("AWS blog posts only. Services are matched from the title "
                 "against the AWS catalogue; about half carry none, and a "
                 "post with no service is still searchable by text."),
    }
    with io.open(os.path.join(OUT, "index.json"), "w",
                 encoding="utf-8", newline="\n") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    for y, recs in years.items():
        with io.open(os.path.join(OUT, "%s.json" % y), "w",
                     encoding="utf-8", newline="\n") as f:
            json.dump({"items": recs}, f, ensure_ascii=False,
                      separators=(",", ":"))
            f.write("\n")
    size = sum(os.path.getsize(os.path.join(OUT, f))
               for f in os.listdir(OUT)) / 1048576.0
    print("\nwrote %s -- %d year file(s) + index, %.1f MB total"
          % (os.path.relpath(OUT, ROOT), len(years), size))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
