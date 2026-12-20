"""Refresh the data platform reader. Standard library only."""
import concurrent.futures
import datetime as dt
import html
import json
import os
import re
import sys
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

OUT = Path(__file__).resolve().parents[1] / 'data' / 'platform-news.json'
TODAY = dt.datetime.now(dt.timezone.utc).date()
DB = 'https://www.databricks.com'
INV = 'https://investors.snowflake.com'
DBDOC = 'https://docs.databricks.com/aws/en/release-notes/product/'
SFDOC = 'https://docs.snowflake.com/en/release-notes/new-features'


def get(url):
    request = Request(url, headers={'User-Agent': 'JayanthKatta-DataReader/1.0'})
    token = os.environ.get('ADVISORY_TOKEN')
    if token and url.startswith('https://api.github.com/repos/'):
        request.add_unredirected_header('Authorization', 'Bearer ' + token)
    with urlopen(request, timeout=25) as response:
        return response.read().decode('utf8')


def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]*>', '', s)).replace('\u200b', '').split())


def record(url, title, day=''):
    if urlsplit(url).scheme != 'https' or not clean(title):
        raise ValueError('Invalid source link or title')
    if day:
        dt.date.fromisoformat(day)
    return dict(url=url, title=clean(title), date=day)


def db_article(url):
    page = get(url)
    def value(field):
        match = re.search('property="' + field + '" content="([^"]+)"', page)
        return match[1] if match else ''
    title = value('og:title')
    stamp = re.search(r'data-cy="timestamp">([A-Za-z]+ \d+, \d{4})<', page)
    meta = re.search(r'\d+/\d+/\d{4}', value('article:published_time'))
    day = ''
    if stamp:
        day = dt.datetime.strptime(stamp[1], '%B %d, %Y').date().isoformat()
    elif meta:
        day = dt.datetime.strptime(meta[0], '%m/%d/%Y').date().isoformat()
    return record(url, title, day)


def directory(kind, old):
    folder, prefix = ('en-customer', '/customers/') if kind == 'Customers' else ('press-releases', '/company/newsroom/press-releases/')
    root = DB + '/' + folder + '-assets/sitemap/'
    urls = []
    for sitemap in re.findall(r'<loc>(.*?)</loc>', get(root + 'sitemap-index.xml')):
        if sitemap.startswith(root):
            urls.extend(u for u in re.findall(r'<loc>(.*?)</loc>', get(sitemap))
                        if u.startswith(DB + prefix) and u.rsplit('/', 1)[1] not in
                        ('gen-ai', 'your-ai', 'champions-program', 'solutions-accelerator-general'))
    if not urls:
        raise ValueError('Directory empty')
    pending = [u for u in dict.fromkeys(urls) if u not in old][:40]
    records = []
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for future in concurrent.futures.as_completed([pool.submit(db_article, u) for u in pending]):
            try:
                records.append(future.result())
            except Exception as error:
                print('::warning::Databricks article:', error)
    if pending and not records:
        raise ValueError('No readable pages')
    return records


def rss(url):
    for item in ElementTree.fromstring(get(url)).findall('./channel/item'):
        if not clean(item.findtext('title') or ''):
            continue
        link = item.findtext('link').split('?source=')[0]
        yield record(link, item.findtext('title'), parsedate_to_datetime(item.findtext('pubDate')).date().isoformat())


def db_releases():
    months = list(dict.fromkeys(re.findall(r'href=["\x27]?(/aws/en/release-notes/product/\d{4}/[a-z]+)(?=["\x27 >])', get(DBDOC))))
    for month in months[:3]:
        url = 'https://docs.databricks.com' + month
        page = get(url).split('<article>', 1)[-1].split('</article>')[0]
        for section in page.split('<h2 ')[1:]:
            anchor = re.search(r'id="?([\w-]+)', section)
            date = re.search(r'([A-Za-z]+ \d{1,2}, 20\d\d)', clean(section.split('</h2>')[-1])[:38])
            if date and anchor:
                title = section.split('>', 1)[1].split('</h2>')[0]
                yield record(url + '#' + anchor[1], title, dt.datetime.strptime(date[1], '%B %d, %Y').date().isoformat())


def sf_releases():
    page = get(SFDOC)
    archive = re.search(r'href="(/release-notes/new-features-20\d\d)"', page.split('<article')[-1])
    pages = [page]
    if archive:
        pages.append(get('https://docs.snowflake.com/en'+archive[1]))
    for page in pages:
        article = page.split('<article', 1)[-1].split('</article>')[0]
        for path, title in re.findall(r'<a href="(/release-notes/[^"]+)">([^<]+)</a>', article):
            day = re.search(r'/other/(20\d\d-\d\d-\d\d)', path)
            if day:
                yield record('https://docs.snowflake.com/en'+path, re.sub(r'^\w+ \d+, 20\d\d: ', '', title), day[1])
            elif re.fullmatch(r'/release-notes/\d{4}/\d+_\d+',path):
                date = re.search(r'([A-Z][a-z]{2} \d{1,2}, 20\d\d)', title)
                if date:
                    yield record('https://docs.snowflake.com/en'+path, title, dt.datetime.strptime(date[1], '%b %d, %Y').date().isoformat())


