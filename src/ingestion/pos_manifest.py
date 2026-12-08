import re

from src.ingestion.config import CONTRACT_VERSION
from src.utils.lineage import pos_batch_id


def build_pos_manifest(
    checksum, start, end, raw, quarantine
):
    batch_id = pos_batch_id(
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
        "source_system": "pos",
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
                    f"raw/pos/{batch_id}/records.csv.gz"
                )
            },
            "quarantine": {
                **quarantine,
                "object_key": (
                    f"quarantine/pos/{batch_id}/records.csv.gz"
                )
            }
        }
    }
