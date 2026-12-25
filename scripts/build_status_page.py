#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render intelligence/status/ from the fetched status data.

    python scripts/build_status_page.py

Everything on this page has to survive the question "how do you know?".
--------------------------------------------------------------------
So three rules run through it:

1. Every figure names its source and when that source was read. A status page
   that looks live but is six hours stale is worse than one that admits its
   age, because a reader will act on it.

2. "Could not check" is never rendered as "operational". An unreachable feed
   and a healthy cloud both produce an empty incident list, and collapsing
   them turns a monitoring failure into false reassurance.

3. A statistic states its sample size. The acknowledgement median currently
   rests on six incidents; presenting "209 minutes" without "from 6" would
   dress an anecdote up as a measurement.
"""
import datetime
import datetime as _dt
import html
import io
import json
import os
import re

import region_map  # noqa: E402

from feedback_star import star_html  # noqa: E402
from back_to_top import TOP_HTML, TOP_JS, SRC_HTML  # noqa: E402

import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "intelligence", "status.json")
HISTORY = os.path.join(ROOT, "intelligence", "status-history.json")
RUNS = os.path.join(ROOT, "intelligence", "status-runs.json")
OUT_DIR = os.path.join(ROOT, "intelligence", "status")

e = html.escape
# GitHub is in LABEL but deliberately NOT in ORDER: it is a source the
# Sources table has to name, and not one of the three clouds the page
# compares. Leaving it out of LABEL made the Sources table raise
# KeyError and took the whole build down.
LABEL = {"aws": "AWS", "azure": "Azure", "gcp": "Google Cloud",
         "github": "GitHub"}
ORDER = ["aws", "azure", "gcp"]

# The human-readable status page for each cloud, which is NOT the endpoint the
# data is read from. Making the endpoint itself a link sent readers to raw JSON
# and raw XML -- correct provenance, useless destination. The endpoint stays on
# the page as text because it IS the claim; the link goes somewhere a person
# can read.
HUMAN = {
    "aws":   "https://health.aws.amazon.com/health/status",
    "azure": "https://azure.status.microsoft/en-us/status",
    "gcp":   "https://status.cloud.google.com/",
}

# How old the data may be before the page warns readers.
# Two and a half missed hourly runs. This was 60, calibrated for a
# 15-minute cron that turned out never to fire at all -- on an hourly
# schedule 60 minutes is one ordinary interval, so the page would have
# announced itself stale almost permanently. A staleness warning that is
# always on is a warning a reader learns to ignore, which costs more than
# not having one.
STALE_MINUTES = 150


def t(s):
    """Parse a timestamp, always in UTC.

    A bare date -- "2024-03-15", which is what Google's product history gives
    -- parses to a NAIVE datetime, and subtracting one of those from an
    aware one raises. That surfaced the moment 794 date-only incidents
    arrived: the build died, and because the failure came before the summary
    line, a tail of the output still looked like a successful run.

    Everything else here is UTC, so a naive value is assumed to be UTC rather
    than rejected. The alternative -- dropping date-only incidents -- would
    discard the entire Google archive to avoid an assumption that is true of
    every source feeding this page.
    """
    try:
        d = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:                                          # noqa: BLE001
        return None
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def since(dt):
    if not dt:
        return "?"
    secs = (datetime.datetime.now(datetime.timezone.utc) - dt).total_seconds()
    if secs < 90:
        return "just now"
    mins = secs / 60
    if mins < 90:
        return "%d min ago" % mins
    hours = mins / 60
    if hours < 36:
        return "%d hours ago" % hours
    return "%d days ago" % (hours / 24)


def dur(hours):
    """Hours as something a person reads.

    4597 hours is technically correct and unreadable; the AWS Middle East
    incidents have been open since March, and "191 days" is the fact a reader
    can actually use.
    """
    if hours is None:
        return "?"
    if hours < 1:
        return "%d min" % round(hours * 60)
    if hours < 48:
        return "%dh %dm" % (int(hours), round((hours % 1) * 60))
    return "%d days" % round(hours / 24)


def aws_begin(v):
    """AWS gives a unix timestamp; the other two give ISO 8601."""
    try:
        return datetime.datetime.fromtimestamp(int(v), datetime.timezone.utc)
    except Exception:                                          # noqa: BLE001
        return t(v)


def track_record(history):
    """Acknowledgement and resolution timings, Google only, and say why.

    AWS's `date` field IS its first announcement, so the gap between incident
    start and first word is structurally zero -- ranking AWS best precisely
    because it discloses less. Azure's feed carries no start time at all.
    Publishing a three-way comparison from that would be actively misleading,
    so only the cloud that provides the inputs is measured.
    """
    rows = [i for i in history.values() if i.get("cloud") == "gcp"]
    acks, durs = [], []
    for i in rows:
        b, f, end = t(i.get("begin")), t(i.get("first_update")), t(i.get("end"))
        if b and f:
            acks.append((f - b).total_seconds() / 60)
        if b and end:
            durs.append((end - b).total_seconds() / 3600)
    return {
        "n": len(rows),
        "acks": sorted(acks),
        "durs": sorted(durs),
        "ack_median": statistics.median(acks) if acks else None,
        "dur_median": statistics.median(durs) if durs else None,
    }



MONTH_ABBR = ("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split()

WHYUNK = {
    "aws": "Outside the window AWS's service history reaches.",
    "azure": "Outside the window Azure's status history reaches.",
    "gcp": "Outside the window Google's feed still carries.",
}


_INC_KEYS = {}
_INC_DATA = []


def inc_key(inc):
    """A stable index for one incident, so a cell can name it in the DOM.

    Keyed on id() because the same dict object is what mark() stored, and the
    vendors' own ids are ARNs and URLs -- long enough that repeating one on
    every cell of a 90-day strip would add more bytes than the whole payload.
    """
    k = id(inc)
    if k not in _INC_KEYS:
        _INC_KEYS[k] = len(_INC_DATA)
        _INC_DATA.append(inc)
    return _INC_KEYS[k]


def incident_payload():
    """Everything a day dialog shows, for the incidents actually referenced."""
    out = []
    for i in _INC_DATA:
        cloud = i.get("cloud", "")
        url = i.get("url", "")
        # Only offer a link that goes somewhere specific. AWS's dashboard has
        # no per-incident URL, so its incidents all share one address; sending
        # a reader to a generic page dressed as "the incident" is worse than
        # telling them it does not exist.
        generic = url in ("https://health.aws.amazon.com/health/status",
                          "https://azure.status.microsoft/en-us/status")
        # Where the incident has no page of its own, still name the page it
        # was READ from. "No link" reads as "unsourced" on a page whose whole
        # claim is that every line is traceable -- the vendor's status page is
        # not the incident, but it is where this came from, and a reader who
        # wants to check has to be told where to look.
        out.append({
            "g": url if generic else "",
            "c": cloud,
            "t": detag(i.get("title"))[:240],
            "s": (i.get("service") or "")[:120],
            # Every region, not just a singular field two of the three
            # clouds happen to use. See inc_regions().
            "r": ", ".join(inc_regions(i, cloud)),
            "b": str(i.get("begin") or ""),
            "e": str(i.get("end") or ""),
            "u": "" if generic else url,
            "m": (i.get("update") or "")[:700],
            "k": i.get("tracking") or "",
        })
    return json.dumps(out, ensure_ascii=False).replace("</", "<\/")


INDEX_OUT = os.path.join(ROOT, "intelligence", "timeline-index.json")


def inc_regions(i, cloud=None):
    """Every region an incident names, whichever way its vendor names them.

    AWS and Azure publish one region per incident and set `region` /
    `region_code`. Google publishes `regions`, a list, because one incident
    routinely spans several -- and when a reader asks "where did this happen"
    that list is the answer. Reading only the singular field dropped the
    location from every Google incident on the page, on the map, and in the
    archive, while the data sat in the store the whole time.

    The title is the last resort, not the first: a vendor that writes the
    region code into its own headline is doing us a favour, not meeting a
    standard. Google's 8 October storage incident names no region in its
    title and `regions: ["us-central1"]` in its body.
    """
    regs = [x for x in (i.get("regions") or []) if x]
    if regs:
        return regs
    one = i.get("region_code") or i.get("region")
    if one:
        return [one]
    cloud = cloud or i.get("cloud")
    if cloud:
        return region_map.regions_in(cloud, i.get("title") or "")
    return []


def region_payload(history, live):
    """Every region a vendor named, with where it is and what happened there.

    Written into the index so the map and the archive read the same file. A
    region without a published location still appears in the payload with a
    null position -- the map lists those beneath itself rather than dropping
    them, because a map that quietly omits what it cannot draw is claiming a
    completeness it does not have.
    """
    # The same 90 days the strip above the map covers.
    #
    # Counting all recorded history sized a place by how much its vendors
    # publish rather than by how much broke: Google's records reach back
    # furthest, so anywhere Google runs a region grew a bigger light for a
    # disclosure reason. Over 90 days all three publish from live feeds and
    # the counts are comparable, which is the only footing on which putting
    # them on one map is fair. The full history is still carried, and still
    # readable in the archive, where the year filter says how far each
    # vendor's record actually goes.
    cut90 = _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=90)
    seen = {}
    for i in list(history.values()) + [dict(x, cloud=c)
                                       for c, v in live.items() for x in v]:
        cloud = i.get("cloud")
        if cloud not in ORDER:
            continue
        regs = inc_regions(i, cloud)
        b = (aws_begin if cloud == "aws" else t)(i.get("begin"))
        for r in regs:
            rec = seen.setdefault(r, {"r": r, "n": 0, "n90": 0, "by": {},
                                      "by90": {}, "last": "",
                                      "p": region_map.place(r)})
            rec["n"] += 1
            rec["by"][cloud] = rec["by"].get(cloud, 0) + 1
            if b and b >= cut90:
                rec["n90"] += 1
                rec["by90"][cloud] = rec["by90"].get(cloud, 0) + 1
            if b and b.date().isoformat() > rec["last"]:
                rec["last"] = b.date().isoformat()
    return sorted(seen.values(), key=lambda x: -x["n"])


def detag(text):
    """Plain text, for records fetched before ingest cleaned them.

    Decodes entities and removes HTML. The store holds updates written
    before the fetcher stripped tags -- Azure's are full of them -- and the
    page escapes what it renders, so without this the reader is shown the
    vendor's markup as literal characters.
    """
    t = html.unescape(text or "")
    t = re.sub(r"(?i)</(?:p|div|li|tr|h[1-6]|blockquote|section|article)\s*>|<br\s*/?>", " ", t)
    t = re.sub(r"(?i)</?(?:p|div|span|strong|b|i|em|u|a|br|ul|ol|li|h[1-6]|table|tr|td|th|tbody|thead|tfoot|pre|code|blockquote|img|hr|small|sub|sup|font|section|article|header|footer|figure|figcaption)\b[^>]*>", "", t)
    return re.sub(r"\s+", " ", t).strip()


def write_timeline_index(history, live):
    """A trimmed index of every incident held, for the year views.

    The strip on the page covers 90 days. The store holds 904 incidents back
    to 2021, so "what broke in 2026" was answerable from the data and not from
    the page -- the most basic question of the three it tries to answer.

    This is a separate file rather than more markup because the trimmed index
    is about 180 KB against a 108 KB page: embedding it would double the cost
    of a visit for a view most readers never open. Fetched on demand, the way
    the write-up dialogs already fetch theirs.

    Trimmed hard on purpose -- date, cloud, title, link. The full text stays in
    status-history.json for anyone who wants it; a year strip needs only
    enough to draw a cell and name what is under it.
    """
    rows = []
    seen = set()
    for i in list(history.values()) + [dict(x, cloud=c)
                                       for c, v in live.items() for x in v]:
        cloud = i.get("cloud")
        if cloud not in ORDER:
            continue
        b = (aws_begin if cloud == "aws" else t)(i.get("begin"))
        if not b:
            continue
        end = (aws_begin if cloud == "aws" else t)(i.get("end"))
        key = (cloud, i.get("id") or i.get("title", "")[:60])
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "c": cloud,
            "i": i.get("id") or "",
            "b": b.date().isoformat(),
            # An open incident has no end. Null rather than today's date, so a
            # strip drawn tomorrow does not quietly claim it ended yesterday.
            "e": end.date().isoformat() if end else None,
            "t": detag(i.get("title"))[:110],
            # The regions, structurally. Without this the map had nothing to
            # match on but the title text, so an incident whose headline did
            # not happen to contain its own region code was invisible at the
            # place it actually happened.
            "r": inc_regions(i, cloud),
            "u": i.get("url") or "",
        })
    # Flag the ones with a published write-up, and add write-ups that have no
    # incident record at all.
    #
    # These were two separate stores feeding two separate views: the timeline
    # from status-history.json and the archive from postmortems.json. So the
    # timeline showed 210 Google incidents in 2022 and the archive showed
    # none, on the same page, for the same year. Same question, two answers.
    #
    # AWS's older post-event summaries are the reason for the second half:
    # they describe outages from 2011 onwards that its incident feed, which
    # starts in 2025, has no record of. Dropping them to keep one clean key
    # would lose the oldest material on the page.
    pm_path = os.path.join(ROOT, "intelligence", "postmortems.json")
    have = {}
    if os.path.exists(pm_path):
        try:
            for w in (json.load(io.open(pm_path, encoding="utf-8"))
                      .get("postmortems") or []):
                have[(w.get("cloud"), w.get("id"))] = w
        except ValueError:
            have = {}

    for r in rows:
        if (r["c"], r["i"]) in have:
            r["w"] = 1
            have.pop((r["c"], r["i"]), None)

    for (cloud, wid), w in have.items():
        rows.append({
            "c": cloud, "i": wid, "b": w.get("date") or "",
            "e": w.get("date") or None, "t": detag(w.get("title"))[:110],
            "u": w.get("url") or "", "w": 1,
        })

    rows.sort(key=lambda r: r["b"] or "", reverse=True)
    years = sorted({r["b"][:4] for r in rows if r["b"]}, reverse=True)
    payload = {"updated": stamp_now(), "years": years, "incidents": rows,
               "regions": region_payload(history, live)}
    tmp = INDEX_OUT + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    os.replace(tmp, INDEX_OUT)
    return years, len(rows)


def stamp_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(
        timespec="seconds").replace("+00:00", "Z")


def timeline(history, live, hist_meta=None):
    """Ninety days, one cell per day, per cloud.

    The thing a list of cards cannot show. Two AWS regions have been degraded
    since March; as two rows of text that is something a reader scrolls past,
    and as an unbroken red line across the whole strip it is the first thing
    they see.

    A cell is marked only where a vendor published an incident open on that
    day. An unmarked cell means nothing was reported -- NOT that anything was
    verified healthy. That distinction is the entire reason this page does not
    copy Google's green-tick product matrix: those ticks mean Google checked,
    and ours would mean we did not know.
    """
    hist_meta = hist_meta or {}
    today = datetime.datetime.now(datetime.timezone.utc).date()
    days = [today - datetime.timedelta(days=i) for i in range(89, -1, -1)]
    dayset = set(days)
    # Each marked day remembers WHICH incident marked it. A red cell that will
    # not say why is decoration: a reader who spots one immediately wants to
    # know what happened, and a bare date does not answer that.
    bad = {c: {} for c in ORDER}
    # The day each incident began, so a start can be told from a continuation.
    # Keyed by id() because these dicts are not hashable and are never copied
    # between here and the render loop below.
    startday = {}

    # How far back each cloud's record actually reaches.
    #
    # AWS and Azure expose only what is open right now, so nothing that closed
    # before this store's first run exists anywhere -- their horizon is the day
    # the store began. Google publishes resolved incidents, so its first run
    # backfilled to the oldest incident the feed still carries.
    since_d = (t(hist_meta.get("since")) or datetime.datetime.now(
        datetime.timezone.utc)).date()

    # How far back each cloud's record reaches, measured from what is actually
    # held rather than assumed per vendor.
    #
    # This used to hardcode "AWS and Azure start when this log started",
    # because their live feeds carry only open incidents. That was true of the
    # feeds and false of the vendors: AWS publishes resolved events through the
    # history endpoint behind its dashboard, and Azure through the API behind
    # its history page. Both were found later, and the hardcoded assumption
    # would have gone on drawing hatched "not recorded" cells over days that
    # were, by then, perfectly well recorded.
    #
    # So the horizon is now derived: the oldest incident held for a cloud, or
    # the day this log began if that is earlier. Add a new source and the
    # strip extends on its own.
    oldest = {}
    for i in list(history.values()) + [dict(x, cloud=c)
                                       for c, v in live.items() for x in v]:
        c = i.get("cloud")
        if c not in bad:
            continue
        b = (aws_begin if c == "aws" else t)(i.get("begin"))
        if b and (c not in oldest or b.date() < oldest[c]):
            oldest[c] = b.date()
    horizon = {c: min(oldest.get(c, since_d), since_d) for c in ORDER}

    def mark(cloud, begin, end, inc):
        if not begin:
            return
        startday[id(inc)] = begin.date()
        d, last = begin.date(), (end or datetime.datetime.now(datetime.timezone.utc)).date()
        # Clip to the window before walking. The Middle East incidents have
        # been open 190+ days, and counting every one of them produced
        # "193 of 90 days" -- true about the incident, nonsense about the strip.
        d = max(d, days[0])
        while d <= min(last, today):
            bad[cloud].setdefault(d, []).append(inc)
            d += datetime.timedelta(days=1)

    # An incident that is BOTH still open and already stored would otherwise
    # be marked twice -- once from the store, once from the live fetch -- and
    # inc_key() indexes on id(), the Python object, so the two copies are two
    # different objects and the day dialog lists the same outage twice.
    #
    # Reported 2026-10-20: the europe-west2 disruption showed as two GCP
    # incidents, one "ended" and one "still open". Same Google incident id,
    # same vendor URL, two rows -- the stored copy carried a date-only begin
    # from Google's product pages (a day early, and closed), the live copy
    # carried the real timestamp and no end yet.
    #
    # The live copy wins: it is the one being refreshed, and it carries the
    # update text and the real timestamps.
    live_keys = {(c, (i.get("id") or "").strip())
                 for c, rows in live.items() for i in rows
                 if (i.get("id") or "").strip()}

    for i in history.values():
        c = i.get("cloud")
        if (c, (i.get("id") or "").strip()) in live_keys:
            continue
        if c in bad:
            # AWS timestamps are epoch seconds in the history feed too, not
            # just in the live one. Parsing them with the ISO reader returned
            # None, mark() bailed out, and all 31 resolved AWS incidents were
            # silently absent from the strip -- present in the store, counted
            # in the region grid, and invisible on the one chart meant to show
            # when things broke.
            when = aws_begin if c == "aws" else t
            mark(c, when(i.get("begin")), when(i.get("end")), i)
    for c, rows in live.items():
        for i in rows:
            # Stamp the cloud on live incidents. Only history records carry
            # one, so the day dialog rendered "has no address for a single
            # incident" with the vendor's name missing from the front of the
            # sentence -- for the two incidents that are open right now, which
            # are the ones most likely to be read.
            i.setdefault("cloud", c)
            mark(c, aws_begin(i.get("begin")) if c == "aws" else t(i.get("begin")), None, i)

    out = []
    for c in ORDER:
        # A row that is almost entirely unrecorded is not a timeline, it is an
        # empty row with texture on it. Azure's read "0 of 90 - 89 unrecorded"
        # over 89 hatched cells and one green one, which is accurate and tells
        # a reader nothing. Where the record simply has not started yet, the
        # leading gap collapses into one labelled band and only the days that
        # ARE recorded get drawn as days.
        lead = 0
        for d in days:
            if d < horizon[c] and not bad[c].get(d):
                lead += 1
            else:
                break
        collapse = lead >= 14
        cells = ""
        if collapse:
            # Formatted BEFORE the % expression below. Written inline it was
            # double-escaped and strftime received "%%d %%b" literally, so the
            # band read "no record before %d %b".
            hd = horizon[c]
            pretty = "%d %s" % (hd.day, MONTH_ABBR[hd.month - 1])
            cells += ('<span class="tl-gap" style="--n:%d" title="No record '
                      'before %s. %s">no record before %s</span>'
                      % (lead, e(hd.isoformat()), e(WHYUNK[c]), e(pretty)))
        for d in (days[lead:] if collapse else days):
            incs = bad[c].get(d)
            if not incs:
                # Unknown is not clear, and drawing them the same way is the
                # false reassurance this whole page exists to avoid. AWS and
                # Azure publish only incidents that are OPEN RIGHT NOW, so a
                # problem that started and finished before this store began
                # left no trace in any feed and never can. Those days are
                # blanks in the record, not clean bills of health.
                if d < horizon[c]:
                    cells += ('<i class="d unk" title="%s — not recorded. %s"></i>'
                              % (d.isoformat(), e(WHYUNK[c])))
                else:
                    cells += ('<i class="d ok" title="%s — nothing reported '
                              '(not the same as verified healthy)"></i>'
                              % d.isoformat())
                continue
            titles = " | ".join(dict.fromkeys(
                (x.get("title") or "").strip()[:90] for x in incs if x.get("title")))
            more = "" if len(incs) == 1 else "  (%d open)" % len(incs)
            # An anchor, not a div: the cell links to the vendor's own page for
            # that incident, so "what was this?" is one tap rather than a hunt
            # through the card list below.
            # A day an incident BEGAN is a different fact from a day one
            # merely continued. AWS has two incidents open since 1 March, so
            # every cell in its strip was solid red -- ninety days that look
            # like ninety events and are two. Continuation days are drawn
            # faintly so the starts stand out as the things that happened.
            started = any(startday.get(id(x)) == d for x in incs)
            kind = "bad" if started else "bad cont"
            # NOT `lead`: that name already holds the count of leading
            # unrecorded days in this row, and assigning a string to it
            # here made `90 - lead` a TypeError. It only surfaced when
            # Azure gained its first marked cell -- the collapse path is
            # the only place the count is read, and Azure was the only
            # row that collapses.
            pre = "" if started else "ongoing — "
            # A BUTTON that opens the day, not a link straight out.
            #
            # A cell can cover several incidents at once, and a link can only
            # go to one of them -- so it opens a panel listing each, with the
            # vendor's own text and a link per incident. All three publish a
            # per-incident address: Google in its feed, Azure as aka.ms/AzPIR,
            # and AWS via ?eventID=<arn> on its dashboard.
            ids = ",".join(str(inc_key(x)) for x in incs)
            cells += ('<button class="d %s" data-day="%s" data-inc="%s" '
                      'type="button" title="%s%s&#10;%s%s"></button>'
                      % (kind, d.isoformat(), e(ids), d.isoformat(), more,
                         pre, e(titles)))
        n = len(set(bad[c]) & dayset)
        starts = sum(1 for d in days
                     if any(startday.get(id(x)) == d for x in bad[c].get(d, [])))
        unknown = sum(1 for d in days if d < horizon[c] and not bad[c].get(d))
        if collapse:
            # "0 of 90" leads with a zero that reads as ninety verified-clear
            # days. Say how much record there actually is instead.
            rec = 90 - lead
            label = "%d day%s of record" % (rec, "" if rec == 1 else "s")
            if n:
                label = "%d of %d recorded day(s)" % (n, rec)
        else:
            label = "%d of 90" % n
            if unknown:
                label += " · %d unrecorded" % unknown
        out.append('<div class="tl-row"><div class="tl-n">%s</div>'
                   '<div class="tl-cells">%s</div>'
                   '<div class="tl-s" title="%d incident(s) began in this '
                   'window">%s</div></div>'
                   % (e(LABEL[c]), cells, starts, e(label)))

    # The index still gets written -- the archive below uses it -- but the
    # strip stays at 90 days.
    #
    # Year chips here were the wrong answer to the right question. This
    # section asks whether anything is broken now; nobody arrives at it
    # wanting a 2022 calendar, and offering one made the page look like it
    # could not decide what it was for. The history belongs in the archive,
    # which is built for browsing.
    write_timeline_index(history, live)

    key = ('<div class="tl-key">'
           '<span><i class="d bad"></i>incident began</span>'
           '<span><i class="d bad cont"></i>still open</span>'
           '<span><i class="d ok"></i>nothing reported</span>'
           '<span><i class="d unk"></i>not recorded</span>'
           '<span class="tl-tz">days are UTC</span></div>')
    reach = ", ".join("%s to %s" % (LABEL[c], horizon[c].isoformat())
                       for c in ORDER)
    note = ('<p class="note-sm">Days here are counted in <b>UTC</b>, while the '
            'vendors’ own dashboards show your local time — so an '
            'incident late in your evening can sit on the next day here than '
            'on theirs. Open a cell and it prints both. '
            'A grey cell is a gap in the record, not a good day — it '
            'means the vendor’s own history does not reach that far back, '
            'not that nothing happened. Each record reaches to: %s.</p>'
            % (e(reach)))
    return ('<div class="tl">%s</div>%s%s'
            '<script type="application/json" id="tl-data">%s</script>'
            % ("".join(out), key, note, incident_payload()))


def blast(inc, cloud):
    """How far an incident reaches, from what the vendor published.

    A single zone degrading and three regions degrading read identically in a
    list of cards, and they are not remotely the same problem. Google names
    zones as region-plus-letter, so the suffix distinguishes the two.
    """
    if cloud == "gcp":
        regs = inc.get("regions") or []
        zones = [r for r in regs if re.search(r"-[a-f]$", r)]
        if len(regs) > 1:
            return ("multi-region", "%d regions" % len(regs), 3)
        if zones:
            return ("zonal", zones[0], 1)
        if regs:
            return ("regional", regs[0], 2)
        return ("not stated", "the vendor did not say", 0)
    reg = inc.get("region") or ""
    return ("regional", reg, 2) if reg else ("not stated", "the vendor did not say", 0)


def region_label(i):
    """"UAE (me-central-1)" -- the place name and the code that goes with it."""
    name, code = i.get("region", ""), i.get("region_code", "")
    if name and code and code.lower() != name.lower():
        return "%s <span class=\"rc\">%s</span>" % (e(name), e(code))
    return e(code or name)


SHORT = {"aws": "AWS", "azure": "Azure", "gcp": "Google"}

DISCLOSURE = [
    ("Incident start",      {"aws": 0,   "azure": 0,   "gcp": 1}),
    ("First-update time",   {"aws": 0,   "azure": 0,   "gcp": 1}),
    ("Timestamped updates", {"aws": 1,   "azure": 0,   "gcp": 1}),
    ("Affected services",   {"aws": 0.5, "azure": 0.5, "gcp": 1}),
    ("Affected regions",    {"aws": 1,   "azure": 0.5, "gcp": 1}),
    ("Severity",            {"aws": 0,   "azure": 0,   "gcp": 1}),
]


def disclosure():
    """The same six facts, drawn two ways, because one layout cannot do both.

    The wide layout is cloud-major: a row per cloud, six bars across. That only
    works while the column headers are visible, and on a phone six labels will
    not fit above 6 bars in a 360px column. They used to be display:none there,
    which left six unlabelled bars and a score -- a reader could see that Azure
    scored 1.0 and had no way to learn what it scored 1.0 AT. That is
    decoration, and worse than omitting the chart, because it looks like
    information.

    So narrow screens get a criterion-major list instead: one row per fact,
    named in full, with three labelled chips. Taller, but every mark says what
    it means. Both are generated; CSS picks one.

    A key is now shown in both. Three fill states that nothing explained was
    the same failure in miniature.
    """
    key = ('<div class="dv-key">'
           '<span><i class="f full"></i>published as a field</span>'
           '<span><i class="f part"></i>in prose, not a field</span>'
           '<span><i class="f none"></i>absent</span></div>')

    def cls(v):
        return "full" if v == 1 else ("part" if v else "none")

    # Wide: a row per cloud.
    head = "".join("<span>%s</span>" % e(f) for f, _ in DISCLOSURE)
    rows = ""
    for c in ORDER:
        vals = [d[c] for _, d in DISCLOSURE]
        bars = "".join('<i class="f %s" title="%s"></i>' % (cls(v), e(f))
                       for (f, _), v in zip(DISCLOSURE, vals))
        rows += ('<div class="dv-row"><div class="dv-n">%s</div>'
                 '<div class="dv-bars">%s</div><div class="dv-s">%.1f / 6</div></div>'
                 % (e(LABEL[c]), bars, sum(vals)))
    wide = ('<div class="dv-w"><div class="dv-head">%s</div>%s</div>' % (head, rows))

    # Narrow: a row per criterion, every one named.
    mrows = ""
    for field, d in DISCLOSURE:
        chips = "".join('<span class="dv-c"><i class="f %s"></i>%s</span>'
                        % (cls(d[c]), e(SHORT[c])) for c in ORDER)
        mrows += ('<div class="dv-mrow"><div class="dv-mn">%s</div>'
                  '<div class="dv-cs">%s</div></div>' % (e(field), chips))
    totals = " · ".join("%s %.1f/6" % (SHORT[c], sum(d[c] for _, d in DISCLOSURE))
                        for c in ORDER)
    narrow = ('<div class="dv-m">%s<p class="dv-tot">%s</p></div>'
              % (mrows, e(totals)))

    return '<div class="dv">%s%s%s</div>' % (wide, narrow, key)



POSTMORTEMS = os.path.join(ROOT, "intelligence", "postmortems.json")

VENDOR_OF = {"aws": "AWS", "azure": "Microsoft", "gcp": "Google"}


HOOK_ORDER = ("root cause", "preliminary root cause", "what went wrong and why",
              "what happened", "summary")

# Openers that say nothing about the incident: apologies, survey links, and the
# standing caveat every Google preliminary report carries. A hook is meant to
# be the one line worth stopping for, so a card that opens "We sincerely
# apologize" is a wasted slot.
HOOK_SKIP = ("sincerely apolog", "we apolog", "survey", "rate this pir",
             "please note", "subject to change", "if you have experienced",
             "we wanted to provide")


def first_sentence(t):
    t = re.sub(r"\s+", " ", (t or "").strip())
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", t)
    for p in parts:
        p = p.strip()
        if len(p) < 60 or len(p) > 320:
            continue
        if any(k in p.lower() for k in HOOK_SKIP):
            continue
        return p
    return ""


def hooks():
    """One quoted line per write-up, for the "did you know" card.

    The line is the vendor's own first sentence from whichever section they
    labelled as the cause -- never a sentence assembled here, and never a
    paraphrase. Picking WHICH sentence is the only editorial act, and it is
    made mechanical on purpose: the first sentence of the first section that
    matches HOOK_ORDER, skipping openers that carry no information.

    AWS is largely absent from this rotation and that is the honest outcome:
    it publishes essays with no labelled cause section, so there is nothing to
    take a first sentence FROM without me deciding which sentence of a
    four-thousand-word narrative is the interesting one. That decision is
    exactly where a quote stops being the vendor's and starts being mine.
    """
    if not os.path.exists(POSTMORTEMS):
        return []
    try:
        rows = (json.load(io.open(POSTMORTEMS, encoding="utf-8"))
                .get("postmortems") or [])
    except ValueError:
        return []
    out = []
    for r in rows:
        secs = r.get("sections") or []
        chosen, head = "", ""
        for want in HOOK_ORDER:
            for s in secs:
                if s.get("heading", "").strip().lower() == want:
                    line = first_sentence(s.get("text"))
                    if line:
                        chosen, head = line, s["heading"]
                        break
            if chosen:
                break
        if not chosen:
            continue
        out.append({
            "q": chosen, "sec": head, "cloud": r.get("cloud", ""),
            "date": r.get("date", ""), "title": r.get("title", ""),
            "id": "%s:%s" % (r.get("cloud", ""), r.get("id", "")),
            "url": r.get("url", ""),
        })
    return out




def cadence():
    """The refresh rate this page ACHIEVED, measured, not the one intended.

    The page spent a day claiming "refreshed every 15 minutes" while the
    scheduled job had never run at all -- the cron was silently dropped and
    nothing said so. A freshness claim a reader cannot check is just a nicer
    way of saying trust me.

    So this counts actual runs from the log every refresh writes. If the
    scheduler dies again the number drops on its own, in public, without
    anyone having to notice.
    """
    if not os.path.exists(RUNS):
        return ""
    try:
        runs = (json.load(io.open(RUNS, encoding="utf-8")) or {}).get("runs") or []
    except ValueError:
        return ""
    if not runs:
        return ""
    now = datetime.datetime.now(datetime.timezone.utc)
    day = [r for r in runs if (t(r.get("at")) or now) > now - datetime.timedelta(hours=24)]
    week = [r for r in runs if (t(r.get("at")) or now) > now - datetime.timedelta(days=7)]
    failed = sum(1 for r in day if r.get("failed"))

    # Below about 18 in 24 hours the hourly schedule is missing runs, which is
    # exactly the failure that went unnoticed before. Say so rather than
    # printing a number and leaving the reader to judge it.
    verdict = ("on schedule" if len(day) >= 18 else
               "fewer than the hourly schedule intends")
    bits = ("<b>%d</b> refresh%s in the last 24 hours (%s), "
            "<b>%d</b> in the last 7 days."
            % (len(day), "" if len(day) == 1 else "es", e(verdict), len(week)))
    if failed:
        bits += (" %d run%s had a source that did not answer; those keep the "
                 "previous data rather than showing a blank."
                 % (failed, "" if failed == 1 else "s"))
    # Link the COMMIT HISTORY, not the raw log.
    #
    # This pointed at /intelligence/status-runs.json, which is the evidence but
    # not in a form that evidences anything to a reader: clicking it produces a
    # wall of JSON, and "here is my machine-readable file" is developer
    # furniture on a page written for people. The commit list shows the same
    # runs as dated entries, each with what changed, on a host the reader
    # already trusts more than this page.
    last = t(runs[-1].get("at"))
    when = (" Most recent: %s UTC." % last.strftime("%d %b, %H:%M")) if last else ""
    return ('<p class="note-sm">Counted, not claimed: %s%s '
            'Every refresh is a commit, so the record is '
            '<a href="https://github.com/katta698/katta698.github.io/'
            'commits/main/intelligence/status.json" target="_blank" '
            'rel="noopener">public and dated</a>.</p>' % (bits, when))


def postmortems(cssv="1"):
    """The archive: every past incident held, browsable by year and cloud.

    This used to render only the 73 vendor write-ups, from a different store
    than the timeline above it -- so the strip reported 210 Google incidents in
    2022 while the archive below reported none. One page, one year, two
    answers, because one view was built from postmortems.json and the other
    from status-history.json.

    Both now read the same index, so the counts cannot disagree. An entry with
    a published write-up opens the vendor's full text; one without opens what
    is actually known -- title, dates, and a link to the vendor's record. The
    difference is marked rather than hidden, because "AWS wrote 4,000 words
    about this" and "AWS logged a line" are different facts and a reader
    deciding what to open deserves to know which is which.

    Cards are rendered in the browser from the index rather than baked in:
    922 of them is roughly 200 KB of markup, against a page that is currently
    108 KB in total.
    """
    idx_path = os.path.join(ROOT, "intelligence", "timeline-index.json")
    if not os.path.exists(idx_path):
        return ""
    try:
        idx = json.load(io.open(idx_path, encoding="utf-8"))
    except ValueError:
        return ""
    rows = idx.get("incidents") or []
    if not rows:
        return ""

    by_year, by_cloud = {}, {}
    for r in rows:
        y = (r.get("b") or "")[:4] or "Undated"
        by_year[y] = by_year.get(y, 0) + 1
        by_cloud[r.get("c")] = by_cloud.get(r.get("c"), 0) + 1

    def yr_key(y):
        return (0, 0) if y == "Undated" else (1, int(y))

    years = sorted(by_year, key=yr_key, reverse=True)
    newest = years[0] if years else ""

    chips = ('<button class="pm-yr" data-yr="all" type="button">All years '
             '<span class="pm-yn">%d</span></button>' % len(rows))
    chips += "".join(
        '<button class="pm-yr%s" data-yr="%s" type="button">%s '
        '<span class="pm-yn">%d</span></button>'
        % (" is-on" if y == newest else "", e(y), e(y), by_year[y])
        for y in years)

    cchips = ('<button class="pm-cl is-on" data-cl="all" type="button">All '
              '<span class="pm-yn">%d</span></button>' % len(rows))
    cchips += "".join(
        '<button class="pm-cl %s" data-cl="%s" type="button">%s '
        '<span class="pm-yn">%d</span></button>'
        % (c, c, e(LABEL[c]), by_cloud.get(c, 0))
        for c in ORDER if by_cloud.get(c))

    wrote = sum(1 for r in rows if r.get("w"))
    span = {}
    for r in rows:
        if not r.get("b"):
            continue
        c = r.get("c")
        lo, hi = span.get(c, (r["b"], r["b"]))
        span[c] = (min(lo, r["b"]), max(hi, r["b"]))
    reach_txt = "; ".join("%s back to %s" % (LABEL[c], span[c][0][:4])
                          for c in ORDER if c in span)
    # The sentence about Undated only appears while there is an Undated
    # bucket. Four AWS summaries used to state a month and a day with no year
    # anywhere in the text; they were dated from the vendor's own index, and
    # the paragraph went on explaining them -- "and 0 AWS summaries state a
    # month and day with no year ... so they sit under Undated" -- describing a
    # bucket with nothing in it, on the live page, to every reader.
    #
    # The count was right the whole time. It was the prose around it that had
    # not noticed, which is the sort of thing a count check cannot catch: every
    # number in this paragraph verifies, and the paragraph was still wrong.
    undated = sum(1 for r in rows if not r.get("b"))
    undated_txt = (
        ' A missing year means nothing was published for it — and %d AWS '
        'summar%s state a month and day with no year anywhere in the text, so '
        'they sit under Undated rather than being guessed into one.'
        % (undated, "y" if undated == 1 else "ies")) if undated else (
        ' A missing year means nothing was published for it.')

    note = ('<p class="note-sm">%d outage%s recorded across the three clouds, '
            'the same set the timeline above is drawn from. %d of them have a '
            'full incident report from the vendor; the rest carry what the '
            'vendor recorded — what it was, when, and a link to their page '
            'for it. Nothing is left out for being minor. How far back each '
            'goes is their choice, not a filter here: %s.%s</p>'
            % (len(rows), "" if len(rows) == 1 else "s", wrote, e(reach_txt),
               undated_txt))

    dialog = ('<dialog id="pm-dialog" aria-labelledby="pm-title">'
              '<button class="pm-x" data-pm-close aria-label="Close">×</button>'
              '<div class="pm-body"></div></dialog>')

    return ('<div class="pm-yrs">%s</div>'
            '<div class="pm-yrs pm-cls" id="pm-clouds">%s</div>'
            '<div class="pm" id="pm-list"></div>'
            '<p class="pm-none note-sm" hidden></p>%s%s'
            '<script src="/intelligence/status/pm.js?v=%s" defer></script>'
            % (chips, cchips, note, dialog, e(cssv)))


def resolved_at(i):
    """When the vendor closed this incident, or None if it is still open.

    Reported from the live page: a card titled "[RESOLVED] Increased Error
    Rates" carrying an ONGOING badge and an "open for" counter that had
    reached 12h 43m and was still climbing. Both were wrong in the same way
    -- nothing here ever asked whether an incident had ended.

    AWS keeps a resolved event on its dashboard for a while after it closes
    and marks it by prefixing the summary with [RESOLVED]; that prefix is
    the only signal its live feed carries. Azure and Google publish an end
    timestamp instead. So both are read, and an explicit end wins, because
    it is a time rather than an inference.
    """
    end = (i.get("end") or "").strip()
    if end:
        got = t(end) or aws_begin(end)
        if got:
            return got
    last = (i.get("last_update") or "").strip()
    title = (i.get("title") or "").lstrip()
    if title.upper().startswith("[RESOLVED]"):
        # last_update is written by the fetcher; records stored before it
        # existed have only the title, and a resolved incident with no known
        # end is still resolved.
        return (t(last) or aws_begin(last)) if last else True
    return None


def is_open(i):
    return resolved_at(i) is None


def cloud_card(cloud, incidents, source):
    if not source.get("ok"):
        state, cls, note = "Could not check", "err", e(source.get("error", "")[:60])
    elif [i for i in incidents if is_open(i)]:
        live = [i for i in incidents if is_open(i)]
        n = len(live)
        state, cls = "%d incident%s" % (n, "" if n == 1 else "s"), "bad"
        done = len(incidents) - n
        note = ("as reported by the vendor" if not done else
                "as reported by the vendor &middot; %d resolved" % done)
    elif incidents:
        # Everything the vendor still lists has been closed. That is not the
        # same as "no incidents" -- the reader can see the cards -- and it is
        # certainly not a red light.
        n = len(incidents)
        state, cls = "%d resolved" % n, "ok"
        note = "closed by the vendor, still listed"
    else:
        state, cls, note = "No active incidents", "ok", "vendor reports none"
    # Which vendor is carried by the card's left edge, the same way the
    # post-mortem cards already do it. The dot stays a health light: on this
    # page a small round dot had come to mean "which vendor" in the filter
    # chips and "how healthy" here, two meanings for one shape a few hundred
    # pixels apart.
    # The chevron rides with the verdict, not at the card's right edge.
    #
    # It was pinned right, which is the conventional place and was wrong here:
    # the feedback star is a fixed-position button at the right of the viewport
    # and it landed exactly on top of the chevron on a phone. The only signal
    # that the card could be opened was invisible on the device the question
    # came from. Beside the text it cannot be covered by anything, and it sits
    # where the reader is already looking.
    def inner_for(go):
        return ('<div class="sc-n">%s</div>'
                '<div class="sc-v"><span class="pill %s"></span>'
                '<span class="sc-vt">%s</span>%s</div>'
                '<div class="sc-s">%s</div>'
                '<div class="sc-t">read %s</div>'
                % (e(LABEL[cloud]), cls, e(state), go, note,
                   e(since(t(source.get("fetched"))))))

    # A card opens its incidents only when it HAS incidents.
    #
    # "No active incidents" is the whole answer -- there is nothing behind it
    # to show. Making all three tappable for consistency would mean a reader
    # taps a healthy cloud, gets an empty panel, and learns that the cards lie
    # about being tappable. One dead tap is enough to stop anyone trying the
    # live one.
    if not incidents:
        return '<div class="scard %s">%s</div>' % (e(cloud), inner_for(""))

    # An anchor, not a button, and the href is real.
    #
    # The incidents are still in the page, in a section with this id; the
    # script below hides those sections and intercepts the click to open them
    # in a dialog instead. With JavaScript off, nothing is intercepted and
    # nothing is hidden, so the link jumps to the incidents exactly as the page
    # behaved before. A <button> would have been dead in that case, and the
    # detail unreachable -- which is a worse page than the one being replaced.
    # data-cloud-inc, NOT data-inc.
    #
    # data-inc was already taken: the 90-day timeline puts it on every day
    # cell, holding a comma-separated list of incident indexes, and pm.js has a
    # document-level handler for [data-inc]. Naming the card's attribute the
    # same made one tap open two dialogs -- mine, and the timeline's on top of
    # it, reading "Nothing began on this day", because "aws".split(',') mapped
    # through Number gives [NaN] and matches no incident. Both handlers were
    # behaving correctly; the attribute was the bug.
    go = '<span class="sc-go" aria-hidden="true">&rsaquo;</span>'
    return ('<a class="scard tap %s" href="#inc-%s" data-cloud-inc="%s"'
            ' aria-haspopup="dialog">%s</a>'
            % (e(cloud), e(cloud), e(cloud), inner_for(go)))


def incident_card(cloud, i):
    rows = []
    if cloud == "aws":
        b = aws_begin(i.get("begin"))
        rows += [("Service", e(i.get("service", ""))),
                 # Both names: AWS publishes the place ("UAE") but a reader
                 # matches infrastructure on the code, and the region grid is
                 # keyed on the code. Showing one without the other leaves the
                 # card and the grid looking like they describe different
                 # places.
                 ("Region", region_label(i))]
        if b:
            closed = resolved_at(i)
            stop = closed if isinstance(closed, datetime.datetime) else                 (None if closed else datetime.datetime.now(datetime.timezone.utc))
            rows += [("Announced", b.strftime("%d %b %Y %H:%M") + " UTC")]
            if stop:
                rows.append((("Open for" if not closed else "Lasted"),
                             dur((stop - b).total_seconds() / 3600)))
            else:
                # Resolved, but the vendor never said when. A counter that
                # keeps climbing would be the wrong answer stated precisely.
                rows.append(("Status", "Resolved &middot; end time not published"))
    else:
        if i.get("products"):
            rows.append(("Products", '<div class="tags">%s</div>'
                         % "".join('<span class="tag">%s</span>' % e(p)
                                   for p in i["products"])))
        if i.get("regions"):
            rows.append(("Regions", '<div class="tags">%s</div>'
                         % "".join('<span class="tag">%s</span>' % e(r)
                                   for r in i["regions"])))
        if i.get("impact"):
            rows.append(("Impact", e(i["impact"].replace("_", " ").title())))
        b = t(i.get("begin"))
        if b:
            closed = resolved_at(i)
            stop = closed if isinstance(closed, datetime.datetime) else                 (None if closed else datetime.datetime.now(datetime.timezone.utc))
            rows += [("Started", b.strftime("%d %b %Y %H:%M") + " UTC")]
            if stop:
                rows.append((("Open for" if not closed else "Lasted"),
                             dur((stop - b).total_seconds() / 3600)))
            else:
                # Resolved, but the vendor never said when. A counter that
                # keeps climbing would be the wrong answer stated precisely.
                rows.append(("Status", "Resolved &middot; end time not published"))

    kind, where, level = blast(i, cloud)
    if level:
        rows.append(("Reach", '<span class="br-bars">%s</span>'
                     '<span class="br-w">%s &middot; %s</span>'
                     % ("".join('<i class="%s"></i>' % ("b on" if n < level else "b")
                                for n in range(3)), e(kind), e(where))))

    chips = '<span class="chip %s">%s</span>' % (cloud, e(LABEL[cloud]))
    if i.get("severity"):
        chips += '<span class="chip sev">%s</span>' % e(i["severity"])
    done = resolved_at(i)
    chips += ('<span class="chip done">Resolved</span>' if done
              else '<span class="chip sev">Ongoing</span>')

    meta = "".join('<div class="k">%s</div><div>%s</div>' % (k, v) for k, v in rows)
    upd = ('<div class="upd"><span class="lab">Latest update, in the vendor’s '
           'words</span>%s</div>' % e(detag(i["update"]))) if i.get("update") else ""
    return ('<article class="inc"><div class="top">%s</div>'
            '<h3 class="ttl">%s</h3><div class="meta">%s</div>%s'
            '<div class="foot"><span>%d update%s published by the vendor</span>'
            '<a href="%s" target="_blank" rel="noopener">Vendor status page &rarr;</a>'
            '</div></article>'
            % (chips, e(detag(i.get("title", ""))), meta, upd,
               i.get("updates", 0), "" if i.get("updates") == 1 else "s",
               e(i.get("url", "#"))))


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#1D2322"/>
<title>Cloud status &mdash; AWS, Azure and Google Cloud | Jayanth Katta</title>
<meta name="description" content="Live incident status for AWS, Azure and Google Cloud, read from each vendor&rsquo;s own status feed, with the time each source was last checked."/>
<link rel="canonical" href="https://jayanthkatta.com/intelligence/status/"/>
<meta property="og:type" content="website"/>
<meta property="og:title" content="Cloud status &mdash; AWS, Azure and Google Cloud"/>
<meta property="og:description" content="Live incidents across AWS, Azure and Google Cloud, read from each vendor&rsquo;s own status feed. Nothing summarised, nothing inferred."/>
<meta property="og:url" content="https://jayanthkatta.com/intelligence/status/"/>
<meta property="og:image" content="https://jayanthkatta.com/blog/assets/intelligence-card.png"/>
<meta name="twitter:card" content="summary_large_image"/>
<!-- Feed readers and browser extensions look for these, so a reader can
     subscribe without giving anyone an email address and without me keeping a
     list of anyone. Per-cloud as well as all three: somebody who only runs on
     AWS should not be woken by a Google incident. -->
<link rel="alternate" type="application/atom+xml" title="Cloud incidents &mdash; all three clouds" href="/intelligence/status/feed.xml"/>
<link rel="alternate" type="application/atom+xml" title="Cloud incidents &mdash; AWS" href="/intelligence/status/feed-aws.xml"/>
<link rel="alternate" type="application/atom+xml" title="Cloud incidents &mdash; Azure" href="/intelligence/status/feed-azure.xml"/>
<link rel="alternate" type="application/atom+xml" title="Cloud incidents &mdash; Google Cloud" href="/intelligence/status/feed-gcp.xml"/>
<link rel="icon" href="/brand-mark-96.png" type="image/png">
<link rel="apple-touch-icon" href="/blog/assets/icons/apple-touch-icon.png"/>
<!-- The same request the other Intelligence pages make. This asked for DM
     Sans at 400 and 600 only, and the navigation links are set at 500 --
     so the browser synthesised the weight it had not been given and every
     word in the bar came out 2px narrower than the same word on the same
     bar on every other page. Nothing looked wrong on this page alone; the
     five links simply never lined up with the other four. -->
<link rel="preload" as="font" type="font/woff2" crossorigin href="/blog/assets/fonts/dm-sans-latin.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin href="/blog/assets/fonts/playfair-latin.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin href="/blog/assets/fonts/dm-mono-400-latin.woff2">
<link rel="stylesheet" href="/blog/assets/fonts.css">
<link rel="stylesheet" href="/intelligence/status/status.css?v=__CSSV__">
<script>
/* Byte-identical to the setter in index.html, now.html and the other
   intelligence pages. It runs before first paint deliberately: setting the
   palette after the stylesheet has applied produces a visible flash of the
   default ground colour on every load. */
(function(){var D=["sun","mon","tue","wed","thu","fri","sat"],p;
try{p=new URLSearchParams(location.search).get("palette")||localStorage.getItem("paletteDay");}catch(e){p=null;}
if(D.indexOf(p)===-1)p=D[new Date().getDay()];
document.documentElement.setAttribute("data-palette",p);})();
</script>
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
<script src="/blog/assets/occasion-banner.js?v=__JSV__" data-occasion-banner></script>
<link rel="preload" as="font" type="font/woff2" crossorigin
      href="/blog/assets/fonts/dm-sans-latin.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin
      href="/blog/assets/fonts/playfair-latin.woff2">
<link rel="stylesheet" data-site-footer-style href="/blog/assets/site-footer.css?v=__JSV__">
</head><body>
<nav>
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
    <li><a href="/intelligence/whats-new/">What&rsquo;s new</a></li>
    <li><a href="/intelligence/status/" class="active" aria-current="page">Live status</a></li>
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
    <li class="nav-ctl"><button class="theme-toggle" onclick="toggleTheme()" id="theme-btn" type="button">
      <span id="theme-icon">&#9681;</span><span id="theme-label">Light</span>
    </button></li>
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
    <p class="eyebrow"><span class="dot"></span>Cloud status</p>
    <h1>Is anything broken right now?</h1>
    <p class="sub">Live incidents across AWS, Azure and Google Cloud, read from each
       vendor&rsquo;s own status feed. Nothing here is summarised or inferred &mdash;
       the wording is theirs.</p>
    <p class="fresh__STALE__">Last checked __AGE__ &middot; refresh is scheduled hourly and can run late, so this timestamp is the one to trust__WARN__</p>
  </div>
</header>
<div class="wrap">
  __CARDS__
  __GHSTRIP__
  <dialog id="inc-dialog" aria-labelledby="inc-title">
    <button class="pm-x" data-inc-close aria-label="Close">&times;</button>
    <div class="pm-body" id="inc-body"></div>
  </dialog>
  <script>
  /* Open a cloud's incidents in a panel instead of listing them down the page.
     Inline on purpose: it is forty lines, it belongs to markup this file
     writes, and putting it in pm.js would tie it to that file's cache token --
     which is derived from the STYLESHEET hash, so a change here could ship
     behind a copy a returning reader already has. This page rebuilds hourly,
     so inline is always the current version. */
  (function () {
    var dlg = document.getElementById('inc-dialog');
    var body = document.getElementById('inc-body');
    if (!dlg || !body) return;
    var lastFocus = null;

    function open(cloud, label) {
      var src = document.getElementById('inc-' + cloud);
      if (!src) return false;
      lastFocus = document.activeElement;
      /* Count what is still open. The heading said "3 ongoing incidents"
         over a list whose first card was badged RESOLVED -- the same fault
         as the badge itself, one level up. */
      var all = src.querySelectorAll('.inc').length;
      var shut = src.querySelectorAll('.chip.done').length;
      var n = all - shut;
      var head = n ? (n + ' ongoing incident' + (n === 1 ? '' : 's')) : 'all clear';
      if (shut) head += (n ? ' · ' : ' · ') + shut + ' resolved';
      body.innerHTML = '<h3 id="inc-title">' + label + ' · ' + head + '</h3>';
      /* A copy, not a move: the originals stay in the document so the page is
         still whole for a reader without JavaScript, for find-in-page, and for
         anything that reads the markup rather than running it. */
      var copy = src.cloneNode(true);
      while (copy.firstChild) body.appendChild(copy.firstChild);
      body.scrollTop = 0;
      if (typeof dlg.showModal === 'function') dlg.showModal();
      else dlg.setAttribute('open', '');
      return true;
    }

    function close() {
      if (typeof dlg.close === 'function' && dlg.open) dlg.close();
      else dlg.removeAttribute('open');
      if (lastFocus && lastFocus.focus) lastFocus.focus();
    }

    document.addEventListener('click', function (ev) {
      var card = ev.target.closest ? ev.target.closest('[data-cloud-inc]') : null;
      if (card) {
        var label = (card.querySelector('.sc-n') || {}).textContent || '';
        /* Only swallow the click if the panel actually opened. If the section
           is missing the href still works and the reader lands on the
           incidents, rather than tapping a card that does nothing. */
        if (open(card.getAttribute('data-cloud-inc'), label)) ev.preventDefault();
        return;
      }
      if (ev.target.hasAttribute && ev.target.hasAttribute('data-inc-close')) close();
      if (ev.target === dlg) close();
    });
    dlg.addEventListener('cancel', function () { close(); });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && dlg.open) close();
    });
  })();
  </script>
  <!-- Directly under the verdict, because this is the moment a reader has just
       learned whether anything is broken and is most likely to want telling
       next time. It sat at the foot of the page before -- 99% of the way down,
       below the map, the timeline and the sources -- where essentially nobody
       reached it. -->
  <p class="om-sub-line">Rather than checking: these are
     <a href="/feed-reader.html?feed=/intelligence/status/feed.xml">feeds</a>. Put one in a feed reader
     or in Slack and you will hear once when a cloud breaks and once when it
     clears. No sign-up and no email address &mdash; you are not on a list,
     because there is no list.</p>
  <p class="om-feeds">
    <a href="/feed-reader.html?feed=/intelligence/status/feed.xml">All three clouds</a>
    <a href="/feed-reader.html?feed=/intelligence/status/feed-aws.xml">AWS only</a>
    <a href="/feed-reader.html?feed=/intelligence/status/feed-azure.xml">Azure only</a>
    <a href="/feed-reader.html?feed=/intelligence/status/feed-gcp.xml">Google Cloud only</a>
  </p>
  __BODY__
  <h2>Last 90 days</h2>
  <p class="sub">One cell per day. A cell is marked only where a vendor published an
     incident that was open on that day &mdash; an unmarked cell means nothing was
     reported, not that anything was verified healthy.</p>
  __TIMELINE__

  <h2>Where the clouds are, and where they break</h2>
  <div class="pm-cls om-cls" id="om-clouds">
    <button class="pm-cl is-on" data-cl="all" type="button">All clouds</button>
    <button class="pm-cl aws" data-cl="aws" type="button">AWS</button>
    <button class="pm-cl azure" data-cl="azure" type="button">Azure</button>
    <button class="pm-cl gcp" data-cl="gcp" type="button">Google Cloud</button>
  </div>
  <!-- Find one place among 159.
       The cloud pills answer "show me only Azure"; this answers "where is
       Mumbai", which is the question somebody actually arrives with when they
       run something in a particular region. It matches the region code and
       the place name, because a reader knows one or the other and rarely
       both. Non-matches are dimmed rather than removed: a map that empties as
       you type stops being a map, and keeping the others faintly visible
       shows WHERE the match sits in the world, which is the only reason to
       use a map instead of a list. -->
  <div class="om-find">
    <label class="om-find-label" for="om-q">Find a region</label>
    <!-- The suggestion list is built here rather than handed to the browser.
         It was a native <datalist>, on the reasoning that the browser's own
         control is the one a phone keyboard and a screen reader already
         understand. That reasoning only holds where the browser draws it.

         Chrome on Android drew a popup that covered the site header. Safari on
         iPad drew nothing at all -- all 248 suggestions present in the markup,
         no way to see one. Same page, same data, two different failures, and
         neither fixable from here, because a native control is not ours to
         position or style.

         So it is ours now: same on every browser, placed under the field, and
         it cannot paint over the nav. -->
    <div class="om-find-box">
      <input id="om-q" class="om-find-in" type="search" autocomplete="off"
             autocapitalize="off" autocorrect="off" spellcheck="false"
             role="combobox" aria-expanded="false" aria-autocomplete="list"
             aria-controls="om-sug"
             placeholder="Mumbai, eu-west-1, Germany&hellip;"
             aria-describedby="om-found">
      <!-- Our own clear button. type="search" gets a native one in Chrome and
           an unreliable one in Safari, which is the same split that cost the
           suggestions: a control the browser owns is a control that behaves
           differently, or not at all, depending on who is reading. The native
           one is hidden in the stylesheet so there are never two. -->
      <button type="button" id="om-clear" class="om-clear"
              aria-label="Clear the search" hidden>&times;</button>
      <ul id="om-sug" class="om-sug" role="listbox" aria-label="Matching regions" hidden></ul>
    </div>
    <span id="om-found" class="om-find-n" role="status" aria-live="polite"></span>
  </div>
  <div id="outage-map" class="om"></div>
  <!-- Expanded in the page rather than through the Fullscreen API.
       Element.requestFullscreen does not exist for Safari on the iPhone --
       there it is video only -- so the button would work on a desktop and an
       iPad and do nothing at all on a phone, which is the same split that cost
       the region suggestions. A fixed overlay behaves the same everywhere. -->
  <p class="om-tools">
    <button type="button" id="om-expand" class="om-expand"
            aria-expanded="false">Expand the map</button>
  </p>

  <h2>What the vendors do and don&rsquo;t tell you</h2>
  <p class="sub">The three publish very different amounts, and that difference is
     itself worth knowing when you decide how far to trust a status page.</p>
  __DISCLOSURE__

  <div class="note"><strong>Why the timings below are Google&rsquo;s only.</strong>
     Google publishes when an incident <em>began</em> and, separately, when it first
     said something publicly, so the gap between the two is a real number. AWS&rsquo;s
     status data carries no start time distinct from its first announcement, making
     that gap structurally zero; Azure&rsquo;s feed carries no start time at all.
     Ranking all three would put AWS first for disclosing less, so only the cloud
     that supplies the inputs is measured.</div>
  __STATS__
</section>

<section class="sec">
  __GITHUB__

  <h2>Past outages</h2>
  <p class="lede">Every outage the three clouds have recorded, by year and by
  cloud. Open one for what the vendor said about it and a link to their own
  page for it. Where they published a full incident report, you get the whole
  thing.</p>
  __POSTMORTEMS__
  <h2 id="sources">Sources</h2>
  <div class="tw"><table><tr><th>Status page</th><th>Endpoint we read</th><th>Last response</th><th>Read</th></tr>__SRC__</table></div>
  __CADENCE__
  <p class="src">No ETA appears anywhere on this page. None of the three publishes one
     as structured data, and lifting &ldquo;we expect recovery shortly&rdquo; out of an
     update would manufacture a commitment the vendor never made.</p>

</div>
<footer></footer>
<script>
function applyTheme(dark){
  document.body.classList.toggle("light", !dark);
  var i=document.getElementById("theme-icon"), l=document.getElementById("theme-label");
  if(i) i.textContent = dark ? "◑" : "◐";
  if(l) l.textContent = dark ? "Light" : "Dark";
}
function toggleTheme(){
  var goingDark = document.body.classList.contains("light");
  localStorage.setItem("theme", goingDark ? "dark" : "light");
  applyTheme(goingDark);
}
applyTheme(localStorage.getItem("theme") !== "light");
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
</body></html>
"""



