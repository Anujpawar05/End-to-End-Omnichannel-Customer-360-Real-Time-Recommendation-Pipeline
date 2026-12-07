import re
from datetime import datetime, timezone

CRM_FIELDS = (
    "crm_customer_id",
    "web_user_id",
    "customer_name",
    "email",
    "city",
    "loyalty_id",
    "loyalty_tier",
    "created_at",
    "updated_at"
)

MAX_ID = 2**63 - 1


def validate_crm_row(row):
    if set(row) != set(CRM_FIELDS):
        raise ValueError("Unexpected CRM source schema")

    errors = []

    # Required text attributes
    for field in ("crm_customer_id", "customer_name"):
        value = row[field]

        if not isinstance(value, str) or not value.strip():
            errors.append(f"INVALID_{field.upper()}")

    # Optional web identity
    web_id = row["web_user_id"]

    if web_id is not None:
        if type(web_id) is not int or not 1 <= web_id <= MAX_ID:
            errors.append("INVALID_WEB_USER_ID")

    # Synthetic email validation
    email = row["email"]

    if email is not None:
        if not isinstance(email, str) or not re.fullmatch(
            r"[^@\s]+@example\.invalid", email
        ):
            errors.append("INVALID_EMAIL")

    # Nullable text attributes
    for field in ("city", "loyalty_id", "loyalty_tier"):
        value = row[field]

        if value is not None and not isinstance(value, str):
            errors.append(f"INVALID_{field.upper()}")

    # Timestamp validation
    timestamps = {}

    for field in ("created_at", "updated_at"):
        value = row[field]

        if not isinstance(value, datetime) or value.utcoffset() is None:
            errors.append(f"INVALID_{field.upper()}")
        else:
            timestamps[field] = value.astimezone(timezone.utc)

    if len(timestamps) == 2:
        if timestamps["updated_at"] < timestamps["created_at"]:
            errors.append("INVALID_TIMESTAMP_ORDER")

    return errors