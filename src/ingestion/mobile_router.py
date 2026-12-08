from src.ingestion.config import CONTRACT_VERSION
from src.validation.mobile_contract import (
    MOBILE_FIELDS,
    validate_mobile_row
)
from src.utils.lineage import mobile_business_key


def route_mobile_batch(batch):
    accepted = []
    rejected = []

    for record in batch:
        errors = list(record["parse_errors"])
        row = record["values"]
        business_key = None

        if not errors:
            if (
                not isinstance(row, dict)
                or set(row) != set(MOBILE_FIELDS)
            ):
                errors.append("INVALID_SCHEMA")
            else:
                errors = validate_mobile_row(row)

        if not errors:
            business_key = mobile_business_key(
                row["event_id"]
            )

        enriched = {
            **record,
            "source_system": "mobile",
            "is_synthetic": True,
            "contract_version": CONTRACT_VERSION,
            "business_key": business_key,
            "errors": errors,
            "warnings": []
        }

        if errors:
            rejected.append(enriched)
        else:
            accepted.append(enriched)

    return accepted, rejected
