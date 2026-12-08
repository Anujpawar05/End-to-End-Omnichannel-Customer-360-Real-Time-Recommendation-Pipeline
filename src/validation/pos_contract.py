import re
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

POS_FIELDS = (
    "transaction_id",
    "line_id",
    "pos_customer_id",
    "loyalty_id",
    "store_id",
    "product_id",
    "quantity",
    "unit_price",
    "transaction_time"
)

MAX_ID = 2**63 - 1
MAX_PRICE = Decimal("9999999999999999.99")


def validate_pos_row(row):
    if set(row) != set(POS_FIELDS):
        raise ValueError("Unexpected POS source schema")

    errors = []

    if any(value == r"\N" for value in row.values()):
        errors.append("RESERVED_NULL_TOKEN")


    # Required text attributes
    for field in (
        "transaction_id",
        "line_id",
        "pos_customer_id",
        "store_id"
    ):
        value = row[field]

        if not isinstance(value, str) or not value.strip():
            errors.append(f"INVALID_{field.upper()}")

    # Optional identity evidence
    loyalty_id = row["loyalty_id"]

    if loyalty_id is not None and not isinstance(loyalty_id, str):
        errors.append("INVALID_LOYALTY_ID")

    # Positive integer attributes
    for field in ("product_id", "quantity"):
        value = row[field]

        if (
            not isinstance(value, str)
            or not re.fullmatch(r"[0-9]{1,19}", value)
            or not 1 <= int(value) <= MAX_ID
        ):
            errors.append(f"INVALID_{field.upper()}")

    # Price validation
    try:
        price = Decimal(row["unit_price"])

        if (
            not price.is_finite()
            or price < 0
            or price > MAX_PRICE
            or price.as_tuple().exponent < -2
        ):
            errors.append("INVALID_UNIT_PRICE")

    except (InvalidOperation, TypeError, ValueError):
        errors.append("INVALID_UNIT_PRICE")

    # Timestamp validation
    try:
        value = row["transaction_time"]
        timestamp = datetime.fromisoformat(value)

        if (
            timestamp.utcoffset() != timedelta(0)
            or timestamp.year != 2019
            or timestamp.month != 10
            or re.search(r"\.\d{7,}", value)
        ):
            errors.append("INVALID_TRANSACTION_TIME")

    except (TypeError, ValueError):
        errors.append("INVALID_TRANSACTION_TIME")

    return errors