def _shared_js_version():
    """The same token sync_blog stamps on the blog and What's New.

    Imported rather than recomputed: three builders each hashing their own idea
    of "the shared assets" is how one page ends up pinned to a stale copy while
    the others move on.

    It used to import sync_blog for this and fall back to "0" if that failed.
    sync_blog imports markdown, yaml and BeautifulSoup at module level and the
    hourly status workflow installs none of them, so the import raised every
    hour, the fallback caught it, and this page shipped

        site-footer.js?v=0

    to everyone. A constant is not a cache-buster: the shared script was pinned
    on the one page that rebuilds hourly, so a returning reader kept running
    whatever copy they already had. Nothing reported it -- the page had a
    version and looked fine.

    asset_version imports nothing but hashlib and pathlib, so there is no
    failure left to fall back from. If the assets cannot be read this raises,
    which is the correct outcome: a build that cannot stamp its assets should
    stop, not publish something that looks stamped.
    """
    from asset_version import JS_VERSION
    return JS_VERSION



# How Statuspage names a component's health, and what to call it here.
GH_WORD = {
    "operational": ("ok", "Operational"),
    "degraded_performance": ("warn", "Degraded"),
    "partial_outage": ("warn", "Partial outage"),
    "major_outage": ("bad", "Major outage"),
    "under_maintenance": ("warn", "Maintenance"),
}

