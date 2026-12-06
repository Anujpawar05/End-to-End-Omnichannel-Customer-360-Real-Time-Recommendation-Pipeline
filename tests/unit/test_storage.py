import csv
import gzip
import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.utils.storage import write_gzip_csv


class TestStorage(unittest.TestCase):

    def test_gzip_roundtrip(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv.gz"

            rows = [
                {"id": "1", "value": "hello"},
                {"id": "2", "value": "world"}
            ]

            metadata = write_gzip_csv(
                path, ["id", "value"], rows
            )

            with gzip.open(
                path, "rt", encoding="utf-8", newline=""
            ) as file:
                self.assertEqual(
                    list(csv.DictReader(file)), rows
                )

            self.assertEqual(metadata["record_count"], 2)
            self.assertEqual(
                metadata["size_bytes"], path.stat().st_size
            )
            self.assertEqual(
                metadata["sha256"],
                hashlib.sha256(path.read_bytes()).hexdigest()
            )

            second = path.with_name("second.csv.gz")

            write_gzip_csv(second, ["id", "value"], rows)

            self.assertEqual(
                path.read_bytes(), second.read_bytes()
            )

            with self.assertRaises(FileExistsError):
                write_gzip_csv(path, ["id", "value"], rows)


if __name__ == "__main__":
    unittest.main()