#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collapse the re:Invent catalog's repeats into unique sessions.

    python scripts/reinvent_dedupe.py
    python scripts/reinvent_dedupe.py --audit    # report, write nothing

Reads intelligence/reinvent2026.json (2,955 catalog entries) and writes
data/reinvent/unique-sessions.json. Every entry lands in exactly one group
and the arithmetic is asserted, so "duplicates removed" is a number somebody
can check rather than a claim.

WHAT A DUPLICATE IS HERE
------------------------
AWS schedules one session several times and encodes that in the code, not in
the content: ANT319, ANT319-R, ANT319-R1 are the same talk in three rooms.
The suffixes seen in this catalog are R/R1..R5 (repeats), S (a second
delivery), SC2..SC4 (simulcast rooms) and D1..D3 (day variants), freely
combined -- "DAT318-S-SC2".

So the group key is the BASE CODE, and the title is the evidence. 729 of the
732 multi-entry base codes carry a byte-identical title; the other three
differ only because AWS typed a curly apostrophe (U+2019) in one delivery and
a straight one in the repeat. That is why titles are normalised before being
compared rather than tested for equality -- a dedup that trusted raw strings
would have reported three sessions as distinct talks on the strength of an
apostrophe.

WHAT IS NOT A DUPLICATE
-----------------------
Two different codes are two different sessions, however similar the titles.
Several teams present overlapping material at this conference and collapsing
on title similarity would destroy exactly the distinctions the research is
for. Only the code groups.

