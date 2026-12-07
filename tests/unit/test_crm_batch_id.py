import unittest
from datetime import datetime, timedelta, timezone

from src.utils.lineage import crm_batch_id


class TestCRMBatchID(unittest.TestCase):

    def setUp(self):
        self.cutoff = datetime(
            2019, 9, 3, tzinfo=timezone.utc
        )

        self.watermark = (
            datetime(2019, 9, 1, tzinfo=timezone.utc),
            "CRM0100000"
        )

    def test_deterministic_batch_id(self):
        first = crm_batch_id(
            self.watermark, self.cutoff, "1.0"
        )

        second = crm_batch_id(
            self.watermark, self.cutoff, "1.0"
        )

        self.assertEqual(first, second)
        self.assertRegex(first, r"^[0-9a-f]{64}$")

    def test_timezone_normalization(self):
        alternate = self.cutoff.astimezone(
            timezone(timedelta(hours=5, minutes=30))
        )

        self.assertEqual(
            crm_batch_id(None, self.cutoff, "1.0"),
            crm_batch_id(None, alternate, "1.0")
        )

    def test_changed_cutoff(self):
        self.assertNotEqual(
            crm_batch_id(None, self.cutoff, "1.0"),
            crm_batch_id(
                None,
                self.cutoff + timedelta(seconds=1),
                "1.0"
            )
        )

    def test_changed_watermark_and_contract(self):
        original = crm_batch_id(
            self.watermark, self.cutoff, "1.0"
        )

        self.assertNotEqual(
            original,
            crm_batch_id(None, self.cutoff, "1.0")
        )

        self.assertNotEqual(
            original,
            crm_batch_id(
                self.watermark, self.cutoff, "2.0"
            )
        )

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            crm_batch_id(
                None, datetime(2019, 9, 3), "1.0"
            )

        with self.assertRaises(ValueError):
            crm_batch_id(
                (
                    self.cutoff + timedelta(days=1),
                    "CRM0100000"
                ),
                self.cutoff,
                "1.0"
            )

        with self.assertRaises(ValueError):
            crm_batch_id(None, self.cutoff, "")