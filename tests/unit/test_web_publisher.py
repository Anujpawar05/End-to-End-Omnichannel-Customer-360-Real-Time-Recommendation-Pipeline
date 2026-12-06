import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.web_publisher import publish_web_batch
from src.utils.lineage import web_occurrence_key


class TestWebPublisher(unittest.TestCase):

    def setUp(self):
        checksum = "a" * 64

        valid = [
            "2019-10-01 12:00:00 UTC",
            "view", "1000978",
            "2053013552226107603",
            "electronics", "test_brand",
            "199.99", "33869381", ""
        ]

        invalid = valid.copy()
        invalid[6] = "-100"

        self.batch = [
            {
                "source_file_sha256": checksum,
                "source_record_ordinal": i,
                "source_occurrence_key": web_occurrence_key(
                    checksum, i
                ),
                "values": row
            }
            for i, row in enumerate([valid, invalid], 1)
        ]

    def test_publication_and_retry(self):
        with TemporaryDirectory() as directory:
            first = publish_web_batch(self.batch, directory)
            second = publish_web_batch(self.batch, directory)

            self.assertEqual(first, second)
            self.assertEqual(first["accepted_count"], 1)
            self.assertEqual(first["rejected_count"], 1)

    def test_incomplete_batch_recovery(self):
        with TemporaryDirectory() as directory:
            manifest = publish_web_batch(self.batch, directory)

            path = (
                Path(directory) / "manifests" / "web"
                / f"{manifest['batch_id']}.json"
            )

            path.unlink()

            recovered = publish_web_batch(self.batch, directory)

            self.assertEqual(manifest, recovered)
            self.assertTrue(path.exists())

    def test_corrupted_object(self):
        with TemporaryDirectory() as directory:
            manifest = publish_web_batch(self.batch, directory)

            path = (
                Path(directory)
                / manifest["objects"]["raw"]["object_key"]
            )

            path.write_bytes(b"corrupted")

            with self.assertRaises(RuntimeError):
                publish_web_batch(self.batch, directory)