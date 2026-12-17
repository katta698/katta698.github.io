"""Offline checks before committing refreshed platform news."""
import json
from datetime import date, datetime, timezone
from urllib.parse import urlsplit
from fetch_platform_news import OUT, feeds

archive = json.loads(OUT.read_text(encoding='utf8'))
sources = archive['sources']
expected = {name: (platform, url) for platform, _, name, url, _ in feeds(set())}
assert set(expected) == set(sources)
urls = set()
kinds = set()
for item in archive['items']:
    u = urlsplit(item['url'])
    assert u.scheme == 'https' and u.hostname in {
        'redis.io','techcommunity.microsoft.com','www.tableau.com','mariadb.org','blogs.oracle.com','wf.fivetran.com','sqlite.org',
        'docs.snowflake.com','investors.snowflake.com','www.databricks.com',
        'docs.databricks.com','medium.com','community.fabric.microsoft.com','www.postgresql.org','github.com'}
    assert item['url'] not in urls and item['title'].strip()
    urls.add(item['url'])
    assert expected[item['source']][0] == item['platform']
    if item['date']:
        assert date.fromisoformat(item['date']) <= datetime.now(timezone.utc).date()
    kinds.add((item['platform'],item['kind']))
for platform in ('Snowflake','Databricks'):
    for kind in ('News','Releases','Customers','Blogs'):
        assert (platform,kind) in kinds, (platform,kind)
print('Validated',len(urls),'links across',len(sources),'sources')
