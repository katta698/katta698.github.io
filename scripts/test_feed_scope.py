import datetime as dt
import unittest
from fetch_platform_news import VENDOR_RSS, feeds, selected
from check_reader_health import check


class Schedule(unittest.TestCase):
    def test_partition_and_rescue(self):
        now = dt.datetime.now(dt.timezone.utc)
        fresh = dict(checked=now.isoformat(), failed=False)
        names = {row[2] for row in feeds(set())}
        vendor = {n for n in names if selected('vendor-rss', n, fresh, now)}
        github = {n for n in names if selected('github', n, fresh, now)}
        self.assertEqual(vendor, VENDOR_RSS)
        self.assertEqual(len(vendor), 3)
        self.assertEqual(github, names-vendor)
        for n in vendor:
            for entry in ({}, dict(fresh, failed=True), dict(fresh, checked='bad'),
                          dict(fresh, checked=(now-dt.timedelta(hours=16)).isoformat())):
                self.assertTrue(selected('github', n, entry, now))
            self.assertTrue(selected('all', n, fresh, now))
            news = dict(items=[], sources={n:dict(fresh,failed=True)})
            self.assertIn(n+' refresh failed', check(news,dict(items=[],sources={}),now))
