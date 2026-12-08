import json
from decimal import Decimal

from src.validation.mobile_contract import (
    MOBILE_FIELDS,
    NULL_TOKEN
)

METADATA_FIELDS = (
    "source_system",
    "is_synthetic",
    "contract_version",
    "batch_id",
    "source_locator",
    "source_occurrence_key",
    "source_file_sha256",
    "source_record_ordinal"
)

RAW_FIELDS = MOBILE_FIELDS + METADATA_FIELDS + (
    "business_key",
    "warnings"
)

QUARANTINE_FIELDS = METADATA_FIELDS + (
    "original_line",
    "errors",
    "warnings"
)


def get_metadata(record, batch_id):
    metadata = {
        field: record[field]
        for field in METADATA_FIELDS
        if field not in {"batch_id", "source_locator"}
    }

    metadata["is_synthetic"] = "true"
    metadata["batch_id"] = batch_id
    metadata["source_locator"] = (
        f"mobile:{record['source_file_sha256']}:"
        f"{record['source_record_ordinal']}"
    )

    return {
        field: metadata[field]
        for field in METADATA_FIELDS
    }


def serialize_accepted(record, batch_id):
    if record["errors"]:
        raise ValueError(
            "Cannot serialize rejected mobile record as raw"
        )

    row = {}

    for field in MOBILE_FIELDS:
        value = record["values"][field]

        if value == NULL_TOKEN:
            raise ValueError("Reserved NULL token collision")

        if value is None:
            row[field] = NULL_TOKEN
        elif field == "price":
            row[field] = format(Decimal(value), ".2f")
        else:
            row[field] = str(value)

    return {
        **row,
        **get_metadata(record, batch_id),
        "business_key": record["business_key"],
        "warnings": json.dumps(record["warnings"])
    }


def serialize_rejected(record, batch_id):
    return {
        **get_metadata(record, batch_id),
        "original_line": record["original_line"],
        "errors": json.dumps(record["errors"]),
        "warnings": json.dumps(record["warnings"])
    }
