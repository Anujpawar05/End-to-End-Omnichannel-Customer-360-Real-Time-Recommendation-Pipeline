import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, timezone

from src.ingestion.crm_checkpoint import (
    commit_checkpoint,
    load_checkpoint
)
from src.ingestion.crm_publisher import (
    capture_crm_snapshot,
    publish_crm_snapshot
)


class TestCRMCheckpoint(unittest.TestCase):

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        self.root = Path(self.directory.name)
        self.cutoff = datetime(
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
            "created_at": self.cutoff,
            "updated_at": self.cutoff
        }

        self.baseline = self.publish(
            self.row, self.cutoff
        )

        self.checkpoint = commit_checkpoint(
            self.baseline["batch_id"], self.root
        )

        self.path = self.root / "checkpoints" / "crm.json"
        self.original = self.path.read_bytes()

        self.watermark = (
            self.cutoff, "CRM0000001"
        )

    def publish(self, row, cutoff, watermark=None):
        metadata = capture_crm_snapshot(
            lambda: iter([row]),
            cutoff,
            watermark,
            root=self.root
        )

        return publish_crm_snapshot(
            metadata,
            cutoff,
            watermark,
            root=self.root
        )

    def updated_row(self):
        row = self.row.copy()
        row["loyalty_tier"] = "Silver"
        row["updated_at"] += timedelta(days=2)
        return row

    def test_checkpoint_replay(self):
        result = commit_checkpoint(
            self.baseline["batch_id"], self.root
        )

        self.assertEqual(result, load_checkpoint(self.root))
        self.assertEqual(self.original, self.path.read_bytes())

    def test_corrupted_raw_object(self):
        row = self.updated_row()

        manifest = self.publish(
            row, row["updated_at"], self.watermark
        )

        raw = self.root / manifest["objects"]["raw"]["object_key"]
        raw.write_bytes(b"corrupted")

        with self.assertRaises(RuntimeError):
            commit_checkpoint(
                manifest["batch_id"], self.root
            )

        self.assertEqual(self.original, self.path.read_bytes())

    def test_rejected_records(self):
        row = self.updated_row()
        row["customer_name"] = ""

        manifest = self.publish(
            row, row["updated_at"], self.watermark
        )

        with self.assertRaises(RuntimeError):
            commit_checkpoint(
                manifest["batch_id"], self.root
            )

        self.assertEqual(self.original, self.path.read_bytes())

    def test_previous_watermark_mismatch(self):
        row = self.updated_row()

        manifest = self.publish(
            row,
            row["updated_at"],
            (self.cutoff, "CRM0000002")
        )

        with self.assertRaises(RuntimeError):
            commit_checkpoint(
                manifest["batch_id"], self.root
            )

        self.assertEqual(self.original, self.path.read_bytes())

    def test_missing_manifest(self):
        with self.assertRaises(FileNotFoundError):
            commit_checkpoint("a" * 64, self.root)

        self.assertEqual(self.original, self.path.read_bytes())
