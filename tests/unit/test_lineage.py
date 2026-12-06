import unittest

from src.utils.lineage import web_occurrence_key


class TestLineage(unittest.TestCase):

    def test_deterministic_key(self):
        checksum = "a" * 64

        self.assertEqual(
            web_occurrence_key(checksum, 1),
            web_occurrence_key(checksum, 1)
        )

    def test_distinct_records(self):
        self.assertNotEqual(
            web_occurrence_key("a" * 64, 1),
            web_occurrence_key("a" * 64, 2)
        )

    def test_distinct_files(self):
        self.assertNotEqual(
            web_occurrence_key("a" * 64, 1),
            web_occurrence_key("b" * 64, 1)
        )

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            web_occurrence_key("invalid", 1)

        with self.assertRaises(ValueError):
            web_occurrence_key("a" * 64, 0)


if __name__ == "__main__":
    unittest.main()