#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ensure no live event clock survives on the archive or contact card."""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("  playwright not installed -- skipping")
    sys.exit(0)

PORT = 8975
PLANNER = "http://127.0.0.1:%d/reinvent-2026/" % PORT
CARD = "http://127.0.0.1:%d/connect/" % PORT


def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (390, 1440):
                page = browser.new_page(viewport={"width": width, "height": 900})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                for route in ("", "planner/", "plan/", "insights/"):
                    page.goto(PLANNER + route, wait_until="domcontentloaded")
                    if not route:
                        page.wait_for_selector("#browse .card")
                        assert "archive" in page.inner_text("#fresh")
                    assert "archive" in page.inner_text("h1").lower(), route
                    assert not page.locator("#countdown, #verify, .livebtn").count()
                page.goto(CARD, wait_until="domcontentloaded")
                assert not page.locator("#rein:visible").count()
                assert page.locator('a[href="/connect/jayanth-katta.vcf"]').count()
                assert not errors, errors
                page.close()
            browser.close()
    finally:
        srv.terminate()
    print("Archive and contact card verified at desktop and mobile widths.")


if __name__ == "__main__":
    main()
