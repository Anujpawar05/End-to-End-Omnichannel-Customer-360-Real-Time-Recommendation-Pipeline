import json
from decimal import Decimal

from src.ingestion.config import (
    MOBILE_SOURCE,
    SOURCE_MANIFEST,
    BATCH_SIZE
)
from src.utils.storage import fingerprint
from src.utils.lineage import mobile_occurrence_key


def verify_source():
    manifest = json.loads(
        SOURCE_MANIFEST.read_text(encoding="utf-8")
    )

    source = next(
        item for item in manifest["files"]
        if item["filename"] == MOBILE_SOURCE.name
    )

    before = MOBILE_SOURCE.stat()

    if before.st_size != source["size_bytes"]:
        raise ValueError("Mobile source size mismatch")

    checksum = fingerprint(MOBILE_SOURCE)
    after = MOBILE_SOURCE.stat()

    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
    ):
        raise ValueError("Mobile source changed during verification")

    if checksum != source["sha256"]:
        raise ValueError("Mobile source checksum mismatch")

    return checksum


def reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_ATTRIBUTE")

        result[key] = value

    return result


def reject_constant(value):
    raise ValueError("INVALID_JSON_CONSTANT")


def parse_mobile_line(line):
    try:
        row = json.loads(
            line,
            parse_float=Decimal,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant
        )

    except json.JSONDecodeError:
        return None, ["INVALID_JSON"]

    except ValueError as error:
        code = str(error)

        if code not in {
            "DUPLICATE_JSON_ATTRIBUTE",
            "INVALID_JSON_CONSTANT"
        }:
            code = "INVALID_JSON"

        return None, [code]

    if not isinstance(row, dict):
        return None, ["INVALID_SCHEMA"]

    return row, []


def read_mobile_batches(batch_size=BATCH_SIZE):
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("Invalid mobile batch size")

    checksum = verify_source()

    with MOBILE_SOURCE.open(
        encoding="utf-8", newline=""
    ) as file:

        batch = []

        for ordinal, line in enumerate(file, start=1):
            original = line.rstrip("\r\n")
            row, errors = parse_mobile_line(original)

            batch.append({
                "source_file_sha256": checksum,
                "source_record_ordinal": ordinal,
                "source_occurrence_key": mobile_occurrence_key(
                    checksum, ordinal
                ),
                "original_line": original,
                "values": row,
                "parse_errors": errors
            })

            if len(batch) == batch_size:
                yield batch
                batch = []

        if batch:
            yield batch
