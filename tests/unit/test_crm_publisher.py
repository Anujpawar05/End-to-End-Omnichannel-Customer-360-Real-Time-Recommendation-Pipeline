import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone

from src.ingestion.crm_publisher import capture_crm_snapshot
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone

from src.ingestion.crm_publisher import (
    capture_crm_snapshot,
    iter_crm_archive
)
from src.ingestion.crm_publisher import (
    capture_crm_snapshot,
    iter_crm_archive,
    publish_crm_snapshot
)

class TestCRMPublisher(unittest.TestCase):

    def setUp(self):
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

    def test_archive_publication(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            archive = Path(directory) / metadata["object_key"]

            self.assertEqual(metadata["record_count"], 1)
            self.assertTrue(archive.is_file())
            self.assertTrue(
                (archive.parent / "receipt.json").is_file()
            )

    def test_archive_replay(self):
        with TemporaryDirectory() as directory:
            first = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            def forbidden_extraction():
                raise AssertionError("Unexpected source extraction")

            second = capture_crm_snapshot(
                forbidden_extraction,
                self.cutoff,
                root=directory
            )

            self.assertEqual(first, second)

    def test_corrupted_archive(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            archive = Path(directory) / metadata["object_key"]
            archive.write_bytes(b"corrupted")

            with self.assertRaises(RuntimeError):
                capture_crm_snapshot(
                    lambda: iter([self.row]),
                    self.cutoff,
                    root=directory
                )

    def test_schema_mismatch(self):
        del self.row["customer_name"]

        with TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                capture_crm_snapshot(
                    lambda: iter([self.row]),
                    self.cutoff,
                    root=directory
                )

    def test_archive_roundtrip(self):
        self.row["city"] = ""
        self.row["loyalty_id"] = None

        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            records = list(
                iter_crm_archive(metadata, directory)
            )

            self.assertEqual(records, [self.row])

    def test_archive_read_integrity(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            archive = Path(directory) / metadata["object_key"]
            archive.write_bytes(b"corrupted")

            with self.assertRaises(RuntimeError):
                list(iter_crm_archive(metadata, directory))

    def test_archive_count_mismatch(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            metadata["record_count"] = 2

            with self.assertRaises(RuntimeError):
                list(iter_crm_archive(metadata, directory))

    def test_raw_and_quarantine(self):
        invalid = self.row.copy()
        invalid["customer_name"] = ""

        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row, invalid]),
                self.cutoff,
                root=directory
            )

            manifest = publish_crm_snapshot(
                metadata, self.cutoff, root=directory
            )

            self.assertEqual(manifest["input_count"], 2)
            self.assertEqual(manifest["accepted_count"], 1)
            self.assertEqual(manifest["rejected_count"], 1)

    def test_publication_replay(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            first = publish_crm_snapshot(
                metadata, self.cutoff, root=directory
            )

            second = publish_crm_snapshot(
                metadata, self.cutoff, root=directory
            )

            self.assertEqual(first, second)

    def test_corrupted_raw_object(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            manifest = publish_crm_snapshot(
                metadata, self.cutoff, root=directory
            )

            raw = Path(directory) / (
                manifest["objects"]["raw"]["object_key"]
            )

            raw.write_bytes(b"corrupted")

            with self.assertRaises(RuntimeError):
                publish_crm_snapshot(
                    metadata, self.cutoff, root=directory
                )

    def test_publication_count_mismatch(self):
        with TemporaryDirectory() as directory:
            metadata = capture_crm_snapshot(
                lambda: iter([self.row]),
                self.cutoff,
                root=directory
            )

            metadata["record_count"] = 2

            with self.assertRaises(RuntimeError):
                publish_crm_snapshot(
                    metadata, self.cutoff, root=directory
                )