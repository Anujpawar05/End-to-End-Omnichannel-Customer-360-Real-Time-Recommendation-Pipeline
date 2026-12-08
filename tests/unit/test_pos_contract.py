import unittest

from src.validation.pos_contract import validate_pos_row


class TestPOSContract(unittest.TestCase):

    def setUp(self):
        self.row = {
            "transaction_id": "TXN0000001",
            "line_id": "1",
            "pos_customer_id": "POS0000001",
            "loyalty_id": "LOY0000001",
            "store_id": "STORE001",
            "product_id": "1000978",
            "quantity": "2",
            "unit_price": "125.50",
            "transaction_time": "2019-10-01T10:00:00+00:00"
        }

    def test_valid_record(self):
        self.assertEqual(validate_pos_row(self.row), [])

    def test_schema_mismatch(self):
        del self.row["store_id"]

        with self.assertRaises(ValueError):
            validate_pos_row(self.row)

    def test_required_attributes(self):
        for field in (
            "transaction_id",
            "line_id",
            "pos_customer_id",
            "store_id"
        ):
            with self.subTest(field=field):
                row = dict(self.row, **{field: ""})

                self.assertIn(
                    f"INVALID_{field.upper()}",
                    validate_pos_row(row)
                )

    def test_nullable_loyalty_id(self):
        for value in (None, ""):
            with self.subTest(value=value):
                row = dict(self.row, loyalty_id=value)
                self.assertEqual(validate_pos_row(row), [])

    def test_invalid_loyalty_id(self):
        self.row["loyalty_id"] = 123

        self.assertIn(
            "INVALID_LOYALTY_ID",
            validate_pos_row(self.row)
        )

    def test_invalid_integers(self):
        for field in ("product_id", "quantity"):
            for value in (
                "0", "-1", "1.5", "",
                "9223372036854775808"
            ):
                with self.subTest(field=field, value=value):
                    row = dict(self.row, **{field: value})

                    self.assertIn(
                        f"INVALID_{field.upper()}",
                        validate_pos_row(row)
                    )

    def test_invalid_price(self):
        for value in (
            "-1", "NaN", "Infinity",
            "12.345", "",
            "10000000000000000.00"
        ):
            with self.subTest(value=value):
                row = dict(self.row, unit_price=value)

                self.assertIn(
                    "INVALID_UNIT_PRICE",
                    validate_pos_row(row)
                )

    def test_zero_price(self):
        self.row["unit_price"] = "0.00"
        self.assertEqual(validate_pos_row(self.row), [])

    def test_invalid_timestamp(self):
        for value in (
            "",
            "invalid",
            "2019-10-01T10:00:00",
            "2019-10-01T10:00:00+05:30",
            "2019-11-01T10:00:00+00:00",
            "2019-10-01T10:00:00.1234567+00:00"
        ):
            with self.subTest(value=value):
                row = dict(self.row, transaction_time=value)

                self.assertIn(
                    "INVALID_TRANSACTION_TIME",
                    validate_pos_row(row)
                )


if __name__ == "__main__":
    unittest.main()