def sf_news():
    url = (INV + '/feed/PressRelease.svc/GetPressReleaseList?LanguageId=1&bodyType=0&pressReleaseDateFilter=3'
           '&categoryId=1cb807d2-208f-4bc3-9133-6a9ad45ac3b0&pageSize=-1&pageNumber=0&tagList=&includeTags=true')
    for item in json.loads(get(url))['GetPressReleaseListResult']:
        if item['LinkToDetailPage'].startswith('/news/'):
            yield record(INV + item['LinkToDetailPage'], item['Headline'],
                         dt.datetime.strptime(item['PressReleaseDate'][:10], '%m/%d/%Y').date().isoformat())


def bulletins(repo):
    url = 'https://api.github.com/repos/' + repo + '/security-advisories?per_page=100'
    for advisory in json.loads(get(url)):
        if not advisory.get('withdrawn_at'):
            yield record(advisory['html_url'], advisory['ghsa_id'] + ' · ' + advisory['summary'], advisory['published_at'][:10])


def tags(url):
    for entry in ElementTree.fromstring(get(url)).findall('{*}entry'):
        title = entry.findtext('{*}title')
        if not re.search(r'(?i)(?:alpha|beta|nightly|preview|tentative|[-.]rc)', title):
            yield record(entry.find('{*}link').get('href'), title, entry.findtext('{*}updated')[:10])


SQLITE = 'https://sqlite.org/changes.html'


def sqlite_changes():
    for anchor, date, version in re.findall(
            r'<a name="(version_[\d_]+)"></a>\s*<h3>(20\d\d-\d\d-\d\d) \(([\d.]+)\)', get(SQLITE)):
        yield record(SQLITE+'#'+anchor, 'SQLite '+version, date)


def additional():
    yield 'SQLite','Releases','SQLite change history',SQLITE,sqlite_changes
    for name, url in {
        'Oracle Database':'https://blogs.oracle.com/database/rss',
        'SQL Server':'https://techcommunity.microsoft.com/t5/s/gxcuf89792/rss/board?board.id=SQLServer',
        'MySQL':'https://blogs.oracle.com/mysql/rss',
        'MariaDB':'https://mariadb.org/feed/',
        'Redis':'https://redis.io/blog/feed/',
        'Power BI':'https://powerbi.microsoft.com/en-us/blog/feed/',
        'Tableau':'https://www.tableau.com/blog/feed',
        'Fivetran':'https://www.fivetran.com/blog/rss.xml',
    }.items():
        yield name,'Blogs',name+' blog',url,lambda url=url: rss(url)
    for name, repo in {
        'Apache Cassandra':'apache/cassandra','CockroachDB':'cockroachdb/cockroach',
        'Weaviate':'weaviate/weaviate','Qdrant':'qdrant/qdrant','Milvus':'milvus-io/milvus',
        'Airbyte':'airbytehq/airbyte','TimescaleDB':'timescale/timescaledb',
        'Neo4j':'neo4j/neo4j','Redis':'redis/redis','MongoDB':'mongodb/mongo',
        'Elastic':'elastic/elasticsearch','Pinecone':'pinecone-io/pinecone-python-client',
        'Confluent':'confluentinc/confluent-kafka-python',
    }.items():
        url='https://github.com/'+repo+'/releases.atom'
        label = name+(' Python client' if name in ('Pinecone','Confluent') else '')
        yield name,'Releases',label+' releases',url,lambda url=url,label=label: (
            dict(r,title=label+' · '+r['title']) for r in tags(url))


