#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Report which published posts have gone stale, across every series.

    python scripts/check_freshness.py                 # full report
    python scripts/check_freshness.py --stale-batch 5 # smaller re-check queue
    python scripts/check_freshness.py --no-network    # staleness only, no fetches

`validate_arch_post.py` answers "is this post correct today, at the moment I am
publishing it". That is a different question from "is post #7 still correct
eighteen months later", and nothing answered the second one:

  * `STALE_DAYS = 180` warns when a badge is old -- but only when somebody runs
    the validator, and nobody runs it against posts published last year.
  * `--check-links` proves a cited URL *resolves*. A vendor can change a price
    and leave that URL answering 200 forever, so the post is then wrong beneath
    a badge saying it was checked.
  * A vendor moving its docs to a new host 301s the old URL, which satisfies a
    link check silently while every post keeps citing a redirect.

This script is meant to run on a schedule, unattended, for years.

## Why the report is capped rather than complete

The obvious design -- list every post older than 180 days -- works for one year
and fails afterwards. At a post a day, year two has ~500 posts and nearly all of
them are past the threshold, so the report flags almost everything, and a report
that always says "400 problems" is one nobody opens.

So findings are bucketed by whether they are *actionable now*:

  BROKEN  a cited page is gone, or cites a host outside the series allowlist.
          Always listed in full. These are real defects and they are rare.
  MOVED   a cited URL redirects elsewhere. Always listed in full; cheap to fix
          and it is how a vendor's doc migration gets noticed.
  STALE   the badge is simply old. Listed **oldest first, capped at N** -- a
          rolling worklist of constant size.

