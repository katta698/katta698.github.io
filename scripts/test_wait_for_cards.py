import unittest
from unittest.mock import Mock
from wait_for_cards import cards, wait


class Readiness(unittest.TestCase):
    def test_retry_then_match(self):
        expected = [{"slug": "one"}, {"slug": "two", "title": "new"}]
        read = Mock(side_effect=[OSError(), ValueError(), [], expected[:1],
                                [{"slug": "one"}, {"slug": "other"}],
                                [{"slug": "one"}, {"slug": "two", "title": "old"}],
                                expected[::-1]])
        pause = Mock()
        wait(cards(expected), read, pause)
        self.assertEqual(pause.call_count, 6)

    def test_bad_cards(self):
        for rows in [None, {}, [{}], [{"slug": "x"}] * 2]:
            with self.assertRaises(ValueError):
                cards(rows)

    def test_deadline(self):
        with self.assertRaises(TimeoutError):
            wait(cards([{"slug": "one"}]), lambda: [], seconds=0)