A group's representative keeps the union of its deliveries' schedule slots,
so no room and no time is lost by collapsing.
"""
import argparse
import collections
import datetime
import io
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "intelligence", "reinvent2026.json")
OUT = os.path.join(ROOT, "data", "reinvent", "unique-sessions.json")

# A code is LETTERS + DIGITS, then any number of delivery suffixes.
CODE_RE = re.compile(r"^([A-Z]{2,5}\d{2,4})((?:-[A-Z0-9]+)*)$")

# Suffixes that mean "the same talk again". Anything else is kept in the
# code, so an unrecognised suffix makes its own group rather than being
# silently folded into a neighbour.
REPEAT_SUFFIX = re.compile(r"^(R\d*|S|SC\d*|D\d+)$")

PUNCT = {
    0x2018: "'", 0x2019: "'", 0x201A: "'", 0x201B: "'",
    0x201C: '"', 0x201D: '"', 0x2013: "-", 0x2014: "-",
    0x2026: "...", 0x00A0: " ", 0x200B: "", 0x2011: "-",
}


def norm_title(t):
    """Compare what a reader would call the same title.

    NFKC alone does not fold a curly apostrophe to a straight one, which is
    the exact difference that split SNR304, DAT317 and IND379.
    """
    t = unicodedata.normalize("NFKC", t or "").translate(PUNCT)
    return re.sub(r"\s+", " ", t).strip().casefold()


def split_code(code):
    """-> (base, [suffixes], recognised) for a catalog session code."""
    m = CODE_RE.match((code or "").strip().upper())
    if not m:
        return (code or "").strip().upper(), [], False
    sufs = [s for s in m.group(2).split("-") if s]
    known = all(REPEAT_SUFFIX.match(s) for s in sufs)
    return m.group(1), sufs, known


def canary():
    """A dedup that cannot fail is worse than no dedup."""
    assert split_code("ANT319-R1") == ("ANT319", ["R1"], True)
    assert split_code("DAT318-S-SC2") == ("DAT318", ["S", "SC2"], True)
    assert split_code("CMP404")[0] == "CMP404"
    # an unknown suffix must NOT be treated as a repeat
    assert split_code("XYZ100-FOO")[2] is False
    a = norm_title("Amazon’s ways")
    b = norm_title("Amazon's ways")
    assert a == b, (a, b)
    assert norm_title("A  b") == "a b"
    # two different codes are never one session
    assert split_code("ANT319")[0] != split_code("ANT320")[0]
    return True


def group(sessions):
    """Group by base code; return (groups, unparsed, unknown_suffix)."""
    groups = collections.OrderedDict()
    unparsed, unknown = [], []
    for s in sessions:
        base, sufs, known = split_code(s.get("c"))
        if not CODE_RE.match((s.get("c") or "").strip().upper()):
            unparsed.append(s.get("c"))
        elif sufs and not known:
            unknown.append(s.get("c"))
        # An unrecognised suffix keeps the whole code as its key, so it
        # stands alone instead of being folded into the base group.
        key = base if (not sufs or known) else (s.get("c") or "").upper()
        groups.setdefault(key, []).append(s)
    return groups, unparsed, unknown


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args()
    canary()

    with io.open(SRC, encoding="utf-8") as f:
        cat = json.load(f)
    sessions = cat["sessions"]
    total = len(sessions)
    declared = cat.get("catalog_total")

    groups, unparsed, unknown = group(sessions)

    rows, title_splits = [], []
    for base, grp in groups.items():
        titles = {norm_title(s.get("t")) for s in grp}
        if len(titles) > 1:
            title_splits.append((base, sorted({s.get("t") for s in grp})))
        slots = []
        for s in grp:
            slots.extend(s.get("when") or [])
        rep = max(grp, key=lambda s: len(s.get("a") or ""))
        rows.append({
            "base": base,
            "codes": [s.get("c") for s in grp],
            "deliveries": len(grp),
            "title": rep.get("t"),
            "abstract": rep.get("a"),
            "ty": rep.get("ty"), "lv": rep.get("lv"),
            "sv": rep.get("sv") or [], "tp": rep.get("tp") or [],
            "ai": rep.get("ai") or [], "ro": rep.get("ro") or [],
            "len": rep.get("len"),
            "slots": slots,
        })

    removed = total - len(rows)
    print("catalog entries        %5d  (catalog_total says %s)"
          % (total, declared))
    print("unique sessions        %5d" % len(rows))
    print("duplicate deliveries   %5d  collapsed into the above" % removed)
    print("groups with >1 entry   %5d"
          % sum(1 for r in rows if r["deliveries"] > 1))
    print("largest group          %5d  (%s)"
          % max((r["deliveries"], r["base"]) for r in rows))

    if unparsed:
        print("\ncodes that do not parse (%d), kept whole and ungrouped:"
              % len(unparsed))
        for c in sorted(set(unparsed))[:20]:
            print("    %s" % c)
    if unknown:
        print("\nunrecognised delivery suffix (%d). These were NOT collapsed "
              "-- a new suffix must be read before it is trusted:"
              % len(unknown))
        for c in sorted(set(unknown))[:20]:
            print("    %s" % c)
    if title_splits:
        print("\nsame base code, titles that still differ after "
              "normalising (%d):" % len(title_splits))
        for base, ts in title_splits[:10]:
            print("    %s" % base)
            for t in ts:
                print("        %s" % t[:90])

    # Every entry in exactly one group, or the counts above are decoration.
    assert sum(r["deliveries"] for r in rows) == total, "entries lost"
    if declared is not None and declared != total:
        print("\nNOTE: the catalog declares %s entries and carries %d. "
              "Coverage is reported against what is HERE." % (declared, total))

    if args.audit:
        return 0

    rows.sort(key=lambda r: r["base"])
    payload = {
        "generated": datetime.datetime.now(datetime.timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": SRC.replace(ROOT + os.sep, "").replace(os.sep, "/"),
        "captured": cat.get("captured"),
        "catalog_entries": total,
        "catalog_total_declared": declared,
        "unique_sessions": len(rows),
        "duplicates_removed": removed,
        "facets": cat.get("facets"),
        "unparsed_codes": sorted(set(unparsed)),
        "unknown_suffix_codes": sorted(set(unknown)),
        "method": ("Grouped on the catalog's base session code; delivery "
                   "suffixes R/R1-R5, S, SC2-SC4 and D1-D3 are the same talk "
                   "repeated. Titles are Unicode-normalised before comparison "
                   "because AWS types the apostrophe inconsistently between "
                   "deliveries. Two different base codes are never merged, "
                   "however similar the titles."),
        "sessions": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("\nwrote %s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
