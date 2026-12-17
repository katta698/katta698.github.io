"""English case studies from the public Google Cloud customer directory.

This is the site's Show more request, not a versioned Google Cloud API.
Check pagination and response shape before allowing an archive refresh.
"""
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DIRECTORY = 'https://cloud.google.com/customers'
ENDPOINT = 'https://cloud.google.com/_/GoogleCloudUxWebAppCgcUi/data/batchexecute?rpcids=BDheQd'


def page(cursor):
    query = [None, None, None, [[1, [[None, None, 'CORPUS_TYPE_CUSTOMER_CASE_STUDY']]]],
             100, cursor, [None, None, ['en'], None, 1]]
    body = urlencode({'f.req': json.dumps([[['BDheQd', json.dumps(query), None, 'generic']]])})
    with urlopen(Request(ENDPOINT, body.encode()), timeout=40) as response:
        for line in response.read().decode().splitlines():
            if line.startswith('[["wrb.fr"'):
                envelope = json.loads(line)[0]
                if envelope[1] == 'BDheQd' and envelope[2]:
                    return json.loads(envelope[2])
    raise ValueError('Google customer directory format changed')


def cards(stats):
    cursor = None
    seen = set()
    while True:
        data = page(cursor)
        if not data[3] or not isinstance(data[8], int) or data[8] < 2000:
            raise ValueError('Unexpected Google directory response')
        stats['reported'] = data[8]
        for row in data[3]:
            if not row[1] or not row[4]:
                raise ValueError('Google customer card missing title or link')
            yield row
        cursor = data[2]
        if not cursor:
            break
        if cursor in seen or len(seen) > 100:
            raise ValueError('Google pagination did not terminate')
        seen.add(cursor)
        time.sleep(.4)