def feeds(old):
    yield from additional()
    fabric = 'https://blog.fabric.microsoft.com/en-us/blog/feed/'
    yield 'Microsoft Fabric', 'Blogs', 'Fabric Updates Blog', fabric, lambda: rss(fabric)
    pg = 'https://www.postgresql.org/news.rss'
    yield 'PostgreSQL', 'News', 'PostgreSQL news', pg, lambda: rss(pg)
    for name, repo in [('ClickHouse','ClickHouse/ClickHouse'), ('Dagster','dagster-io/dagster')]:
        url = 'https://github.com/'+repo+'/releases.atom'
        yield name, 'Releases', name+' tags', url, lambda url=url: tags(url)

    yield 'Databricks', 'Releases', 'Databricks on AWS', DBDOC, db_releases
    yield 'Databricks', 'Blogs', 'Databricks blog', DB+'/feed', lambda: rss(DB+'/feed')
    yield 'Databricks', 'News', 'Databricks newsroom', DB+'/company/newsroom/press-releases', lambda: directory('News', old)
    yield 'Databricks', 'Customers', 'Databricks customers', DB+'/customers', lambda: directory('Customers', old)
    yield 'Snowflake', 'Releases', 'Snowflake docs', SFDOC, sf_releases
    yield 'Snowflake', 'News', 'Snowflake newsroom', INV+'/news/default.aspx', sf_news
    yield 'Snowflake', 'Blogs', 'Snowflake Builders · community', 'https://medium.com/snowflake', lambda: rss('https://medium.com/feed/snowflake')
    for name, repo in [('Databricks','databricks/databricks-sdk-py'), ('Databricks','databricks/databricks-jdbc'),
                       ('Databricks','databricks/databricks-sql-python'), ('Databricks','databricks/cli'),
                       ('Snowflake','snowflakedb/snowflake-jdbc'), ('Snowflake','snowflakedb/snowflake-connector-python')]:
        yield name, 'Security', repo.split('/')[1], 'https://github.com/'+repo+'/security/advisories', lambda repo=repo: bulletins(repo)


# The independent vendor-rss schedule runs at 03:15, 11:15 and 19:15 UTC.
# GitHub runners receive 403s from these feeds. Rescue a missed cycle after 16h.
VENDOR_RSS = frozenset(('Oracle Database blog', 'MySQL blog', 'Tableau blog'))


def selected(scope, name, entry, now):
    if scope == 'vendor-rss':
        return name in VENDOR_RSS
    if scope == 'all' or name not in VENDOR_RSS:
        return True
    if entry.get('failed') is not False:
        return True
    try:
        age = now - dt.datetime.fromisoformat(entry['checked'].replace('Z', '+00:00'))
    except (KeyError, TypeError, ValueError, AttributeError):
        return True
    return not dt.timedelta(0) <= age < dt.timedelta(hours=16)


def refresh(scope='all'):
    previous = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    items = {r['url']:r for r in previous.get('items', [])}
    old = set(items)
    sources = previous.get('sources', {})
    failures = []
    instant = dt.datetime.now(dt.timezone.utc)
    now = instant.strftime('%Y-%m-%dT%H:%M:%SZ')
    for platform, kind, source, url, fetch in feeds(old):
        if not selected(scope, source, sources.get(source, {}), instant):
            continue
        try:
            batch = list(fetch())
            if not batch and kind != 'Security' and (source not in ('Databricks customers','Databricks newsroom') or not any(r['source']==source for r in items.values())):
                raise ValueError('No usable records')
            if not batch and (kind in ('Releases','Blogs') or source=='Snowflake newsroom'):
                raise ValueError('Unexpected empty feed')
            if source=='Databricks blog':
                history = json.loads((OUT.parent/'releases.json').read_text(encoding="utf-8"))['releases']
                batch += [record(x['url'], x['title'], x['date']) for x in history if x['vendor']==platform and x['kind']=='blog']
            if kind=='Security':
                if not batch and any(v['source']==source for v in items.values()):
                    raise ValueError('Advisory history unexpectedly empty')
                items = {k:v for k,v in items.items() if v['source']!=source}
            for row in batch:
                if row['date'] > TODAY.isoformat():
                    continue
                # A named customer deployment in the newsroom is one story, not two rows.
                category = kind
                if source=='Snowflake newsroom' and re.search(
                    r'^(Unlimitail |Thomson Reuters |Sanofi |U.S. Figure Skating |United Rentals |USA Bobsled/Skeleton |Canva )|^.{2,55} (chooses|selects|deploys|adopts|taps) Snowflake\b', row['title'], re.I):
                    category = 'Customers'
                items[row['url']] = dict(row, platform=platform, kind=category, source=source)
            sources[source] = dict(url=url, platform=platform, checked=now, failed=False)
            print(source,len(batch),flush=True)
        except Exception as exc:
            failures.append(source)
            print('::warning::%s: %s' % (source,exc),flush=True)
            sources[source] = dict(url=url, platform=platform, checked=sources.get(source,{}).get('checked'), failed=True)
    if not items or len(failures)==len(sources):
        raise RuntimeError('No sources available')
    rows = sorted(items.values(), key=lambda x:(x['date'],x['title']), reverse=True)
    tmp = OUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(sources=sources,items=rows),ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
    tmp.replace(OUT)
    return int(bool(failures))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--scope', choices=('all', 'github', 'vendor-rss'), default='all')
    sys.exit(refresh(parser.parse_args().scope))