GH_IMPACT = {"none": "ok", "minor": "warn", "major": "bad", "critical": "bad"}

# Where a reader goes to read the incident itself.
#
# Asked as: "why do those incidents not point to any URLs from GitHub? At the
# bottom we have githubstatus.com, but it's good to have those links on each
# incident so we can directly open it." The data always carried one -- the
# fetcher has stored a shortlink per incident from the start -- and the page
# simply never rendered it, printing the name as plain text.
#
# Canonical URL first, shortlink second. Both resolve: stspg.io/<code>
# 302s to githubstatus.com/incidents/<id>, verified against three live
# incidents. The canonical form is preferred anyway because a reader can see
# where a link goes before clicking it, and "stspg.io" reads like a tracker
# on a page whose whole claim is that its figures can be checked.
GH_INCIDENT = "https://www.githubstatus.com/incidents/%s"


def gh_link(i):
    """The incident's own page, or "" when the record carries no way there."""
    ident = (i.get("id") or "").strip()
    if ident:
        return GH_INCIDENT % ident
    return (i.get("url") or "").strip()



# The two components this site actually runs on. Named in the strip
# because "GitHub is degraded" is not the useful sentence -- "Actions is
# degraded" is, and Pages being fine while Copilot is not should not read
# as a problem for this site.
# What this site actually runs on: Actions builds it, Pages serves it,
# and Git Operations is how anything reaches either. Named explicitly
# so "Copilot is down" never reads as "this site is in trouble".
GH_MINE = ("Git Operations", "Actions", "Pages")


