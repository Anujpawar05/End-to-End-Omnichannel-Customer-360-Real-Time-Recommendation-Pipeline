import json
from datetime import timezone

from src.validation.crm_contract import (
    CRM_FIELDS,
    validate_crm_row
)
from src.utils.lineage import crm_version_key


NULL_TOKEN = r"\N"

RAW_FIELDS = CRM_FIELDS + (
    "source_system",
    "is_synthetic",
    "contract_version",
    "batch_id",
    "source_locator",
    "source_occurrence_key"
)


def serialize_crm_row(row, batch_id, contract_version):
    errors = validate_crm_row(row)

    if errors:
        raise ValueError(f"Invalid CRM record: {errors}")

    result = {}

    for field in CRM_FIELDS:
        value = row[field]

        if value is None:
            result[field] = NULL_TOKEN

        elif field in ("created_at", "updated_at"):
            result[field] = value.astimezone(
                timezone.utc
            ).isoformat(timespec="microseconds")

        else:
            if value == NULL_TOKEN:
                raise ValueError("Reserved NULL token collision")

            result[field] = str(value)

    result.update({
        "source_system": "crm",
        "is_synthetic": "true",
        "contract_version": contract_version,
        "batch_id": batch_id,
        "source_locator": json.dumps(
            [
                "crm",
                row["crm_customer_id"],
                result["updated_at"]
            ],
            separators=(",", ":")
        ),
        "source_occurrence_key": crm_version_key(
            row["crm_customer_id"],
            row["updated_at"]
        )
    })

    return result