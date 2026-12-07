import unittest
from datetime import datetime, timedelta, timezone

from src.ingestion.crm_serializer import (
    RAW_FIELDS,
    serialize_crm_row
)
from src.utils.lineage import crm_version_key


class TestCRMSerializer(unittest.TestCase):

    def setUp(self):
        timestamp = datetime(
            2019, 9, 1, tzinfo=timezone.utc
        )

        self.row = {
            "crm_customer_id": "CRM0000001",
            "web_user_id": 33869381,
            "customer_name": "Synthetic Customer",
            "email": "customer1@example.invalid",
            "city": "Nagpur",
            "loyalty_id": "LOY0000001",
            "loyalty_tier": "Gold",
            "created_at": timestamp,
            "updated_at": timestamp
        }

    def serialize(self):
        return serialize_crm_row(
            self.row, "a" * 64, "1.0"
        )

    def test_metadata_and_lineage(self):
        result = self.serialize()

        self.assertEqual(tuple(result), RAW_FIELDS)
        self.assertEqual(result["source_system"], "crm")
        self.assertEqual(result["is_synthetic"], "true")
        self.assertEqual(result["web_user_id"], "33869381")
        self.assertEqual(
            result["customer_name"],
            self.row["customer_name"]
        )

        self.assertEqual(
            result["source_occurrence_key"],
            crm_version_key(
                self.row["crm_customer_id"],
                self.row["updated_at"]
            )
        )

    def test_null_preservation(self):
        self.row["web_user_id"] = None
        self.row["city"] = ""

        result = self.serialize()

        self.assertEqual(result["web_user_id"], r"\N")
        self.assertEqual(result["city"], "")

    def test_timezone_normalization(self):
        self.row["updated_at"] = self.row[
            "updated_at"
        ].astimezone(
            timezone(timedelta(hours=5, minutes=30))
        )

        self.assertEqual(
            self.serialize()["updated_at"],
            "2019-09-01T00:00:00.000000+00:00"
        )

    def test_invalid_record(self):
        self.row["city"] = r"\N"

        with self.assertRaises(ValueError):
            self.serialize()

        self.row["city"] = "Nagpur"
        self.row["customer_name"] = ""

        with self.assertRaises(ValueError):
            self.serialize()