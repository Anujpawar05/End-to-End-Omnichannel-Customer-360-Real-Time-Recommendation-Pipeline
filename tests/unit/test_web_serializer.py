import json
import unittest

from src.ingestion.web_serializer import (
    RAW_FIELDS,
    QUARANTINE_FIELDS,
    serialize_accepted,
    serialize_rejected
)


class TestWebSerializer(unittest.TestCase):

    def setUp(self):
        self.record = {
            "source_system": "web",
            "is_synthetic": False,
            "contract_version": "1.0",
            "source_file_sha256": "a" * 64,
            "source_record_ordinal": 1,
            "source_occurrence_key": "b" * 64,
            "values": [
                "2019-10-01 12:00:00 UTC",
                "view", "1000978",
                "2053013552226107603",
                "electronics", "",
                "199.90", "33869381", ""
            ],
            "errors": [],
            "warnings": ["MISSING_BRAND", "MISSING_SESSION"]
        }

    def test_accepted_serialization(self):
        row = serialize_accepted(self.record, "test_batch")

        self.assertEqual(set(row), set(RAW_FIELDS))
        self.assertEqual(row["price"], "199.90")
        self.assertEqual(row["brand"], "")
        self.assertEqual(row["batch_id"], "test_batch")
        self.assertEqual(row["source_record_ordinal"], 1)
        self.assertEqual(
            json.loads(row["warnings"]),
            self.record["warnings"]
        )

    def test_rejected_serialization(self):
        self.record["values"] = ["invalid"]
        self.record["errors"] = ["INVALID_COLUMN_COUNT"]

        row = serialize_rejected(self.record, "test_batch")

        self.assertEqual(set(row), set(QUARANTINE_FIELDS))
        self.assertEqual(
            json.loads(row["original_values"]), ["invalid"]
        )
        self.assertEqual(
            json.loads(row["errors"]), ["INVALID_COLUMN_COUNT"]
        )
        self.assertEqual(
            row["source_occurrence_key"], "b" * 64
        )