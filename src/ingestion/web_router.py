from src.ingestion.config import CONTRACT_VERSION
from src.validation.web_contract import validate_web_row


def route_web_batch(batch):
    accepted = []
    rejected = []

    for record in batch:
        errors, warnings = validate_web_row(record["values"])

        enriched = {
            **record,
            "source_system": "web",
            "is_synthetic": False,
            "contract_version": CONTRACT_VERSION,
            "errors": errors,
            "warnings": warnings
        }

        if errors:
            rejected.append(enriched)
        else:
            accepted.append(enriched)

    return accepted, rejected