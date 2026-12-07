import unittest
from datetime import datetime, timedelta, timezone

from src.utils.lineage import crm_version_key


class TestCRMLineage(unittest.TestCase):

    def setUp(self):
        self.customer = "CRM0000001"
        self.timestamp = datetime(
            2019, 9, 1, tzinfo=timezone.utc
        )

    def test_deterministic_key(self):
        key = crm_version_key(
            self.customer, self.timestamp
        )

        self.assertEqual(
            key,
            "6cc43dfdb0ed803c952a52b466d5b07cdb49fe04842b091ded14b85776275817"
        )

    def test_updated_version(self):
        self.assertNotEqual(
            crm_version_key(self.customer, self.timestamp),
            crm_version_key(
                self.customer,
                self.timestamp + timedelta(microseconds=1)
            )
        )

    def test_different_customer(self):
        self.assertNotEqual(
            crm_version_key(self.customer, self.timestamp),
            crm_version_key("CRM0000002", self.timestamp)
        )

    def test_timezone_normalization(self):
        alternate = self.timestamp.astimezone(
            timezone(timedelta(hours=5, minutes=30))
        )

        self.assertEqual(
            crm_version_key(self.customer, self.timestamp),
            crm_version_key(self.customer, alternate)
        )

    def test_invalid_customer(self):
        with self.assertRaises(ValueError):
            crm_version_key("", self.timestamp)

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            crm_version_key(
                self.customer,
                datetime(2019, 9, 1)
            )