import json

from src.validation.pos_contract import POS_FIELDS

NULL_TOKEN = r"\N"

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

RAW_FIELDS = POS_FIELDS + METADATA_FIELDS + (
    "business_key",
    "warnings"
)

QUARANTINE_FIELDS = METADATA_FIELDS + (
    "original_values",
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
        f"pos:{record['source_file_sha256']}:"
        f"{record['source_record_ordinal']}"
    )

    return {field: metadata[field] for field in METADATA_FIELDS}


def serialize_accepted(record, batch_id):
    if record["errors"]:
        raise ValueError("Cannot serialize rejected POS record as raw")

    row = dict(zip(POS_FIELDS, record["values"], strict=True))

    if any(value == NULL_TOKEN for value in row.values()):
        raise ValueError("Reserved NULL token collision")

    if row["loyalty_id"] in ("", None):
        row["loyalty_id"] = NULL_TOKEN

    return {
        **row,
        **get_metadata(record, batch_id),
        "business_key": record["business_key"],
        "warnings": json.dumps(record["warnings"])
    }


def serialize_rejected(record, batch_id):
    return {
        **get_metadata(record, batch_id),
        "original_values": json.dumps(record["values"]),
        "errors": json.dumps(record["errors"]),
        "warnings": json.dumps(record["warnings"])
    }
