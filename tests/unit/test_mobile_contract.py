import unittest
from decimal import Decimal

from src.validation.mobile_contract import validate_mobile_row


class TestMobileContract(unittest.TestCase):

    def setUp(self):
        self.row = {
            "event_id": "EVT000000001",
            "app_user_id": "APP0000001",
            "email": "customer0000001@example.invalid",
            "session_id": "SES00000001",
            "event_type": "view",
            "product_id": 1000978,
            "price": Decimal("125.50"),
            "device_type": "Android",
            "event_time": "2019-10-01T10:00:00+00:00"
        }

    def test_valid_record(self):
        self.assertEqual(validate_mobile_row(self.row), [])

    def test_schema_mismatch(self):
        del self.row["device_type"]

        with self.assertRaises(ValueError):
            validate_mobile_row(self.row)

    def test_required_attributes(self):
        for field in ("event_id", "app_user_id", "session_id"):
            for value in ("", None, 123):
                with self.subTest(field=field, value=value):
                    row = dict(self.row, **{field: value})

                    self.assertIn(
                        f"INVALID_{field.upper()}",
                        validate_mobile_row(row)
                    )

    def test_nullable_email(self):
        self.row["email"] = None
        self.assertEqual(validate_mobile_row(self.row), [])

    def test_invalid_email(self):
        for value in ("", "invalid", "user@gmail.com", 123):
            with self.subTest(value=value):
                row = dict(self.row, email=value)

                self.assertIn(
                    "INVALID_EMAIL",
                    validate_mobile_row(row)
                )

    def test_invalid_event_type(self):
        for value in ("click", None, [], 123):
            with self.subTest(value=value):
                row = dict(self.row, event_type=value)

                self.assertIn(
                    "INVALID_EVENT_TYPE",
                    validate_mobile_row(row)
                )

    def test_invalid_product_id(self):
        for value in (
            0, -1, True, "123",
            Decimal("1.5"), 2**63
        ):
            with self.subTest(value=value):
                row = dict(self.row, product_id=value)

                self.assertIn(
                    "INVALID_PRODUCT_ID",
                    validate_mobile_row(row)
                )

    def test_invalid_price(self):
        for value in (
            Decimal("-1"),
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("12.345"),
            Decimal("10000000000000000.00"),
            True, "125.50", 1.25, None
        ):
            with self.subTest(value=value):
                row = dict(self.row, price=value)

                self.assertIn(
                    "INVALID_PRICE",
                    validate_mobile_row(row)
                )

    def test_zero_and_integer_price(self):
        for value in (Decimal("0.00"), 100):
            with self.subTest(value=value):
                row = dict(self.row, price=value)
                self.assertEqual(validate_mobile_row(row), [])

    def test_invalid_device(self):
        for value in ("Windows", "", None, []):
            with self.subTest(value=value):
                row = dict(self.row, device_type=value)

                self.assertIn(
                    "INVALID_DEVICE_TYPE",
                    validate_mobile_row(row)
                )

    def test_invalid_timestamp(self):
        for value in (
            "",
            None,
            "invalid",
            "2019-10-01T10:00:00",
            "2019-10-01T10:00:00+05:30",
            "2019-11-01T10:00:00+00:00",
            "2019-10-01T10:00:00.1234567+00:00"
        ):
            with self.subTest(value=value):
                row = dict(self.row, event_time=value)

                self.assertIn(
                    "INVALID_EVENT_TIME",
                    validate_mobile_row(row)
                )

    def test_reserved_null_token(self):
        self.row["email"] = r"\N"

        self.assertIn(
            "RESERVED_NULL_TOKEN",
            validate_mobile_row(self.row)
        )


if __name__ == "__main__":
    unittest.main()
