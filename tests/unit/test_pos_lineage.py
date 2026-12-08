import unittest

from src.utils.lineage import (
    pos_occurrence_key,
    pos_business_key,
    pos_batch_id,
    web_occurrence_key,
    web_batch_id
)


class TestPOSLineage(unittest.TestCase):

    def setUp(self):
        self.checksum = "a" * 64

    def test_deterministic_occurrence(self):
        key = pos_occurrence_key(self.checksum, 1)
        self.assertEqual(
            key, pos_occurrence_key(self.checksum, 1)
        )

    def test_distinct_occurrences(self):
        self.assertNotEqual(
            pos_occurrence_key(self.checksum, 1),
            pos_occurrence_key(self.checksum, 2)
        )

    def test_namespace_isolation(self):
        self.assertNotEqual(
            pos_occurrence_key(self.checksum, 1),
            web_occurrence_key(self.checksum, 1)
        )

        self.assertNotEqual(
            pos_batch_id(self.checksum, 1, 100, "1.0"),
            web_batch_id(self.checksum, 1, 100, "1.0")
        )

    def test_business_key(self):
        key = pos_business_key("TXN001", "1")

        self.assertEqual(
            key, pos_business_key("TXN001", "1")
        )

        self.assertNotEqual(
            key, pos_business_key("TXN001", "2")
        )

    def test_deterministic_batch(self):
        key = pos_batch_id(self.checksum, 1, 100, "1.0")

        self.assertEqual(
            key,
            pos_batch_id(self.checksum, 1, 100, "1.0")
        )

    def test_contract_change(self):
        self.assertNotEqual(
            pos_batch_id(self.checksum, 1, 100, "1.0"),
            pos_batch_id(self.checksum, 1, 100, "2.0")
        )

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            pos_occurrence_key("invalid", 1)

        with self.assertRaises(ValueError):
            pos_occurrence_key(self.checksum, 0)

        with self.assertRaises(ValueError):
            pos_business_key("", "1")

        with self.assertRaises(ValueError):
            pos_batch_id(self.checksum, 100, 1, "1.0")


if __name__ == "__main__":
    unittest.main()
