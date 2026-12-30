"""Reject a publication when a reader-facing badge disagrees with its filter."""
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from bs4 import BeautifulSoup


def main():
    blog = Path(__file__).resolve().parents[1] / "blog"
    cards = json.loads((blog / "cards.json").read_text(encoding="utf8"))
    stats = json.loads((blog / "stats.json").read_text(encoding="utf8"))
    counts = {
        key: Counter(token for card in cards for token in set(card[field].split("|")) if token)
        for key, field in (("tag", "tagKeys"), ("topic", "topics"), ("service", "services"))
    }
    errors = []
    checked = 0

    def compare(label, badge, actual):
        nonlocal checked
        checked += 1
        if badge != actual:
            errors.append(f"{label}: displayed {badge}, expected {actual}")

    compare("unique posts", len(cards), len({card["slug"] for card in cards}))
    compare("posts", stats["total_posts"], len(cards))
    dates = [card["date"][:10] for card in cards]
    compare("first", stats["first_post_date"], min(dates))
    compare("latest", stats["latest_post_date"], max(dates))
    for series in stats["series"]:
        tag = series["label"].lower()
        members = [c for c in cards if tag in c["tagKeys"].split("|")]
        latest = max(members, key=lambda c: c["date"])
        compare(tag, series["latest_post_date"], latest["date"][:10])
        if tag.endswith("weekly lab"):
            article = (blog / latest["slug"] / "index.html").read_text(encoding="utf8")
            match = re.search(r"Week [0-9]+ of ([0-9]+)", article, re.I)
            if match:
                compare(tag, series.get("total"), int(match[1]))
    items = stats["series"] + stats["top_tags"]
    clouds = stats["cloud_services"]
    for cloud in ("Azure", "GCP"):
        expected = sum(k.startswith(cloud.lower() + ":") for k in counts["service"])
        compare(cloud, sum(len(g["items"]) for g in clouds[cloud]), expected)
    for group in stats["skills"] + stats["services"] + clouds["Azure"] + clouds["GCP"]:
        items.extend(group["items"])
    for item in items:
        (key, value), = parse_qsl(urlsplit(item["href"]).query)
        compare(item["href"], item["count"], counts[key][value.lower()])
    # Parse the deferred rows as ordinary markup so selectors and badge text
    # cover every service, including those outside the initial scrollport.
    html = (blog / "index.html").read_text(encoding="utf8")
    html = re.sub(r'<template class="svc-more">(.*?)</template>', r'\1', html, flags=re.S)
    page = BeautifulSoup(html, "html.parser")
    buttons = page.select("button[data-service]")
    if not buttons:
        errors.append("No sidebar service filters found")
    for button in buttons:
        service = button["data-service"]
        badge = button.find_parent(class_="svc-row").select_one(".svc-count")
        compare(service, int(badge.get_text(strip=True)), counts["service"][service])
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"{checked} checks passed including {len(buttons)} sidebar service filters")


if __name__ == "__main__":
    main()