# Drawn rather than a character, because the glyph fonts render for a
# lightning bolt vary enough to arrive as an emoji on one platform and a
# box on another.
BOLT = ('<svg class="bolt" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
        ' stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
        ' aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10'
        ' 13 2"/></svg>')


def github_strip(gh, source):
    """GitHub as the supply the site runs on, under the cloud cards.

    Not a fourth card. The rail's fill is the share of components that
    are operational, its colour is the severity GitHub declares, and the
    spark moves only while everything is up.
    """
    if not gh:
        return (
            '<a class="rail rail-err" href="#github">'
            '<span class="rail-src">%s<span class="rail-k">GitHub</span></span>'
            '<span class="rail-line" style="--fill:0%%"></span>'
            '<span class="rail-say">Could not check &mdash; this is not '
            'a report that GitHub is healthy</span>'
            '</a>\n' % BOLT)

    ind = gh.get("indicator", "")
    tone = "ok" if ind == "none" else ("bad" if ind in ("major", "critical")
                                       else "err")
    comps = gh.get("components", []) or []
    up = sum(1 for c in comps if c.get("status") == "operational")
    fill = int(round(100.0 * up / len(comps))) if comps else 0

    by = {c.get("name", ""): c.get("status", "") for c in comps}
    stems = ""
    for name in GH_MINE:
        st = by.get(name)
        if not st:
            continue
        cls = "ok" if st == "operational" else (
            "bad" if st == "major_outage" else "err")
        stems += ('<span class="stem"><i class="pin %s"></i>'
                  '<b>%s</b> <span>%s</span></span>'
                  % (cls, e(name),
                     e(GH_WORD.get(st, ("warn", "Unknown"))[1].lower())))

    return (
        '<a class="rail rail-%s" href="#github">'
        '<span class="rail-src">%s<span class="rail-k">GitHub</span>'
        '<i class="spark"></i></span>'
        '<span class="rail-line" style="--fill:%d%%"></span>'
        '<span class="rail-stems">%s</span>'
        '<span class="rail-say">%s &middot; %d of %d components operational '
        '&middot; builds and serves this site <span aria-hidden="true">&rsaquo;'
        '</span></span>'
        '</a>\n'
        % (tone, BOLT, fill, stems,
           e(gh.get("description") or "Unknown"), up, len(comps)))

