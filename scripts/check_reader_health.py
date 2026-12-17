"""Check what readers actually receive, independently of the collection jobs."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from platform_catalog import NAMES
from fetch_platform_news import feeds


def load(path):
    if '--live' in sys.argv:
        with urlopen('https://jayanthkatta.com/'+path, timeout=30) as response:
            return json.load(response)
    return json.loads((Path(__file__).resolve().parents[1]/path).read_text(encoding='utf8'))


def check(news, cloud, now):
    errors = []
    covered = set()
    for archive in (news, cloud):
        used = set()
        for row in archive['items']:
            used.add(row['source'])
            covered.update([row['platform'], *row.get('also', [])])
        for name, source in archive['sources'].items():
            if source.get('failed'):
                errors.append(name+' refresh failed')
            stamp = source.get('checked')
            if not stamp or now - datetime.fromisoformat(stamp.replace('Z','+00:00')) > timedelta(hours=36):
                errors.append(name+' overdue')
        if archive is news:
            for _, kind, name, _, _ in feeds(set()):
                if name not in archive['sources'] or (kind != 'Security' and name not in used):
                    errors.append(name+' missing or empty')
    errors.extend(p+' missing from reader' for p in sorted(NAMES-covered))
    return errors


def intelligence_checks(now, read=load):
    errors = []
    for key, days in [('ai',2),('events',2),('services',2),('clouds',9)]:
        try:
            entry = read('intelligence/'+key+'/pulse.json')
            checked = datetime.fromisoformat(entry['date'][:10]).date()
            if (now.date()-checked).days >= days:
                errors.append(key+' overdue since '+str(checked))
            if not entry['summary'] or entry['issues']:
                errors.append(key+' partial coverage '+str(entry['issues']))
            if key=='services' and checked.isoformat()!=read('intelligence/news.json')['generated']:
                errors.append('Momentum and cloud announcement dates differ')
        except (ValueError, KeyError, OSError, TypeError) as exc:
            errors.append(key+' summary unavailable '+str(exc))
    return errors


if __name__ == '__main__':
    now = datetime.now(timezone.utc)
    errors = intelligence_checks(now) + check(load('data/platform-news.json'), load('data/platform-cloud.json'), now)
    for path, key in [('intelligence/data/last_ingest.json','fetched_at'),
                      ('intelligence/news.json','checked_at'), ('intelligence/stories/index.json','generated'),
                      ('data/releases.json','generated')]:
        d = load(path)
        print(path, d[key])
        if 'clouds' in d:
            errors.extend(d.get('failed', []))
            for provider in ('aws','azure','gcp'):
                if not d['clouds'].get(provider):
                    errors.append(provider+' empty cloud feed')
        if 'coverage' in d:
            for provider in ('aws','azure','gcp'):
                status = d['coverage'].get(provider, {})
                if status.get('stale') or not status.get('count'):
                    errors.append(provider+' customer feed stale or empty')
        if now - datetime.fromisoformat(d[key].replace('Z','+00:00')) > timedelta(hours=36):
            errors.append(path+' overdue')
    for message in errors:
        print('::error::'+message)
    print(len(NAMES), 'platforms checked,', len(errors), 'issues')
    sys.exit(bool(errors))
