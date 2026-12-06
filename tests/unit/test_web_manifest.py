import unittest

from src.ingestion.web_manifest import build_web_manifest


class TestWebManifest(unittest.TestCase):

    def setUp(self):
        self.raw = {
            "filename": "records.csv.gz",
            "record_count": 8,
            "size_bytes": 1000,
            "sha256": "a" * 64
        }

        self.quarantine = {
            "filename": "records.csv.gz",
            "record_count": 2,
            "size_bytes": 200,
            "sha256": "b" * 64
        }

    def test_valid_manifest(self):
        manifest = build_web_manifest(
            "c" * 64, 1, 10,
            self.raw, self.quarantine
        )

        self.assertEqual(manifest["input_count"], 10)
        self.assertEqual(manifest["accepted_count"], 8)
        self.assertEqual(manifest["rejected_count"], 2)

        self.assertEqual(
            manifest["objects"]["raw"]["object_key"],
            f"raw/web/{manifest['batch_id']}/records.csv.gz"
        )

    def test_count_mismatch(self):
        self.raw["record_count"] = 7

        with self.assertRaises(ValueError):
            build_web_manifest(
                "c" * 64, 1, 10,
                self.raw, self.quarantine
            )

    def test_invalid_checksum(self):
        self.raw["sha256"] = "invalid"

        with self.assertRaises(ValueError):
            build_web_manifest(
                "c" * 64, 1, 10,
                self.raw, self.quarantine
            )