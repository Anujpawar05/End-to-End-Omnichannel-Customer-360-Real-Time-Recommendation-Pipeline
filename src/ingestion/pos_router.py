from src.ingestion.config import CONTRACT_VERSION
from src.validation.pos_contract import (
    POS_FIELDS,
    validate_pos_row
)
from src.utils.lineage import pos_business_key


def route_pos_batch(batch):
    accepted = []
    rejected = []

    for record in batch:
        values = record["values"]
        business_key = None

        if len(values) != len(POS_FIELDS):
            errors = ["INVALID_COLUMN_COUNT"]
        else:
            row = dict(zip(POS_FIELDS, values))
            errors = validate_pos_row(row)

            if not errors:
                business_key = pos_business_key(
                    row["transaction_id"],
                    row["line_id"]
                )

        enriched = {
            **record,
            "source_system": "pos",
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
