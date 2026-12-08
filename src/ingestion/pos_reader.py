import csv
import json

from src.ingestion.config import (
    POS_SOURCE,
    SOURCE_MANIFEST,
    BATCH_SIZE
)
from src.utils.storage import fingerprint
from src.utils.lineage import pos_occurrence_key
from src.validation.pos_contract import POS_FIELDS


def verify_source():
    manifest = json.loads(
        SOURCE_MANIFEST.read_text(encoding="utf-8")
    )

    source = next(
        item for item in manifest["files"]
        if item["filename"] == POS_SOURCE.name
    )

    before = POS_SOURCE.stat()

    if before.st_size != source["size_bytes"]:
        raise ValueError("POS source size mismatch")

    checksum = fingerprint(POS_SOURCE)
    after = POS_SOURCE.stat()

    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
    ):
        raise ValueError("POS source changed during verification")

    if checksum != source["sha256"]:
        raise ValueError("POS source checksum mismatch")

    return checksum


def read_pos_batches(batch_size=BATCH_SIZE):
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("Invalid POS batch size")

    checksum = verify_source()

    with POS_SOURCE.open(
        encoding="utf-8", newline=""
    ) as file:

        reader = csv.reader(file, strict=True)

        if next(reader, None) != list(POS_FIELDS):
            raise ValueError("Unexpected POS source header")

        batch = []

        for ordinal, values in enumerate(reader, start=1):
            batch.append({
                "source_file_sha256": checksum,
                "source_record_ordinal": ordinal,
                "source_occurrence_key": pos_occurrence_key(
                    checksum, ordinal
                ),
                "values": values
            })

            if len(batch) == batch_size:
                yield batch
                batch = []

        if batch:
            yield batch