def github_block(gh, source):
    """GitHub's own status, or an honest account of why it is missing.

    An unreachable status page renders as "could not check", never as an
    absence of incidents -- the same rule the cloud cards follow, and for
    the same reason: a fetch failure shown as good news is a lie the
    reader cannot detect.
    """
    head = ('<h2 id="github">GitHub</h2>\n'
            '  <p class="sub">Not a cloud, and not counted with the three above. '
            'It is here because GitHub Pages and Actions are what build and '
            'serve this site &mdash; when they break, this page breaks with '
            'them. Status comes from GitHub\u2019s own Statuspage API.</p>\n')

    if not gh:
        why = e((source or {}).get("error", "")[:120]) or "no reason given"
        return (head + '  <div class="gh-wrap gh-err">'
                '<p><b>Could not check GitHub.</b> %s</p>'
                '<p class="gh-note">Nothing is claimed about GitHub\u2019s health '
                'here. An unanswered status page is not an operational one.</p>'
                '</div>\n' % why)

    cls, word = GH_WORD.get(
        "operational" if gh.get("indicator") == "none" else "", ("warn", ""))
    if gh.get("indicator") == "none":
        cls, word = "ok", e(gh.get("description") or "All systems operational")
    else:
        cls = GH_IMPACT.get(gh.get("indicator", ""), "warn")
        word = e(gh.get("description") or gh.get("indicator", ""))

    comps = "".join(
        '<div class="gh-c"><span class="gh-dot %s"></span>'
        '<span class="gh-n">%s</span><span class="gh-s">%s</span></div>'
        % (GH_WORD.get(c.get("status", ""), ("warn", "Unknown"))[0],
           e(c.get("name", "")),
           GH_WORD.get(c.get("status", ""), ("warn", "Unknown"))[1])
        for c in gh.get("components", []))

    def named(i):
        """The incident name, linked to its own page when we have one.

        Not linked when we do not: a link that goes nowhere useful is worse
        than plain text, and older stored records predate the id being kept.
        """
        name = e(i.get("name", ""))
        href = gh_link(i)
        if not href:
            return name
        return ('<a class="gh-l" href="%s" target="_blank" rel="noopener">%s</a>'
                % (e(href), name))

    rows = ""
    for i in (gh.get("open") or []):
        rows += ('<li class="gh-i gh-open"><b>Open</b> %s<span class="gh-when">'
                 'since %s</span></li>'
                 % (named(i), e((i.get("began") or "")[:10])))
    for i in (gh.get("past") or []):
        rows += ('<li class="gh-i"><span class="gh-imp %s">%s</span> %s'
                 '<span class="gh-when">%s</span></li>'
                 % (GH_IMPACT.get(i.get("impact", ""), "warn"),
                    e((i.get("impact") or "").title()),
                    named(i),
                    e((i.get("began") or "")[:10])))

    return (head +
            '  <div class="gh-wrap">\n'
            '    <p class="gh-top"><span class="gh-dot %s"></span>'
            '<b>%s</b><span class="gh-when">as GitHub reported it, %s</span></p>\n'
            '    <div class="gh-cs">%s</div>\n'
            '    <p class="gh-h">Recent incidents</p>\n'
            '    <ul class="gh-is">%s</ul>\n'
            '    <p class="gh-note">Component health and incidents come from '
            'GitHub&rsquo;s Statuspage API. The uptime percentages shown on '
            'githubstatus.com are not in that API and are not reproduced here '
            '&mdash; a figure computed from incident durations would not match '
            'the one GitHub publishes. '
            '<a href="https://www.githubstatus.com/" target="_blank" '
            'rel="noopener">githubstatus.com &rarr;</a></p>\n'
            '  </div>\n'
            % (cls, word, e((gh.get("updated") or "")[:16].replace("T", " ")),
               comps, rows or '<li class="gh-i">None listed.</li>'))


