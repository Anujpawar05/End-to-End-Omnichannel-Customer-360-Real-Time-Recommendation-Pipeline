import unittest

from src.ingestion.web_router import route_web_batch
from src.utils.lineage import web_occurrence_key


class TestWebRouter(unittest.TestCase):

    def test_batch_routing(self):
        valid = [
            "2019-10-01 12:00:00 UTC",
            "view",
            "1000978",
            "2053013552226107603",
            "electronics",
            "test_brand",
            "199.99",
            "33869381",
            "12345678-1234-1234-1234-123456789abc"
        ]

        warning = valid.copy()
        warning[5] = ""

        invalid = valid.copy()
        invalid[6] = "-100"

        checksum = "a" * 64

        batch = [
            {
                "source_file_sha256": checksum,
                "source_record_ordinal": i,
                "source_occurrence_key": web_occurrence_key(
                    checksum, i
                ),
                "values": row
            }
            for i, row in enumerate(
                [valid, warning, invalid], 1
            )
        ]

        accepted, rejected = route_web_batch(batch)

        self.assertEqual(len(accepted), 2)
        self.assertEqual(len(rejected), 1)

        self.assertIn(
            "MISSING_BRAND", accepted[1]["warnings"]
        )

        self.assertIn(
            "INVALID_PRICE", rejected[0]["errors"]
        )

        self.assertEqual(
            rejected[0]["source_occurrence_key"],
            batch[2]["source_occurrence_key"]
        )

        self.assertEqual(rejected[0]["values"], invalid)
        self.assertNotIn("errors", batch[2])

        self.assertEqual(
            len(batch), len(accepted) + len(rejected)
        )


if __name__ == "__main__":
    unittest.main()