import json
import unittest

from src.ingestion.pos_router import route_pos_batch
from src.ingestion.pos_serializer import (
    RAW_FIELDS,
    QUARANTINE_FIELDS,
    NULL_TOKEN,
    serialize_accepted,
    serialize_rejected
)
from src.utils.lineage import pos_occurrence_key


class TestPOSSerialization(unittest.TestCase):

    def setUp(self):
        checksum = "a" * 64

        self.batch_id = "b" * 64

        self.record = {
            "source_file_sha256": checksum,
            "source_record_ordinal": 1,
            "source_occurrence_key": pos_occurrence_key(
                checksum, 1
            ),
            "values": [
                "TXN001", "1", "POS001", "",
                "STORE001", "1000978", "2",
                "125.50", "2019-10-01T10:00:00+00:00"
            ]
        }

    def test_accepted_serialization(self):
        accepted, rejected = route_pos_batch([self.record])

        self.assertEqual(len(accepted), 1)
        self.assertFalse(rejected)

        row = serialize_accepted(
            accepted[0], self.batch_id
        )

        self.assertEqual(tuple(row), RAW_FIELDS)
        self.assertEqual(row["source_system"], "pos")
        self.assertEqual(row["is_synthetic"], "true")
        self.assertEqual(row["batch_id"], self.batch_id)
        self.assertTrue(row["business_key"])

    def test_null_preservation(self):
        accepted, _ = route_pos_batch([self.record])

        row = serialize_accepted(
            accepted[0], self.batch_id
        )

        self.assertEqual(row["loyalty_id"], NULL_TOKEN)

    def test_malformed_row(self):
        self.record["values"] = ["INVALID"]

        accepted, rejected = route_pos_batch([self.record])

        self.assertFalse(accepted)

        row = serialize_rejected(
            rejected[0], self.batch_id
        )

        self.assertEqual(tuple(row), QUARANTINE_FIELDS)
        self.assertEqual(
            json.loads(row["original_values"]),
            ["INVALID"]
        )
        self.assertIn(
            "INVALID_COLUMN_COUNT",
            json.loads(row["errors"])
        )

    def test_reserved_null_token(self):
        self.record["values"][3] = NULL_TOKEN

        accepted, rejected = route_pos_batch([self.record])

        self.assertFalse(accepted)
        self.assertIn(
            "RESERVED_NULL_TOKEN",
            rejected[0]["errors"]
        )

    def test_invalid_quantity(self):
        self.record["values"][6] = "-1"

        accepted, rejected = route_pos_batch([self.record])

        self.assertFalse(accepted)
        self.assertIn(
            "INVALID_QUANTITY",
            rejected[0]["errors"]
        )


if __name__ == "__main__":
    unittest.main()
