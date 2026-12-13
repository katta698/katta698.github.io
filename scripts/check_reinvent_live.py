#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A historical session archive must never adopt a local live catalog.
Keep the reader's browser data intact, including existing saved plans.
"""
import io
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "intelligence", "reinvent2026.json")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("  playwright not installed -- skipping")
    sys.exit(0)

PORT = 8977
URL = "http://127.0.0.1:%d/reinvent-2026/" % PORT
KEY = "ri2026.live"
DROP = 40           # the "pulled" copy is deliberately a different size

READ = """()=>{
  const g = s => { const e = document.querySelector(s);
    return e ? e.textContent.trim() : null; };
  return { total: g('#n-total'), fresh: g('#fresh'),
           all: g('[data-count="all"]'),
           kept: !!localStorage.getItem('ri2026.live') };
}"""


def main():
    store = json.load(io.open(STORE, encoding="utf-8"))
    shipped = len(store["sessions"])
    pulled = json.loads(json.dumps(store))
    pulled["sessions"] = pulled["sessions"][:-DROP]
    want = shipped - DROP

    now = datetime.now(timezone.utc)
    captured = store.get("captured_utc") or (store["captured"] + "T00:00:00Z")
    after_capture = (datetime.strptime(captured, "%Y-%m-%dT%H:%M:%SZ")
                     .replace(tzinfo=timezone.utc) + timedelta(minutes=30))

    cases = [
        ("a copy pulled since the snapshot",
         max(now, after_capture).strftime("%Y-%m-%dT%H:%M:%SZ"), shipped),
        ("a copy the morning refresh superseded",
         (after_capture - timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"),
         shipped),
        ("a copy from last week",
         (now - timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ"),
         shipped),
    ]

    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)],
                           cwd=ROOT, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
    time.sleep(2)
    bad = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for label, at, expect in cases:
                ctx = b.new_context(viewport={"width": 1250, "height": 1000})
                pg = ctx.new_page()
                pg.goto(URL, wait_until="domcontentloaded")
                pg.evaluate("""(kept)=>{
                    localStorage.setItem('ri2026.live', JSON.stringify(kept));
                }""", {"at": at, "n": want, "d": pulled})
                pg.reload(wait_until="domcontentloaded")
                pg.wait_for_selector("#browse .card", timeout=30000)
                pg.wait_for_timeout(700)
                got = pg.evaluate(READ)
                num = (got["total"] or "").replace(",", "")
                ok = num == str(expect)
                print("  %-36s shows %-6s expected %-6s %s"
                      % (label, num, expect, "ok" if ok else "WRONG"))
                if not ok:
                    bad.append("%s: the page shows %s, not %s"
                               % (label, num, expect))
                if (got["all"] or "").replace(",", "") != str(expect):
                    bad.append("%s: the Everything tab says %s while the "
                               "header says %s"
                               % (label, got["all"], got["total"]))
                text = (got["fresh"] or "").lower()
                if "archive" not in text or not got["kept"]:
                    bad.append(label + ": snapshot notice or local data missing")
                print("     says: %s" % (got["fresh"] or "")[:104])
                ctx.close()
            b.close()
    finally:
        srv.terminate()

    print()
    if bad:
        print("  PROBLEMS:")
        for line in bad:
            print("   -", line)
        print()
        print("  A button that looks like it saved something, and did not,")
        print("  is worse than one that says it cannot.")
        return 1
    print("  The archived catalog takes precedence without deleting local data.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
