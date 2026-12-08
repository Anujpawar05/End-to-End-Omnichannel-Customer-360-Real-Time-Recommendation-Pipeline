import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.warehouse_manifest import (
    validate_manifest,
    validate_object
)
from src.ingestion.mobile_serializer import (
    RAW_FIELDS,
    QUARANTINE_FIELDS
)
from src.ingestion.config import CONTRACT_VERSION
from src.utils.lineage import mobile_batch_id
from src.utils.storage import write_gzip_csv


class TestWarehouseManifest(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.checksum = "a" * 64

        self.batch_id = mobile_batch_id(
            self.checksum, 1, 1, CONTRACT_VERSION
        )

        raw_key = (
            f"raw/mobile/{self.batch_id}/records.csv.gz"
        )

        quarantine_key = (
            f"quarantine/mobile/{self.batch_id}/records.csv.gz"
        )

        self.raw_path = self.root / raw_key
        self.quarantine_path = self.root / quarantine_key

        raw = write_gzip_csv(
            self.raw_path,
            RAW_FIELDS,
            [{field: "fixture" for field in RAW_FIELDS}]
        )

        quarantine = write_gzip_csv(
            self.quarantine_path,
            QUARANTINE_FIELDS,
            []
        )

        raw["object_key"] = raw_key
        quarantine["object_key"] = quarantine_key

        self.manifest = {
            "manifest_version": 1,
            "source_system": "mobile",
            "contract_version": CONTRACT_VERSION,
            "batch_id": self.batch_id,
            "source_file_sha256": self.checksum,
            "start_ordinal": 1,
            "end_ordinal": 1,
            "input_count": 1,
            "accepted_count": 1,
            "rejected_count": 0,
            "objects": {
                "raw": raw,
                "quarantine": quarantine
            }
        }

        self.path = (
            self.root / "manifests/mobile" /
            f"{self.batch_id}.json"
        )

        self.path.parent.mkdir(parents=True)
        self.save_manifest()

    def save_manifest(self):
        self.path.write_text(
            json.dumps(self.manifest),
            encoding="utf-8"
        )

    def test_valid_manifest(self):
        self.assertEqual(
            validate_manifest(self.path, self.root),
            self.manifest
        )

    def test_invalid_source(self):
        self.manifest["source_system"] = "unknown"
        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_invalid_batch_id(self):
        self.manifest["batch_id"] = "invalid"
        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_deterministic_identity_mismatch(self):
        self.manifest["source_file_sha256"] = "b" * 64
        self.save_manifest()

        with self.assertRaisesRegex(
            ValueError, "Deterministic batch identity mismatch"
        ):
            validate_manifest(self.path, self.root)

    def test_invalid_contract_version(self):
        self.manifest["contract_version"] = "999.0"
        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_invalid_manifest_version(self):
        self.manifest["manifest_version"] = 99
        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_count_reconciliation(self):
        self.manifest["input_count"] = 2
        self.save_manifest()

        with self.assertRaisesRegex(
            ValueError, "Manifest reconciliation failed"
        ):
            validate_manifest(self.path, self.root)

    def test_invalid_count(self):
        self.manifest["accepted_count"] = -1
        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_missing_object(self):
        self.raw_path.unlink()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_corrupted_object(self):
        original = self.raw_path.read_bytes()

        corrupted = bytes([
            original[0] ^ 1
        ]) + original[1:]

        self.raw_path.write_bytes(corrupted)

        with self.assertRaisesRegex(
            ValueError, "Object checksum mismatch"
        ):
            validate_manifest(self.path, self.root)

    def test_object_size_mismatch(self):
        self.manifest["objects"]["raw"]["size_bytes"] += 1
        self.save_manifest()

        with self.assertRaisesRegex(
            ValueError, "Object size mismatch"
        ):
            validate_manifest(self.path, self.root)

    def test_unsafe_object_key(self):
        self.manifest["objects"]["raw"]["object_key"] = (
            "../../invalid.csv.gz"
        )

        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_missing_quarantine_metadata(self):
        del self.manifest["objects"]["quarantine"]
        self.save_manifest()

        with self.assertRaises(ValueError):
            validate_manifest(self.path, self.root)

    def test_physical_record_count_mismatch(self):
        metadata = dict(self.manifest["objects"]["raw"])
        metadata["record_count"] = 2

        with self.assertRaisesRegex(
            ValueError, "Physical record count mismatch"
        ):
            validate_object(
                self.root,
                metadata,
                metadata["object_key"],
                2,
                len(RAW_FIELDS)
            )

    def test_header_width_mismatch(self):
        metadata = self.manifest["objects"]["raw"]

        with self.assertRaisesRegex(
            ValueError, "Header width mismatch"
        ):
            validate_object(
                self.root,
                metadata,
                metadata["object_key"],
                1,
                len(RAW_FIELDS) + 1
            )


if __name__ == "__main__":
    unittest.main()
