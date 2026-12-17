"""Build a compact index from the site's cloud, project and lifecycle archives."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CLOUDS = {
    'aws': ('Amazon Redshift', r'\bRedshift\b', 'https://aws.amazon.com/redshift/whats-new/'),
    'azure': ('Microsoft Fabric', r'\b(?:Microsoft Fabric|OneLake|Fabric (?:Data Factory|Warehouse|Lakehouse|Real-Time Intelligence))\b', 'https://learn.microsoft.com/en-us/fabric/fundamentals/whats-new'),
    'gcp': ('BigQuery', r'\bBigQuery\b', 'https://docs.cloud.google.com/bigquery/docs/release-notes'),
}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def build():
    base = ROOT / 'intelligence'
    data = ROOT / 'data'
    news = read(base / 'news.json')
    stories = read(base / 'stories/index.json')
    releases = read(data / 'releases.json')
    sources, items = {}, {}
    for name, _, url in CLOUDS.values():
        sources[name] = dict(url=url, checked=news['checked_at'])
    sources['Customer archive'] = dict(url='/intelligence/whats-new/', checked=stories['generated'])
    for path in [*sorted((base/'stories').glob('[0-9]*.json')), base/'stories/undated.json',
                 base/'news.json', base/'news-more.json', *sorted((base/'blogs').glob('[0-9]*.json'))]:
        for r in read(path)['items']:
            if r['c'] not in CLOUDS:
                continue
            platform, pattern, _ = CLOUDS[r['c']]
            story = path.parent.name == 'stories' or r.get('k') == 'story'
            text = ' '.join([r['t'], *r.get('s', []), r.get('st','') if story else ''])
            if not re.search(pattern, text, re.I) or not r['u'].startswith('https://'):
                continue
            kind = 'Customers' if story else {'announcement':'Releases','release':'Releases',
                                             'blog':'Blogs','security':'Security'}.get(r.get('k'),'News')
            day = '' if r.get('approx') else r.get('d','')
            key = (platform, r['u'].rstrip('/'), r['t'].casefold() if 'release-notes#' in r['u'] else '')
            items.setdefault(key, dict(platform=platform, title=r['t'], date=day, url=r['u'],
                                       source='Customer archive' if story else platform, kind=kind))
    for s in releases['sources']:
        if s['vendor'] != 'Databricks':
            sources[s['vendor']] = dict(url=s['url'], checked=releases['generated'],
                                        failed=s['status'] != 'ok', weekly=True)
    for r in releases['releases']:
        if r['vendor'] == 'Databricks':
            continue
        items[(r['vendor'], r['url'])] = dict(platform=r['vendor'], title=r['title'], date=r['date'],
            url=r['url'], source=r['vendor'], kind='Releases' if r['kind']=='release' else 'Blogs')
    ends = [dict(title=p['name']+' '+str(p['next_eol']['cycle']), date=p['next_eol']['eol'],
                 url=p['vendor_link'] or p['source']) for p in read(data/'lifecycle.json')['products']
            if p.get('next_eol') and p['next_eol'].get('eol')]
    for row in [*items.values(), *ends]:
        if not urlsplit(row['url']).hostname or not row['url'].startswith('https://') or not row['title']:
            raise ValueError(row)
    (data/'platform-cloud.json').write_text(json.dumps(dict(items=list(items.values()), sources=sources,
        ends=ends), ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf8')


if __name__ == '__main__':
    build()
