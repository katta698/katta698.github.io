"""Check the published story archive offline, including date precision and links."""
import json
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from customer_sources import link, TODAY


def check(root):
    index = json.loads((root / 'index.json').read_text(encoding='utf8'))
    urls = set()
    counts = Counter()
    latest = {}
    earliest = {}
    undated, unavailable = Counter(), Counter()
    for source, stats in index['directories'].items():
        assert stats['reported'] > 0 and stats['returned'] > 0, source
        if 'unique_links' in stats:
            assert 0 < stats['unique_links'] <= stats['returned'], source
        else:
            assert stats['reported'] == stats['returned'], source
    sizes = {**index['per_year'], 'undated': index['undated']}
    for key, n in sizes.items():
        rows = json.loads((root / (key + '.json')).read_text(encoding='utf8'))['items']
        assert len(rows) == n, key
        for r in rows:
            cloud, day, url = r['c'], r['d'], r['u']
            assert cloud in ('aws', 'azure', 'gcp') and r['k'] == 'story'
            counts[cloud] += 1
            assert r['t'] and url not in urls, url
            urls.add(url)
            parsed = urlsplit(url)
            assert parsed.hostname and parsed.scheme in ('http', 'https'), url
            if parsed.hostname.endswith('youtube.com') and parsed.path == '/watch':
                assert parse_qs(parsed.query).get('v'), url
            assert (day[:4] or 'undated') == key
            unavailable[cloud] += bool(r.get('unavailable'))
            undated[cloud] += not day
            if day:
                earliest[cloud] = min(earliest.get(cloud, '9999'), day[:4] if r.get('approx') else day)
                assert date.fromisoformat(day) <= TODAY
                if not r.get('approx'):
                    latest[cloud] = max(latest.get(cloud, ''), day)
    assert len(urls) == index['count']
    for cloud in ('aws', 'azure', 'gcp'):
        info = index['coverage'][cloud]
        assert unavailable[cloud] == info['unavailable'] and undated[cloud] == info['undated']
        assert earliest[cloud] == info['earliest']
        assert counts[cloud] == info['count'] and latest[cloud] == info['newest']
    assert link('https://www.youtube.com/watch?did=abc&v=xyz&t=2') == 'https://www.youtube.com/watch?v=xyz&t=2'
    print('Verified', len(urls), 'unique story links and archive totals', latest)


if __name__ == '__main__':
    check(Path(__file__).resolve().parents[1] / 'intelligence' / 'stories')
