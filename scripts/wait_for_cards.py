"""Wait for the published card metadata before indexing. No credentials needed."""
import json
import time
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

URL = "https://jayanthkatta.com/blog/cards.json"


def cards(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list")
    result = {}
    for row in rows:
        slug = row.get("slug") if isinstance(row, dict) else None
        if not isinstance(slug, str) or not slug.strip() or slug in result:
            raise ValueError("Missing or duplicate slug")
        result[slug] = row
    return result


def fetch():
    with urlopen(URL, timeout=12) as response:
        return json.load(response)


def wait(expected, read=fetch, sleep=time.sleep, clock=time.monotonic, seconds=2880):
    deadline = clock() + seconds
    while True:
        try:
            live = cards(read())
            if live == expected:
                print(f"Verified {len(live)} public cards", flush=True)
                return
            reason = f"{len(live)} live cards differ from {len(expected)} expected"
        except (ValueError, HTTPException, OSError) as exc:
            reason = type(exc).__name__
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError(f"Pages did not serve the expected cards ({reason})")
        print(f"Waiting for Pages ({reason})", flush=True)
        sleep(min(15, remaining))


if __name__ == "__main__":
    wait(cards(json.loads(Path("blog/cards.json").read_text(encoding="utf-8"))))