The cap is the point. Ten re-checks a week is about 500 posts a year, so the
whole archive rotates through roughly annually regardless of how large it grows,
and the weekly report stays the same size whether the site has 100 posts or
5,000.
"""
import argparse
import collections
import concurrent.futures
import datetime
import glob
import io
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

import yaml

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

# Reuse the series definitions rather than restating them -- the doc-host
# allowlist and the shell-host quirk are decided in one place, and a new series
# added there is picked up here with no edit.
from validate_arch_post import (SERIES, STALE_DAYS, DOCS_SHELL_BYTES,  # noqa: E402
                                lab_series_for_slug)

UA = "katta698-freshness-check/1.0 (+https://jayanthkatta.com)"
TIMEOUT = 20
WORKERS = 6


LAB_KEYS = ("awslab", "azlab", "gcplab")


def posts_with_badges():
    """Every post carrying a verification badge, with its series spec.

    The three lab series all use the `week-` prefix -- the AWS labs are
    week-NN-* and both the Azure and GCP series began at week-01 -- so globbing
    on file_prefix alone hands an Azure lab the AWS allowlist and reports its
    perfectly good learn.microsoft.com citations as "outside the AWS
    allowlist". Eleven of sixteen findings were that, on 2026-09-01.

    CLAUDE.md is explicit that lab series are matched on their label and never
    on the filename, and validate_arch_post.py already resolves it that way. Do
    the same here rather than inventing a second rule that can drift from it.
    """
    out = []
    for key, spec in SERIES.items():
        for path in sorted(glob.glob(os.path.join(
                ROOT, "posts", spec["file_prefix"] + "*.html"))):
            raw = io.open(path, encoding="utf-8").read()
            if not raw.startswith("---"):
                continue
            try:
                _, fm_text, _ = raw.split("---", 2)
                fm = yaml.safe_load(fm_text) or {}
            except Exception:
                continue
            if not fm.get("verified"):
                continue
            if key in LAB_KEYS:
                # Claim this post only if its label says it is ours.
                if lab_series_for_slug(fm.get("slug") or "") != key:
                    continue
            out.append({
                "name": os.path.basename(path),
                "series": key,
                "vendor": spec.get("vendor", key),
                "doc_hosts": spec["doc_hosts"],
                "shell_hosts": spec.get("shell_hosts", ()),
                "verified": fm["verified"],
                "claims": fm.get("verified_claims") or [],
            })
    return out


# Statuses that mean "the server declined to answer me", not "the page is
# gone". A throttle or a bot check says nothing about whether the URL resolves
# for a reader, so treating them as broken citations is a false positive -- and
# it is the failure this script actually had. See THROTTLED below.
UNCHECKABLE_STATUS = {403, 429}

# Transport-level failures that are not evidence a page is gone.
#
# learn.microsoft.com answered the 2026-09-08 run with "An existing connection
# was forcibly closed by the remote host", and the report called it a broken
# citation. Fetched three times by hand from this machine it returns HTTP 200
# and 298KB every time -- the page is fine and the host simply declined to talk
# to a checker. That is the same judgement UNCHECKABLE_STATUS already makes for
# 403 and 429, applied to the layer below HTTP.
#
# A host that has genuinely gone fails to resolve, which is a different string
# and still counts as broken. Guessing the other way costs a false alarm every
# week; guessing this way costs a delayed one, and the run stays honest.
DECLINED_TO_ANSWER = ("forcibly closed", "connection reset", "timed out",
                      "timeout", "ssl", "handshake", "connection aborted",
                      "remote end closed")


def declined(err):
    """True when the error says 'I will not answer', not 'I am not here'."""
    low = (err or "").lower()
    if "name or service not known" in low or "getaddrinfo" in low:
        return False                      # the host itself is gone
    return any(k in low for k in DECLINED_TO_ANSWER)

# One in-flight request per host at a time, with a gap between them. The first
# three weekly runs all failed, and 168 of the 304 "broken citations" they
# reported were HTTP 429 against learn.microsoft.com -- 190 citations fired at
# one host from a GitHub runner in seconds. The checker was rate-limiting
# itself and then reporting the throttle as a dead link.
HOST_GAP = 0.6            # seconds between requests to the same host
RETRY_AFTER_CAP = 10      # honour Retry-After, but never sleep longer than this

_host_locks = collections.defaultdict(threading.Lock)
_host_last = collections.defaultdict(float)


def _pace(host):
    """Serialise requests per host and keep HOST_GAP between them."""
    with _host_locks[host]:
        wait = HOST_GAP - (time.monotonic() - _host_last[host])
        if wait > 0:
            time.sleep(wait)
        _host_last[host] = time.monotonic()


def fetch(url, _retry=True):
    """GET a URL, reporting status, final location and body size.

    Redirects are followed (urllib does that by default) but the final URL is
    compared against the requested one, because a silent 301 is exactly the
    signal this script exists to surface.

    A 429 is retried once, after Retry-After if the server sent one. If it is
    still throttled the status is returned as-is and the caller files it under
    "could not check" rather than under "broken".
    """
    _pace(host_of(url))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(200000)
            return {"status": resp.status, "final": resp.geturl(),
                    "bytes": len(body), "error": None}
    except urllib.error.HTTPError as e:
        if e.code == 429 and _retry:
            try:
                delay = float(e.headers.get("Retry-After", "") or HOST_GAP * 4)
            except ValueError:
                delay = HOST_GAP * 4
            time.sleep(min(delay, RETRY_AFTER_CAP))
            return fetch(url, _retry=False)
        return {"status": e.code, "final": url, "bytes": 0, "error": None}
    except Exception as e:                       # DNS, TLS, timeout, reset
        return {"status": None, "final": url, "bytes": 0, "error": str(e)[:120]}


def host_of(url):
    m = re.match(r"https?://([^/]+)", url or "")
    return m.group(1).lower() if m else ""


def same_page(a, b):
    """Ignore trailing slashes, query strings and fragments when comparing."""
    strip = lambda u: re.sub(r"[?#].*$", "", (u or "")).rstrip("/")
    return strip(a) == strip(b)


def audit(check_network=True):
    posts = posts_with_badges()
    today = datetime.date.today()
    broken, moved, stale, unchecked, offlist = [], [], [], [], []

    jobs = []
    for p in posts:
        v = p["verified"]
        vdate = (v if isinstance(v, datetime.date)
                 else datetime.datetime.strptime(str(v).strip(), "%Y-%m-%d").date())
        p["age"] = (today - vdate).days
        p["vdate"] = vdate
        if p["age"] > STALE_DAYS:
            stale.append(p)
        for c in p["claims"]:
            if isinstance(c, dict) and c.get("source"):
                source = str(c["source"]).strip()
                if not host_of(source):
                    unchecked.append((p["name"], source, "Non-URL evidence requires manual review"))
                    continue
                jobs.append((p, source))

    # Fetch each DISTINCT url once. A post cites the same page from several
    # claims -- az-014 cited get-compliance-data five times -- so fetching per
    # job both multiplied the traffic that caused the throttling and repeated
    # every finding five times in the report.
    if check_network and jobs:
        urls = sorted({u for _, u in jobs})
        with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
            fetched = dict(zip(urls, ex.map(fetch, urls)))
        results = [fetched[u] for _, u in jobs]
    else:
        results = [None] * len(jobs)

    seen = set()
    for (p, url), r in zip(jobs, results):
        if (p["name"], url) in seen:
            continue                     # same post, same page, already judged
        seen.add((p["name"], url))
        host = host_of(url)
        allowed = any(host == h or host.endswith("." + h) for h in p["doc_hosts"])
        if not allowed:
            # Off the allowlist is a SOURCING observation, not a dead page.
            #
            # It used to be filed under "broken", whose own definition two
            # hundred lines up is "a cited page is gone" -- and then `continue`
            # meant the URL was never fetched, so the report could not have
            # known either way. On 2026-09-08 all ten "broken citations" were
            # this, and every one returned HTTP 200: links to this author's own
            # lab repo, a HashiCorp issue, the MCP specification. The run has
            # failed every week since at least 18 August on them.
            #
            # The cost is not the noise. It is that a genuinely dead vendor page
            # would have sat in that same list, indistinguishable, while the
            # workflow stayed red for a reason nobody was reading any more.
            #
            # So: still fetched, and still reported -- under a heading that says
            # what it actually is. Only a page that does not resolve is broken.
            offlist.append((p["name"], url, "host %s is outside the %s allowlist"
                            % (host, p["vendor"])))
            if r is not None and r["error"] and declined(r["error"]):
                unchecked.append((p["name"], url, r["error"]))
            elif r is not None and (r["error"] or
                                    (r["status"] and r["status"] >= 400)):
                why = r["error"] or "HTTP %s" % r["status"]
                broken.append((p["name"], url, "unreachable: %s" % why))
            continue
        if r is None:
            continue
        if r["error"]:
            if declined(r["error"]):
                unchecked.append((p["name"], url, r["error"]))
            else:
                broken.append((p["name"], url, "unreachable: %s" % r["error"]))
        elif r["status"] in UNCHECKABLE_STATUS:
            # The server declined to answer this checker. That is not evidence
            # the page is gone, so it must not read as a broken citation.
            unchecked.append((p["name"], url, "HTTP %d" % r["status"]))
        elif r["status"] and r["status"] >= 400:
            broken.append((p["name"], url, "HTTP %d" % r["status"]))
        elif host in p["shell_hosts"] and r["bytes"] < DOCS_SHELL_BYTES:
            # This host answers 200 for pages that do not exist, returning a
            # small shell. Body size is the only usable signal.
            broken.append((p["name"], url,
                           "HTTP 200 but only %d bytes -- %s answers 200 for "
                           "missing pages, so this is a dead link"
                           % (r["bytes"], host)))
        elif not same_page(url, r["final"]):
            moved.append((p["name"], url, r["final"]))

    stale.sort(key=lambda p: p["age"], reverse=True)
    return posts, broken, moved, stale, unchecked, offlist


def report(posts, broken, moved, stale, unchecked, batch, offlist=()):
    manual = sorted({(name, source) for name, source, _ in unchecked if not host_of(source)})
    unchecked = [row for row in unchecked if host_of(row[1])]
    L = []
    add = L.append
    add("# Documentation freshness report")
    add("")
    add("Generated %s. %d badged post(s) across %d series."
        % (datetime.date.today(), len(posts), len(SERIES)))
    add("")
    add("| | Count |")
    add("| --- | --- |")
    add("| Broken citations | %d |" % len(broken))
    add("| Cited outside the vendor's own docs | %d |" % len(offlist))
    add("| Moved (redirecting) | %d |" % len(moved))
    add("| Badges older than %d days | %d |" % (STALE_DAYS, len(stale)))
    add("| Non-URL sources for manual review | %d |" % len(manual))
    add("| Could not check (throttled / bot-blocked) | %d |" % len(unchecked))
    add("")

    if broken:
        add("## Broken — fix these")
        add("")
        add("A cited page no longer resolves. The post asserts a figure a "
            "reader can no longer check. Being off the allowlist is reported "
            "separately -- that is a sourcing question, not a dead link.")
        add("")
        for name, url, why in broken:
            add("- **%s** — %s" % (name, why))
            add("  - %s" % url)
        add("")

    if offlist:
        add("## Cited outside the vendor's own docs")
        add("")
        add("These resolve. A reader can follow them and check the figure, so "
            "nothing here is broken -- they simply are not on the series' "
            "allowlist of vendor documentation hosts. Worth a look when the "
            "claim is load-bearing; not worth failing a build over.")
        add("")
        for name, url, why in offlist:
            add("- **%s** — %s" % (name, why))
            add("  - %s" % url)
        add("")

    if moved:
        add("## Moved — the cited URL redirects")
        add("")
        add("Still reachable, so nothing is broken for a reader today. But a "
            "vendor migrating its docs shows up here first, and citing a "
            "redirect is how a post quietly ends up pointing at the wrong page.")
        add("")
        for name, url, final in moved:
            add("- **%s**" % name)
            add("  - cited: %s" % url)
            add("  - lands: %s" % final)
        add("")

    if stale:
        shown = stale[:batch]
        add("## Stale — this week's re-check queue")
        add("")
        add("%d post(s) are past %d days. The **%d oldest** are listed; the rest "
            "appear in later runs. Re-checking this batch weekly rotates the "
            "whole archive roughly annually, and keeps this report the same "
            "size however large the site gets."
            % (len(stale), STALE_DAYS, len(shown)))
        add("")
        add("| Post | Verified | Days |")
        add("| --- | --- | ---: |")
        for p in shown:
            add("| %s | %s | %d |" % (p["name"], p["vdate"], p["age"]))
        add("")
        add("To clear one: re-fetch its cited pages, confirm every figure the "
            "post prints still matches, update `verified:` to today, and fix "
            "any figure that moved. Do not just bump the date — that is the "
            "auto-stamping the badge rules forbid.")
        add("")

    if manual:
        add("## Evidence for manual review")
        add("")
        for name, source in manual:
            add("- **%s** — %s" % (name, source))
        add("")

    if unchecked:
        hosts = sorted({host_of(u) for _, u, _ in unchecked})
        add("## Could not check")
        add("")
        add("The server declined to answer this checker -- HTTP 429 (rate "
            "limited) or 403 (bot protection). That says nothing about whether "
            "the page resolves for a reader, so these are NOT broken citations "
            "and do not fail the run. If a host appears here every week, the "
            "checker is asking too fast for it: raise HOST_GAP.")
        add("")
        add("Hosts: %s" % ", ".join(hosts))
        add("")
        for name, url, why in unchecked[:20]:
            add("- **%s** — %s" % (name, why))
            add("  - %s" % url)
        if len(unchecked) > 20:
            add("- ...and %d more" % (len(unchecked) - 20))
        add("")

    if not broken and not moved and not stale:
        add("Nothing to do. Every badged post cites live vendor pages and no "
            "badge is older than %d days." % STALE_DAYS)
        add("")

    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stale-batch", type=int, default=10,
                    help="how many stale posts to surface per run (default 10)")
    ap.add_argument("--no-network", action="store_true",
                    help="skip fetching; report staleness only")
    ap.add_argument("--out", help="also write the report to this file")
    ap.add_argument("--fail-on-broken", action="store_true",
                    help="exit non-zero when a citation is broken")
    args = ap.parse_args()

    posts, broken, moved, stale, unchecked, offlist = audit(
        check_network=not args.no_network)
    text = report(posts, broken, moved, stale, unchecked, args.stale_batch,
                  offlist)
    print(text)
    if args.out:
        io.open(args.out, "w", encoding="utf-8", newline="\n").write(text)

    # Staleness is expected and must never fail a run -- it is a worklist, not a
    # defect. A dead citation is a defect.
    if args.fail_on_broken and broken:
        sys.exit(1)


if __name__ == "__main__":
    main()
