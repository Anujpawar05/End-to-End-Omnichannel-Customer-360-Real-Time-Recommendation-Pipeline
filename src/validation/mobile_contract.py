import re
from datetime import datetime, timedelta
from decimal import Decimal

MOBILE_FIELDS = (
    "event_id",
    "app_user_id",
    "email",
    "session_id",
    "event_type",
    "product_id",
    "price",
    "device_type",
    "event_time"
)

MAX_ID = 2**63 - 1
MAX_PRICE = Decimal("9999999999999999.99")
NULL_TOKEN = r"\N"


def validate_mobile_row(row):
    if not isinstance(row, dict) or set(row) != set(MOBILE_FIELDS):
        raise ValueError("Unexpected mobile source schema")

    errors = []

    if any(value == NULL_TOKEN for value in row.values()):
        errors.append("RESERVED_NULL_TOKEN")

    # Required text attributes
    for field in (
        "event_id",
        "app_user_id",
        "session_id"
    ):
        value = row[field]

        if not isinstance(value, str) or not value.strip():
            errors.append(f"INVALID_{field.upper()}")

    # Optional synthetic identity evidence
    email = row["email"]

    if email is not None:
        if not isinstance(email, str) or not re.fullmatch(
            r"[^@\s]+@example\.invalid", email
        ):
            errors.append("INVALID_EMAIL")

    # Event type
    event_type = row["event_type"]

    if (
        not isinstance(event_type, str)
        or event_type not in {"view", "cart", "purchase"}
    ):
        errors.append("INVALID_EVENT_TYPE")

    # Product identifier
    product_id = row["product_id"]

    if type(product_id) is not int or not 1 <= product_id <= MAX_ID:
        errors.append("INVALID_PRODUCT_ID")

    # Decimal price
    price = row["price"]

    if type(price) not in (int, Decimal):
        errors.append("INVALID_PRICE")
    else:
        price = Decimal(price)

        if (
            not price.is_finite()
            or price < 0
            or price > MAX_PRICE
            or price.as_tuple().exponent < -2
        ):
            errors.append("INVALID_PRICE")

    # Device classification
    device = row["device_type"]

    if (
        not isinstance(device, str)
        or device not in {"Android", "iOS"}
    ):
        errors.append("INVALID_DEVICE_TYPE")

    # Timestamp validation
    try:
        value = row["event_time"]
        timestamp = datetime.fromisoformat(value)

        if (
            timestamp.utcoffset() != timedelta(0)
            or timestamp.year != 2019
            or timestamp.month != 10
            or re.search(r"\.\d{7,}", value)
        ):
            errors.append("INVALID_EVENT_TIME")

    except (TypeError, ValueError):
        errors.append("INVALID_EVENT_TIME")

    return errors
