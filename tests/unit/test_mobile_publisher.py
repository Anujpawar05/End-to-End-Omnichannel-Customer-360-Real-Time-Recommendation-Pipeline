import csv
import gzip
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.mobile_reader import parse_mobile_line
from src.ingestion.mobile_publisher import publish_mobile_batch
from src.ingestion.mobile_manifest import build_mobile_manifest
from src.utils.lineage import mobile_occurrence_key
from src.utils.storage import fingerprint


class TestMobilePublisher(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.checksum = "a" * 64

        self.batch = []

        for ordinal in range(1, 3):
            original = json.dumps({
                "event_id": f"EVT{ordinal:09d}",
                "app_user_id": "APP001",
                "email": None,
                "session_id": "SES001",
                "event_type": "view",
                "product_id": 1000978,
                "price": 125.50,
                "device_type": "Android",
                "event_time": "2019-10-01T10:00:00+00:00"
            })

            values, errors = parse_mobile_line(original)

            self.batch.append({
                "source_file_sha256": self.checksum,
                "source_record_ordinal": ordinal,
                "source_occurrence_key": mobile_occurrence_key(
                    self.checksum, ordinal
                ),
                "original_line": original,
                "values": values,
                "parse_errors": errors
            })

    def snapshot(self):
        return {
            p.relative_to(self.root): (
                fingerprint(p),
                p.stat().st_mtime_ns
            )
            for p in self.root.rglob("*")
            if p.is_file()
        }

    def test_publication_and_replay(self):
        manifest = publish_mobile_batch(
            self.batch, self.root
        )

        self.assertEqual(manifest["input_count"], 2)
        self.assertEqual(manifest["accepted_count"], 2)
        self.assertEqual(manifest["rejected_count"], 0)

        before = self.snapshot()
        self.assertEqual(len(before), 3)

        replayed = publish_mobile_batch(
            self.batch, self.root
        )

        self.assertEqual(manifest, replayed)
        self.assertEqual(before, self.snapshot())

    def test_object_integrity(self):
        manifest = publish_mobile_batch(
            self.batch, self.root
        )

        for metadata in manifest["objects"].values():
            path = self.root / metadata["object_key"]

            self.assertEqual(
                path.stat().st_size,
                metadata["size_bytes"]
            )

            self.assertEqual(
                fingerprint(path),
                metadata["sha256"]
            )

    def test_incomplete_publication_recovery(self):
        manifest = publish_mobile_batch(
            self.batch, self.root
        )

        manifest_path = (
            self.root / "manifests/mobile" /
            f"{manifest['batch_id']}.json"
        )

        quarantine = (
            self.root /
            manifest["objects"]["quarantine"]["object_key"]
        )

        raw = (
            self.root /
            manifest["objects"]["raw"]["object_key"]
        )

        before = (fingerprint(raw), raw.stat().st_mtime_ns)

        manifest_path.unlink()
        quarantine.unlink()

        recovered = publish_mobile_batch(
            self.batch, self.root
        )

        self.assertEqual(manifest, recovered)
        self.assertTrue(manifest_path.is_file())
        self.assertTrue(quarantine.is_file())

        self.assertEqual(
            before,
            (fingerprint(raw), raw.stat().st_mtime_ns)
        )

    def test_corrupted_object(self):
        manifest = publish_mobile_batch(
            self.batch, self.root
        )

        raw = (
            self.root /
            manifest["objects"]["raw"]["object_key"]
        )

        raw.write_bytes(b"CORRUPTED")
        before = self.snapshot()

        with self.assertRaises(RuntimeError):
            publish_mobile_batch(self.batch, self.root)

        self.assertEqual(before, self.snapshot())

    def test_invalid_lineage(self):
        self.batch[0]["source_record_ordinal"] = 999

        with self.assertRaises(ValueError):
            publish_mobile_batch(self.batch, self.root)

        self.assertFalse(self.snapshot())

    def test_empty_batch(self):
        with self.assertRaises(ValueError):
            publish_mobile_batch([], self.root)

        self.assertFalse(self.snapshot())

    def test_mixed_batch(self):
        original = '{"event_id":'
        values, errors = parse_mobile_line(original)

        self.batch[0].update({
            "original_line": original,
            "values": values,
            "parse_errors": errors
        })

        manifest = publish_mobile_batch(
            self.batch, self.root
        )

        self.assertEqual(manifest["input_count"], 2)
        self.assertEqual(manifest["accepted_count"], 1)
        self.assertEqual(manifest["rejected_count"], 1)

        path = (
            self.root /
            manifest["objects"]["quarantine"]["object_key"]
        )

        with gzip.open(
            path, "rt", encoding="utf-8", newline=""
        ) as file:
            rows = list(csv.DictReader(file))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["original_line"], original)
        self.assertIn(
            "INVALID_JSON", json.loads(rows[0]["errors"])
        )

    def test_manifest_count_mismatch(self):
        metadata = {
            "record_count": 0,
            "size_bytes": 100,
            "sha256": self.checksum
        }

        with self.assertRaises(ValueError):
            build_mobile_manifest(
                self.checksum, 1, 2,
                metadata, metadata
            )

    def test_manifest_invalid_checksum(self):
        metadata = {
            "record_count": 1,
            "size_bytes": 100,
            "sha256": "invalid"
        }

        with self.assertRaises(ValueError):
            build_mobile_manifest(
                self.checksum, 1, 2,
                metadata, metadata
            )


if __name__ == "__main__":
    unittest.main()
