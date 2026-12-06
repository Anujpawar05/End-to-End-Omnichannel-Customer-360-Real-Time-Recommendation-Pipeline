import unittest

from src.validation.web_contract import validate_web_row


class TestWebContract(unittest.TestCase):

    def setUp(self):
        self.row = [
            "2019-10-01 12:00:00 UTC",
            "view",
            "1000978",
            "2053013552226107603",
            "electronics.smartphone",
            "test_brand",
            "199.99",
            "33869381",
            "12345678-1234-1234-1234-123456789abc"
        ]

    def test_valid_record(self):
        self.assertEqual(validate_web_row(self.row), ([], []))

    def test_iso_timestamp(self):
        self.row[0] = "2019-10-01T12:00:00+00:00"
        self.assertEqual(validate_web_row(self.row), ([], []))

    def test_invalid_column_count(self):
        errors, _ = validate_web_row(self.row[:-1])
        self.assertIn("INVALID_COLUMN_COUNT", errors)

    def test_invalid_fields(self):
        cases = [
            (0, "invalid", "INVALID_TIMESTAMP"),
            (0, "2019-11-01T12:00:00+00:00", "INVALID_TIMESTAMP"),
            (0, "2019-10-01T12:00:00+05:30", "INVALID_TIMESTAMP"),
            (0, "2019-10-01T12:00:00.1234567+00:00", "INVALID_TIMESTAMP"),
            (1, "unknown", "INVALID_EVENT_TYPE"),
            (2, "-1", "INVALID_PRODUCT_ID"),
            (3, "", "INVALID_CATEGORY_ID"),
            (7, str(2**63), "INVALID_USER_ID"),
            (6, "-10.00", "INVALID_PRICE"),
            (6, "NaN", "INVALID_PRICE"),
            (6, "10.123", "INVALID_PRICE"),
            (8, "invalid-session", "INVALID_SESSION")
        ]

        for index, value, expected in cases:
            with self.subTest(value=value):
                row = self.row.copy()
                row[index] = value
                errors, _ = validate_web_row(row)
                self.assertIn(expected, errors)

    def test_nullable_attributes(self):
        self.row[4] = ""
        self.row[5] = ""
        self.row[8] = ""

        errors, warnings = validate_web_row(self.row)

        self.assertEqual(errors, [])
        self.assertEqual(set(warnings), {
            "MISSING_CATEGORY_CODE",
            "MISSING_BRAND",
            "MISSING_SESSION"
        })

    def test_zero_price(self):
        self.row[6] = "0.00"
        errors, warnings = validate_web_row(self.row)

        self.assertEqual(errors, [])
        self.assertIn("ZERO_PRICE", warnings)


if __name__ == "__main__":
    unittest.main()