def main():
    if not os.path.exists(STATUS):
        print("  no %s -- run scripts/fetch_status.py first" % STATUS)
        return 1
    data = json.load(io.open(STATUS, encoding="utf-8"))
    hist, hist_meta = {}, {}
    if os.path.exists(HISTORY):
        hist_meta = json.load(io.open(HISTORY, encoding="utf-8")) or {}
        hist = hist_meta.get("incidents", {})

    clouds = data.get("clouds", {})
    sources = data.get("sources", {})
    checked = t(data.get("checked"))
    age = ((datetime.datetime.now(datetime.timezone.utc) - checked).total_seconds() / 60
           if checked else 99999)
    stale = age > STALE_MINUTES

    cards = '<div class="sum">%s</div>' % "".join(
        cloud_card(c, clouds.get(c, []), sources.get(c, {})) for c in ORDER)

    # Grouped per cloud, and each group carries the id its card links to.
    #
    # These used to be a flat run of incident cards under the three summary
    # cards -- so the page answered "is anything broken" in one screen and then
    # spent several more on the detail, whether or not the reader wanted it.
    # Now each group is the contents of its own card's panel. They stay in the
    # HTML rather than being fetched: the panel opens instantly with no second
    # request, and a reader without JavaScript still gets the whole page.
    groups = []
    for c in ORDER:
        items = clouds.get(c, [])
        if not items:
            continue
        groups.append(
            '<section class="inc-src" id="inc-%s" data-inc-src="%s"'
            ' aria-label="%s incidents">%s</section>'
            % (e(c), e(c), e(LABEL[c]),
               "".join(incident_card(c, i) for i in items)))
    body = "".join(groups) if groups else (
        '<div class="allclear">No active incidents reported by any of the three '
        'vendors as of the last check.</div>')

    tr = track_record(hist)
    # Timings as a single sentence, not three display cards.
    #
    # They were the headline: three big figures for median acknowledgement,
    # worst case and median resolution. That is the wrong emphasis for a page
    # whose job is "is anything broken right now" -- how long a past incident
    # took is trivia next to what is happening, and it invites the reader to
    # treat it as a prediction, which six data points cannot support.
    #
    # It stays because the disclosure argument needs it: the numbers exist for
    # Google and cannot exist for the other two. One line, in the note.
    stats = ""
    if tr["ack_median"] is not None:
        stats = ('<p class="note-sm">For what it is worth, across %d recorded '
                 'Google incidents the median gap between an incident starting '
                 'and the first public word was %d minutes, and the widest was '
                 '%s. Too few to predict anything &mdash; shown because the '
                 'numbers exist for Google and cannot for the other two.</p>'
                 % (len(tr["acks"]), round(tr["ack_median"]), dur(max(tr["acks"]) / 60)))

    # EVERY source, not just the three live feeds.
    #
    # The table listed the three status endpoints while the fetcher was also
    # reading AWS's history events and Azure's status-history API -- which by
    # then supplied most of the timeline. So the page named three sources and
    # ran on five, on the one section whose entire job is saying where things
    # came from. Iterating `sources` rather than ORDER means a source added to
    # the fetcher appears here without anyone remembering to add it.
    HUMAN_HISTORY = {
        "aws_history": "https://health.aws.amazon.com/health/status",
        "azure_history": "https://azure.status.microsoft/en-us/status/history/",
        "gcp_history": "https://status.cloud.google.com/summary",
    }
    EXTRA = {
        "aws_history": ("AWS", "service history"),
        "azure_history": ("Azure", "status history"),
        "gcp_history": ("Google Cloud", "product history"),
    }
    src = ""
    for key in list(ORDER) + [k for k in sources if k not in ORDER]:
        s = sources.get(key, {})
        if not s:
            continue
        resp = ("HTTP %s" % s.get("http")) if s.get("ok") else                '<span style="color:#D4A05A">failed</span>'
        if s.get("ok") and s.get("http") is None:
            resp = "read %d" % s.get("count", 0)
        u = s.get("url", "")
        if key in EXTRA:
            label, kind = EXTRA[key]
            name = "%s <span class=\"src-kind\">%s</span>" % (e(label), e(kind))
            # Link the PAGE, not the endpoint.
            #
            # These pointed at the raw feeds, and none of them is a thing a
            # browser can show: the AWS one is gzip and downloads as a file,
            # the Azure one is an HTML fragment that renders as a broken
            # half-page, and the Google one is a wall of JSON. The endpoint
            # still appears in the column beside it, as text, because naming
            # what was read is the point of the table -- but the link has to
            # go somewhere a person can read.
            human = HUMAN_HISTORY.get(key, u)
        else:
            name = e(LABEL[key])
            human = HUMAN.get(key, u)
        src += ('<tr><td><a href="%s" target="_blank" rel="noopener">%s</a></td>'
                '<td>%s</td><td>%s</td><td>%s</td></tr>'
                % (e(human), name, e(u[:56]), resp,
                   e(since(t(s.get("fetched"))))))

    import hashlib
    cssv = "1"
    p = os.path.join(OUT_DIR, "status.css")
    if os.path.exists(p):
        cssv = hashlib.md5(io.open(p, "rb").read()).hexdigest()[:8]

    pm_path = os.path.join(OUT_DIR, "pm.js")
    pmv = hashlib.sha256(io.open(pm_path, "rb").read()).hexdigest()[:8] if os.path.isfile(pm_path) else cssv
    page = (PAGE.replace("__CSSV__", cssv)
                .replace("__STALE__", " stale" if stale else "")
                .replace("__AGE__", e(since(checked)))
                .replace("__WARN__", " &middot; older than expected — the scheduled refresh has missed at least two runs"
                         if stale else "")
                .replace("__CARDS__", cards)
                .replace("__BODY__", body)
                .replace("__TIMELINE__", timeline(hist, clouds, hist_meta))
                .replace("__GHSTRIP__",
                         github_strip(data.get("github"),
                                      (data.get("sources") or {}).get("github")))
                .replace("__GITHUB__",
                         github_block(data.get("github"),
                                      (data.get("sources") or {}).get("github")))
                .replace("__DISCLOSURE__", disclosure())
                .replace("__POSTMORTEMS__", postmortems(pmv))
                .replace("__CADENCE__", cadence())
                .replace("__STATS__", stats)
                .replace("__SRC__", src)
                .replace("__STAR__", star_html("intelligence-status"))
                .replace("__TOP__", TOP_HTML + SRC_HTML + TOP_JS)
                # Cache-bust the shared script the same way every
                # other page does. This page linked it with no
                # version at all, so a returning reader kept
                # running whatever copy their browser had -- which
                # is the whole nav, the menu and the palette.
                .replace("__JSV__", _shared_js_version()))

    os.makedirs(OUT_DIR, exist_ok=True)
    io.open(os.path.join(OUT_DIR, "index.html"), "w",
            encoding="utf-8", newline="\n").write(page)
    n = sum(len([i for i in v if is_open(i)]) for v in clouds.values())
    shut = sum(len(v) for v in clouds.values()) - n
    print("  " + str(n) + " active incident(s)"
          + ("" if not shut else " + " + str(shut) + " resolved")
          + ", " + str(len(hist)) + " in history -> "
            "intelligence/status/index.html")
    print("  data age %.0f min%s" % (age, "   STALE" if stale else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
