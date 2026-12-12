"""Run with Python after installing duckdb==1.4.3. Uses temporary synthetic data."""
import datetime
import json
import os
import tempfile
import duckdb

QUERY = """SELECT count(*) AS orders,
       sum(total) AS sales
FROM read_parquet('orders.parquet');"""
EXPORT = "COPY orders TO 'orders.parquet' (FORMAT PARQUET)"


def run():
    results = []
    with duckdb.connect() as db:
        db.execute("CREATE TABLE orders(id INTEGER, customer VARCHAR, total INTEGER)")
        db.execute("INSERT INTO orders VALUES (101,'Noor',80),(102,'Leo',60)")
        db.execute(EXPORT)
        for phase, expected in [('initial', (2,140)), ('stale', (2,140)), ('refreshed', (3,260))]:
            if phase == 'stale':
                db.execute("INSERT INTO orders VALUES (103,'Maya',120)")
            if phase == 'refreshed':
                db.execute(EXPORT)
            source = db.execute("SELECT count(*),sum(total) FROM orders").fetchone()
            actual = db.execute(QUERY).fetchone()
            if source != ((2,140) if phase == 'initial' else (3,260)) or actual != expected:
                raise ValueError((phase, source, expected, actual))
            results.append(dict(phase=phase, source=source, expected=expected, actual=actual))
    return dict(version=duckdb.__version__, utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                columns=['orders','sales_usd'], results=results)


if __name__ == '__main__':
    previous = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        try:
            os.chdir(folder)
            print(json.dumps(run(), indent=2))
        finally:
            os.chdir(previous)
