#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Instrumentation installs, into data/pypi-observability.json.

    python scripts/fetch_pypi_observability.py
    python scripts/fetch_pypi_observability.py --audit    # probe only

WHAT THIS MEASURES, AND WHAT IT DOES NOT
----------------------------------------
Every other number on /observability/ counts what a VENDOR said. This counts
what somebody typed `pip install` for, which is the only figure on the page
that moves when nobody is selling anything.

It measures INSTRUMENTATION REACH IN PYTHON. It is not deployment, not
revenue, and not market share, and for two of the best-known names in the
field it is close to meaningless:

  - Grafana is not a Python library. `grafana-client` is a thin API wrapper
    and its install count says nothing about how many Grafana dashboards
    exist. It is carried here ONLY so the page can show how small it is and
    say why, because leaving it out would be the quieter lie.
  - `prometheus-client` instruments an application. The Prometheus server
    is a Go binary nobody pip-installs.

So a low number here means "not used from Python", never "not used". The
page has to say that next to the table or it libels two of the most widely
deployed tools in the industry.

Rate limits: pypistats.org returns 429 under a burst, so the fetch is
spaced. A package that fails keeps its previous value rather than being
written as a zero -- a missing measurement must not read as a small one.
"""
import datetime
import io
import json
import os
import ssl
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "pypi-observability.json")
UA = ("jayanthkatta.com observability research; contact "
      "katta.jayant@gmail.com")
API = "https://pypistats.org/api/packages/%s/recent"

# package, display name, what it actually is, which camp
PACKAGES = [
    ("opentelemetry-api", "OpenTelemetry", "the vendor-neutral standard", "open"),
    ("opentelemetry-sdk", "OpenTelemetry SDK", "the implementation behind it", "open"),
    ("prometheus-client", "Prometheus client", "instrumentation, not the server", "open"),
    ("sentry-sdk", "Sentry", "errors and traces", "commercial"),
    ("datadog", "Datadog", "the API client", "commercial"),
    ("ddtrace", "Datadog tracing", "the APM tracer", "commercial"),
    ("newrelic", "New Relic", "the agent", "commercial"),
    ("elastic-apm", "Elastic APM", "the agent", "commercial"),
    ("influxdb-client", "InfluxDB", "the time-series client", "open"),
    ("grafana-client", "Grafana", "an API wrapper, NOT Grafana itself", "open"),
]


def get(url, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    last = None
    for n in range(tries):
        try:
            return urllib.request.urlopen(
                req, timeout=45, context=ssl.create_default_context()).read()
        except Exception as e:                  # noqa: BLE001 - reported
            last = e
            time.sleep(2 + 3 * n)               # 429 wants space, not speed
    raise last


def canary():
    """A parser that cannot fail is worse than no parser."""
    doc = json.loads('{"data":{"last_day":1,"last_week":2,"last_month":3},'
                     '"package":"x","type":"recent_downloads"}')
    assert doc["data"]["last_month"] == 3
    return True


def main():
    canary()
    audit = "--audit" in sys.argv
    prior = {}
    old = None
    try:
        with io.open(OUT, encoding="utf-8") as f:
            old = json.load(f)
        prior = {p["package"]: p for p in old.get("packages", [])}
    except (OSError, ValueError):
        pass

    rows, failed = [], []
    print("%-22s %-34s %14s" % ("PACKAGE", "WHAT IT IS", "LAST MONTH"))
    for pkg, name, what, camp in PACKAGES:
        try:
            d = json.loads(get(API % pkg))["data"]
            rows.append({"package": pkg, "name": name, "what": what,
                         "camp": camp, "last_week": d.get("last_week"),
                         "last_month": d.get("last_month"),
                         "url": "https://pypi.org/project/%s/" % pkg})
            print("%-22s %-34s %14s"
                  % (pkg, what[:34], "{:,}".format(d.get("last_month") or 0)))
        except Exception as e:                  # noqa: BLE001
            failed.append(pkg)
            # Keep the previous reading. A package that 429'd is not a
            # package nobody installs, and writing a zero would say so.
            if pkg in prior:
                kept = dict(prior[pkg])
                kept["stale"] = True
                rows.append(kept)
                print("%-22s %-34s %14s  (kept previous)"
                      % (pkg, what[:34], "{:,}".format(kept.get("last_month") or 0)))
            else:
                print("%-22s  FAILED %s" % (pkg, str(e)[:40]))
        time.sleep(1.5)

    if failed:
        print("\nFAILED: %s" % ", ".join(failed))
    if audit:
        return 1 if failed else 0

    fresh = [r for r in rows if not r.get("stale")]
    if not fresh:
        print("\nREFUSING TO WRITE: not one package was read this run.")
        return 1

    rows.sort(key=lambda r: -(r["last_month"] or 0))
    payload = {
        "generated": datetime.datetime.now(datetime.timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_name": "pypistats.org",
        "window": "last 30 days",
        "caveat": ("Instrumentation reach in Python, inflated by CI. Not "
                   "deployment and not market share: Grafana is not a Python "
                   "library and the Prometheus server is a Go binary, so a "
                   "low number here means 'not used from Python', never "
                   "'not used'."),
        "packages": rows,
        "failed": failed,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("\nwrote %s -- %d package(s), %d fresh"
          % (os.path.relpath(OUT, ROOT), len(rows), len(fresh)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
