#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quarterly revenue for the independent data platforms, from SEC XBRL.

    python scripts/fetch_data_economics.py

Writes data/economics.json. Reuses fetch_cloud_economics.get() so there is
one place that knows the SEC's rate limit and its User-Agent rule.

Public quarterly reports, dated private financing disclosures and archived
filings have distinct measures and dates. Never infer sales from valuation.

THE CONCEPT NAME IS NOT THE SAME EVERYWHERE
-------------------------------------------
us-gaap:Revenues returns 404 for Snowflake. Every firm here reports under
RevenueFromContractWithCustomerExcludingAssessedTax instead, but that is a
fact measured on 2026-11-22, not a rule -- CONCEPTS is tried in order and the
run fails loudly rather than reporting a firm as having no revenue.
"""
import datetime
import io
import json
import os
import sys
import re
import html
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
OUT = os.path.join(ROOT, "data", "economics.json")

CONCEPTS = ["RevenueFromContractWithCustomerExcludingAssessedTax",
            "Revenues",
            "RevenueFromContractWithCustomerIncludingAssessedTax"]

# name, ticker, CIK, what the revenue actually covers
FIRMS = [
    ("Snowflake", "SNOW", "0001640147", "the data cloud; all of it"),
    ("MongoDB", "MDB", "0001441816", "Atlas plus the self-managed server"),
    ("Elastic", "ESTC", "0001707753", "search, observability and security"),
    ("Teradata", "TDC", "0000816761", "the incumbent warehouse"),
]
# Reviewed snapshot. A new funding headline requires source review.
DATABRICKS = {
    "announced": "2026-12-16", "valuation_usd": 236_000_000_000,
    "run_rate_above_usd": 8_000_000_000, "growth_above_pct": 70,
    "url": "https://www.databricks.com/company/newsroom/press-releases/databricks-surpasses-8-billion-revenue-run-rate-growing-70-year",
}
# Confluent stopped reporting. FY less nine months gives its final Q4.
CONFLUENT = {
    "prior_fy": 963642000, "prior_nine": 702422000,
    "net_fy": -295275000, "net_nine": -216028000,
    "quarter_end": "2025-12-31", "fy_usd": 1_166_748_000, "nine_months_usd": 851_929_000,
    "annual": "0001699838-26-000006", "interim": "0001699838-25-000013",
    "deregistered": "0000950142-26-000892",
}


def quarters(rows):
    """Rows that cover one quarter. A 10-K carries the full year too."""
    out = []
    for x in rows:
        if x.get("form") not in ("10-Q", "10-K") or not x.get("start"):
            continue
        try:
            days = (datetime.date.fromisoformat(x["end"])
                    - datetime.date.fromisoformat(x["start"])).days
        except ValueError:
            continue
        if 80 <= days <= 100:
            out.append(x)
    # Some 10-Ks give only the full year. Use a matching fiscal start and
    # an earlier nine-month report, never a calendar-quarter approximation.
    direct = {x["end"] for x in out}
    for annual in rows:
        if annual.get("form") != "10-K" or not annual.get("start") or annual["end"] in direct:
            continue
        start = datetime.date.fromisoformat(annual["start"])
        end = datetime.date.fromisoformat(annual["end"])
        if not 360 <= (end-start).days <= 372:
            continue
        interim = [x for x in rows if x.get("form") == "10-Q"
                   and x.get("start") == annual["start"] and x["filed"] <= annual["filed"]
                   and 81 <= (end-datetime.date.fromisoformat(x["end"])).days <= 101]
        if interim:
            nine = max(interim, key=lambda x:x["filed"])
            qstart = datetime.date.fromisoformat(nine["end"]) + datetime.timedelta(days=1)
            out.append(dict(annual, start=qstart.isoformat(), val=annual["val"]-nine["val"],
                            interim=nine["accn"]))
    out.sort(key=lambda x: (x["end"], x.get("filed", "")))
    return out


def firm(get, name, tick, cik, covers):
    for concept in CONCEPTS:
        url = ("https://data.sec.gov/api/xbrl/companyconcept/CIK%s/us-gaap/"
               "%s.json" % (cik, concept))
        try:
            doc = json.loads(get(url, tries=2))
        except Exception:               # noqa: BLE001 - try the next concept
            continue
        q = quarters(doc.get("units", {}).get("USD", []))
        if not q:
            continue
        last = q[-1]
        # Year on year against the quarter ending in the same month, which is
        # the only honest comparison for firms whose fiscal year is not the
        # calendar one -- Snowflake's Q2 ends 31 July.
        prior = [x for x in q
                 if x["end"][5:7] == last["end"][5:7]
                 and int(x["end"][:4]) == int(last["end"][:4]) - 1]
        yoy = ((last["val"] / prior[-1]["val"] - 1) * 100) if prior and prior[-1]["val"] else None
        profit = json.loads(get(url.replace(concept, "NetIncomeLoss"), tries=2))
        matches = {x["val"] for x in quarters(profit["units"]["USD"])
                   if all(x[k] == last[k] for k in ("accn", "start", "end"))}
        if len(matches) != 1:
            raise ValueError(f"Net income does not match the revenue period for {tick}")
        return {"net_income_usd": matches.pop(), "interim": last.get("interim"), "name": name, "ticker": tick, "cik": cik, "covers": covers,
                "concept": concept, "quarter_end": last["end"],
                "revenue_usd": last["val"], "yoy_pct": yoy,
                "filed": last["filed"], "prior_usd": prior[-1]["val"] if prior else None,
                "form": last.get("form"), "accn": last.get("accn", "")}
    return {"name": name, "ticker": tick, "cik": cik, "covers": covers,
            "error": "no quarterly revenue found under %d concepts"
                     % len(CONCEPTS)}


def daily(payload, get):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    quotes = payload.setdefault("quotes", {})
    for row in payload["firms"]:
        symbol = row["ticker"]
        try:
            url = f"https://api.nasdaq.com/api/quote/{symbol}/summary?assetclass=stocks"
            quote = json.loads(get(url, tries=2))["data"]
            value = int(quote["summaryData"]["MarketCap"]["value"].replace(",", ""))
            if quote["symbol"] != symbol or value <= 0:
                raise ValueError("Unexpected symbol or amount")
            quotes[symbol] = dict(usd=value, checked=now)
        except Exception as exc:
            print(f"::warning::Nasdaq {symbol} refresh failed: {exc}")
            quotes.setdefault(symbol, {})["failed"] = True

    # Accept only explicit, co-dated figures in an official announcement.
    db = payload["databricks"]
    news = json.loads(Path(OUT).with_name("platform-news.json").read_text(encoding="utf-8"))["items"]
    for row in sorted(news, key=lambda r:r["date"], reverse=True):
        if (row["source"] != "Databricks newsroom" or row["date"] <= db["announced"]
                or not re.fullmatch(r"https://www[.]databricks[.]com/company/newsroom/press-releases/[a-zA-Z0-9-]+", row["url"])
                or not re.search(r"valuation|funding|revenue run.rate", row["title"], re.I)):
            continue
        try:
            page = get(row["url"], tries=2).decode()
            page = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.I|re.S)
            text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())
            value = set(re.findall(r"at (?:a )?\$([0-9.]+) billion valuation", text, re.I))
            rates = set(re.findall(r"Databricks (?:surpasses|crosses) (?:an? )?\$([0-9.]+) billion revenue run.rate, growing >([0-9.]+)% year.over.year", text, re.I))
            if len(value)!=1 or len(rates)!=1:
                raise ValueError("Review new disclosure")
            rate, growth = rates.pop()
            db.update(valuation_usd=int(float(value.pop())*1e9), run_rate_above_usd=int(float(rate)*1e9),
                      growth_above_pct=float(growth), announced=row["date"], url=row["url"])
            break
        except Exception as exc:
            print(f"::warning::Databricks disclosure needs review: {exc}")


def main():
    import fetch_cloud_economics as fce

    old = json.loads(Path(OUT).read_text(encoding="utf-8")) if Path(OUT).exists() else {}
    if "--daily" in sys.argv:
        daily(old, fce.get)
        Path(OUT).write_text(json.dumps(old, indent=1, ensure_ascii=False)+"\n", encoding="utf-8")
        return 0
    rows = [firm(fce.get, *f) for f in FIRMS]
    failed = [r["name"] for r in rows if "error" in r]

    print("%-10s %-6s %-12s %12s  %9s  %s"
          % ("FIRM", "TICKER", "QUARTER END", "REVENUE", "YoY", "FORM"))
    for r in rows:
        if "error" in r:
            print("%-10s %-6s  %s" % (r["name"], r["ticker"], r["error"]))
            continue
        print("%-10s %-6s %-12s %11.3fB  %8s  %s"
              % (r["name"], r["ticker"], r["quarter_end"],
                 r["revenue_usd"] / 1e9,
                 ("%+.0f%%" % r["yoy_pct"]) if r["yoy_pct"] is not None
                 else "-", r.get("form")))
    if failed:
        print("\nREFUSING TO WRITE: no revenue for %s" % ", ".join(failed))
        return 1

    # The staleness that matters is a quarter nobody noticed had not arrived.
    today = datetime.date.today()
    for r in rows:
        age = (today - datetime.date.fromisoformat(r["quarter_end"])).days
        r["quarter_age_days"] = age
        if age > 190:
            print("\nWARNING: %s's newest filing is %d days old -- either the "
                  "concept moved or the filing was missed." % (r["name"], age))

    payload = {"generated": datetime.datetime.now(datetime.timezone.utc)
                            .strftime("%Y-%m-%dT%H:%M:%SZ"),
               "firms": rows,
               "databricks": old.get("databricks", DATABRICKS), "confluent": CONFLUENT,
               "quotes": old.get("quotes", {})}
    daily(payload, fce.get)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("\nwrote %s -- %d firms" % (os.path.relpath(OUT, ROOT), len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
