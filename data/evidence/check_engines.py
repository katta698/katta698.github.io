"""Run with Python 3 and Docker. Uses disposable containers without external networking."""
import concurrent.futures
import datetime
import json
import subprocess
import time

IMAGES = ['postgres:16-alpine','mongo:8.0','redis:7-alpine','neo4j:5.26-community']
DIGESTS = ['38fc304aa5b136f221507ef048367b45c83eb46f171b72bb944de128966a79d6', 'a41c17abd625b1417858c7c316906cf295f219a8d2fa19340b96be04b3233908', '7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe', '11840c0d05d796e092205eea604aec64d447e3f259fb7bde105d0adc14c8dd4f']
SQL = """WITH sold AS (
  UPDATE inventory SET qty = qty - 1
  WHERE sku = 'H7' AND qty > 0
  RETURNING sku, price
)
INSERT INTO orders (customer, sku, total)
SELECT 'Maya', sku, price FROM sold
RETURNING id;"""
DOC = 'db.products.findOne({ _id: "H7" })'
CYPHER = """MATCH (a:Customer {name:'Maya'})
  -[:USED]->(d:Device)<-[:USED]-(b:Customer)
WHERE a <> b
RETURN DISTINCT b.name, d.id"""


def docker(*args):
    return subprocess.run(['docker', *args], capture_output=True, text=True,
                          check=True, timeout=180).stdout.strip()


def test(i):
    image = IMAGES[i].split(':')[0] + '@sha256:' + DIGESTS[i]
    env = [['-e','POSTGRES_PASSWORD=temporary'], [], [],
           ['-e','NEO4J_AUTH=none','-e','NEO4J_server_memory_heap_initial__size=256m','-e','NEO4J_server_memory_heap_max__size=512m',
            '-e','NEO4J_server_memory_pagecache_size=128m']][i]
    cid = docker('run','-d','--rm','--network=none',*env,image)
    def run(*args):
        return docker('exec',cid,*args)
    try:
        client = [['psql','-U','postgres','-h','127.0.0.1','-qAt','-v','ON_ERROR_STOP=1','-c'],
                  ['mongosh','--quiet','--eval'],['redis-cli','--raw'],
                  ['cypher-shell','-a','bolt://localhost:7687','--format','plain']][i]
        def query(*args):
            return run(*client,*args)
        for attempt in range(25):
            try:
                version = query(['show server_version','db.version()','INFO','CALL dbms.components() YIELD versions RETURN versions[0]'][i])
                break
            except subprocess.CalledProcessError:
                if attempt == 24:
                    raise
                time.sleep(1)
        if i == 0:
            query("CREATE TABLE inventory(sku text primary key, qty int, price int); INSERT INTO inventory VALUES('H7',1,120); CREATE TABLE orders(id int generated always as identity(start with 103), customer text, sku text, total int)")
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                ids = list(pool.map(query,[SQL,SQL.replace('Maya','Leo')]))
            actual = [sorted(ids),query('SELECT qty FROM inventory'),query('SELECT count(*),sum(total) FROM orders')]
            expected = [['','103'],'0','1|120']
        elif i == 1:
            expected = dict(_id='H7',name='Studio headphones',price=120,specs=dict(wireless=True,battery_hours=32),colors=['Sand','Black'])
            actual = json.loads(query('db.products.insertOne('+json.dumps(expected)+');print(JSON.stringify('+DOC+'))'))
        elif i == 2:
            version = next(line for line in version.splitlines() if line.startswith('redis_version:')).split(':')[1]
            for key in ['cart:maya','cart:leo']:
                query('SET',key,'{"H7":1}')
            def carts():
                return [query('GET',key) for key in ['cart:maya','cart:leo']]
            actual = carts()
            query('DEL','cart:maya')
            actual.extend(carts()+[query('EXISTS','cart:maya')])
            expected = ['{"H7":1}','{"H7":1}','','{"H7":1}','0']
        else:
            version = version.splitlines()[-1].strip('"')
            query("CREATE (:Customer {name:'Maya'})-[:USED]->(d:Device {id:'D7'})<-[:USED]-(:Customer {name:'Noor'}), (:Customer {name:'Leo'})-[:USED]->(:Device {id:'D9'})")
            actual = query(CYPHER).splitlines()[1:]
            expected = ['"Noor", "D7"']
        if actual != expected:
            raise ValueError((image,expected,actual))
        return dict(image=image,digest=docker('image','inspect','--format','{{index .RepoDigests 0}}',image),version=version,expected=expected,actual=actual)
    except subprocess.CalledProcessError as err:
        raise RuntimeError(err.stderr[-500:]) from err
    finally:
        docker('stop','-t','3',cid)


if __name__ == '__main__':
    results = [test(i) for i in range(4)]
    print(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),results=results),indent=2))
