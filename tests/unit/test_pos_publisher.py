import csv
import gzip
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.pos_publisher import publish_pos_batch
from src.ingestion.pos_manifest import build_pos_manifest
from src.utils.lineage import pos_occurrence_key
from src.utils.storage import fingerprint


class TestPOSPublisher(unittest.TestCase):

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        self.root = Path(self.directory.name)
        self.checksum = "a" * 64

        self.batch = [
            {
                "source_file_sha256": self.checksum,
                "source_record_ordinal": ordinal,
                "source_occurrence_key": pos_occurrence_key(
                    self.checksum, ordinal
                ),
                "values": [
                    "TXN001", str(ordinal), "POS001", "",
                    "STORE001", "1000978", "2",
                    "125.50", "2019-10-01T10:00:00+00:00"
                ]
            }
            for ordinal in range(1, 3)
        ]

    def snapshot(self):
        return {
            p.relative_to(self.root): fingerprint(p)
            for p in self.root.rglob("*")
            if p.is_file()
        }

    def test_publication_and_replay(self):
        manifest = publish_pos_batch(self.batch, self.root)

        self.assertEqual(manifest["input_count"], 2)
        self.assertEqual(manifest["accepted_count"], 2)
        self.assertEqual(manifest["rejected_count"], 0)

        before = self.snapshot()
        self.assertEqual(len(before), 3)

        replayed = publish_pos_batch(self.batch, self.root)

        self.assertEqual(manifest, replayed)
        self.assertEqual(before, self.snapshot())

    def test_object_integrity(self):
        manifest = publish_pos_batch(self.batch, self.root)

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
        manifest = publish_pos_batch(self.batch, self.root)
        before = self.snapshot()

        batch_id = manifest["batch_id"]

        manifest_path = (
            self.root / "manifests" / "pos" /
            f"{batch_id}.json"
        )

        quarantine = (
            self.root /
            manifest["objects"]["quarantine"]["object_key"]
        )

        manifest_path.unlink()
        quarantine.unlink()

        recovered = publish_pos_batch(self.batch, self.root)

        self.assertEqual(manifest, recovered)
        self.assertEqual(before, self.snapshot())

    def test_corrupted_object(self):
        manifest = publish_pos_batch(self.batch, self.root)

        raw = (
            self.root /
            manifest["objects"]["raw"]["object_key"]
        )

        raw.write_bytes(b"CORRUPTED")

        before = self.snapshot()

        with self.assertRaises(RuntimeError):
            publish_pos_batch(self.batch, self.root)

        self.assertEqual(before, self.snapshot())

    def test_invalid_lineage(self):
        self.batch[0]["source_record_ordinal"] = 999

        with self.assertRaises(ValueError):
            publish_pos_batch(self.batch, self.root)

        self.assertFalse(self.snapshot())

    def test_empty_batch(self):
        with self.assertRaises(ValueError):
            publish_pos_batch([], self.root)

        self.assertFalse(self.snapshot())

    def test_mixed_batch(self):
        self.batch[0]["values"][6] = "-1"

        manifest = publish_pos_batch(self.batch, self.root)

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
        self.assertIn("INVALID_QUANTITY", rows[0]["errors"])

    def test_manifest_count_mismatch(self):
        metadata = {
            "record_count": 0,
            "size_bytes": 100,
            "sha256": self.checksum
        }

        with self.assertRaises(ValueError):
            build_pos_manifest(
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
            build_pos_manifest(
                self.checksum, 1, 2,
                metadata, metadata
            )


if __name__ == "__main__":
    unittest.main()
