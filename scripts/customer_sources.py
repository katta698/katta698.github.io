"""Dated official customer coverage. Keep rolling feeds across refreshes."""
import datetime as dt
import json
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from news_tag import tag
import google_customer_directory as directory

AWS = 'solution-case-studies-cards-interactive-customer-references'
MS = 'https://www.microsoft.com/msstoreapiprod/api/customerstoriessearch'
GOOGLE = 'https://cloudblog.withgoogle.com/topics/customers/rss/'
TODAY = dt.datetime.now(dt.timezone.utc).date()


def read(url):
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; CloudStoryIndex/1.0)'}), timeout=25) as response:
        return response.read().decode('utf-8')


def clean(value):
    return ' '.join(unescape(re.sub('<[^>]*>', ' ', value or '')).split())


def link(url):
    # Remove only known campaign fields. Video IDs and other query data matter.
    path, mark, fragment = url.strip().partition('#')
    base, _, query = path.partition('?')
    args = [a for a in query.split('&') if a and not re.match(r'^(did|trk|msockid|utm_\w+)=', a, re.I)]
    return base + ('?' + '&'.join(args) if args else '') + mark + fragment


def story(cloud, date, title, url, summary, customer='', industry=''):
    return dict(c=cloud, d=date, t=clean(title), u=link(url), st=clean(summary)[:420],
                k='story', customer=customer, industry=industry, s=[], approx=0)


def aws_card(item):
    f = item['item']['additionalFields']
    href = f.get('ctaLink') or f.get('primaryCTALink')
    if not href:
        return
    # Prefer the story date over a later directory republication timestamp.
    day = (f.get('date') or f.get('publishedDate') or '')[:10]
    return story('aws', day, f.get('title') or f.get('heading'),
                 urljoin('https://aws.amazon.com/', href), f.get('body'), clean(f.get('mediaAlt')))


def google():
    for item in ET.fromstring(read(GOOGLE)).findall('./channel/item'):
        day = parsedate_to_datetime(item.findtext('pubDate')).date()
        yield story('gcp', day.isoformat(), item.findtext('title'), item.findtext('link'),
                    item.findtext('description'))


def reconcile(stats, cards, urls):
    stats.update(returned=len(cards), unique_links=len(set(urls)))
    gap = stats['reported'] - len(cards)
    if abs(gap) > stats['reported'] * .1:
        raise ValueError('Large customer directory discrepancy: %s' % stats)
    if gap:
        print('::warning::Customer directory count differs from returned cards: %s' % stats)


def google_directory(stats):
    cards = list(directory.cards(stats))
    reconcile(stats, cards, [link(x[4]) for x in cards])
    for row in cards:
        groups = {f[0]: [clean(v[1]) for v in f[1] if v[1]] for f in row[7] or []}
        # The search timestamp is shared by 1,056 records including 2013 posts.
        # Do not present it as a publication date.
        r = story('gcp', '', row[1], row[4], row[2], industry=', '.join(groups.get(2, [])))
        # Historic Blogger permalinks supply a year even when the directory doesn't.
        dated = re.match(r'https?://(?:googlecloudplatform.blogspot.com|cloudplatform.googleblog.com)/(20[12]\d)/[01]\d/', r['u'])
        if dated:
            r.update(d=dated[1] + '-01-01', approx=1)
        r['s'] = groups.get(3, [])
        yield r


def microsoft_cards(stats):
    skip = 0
    while True:
        query = dict(products='product:azure', product='product:azure',
                     locale='en-ww', top=100, skip=skip)
        request = Request(MS, json.dumps(query).encode(), {'Content-Type':'application/json'})
        with urlopen(request, timeout=35) as response:
            data = json.load(response)
        stats['reported'] = data['totalCount']
        if data['skip'] != skip or not data['cards']:
            raise ValueError('Incomplete Microsoft search response')
        yield from data['cards']
        if not data['hasMorePages']:
            break
        # Search removes some cards after pagination. Advance by the requested page size.
        skip += query['top']
        if skip >= data['totalCount']:
            break


def microsoft_date(page):
    stamp = re.search(r'data-oc-token-text>\s*(\d{1,2}/\d{1,2}/(?:20)?\d{2}|20\d{2}/\d{1,2}/\d{1,2}|[A-Za-z]+ \d{1,2}, 20\d{2})\s*<', page)
    if not stamp:
        return ''
    fmt = '%B %d, %Y'
    if re.match(r'^20\d{2}/', stamp[1]):
        fmt = '%Y/%m/%d'
    elif '/' in stamp[1] and len(stamp[1].split('/')[-1]) == 2:
        fmt = '%m/%d/%y'
    elif '/' in stamp[1]:
        fmt = '%d/%m/%Y' if int(stamp[1].split('/')[0]) > 12 else '%m/%d/%Y'
    return dt.datetime.strptime(stamp[1], fmt).date().isoformat()


