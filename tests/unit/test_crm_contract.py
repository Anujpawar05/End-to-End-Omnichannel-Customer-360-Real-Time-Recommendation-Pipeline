import unittest
from datetime import datetime, timedelta, timezone

from src.validation.crm_contract import validate_crm_row


class TestCRMContract(unittest.TestCase):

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

    def test_valid_record(self):
        self.assertEqual(validate_crm_row(self.row), [])

    def test_nullable_attributes(self):
        for field in (
            "web_user_id", "email", "city",
            "loyalty_id", "loyalty_tier"
        ):
            self.row[field] = None

        self.assertEqual(validate_crm_row(self.row), [])

    def test_required_attributes(self):
        self.row["crm_customer_id"] = ""
        self.row["customer_name"] = None

        self.assertEqual(set(validate_crm_row(self.row)), {
            "INVALID_CRM_CUSTOMER_ID",
            "INVALID_CUSTOMER_NAME"
        })

    def test_invalid_optional_attributes(self):
        cases = [
            ("web_user_id", -1),
            ("web_user_id", 2**63),
            ("web_user_id", True),
            ("email", "invalid-email"),
            ("email", "user@example.com"),
            ("city", 123),
            ("loyalty_id", 123),
            ("loyalty_tier", 123)
        ]

        for field, value in cases:
            with self.subTest(field=field, value=value):
                row = self.row.copy()
                row[field] = value

                self.assertIn(
                    f"INVALID_{field.upper()}",
                    validate_crm_row(row)
                )

    def test_invalid_timestamps(self):
        row = self.row.copy()
        row["updated_at"] -= timedelta(seconds=1)

        self.assertIn(
            "INVALID_TIMESTAMP_ORDER",
            validate_crm_row(row)
        )

        row["updated_at"] = datetime(2019, 9, 1)

        self.assertIn(
            "INVALID_UPDATED_AT",
            validate_crm_row(row)
        )

    def test_schema_mismatch(self):
        del self.row["loyalty_id"]

        with self.assertRaises(ValueError):
            validate_crm_row(self.row)