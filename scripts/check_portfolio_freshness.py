"""Check the refreshed checkout, then the public files after Pages deploys."""
import datetime as dt
import json
from pathlib import Path
import sys
import urllib.request


def load(path):
    if '--live' in sys.argv:
        with urllib.request.urlopen('https://jayanthkatta.com/' + path, timeout=40) as f:
            return json.load(f)
    return json.loads(Path(path).read_text())


prices = load('data/portfolio-prices.json')
now = dt.datetime.now(dt.timezone.utc)
for stamp, limit in [(prices['checked'], 36),(prices['SPOT_PRICES']['us-east-1']['t3.micro']['at'], 8)]:
    if now - dt.datetime.fromisoformat(stamp) > dt.timedelta(hours=limit):
        raise ValueError('Stale AWS rates ' + stamp)
other = load('data/cloud-rates.json')
if now - dt.datetime.fromisoformat(other['checked']) > dt.timedelta(hours=8):
    raise ValueError('Stale Azure or GCP prices')
stats = load('blog/stats.json')
if not all(stats['cloud_services'][c] for c in ('Azure','GCP')) or stats['total_posts'] < json.loads(Path('blog/stats.json').read_text())['total_posts']:
    raise ValueError('Check live portfolio coverage')
