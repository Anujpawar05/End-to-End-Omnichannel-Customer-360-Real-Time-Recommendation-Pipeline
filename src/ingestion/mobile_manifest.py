import re

from src.ingestion.config import CONTRACT_VERSION
from src.utils.lineage import mobile_batch_id


def build_mobile_manifest(
    checksum, start, end, raw, quarantine
):
    batch_id = mobile_batch_id(
        checksum, start, end, CONTRACT_VERSION
    )

    input_count = end - start + 1

    for metadata in (raw, quarantine):
        if metadata["record_count"] < 0:
            raise ValueError("Invalid record count")

        if metadata["size_bytes"] <= 0:
            raise ValueError("Invalid file size")

        if not re.fullmatch(
            r"[0-9a-f]{64}", metadata["sha256"]
        ):
            raise ValueError("Invalid file checksum")

    accepted = raw["record_count"]
    rejected = quarantine["record_count"]

    if input_count != accepted + rejected:
        raise ValueError("Batch reconciliation failed")

    return {
        "manifest_version": 1,
        "source_system": "mobile",
        "contract_version": CONTRACT_VERSION,
        "batch_id": batch_id,
        "source_file_sha256": checksum,
        "start_ordinal": start,
        "end_ordinal": end,
        "input_count": input_count,
        "accepted_count": accepted,
        "rejected_count": rejected,
        "objects": {
            "raw": {
                **raw,
                "object_key": (
                    f"raw/mobile/{batch_id}/records.csv.gz"
                )
            },
            "quarantine": {
                **quarantine,
                "object_key": (
                    f"quarantine/mobile/{batch_id}/records.csv.gz"
                )
            }
        }
    }
