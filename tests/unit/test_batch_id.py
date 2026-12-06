import unittest

from src.utils.lineage import web_batch_id


class TestBatchId(unittest.TestCase):

    def test_deterministic_batch(self):
        args = ("a" * 64, 1, 100000, "1.0")

        self.assertEqual(
            web_batch_id(*args),
            web_batch_id(*args)
        )

    def test_distinct_batches(self):
        first = web_batch_id("a" * 64, 1, 100000, "1.0")
        second = web_batch_id("a" * 64, 100001, 200000, "1.0")

        self.assertNotEqual(first, second)

    def test_source_change(self):
        self.assertNotEqual(
            web_batch_id("a" * 64, 1, 100000, "1.0"),
            web_batch_id("b" * 64, 1, 100000, "1.0")
        )

    def test_contract_change(self):
        self.assertNotEqual(
            web_batch_id("a" * 64, 1, 100000, "1.0"),
            web_batch_id("a" * 64, 1, 100000, "2.0")
        )

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            web_batch_id("a" * 64, 100, 1, "1.0")

        with self.assertRaises(ValueError):
            web_batch_id("a" * 64, 0, 100, "1.0")