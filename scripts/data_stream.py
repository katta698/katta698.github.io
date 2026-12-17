"""Build a compact index from the site's cloud, project and lifecycle archives."""
import json
from platform_catalog import NAMES
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CLOUDS = {
    'aws': ('Amazon Redshift', r'\bRedshift\b', 'https://aws.amazon.com/redshift/whats-new/'),
    'azure': ('Microsoft Fabric', r'\b(?:Microsoft Fabric|OneLake|Fabric (?:Data Factory|Warehouse|Lakehouse|Real-Time Intelligence))\b', 'https://learn.microsoft.com/en-us/fabric/fundamentals/whats-new'),
    'gcp': ('BigQuery', r'\bBigQuery\b', 'https://docs.cloud.google.com/bigquery/docs/release-notes'),
}


# Additional mentions can qualify for multiple filters but count only once.
ALIASES = {
    'Oracle Database': r'Oracle(?: AI)? Database|Oracle DB|Oracle Autonomous|Oracle GoldenGate|Exadata|RDS (?:Custom )?for Oracle',
    'SQL Server': r'SQL Server|MSSQL', 'PostgreSQL': r'Postgres(?:QL)?',
    'Amazon Aurora': r'Amazon Aurora|Aurora (?:DB|MySQL|PostgreSQL|Serverless|DSQL)',
    'Amazon RDS': r'(?:Amazon )?RDS', 'Amazon Neptune': r'Amazon Neptune',
    'Amazon DynamoDB': r'DynamoDB', 'Azure SQL Database': r'Azure SQL Database',
    'Azure Cosmos DB': r'Cosmos DB', 'Cloud Spanner': r'Spanner',
    'Cloud Firestore': r'Firestore', 'Apache Cassandra': r'Cassandra',
    'Elastic': r'Elasticsearch', 'Apache Kafka': r'Kafka', 'Apache Spark': r'Apache Spark',
    'Apache Airflow': r'Airflow', 'Apache Flink': r'Apache Flink',
    'Apache Iceberg': r'Apache Iceberg', 'Apache Hudi': r'Apache Hudi',
    'dbt Core': r'dbt Core', 'Power BI': r'Power BI',
}
PATTERNS = {name: re.compile(r'\b(?:'+ALIASES.get(name, re.escape(name))+r')\b', re.I)
            for name in sorted(NAMES - {'BigQuery','Microsoft Fabric','Amazon Redshift'})}
MATCH = re.compile('|'.join(p.pattern for p in PATTERNS.values()), re.I)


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
    sources['Cloud archive'] = dict(url='/intelligence/whats-new/', checked=news['checked_at'])
    sources['Customer archive'] = dict(url='/intelligence/whats-new/', checked=stories['generated'])
    for path in [*sorted((base/'stories').glob('[0-9]*.json')), base/'stories/undated.json',
                 base/'news.json', base/'news-more.json', *sorted((base/'blogs').glob('[0-9]*.json'))]:
        for r in read(path)['items']:
            if r['c'] not in CLOUDS:
                continue
            platform, pattern, _ = CLOUDS[r['c']]
            story = path.parent.name == 'stories' or r.get('k') == 'story'
            text = ' '.join([r['t'], *r.get('s', []), r.get('st','') if story else ''])
            products = [platform] if re.search(pattern, text, re.I) else []
            if MATCH.search(text):
                products.extend(name for name, rx in PATTERNS.items() if rx.search(text))
            if not products or not r['u'].startswith('https://'):
                continue
            kind = 'Customers' if story else {'announcement':'Releases','release':'Releases',
                                             'blog':'Blogs','security':'Security'}.get(r.get('k'),'News')
            day = '' if r.get('approx') else r.get('d','')
            key = (r["c"], r['u'].rstrip('/'), r['t'].casefold() if 'release-notes#' in r['u'] else '')
            items.setdefault(key, dict(platform=products[0], also=products[1:], title=r['t'], date=day, url=r['u'],
                                       source='Customer archive' if story else 'Cloud archive', kind=kind))
    for s in releases['sources']:
        if s['vendor'] != 'Databricks':
            sources[s['vendor']] = dict(url=s['url'], checked=releases['generated'],
                                        failed=s['status'] != 'ok')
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