def azure(previous, stats):
    # Microsoft search _ts is an index timestamp. Use the public article date only.
    # Backfill a bounded batch each refresh and reuse verified dates across runs.
    budget = 24
    cards = list(microsoft_cards(stats))
    reconcile(stats, cards, [card['name'] for card in cards])
    for card in cards:
        slug = card['name']
        if not re.fullmatch(r'[\w()-]+', slug):
            continue
        url = 'https://www.microsoft.com/en/customers/story/' + slug
        day = previous.get(url, {}).get('d','')
        unavailable = previous.get(url, {}).get('unavailable', False)
        if not day and budget:
            budget -= 1
            try:
                day = microsoft_date(read(url))
                unavailable = False
            except (OSError, ValueError) as exc:
                if getattr(exc, 'code', None) in (404, 410):
                    unavailable = True
                print('::warning::Unable to date %s (%s)' % (url, exc))
        f = card['content']
        customer = f.get('image',{}).get('slot',{}).get('badge',{}).get('icon',{}).get('alt','')
        industries = ', '.join(clean(i['text']) for i in f.get('industries',[]))
        r = story('azure', day, f['title'], url, '', clean(customer), industries)
        if unavailable:
            r['unavailable'] = True
        products = f.get('footer',{}).get('relatedProducts',{}).get('products',[])
        r['s'] = [clean(p['label']) for p in products if p.get('label')]
        yield r


def combine(rows, out, audit):
    # Latest provider records take precedence over legacy AWS year-only duplicates.
    merged = {}
    for path in sorted(Path(out).glob('*.json')):
        if path.name == 'index.json':
            continue
        for r in json.loads(path.read_text(encoding='utf8'))['items']:
            if r['c'] in ('azure', 'gcp', 'aws'):
                merged[r['u']] = r
    audit['Microsoft Azure'] = {}
    audit['Google Cloud directory'] = {}
    for r in google_directory(audit['Google Cloud directory']):
        if r.get('approx') and merged.get(r['u'], {}).get('approx', True):
            try:
                html = read(r['u'].replace('http:', 'https:'))
                stamp = re.search(r"itemprop='datePublished'>([^<]+)", html)
                if stamp:
                    date = dt.datetime.strptime(stamp[1].strip(), '%A, %B %d, %Y').date()
                    r.update(d=date.isoformat(), approx=0)
                else:
                    iso = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
                    if iso:
                        r.update(d=dt.date.fromisoformat(iso[1]).isoformat(), approx=0)
            except (OSError, ValueError) as exc:
                print('::warning::Google story date unavailable: %s' % exc)
        rows.append(r)
    for provider, fetch in [('azure', lambda: azure(merged, audit['Microsoft Azure'])), ('gcp', google)]:
        batch = list(fetch())
        if not batch or len(batch) < (100 if provider == 'azure' else 1):
            raise ValueError('Truncated customer source: ' + provider)
        if not any(r['t'] and r['d'] and r['d'] <= TODAY.isoformat() and r['u'].startswith('https://') for r in batch):
            raise ValueError('Empty customer source: ' + provider)
        rows.extend(batch)
    for r in rows:
        u = urlsplit(r['u'])
        if not r['t'] or u.scheme not in ('https','http') or not u.hostname or not re.fullmatch(r'[a-z0-9.-]+', u.hostname):
            continue
        if u.hostname.endswith('youtube.com') and u.path == '/watch' and 'v=' not in u.query:
            continue
        if r['d'] and dt.date.fromisoformat(r['d']) > TODAY:
            continue
        old = merged.get(r['u'])
        if old and old['d'] and (not r['d'] or (r.get('approx') and not old.get('approx'))):
            continue
        r['s'] = sorted(set(r['s'] + tag(r['c'], {'headline': r['t']})[0]))
        if old and old.get('industry') and not r.get('industry'):
            r['industry'] = old['industry']
        merged[r['u']] = r
    coverage = {}
    for cloud in ('aws','azure','gcp'):
        group = [r for r in merged.values() if r['c']==cloud]
        newest = max(r['d'] for r in group if r['d'] and not r.get('approx'))
        stale = (TODAY - dt.date.fromisoformat(newest)).days > 90
        if stale:
            print('::warning::Latest indexed %s customer story is %s' % (cloud, newest))
        coverage[cloud] = dict(count=len(group), unavailable=sum(bool(r.get('unavailable')) for r in group), earliest=min(r['d'][:4] if r.get('approx') else r['d'] for r in group if r['d']), undated=sum(not r['d'] for r in group), newest=newest, stale=stale)
    print(coverage)
    return list(merged.values()), coverage
