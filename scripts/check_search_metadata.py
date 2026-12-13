"""Check search metadata during preflight. Blog sync calls update_articles(write=True)."""
import json
import re
from datetime import date
from pathlib import Path
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

from build_sitemap import SITE, SKIP_PATHS, url_for

ROOT = Path(__file__).resolve().parents[1]
BLOG = ROOT / "blog"
BLOCK = re.compile(r'<script type="application/ld\+json" id="blog-schema">.*?</script>\r?\n', re.S)


def schema(card, url):
    crumbs = [("Home", SITE + "/"), ("Blog", SITE + "/blog/"), (card["title"], url)]
    graph = [
        {"@type": "BlogPosting", "headline": card["title"], "url": url,
         "mainEntityOfPage": url, "datePublished": date.fromisoformat(card["date"]).isoformat(),
         "author": {"@type": "Person", "name": "Jayanth Katta", "url": SITE + "/"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": link}
            for i, (name, link) in enumerate(crumbs, 1)]}
    ]
    data = json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return '<script type="application/ld+json" id="blog-schema">' + data + '</script>\n'


def update_articles(write=False):
    urls = set()
    for card in json.loads((BLOG / "cards.json").read_text(encoding="utf-8")):
        slug = card["slug"]
        path = BLOG / slug / "index.html"
        url = SITE + "/blog/" + slug + "/"
        urls.add(url)
        # Normalised, because these pages are checked out with the platform's
        # line endings while schema() builds its block with a bare newline. On
        # a CRLF checkout the byte comparison below calls every page stale, and
        # the write path then APPENDS a second schema block instead of replacing
        # the first, because BLOCK could not match a carriage return before the
        # newline. Measured on Windows: 659 pages reported stale, and two blocks
        # on every page the build touched twice.
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        head, end, body = raw.partition(b"</head>")
        if not end:
            raise ValueError(f"Missing head end in {path}")
        clean = BLOCK.sub("", head.decode("utf-8"))
        expected = (clean + schema(card, url)).encode("utf-8")
        if expected != head:
            if not write:
                raise ValueError(f"Stale schema in {path}. Run blog sync.")
            path.write_bytes(expected + end + body)
    return urls


def main():
    posts = update_articles()
    robots = RobotFileParser()
    robots.parse((ROOT / "robots.txt").read_text().splitlines())
    for page in (BLOG / "page").glob("*/index.html"):
        url = url_for(page.relative_to(ROOT).as_posix())
        if not robots.can_fetch("Googlebot", url):
            raise ValueError(f"Archive blocked: {url}")
    urls = [e.text for e in ElementTree.parse(ROOT / "sitemap.xml").findall(".//{*}loc")]
    excluded = {url_for(p) for p in SKIP_PATHS}
    if len(set(urls)) != len(urls) or posts.difference(urls) or excluded.intersection(urls):
        raise ValueError("Check sitemap for duplicates, missing articles or excluded pages")
    print(f"Validated {len(posts)} articles and {len(urls)} sitemap entries.")


if __name__ == "__main__":
    main()
