"""Update the static English AWS Blogs index. Use --backfill for older records."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / 'intelligence/aws-daily'
API = 'https://aws.amazon.com/api/dirs/items/search?'
SIZE = 1000
CAP = 10000
CATEGORY = 'blog-posts#category#'
CATEGORIES = '''
analytics application-integration architecture artificial-intelligence blockchain
aws-cloud-financial-management compute containers database developer-tools devops
end-user-computing game-development high-performance-computing internet-of-things
management-tools media-services migration-solutions mobile-services
networking-content-delivery quantum-technologies robotics satellite
security-identity-compliance serverless storage supply-chain sustainability
'''.split()
POST_TYPES = 'announcements technical-how-to thought-leadership customer-solutions partner-solutions best-practices'.split()
INDUSTRIES = 'automotive cpg energy financial-services healthcare manufacturing entertainment retail telecommunications travel-and-hospitality'.split()


def search(page=0, order='desc', tag=None, size=SIZE):
    params = {'item.directoryId': 'blog-posts', 'item.locale': 'en_US',
              'sort_by': 'item.additionalFields.createdDate', 'sort_order': order,
              'size': size, 'page': page}
    if tag:
        params['tags.id'] = tag
    for attempt in range(3):
        try:
            with urlopen(API + urlencode(params), timeout=35) as response:
                result = json.load(response)
            if 'totalHits' not in result['metadata']:
                raise ValueError('AWS search response lacks a result count')
            return result
        except HTTPError as error:
            if (error.code != 429 and error.code < 500) or attempt == 2:
                raise
            delay = error.headers.get('Retry-After', '')
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            delay = ''
        time.sleep(min(60, int(delay)) if delay.isdigit() else 2 ** attempt)


def collect(order='desc', tag=None, pages=1):
    first = search(order=order, tag=tag)
    total = first['metadata']['totalHits']
    count = min(pages, (min(total, CAP) + SIZE - 1) // SIZE)
    rows = first['items']
    for page in range(1, count):
        reply = search(page, order, tag)
        if not reply['items']:
            raise ValueError(f'AWS search ended unexpectedly for {tag or order} at page {page}')
        rows.extend(reply['items'])
    return total, rows


def text(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value or '')).split())


def normalize(row):
    item = row['item']
    if item.get('locale') != 'en_US':
        return
    fields = item['additionalFields']
    url = urlsplit(fields.get('link') or '')
    date = fields.get('createdDate', '')[:10]
    title = text(fields.get('title'))
    if (url.scheme != 'https' or url.netloc != 'aws.amazon.com'
            or not url.path.startswith('/blogs/') or not date or not title):
        return
    datetime.fromisoformat(date)
    return {
        'url': urlunsplit(('https', 'aws.amazon.com', url.path.rstrip('/') + '/', '', '')),
        'title': title,
        'date': date,
        'source': url.path.split('/')[2],
        'summary': text(fields.get('postExcerpt'))[:420],
        'tags': sorted({t['name'] for t in row.get('tags', [])
                        if t['id'].startswith(CATEGORY)}),
    }


def write_json(path, contents):
    encoded = json.dumps(contents, ensure_ascii=False, separators=(',', ':')) + '\n'
    if path.exists() and path.read_text(encoding='utf-8') == encoded:
        return
    temporary = path.with_suffix('.tmp')
    temporary.write_text(encoded, encoding='utf-8')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backfill', action='store_true')
    parser.add_argument('--seed', action='store_true', help='Include the oldest 1,000 entries')
    args = parser.parse_args()
    store = ROOT / 'archive'
    store.mkdir(exist_ok=True)
    existing = ROOT / 'archive.json'
    previous = json.loads(existing.read_text()) if existing.exists() else {}
    inventory = {}
    for path in sorted(store.glob('[0-9][0-9][0-9][0-9].json')):
        inventory.update((post['url'], post) for post in json.loads(path.read_text()))
    total, rows = collect(pages=CAP // SIZE if args.backfill else 1)
    sources = [('recent', rows)]
    if args.seed or args.backfill:
        sources.append(('oldest', collect('asc', pages=CAP // SIZE if args.backfill else 1)[1]))
    if args.backfill:
        tags = ([CATEGORY + name for name in CATEGORIES]
                + ['blog-posts#category-post-types#' + name for name in POST_TYPES]
                + ['blog-posts#category-industries#' + name for name in INDUSTRIES])
        with ThreadPoolExecutor(max_workers=4) as pool:
            batches = pool.map(lambda tag: collect(tag=tag, pages=CAP // SIZE)[1], tags)
            sources.extend(zip(tags, batches))
    refreshed = set()
    for _, batch in sources:
        for row in batch:
            post = normalize(row)
            if post and post['url'] not in refreshed:
                inventory[post['url']] = post
                refreshed.add(post['url'])

    years = {}
    for post in sorted(inventory.values(), key=lambda p: (p['date'], p['url']), reverse=True):
        years.setdefault(post['date'][:4], []).append(post)
    for year, posts in years.items():
        write_json(store / f'{year}.json', posts)
    # Keep all known URLs if AWS removes a record or its search window shrinks.
    write_json(existing, {'years': list(years), 'count': len(inventory), 'directoryCount': total,
                          'backfilled': bool(args.backfill or previous.get('backfilled')),
                          'tags': sorted({tag for post in inventory.values() for tag in post['tags']}),
                          'checked': datetime.now(timezone.utc).isoformat(timespec='seconds')})
    print(f'Indexed {len(inventory):,} distinct URLs from {total:,} reported directory entries')


if __name__ == '__main__':
    main()
