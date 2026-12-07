import json
import csv
import gzip
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.config import STAGING_DIR, CONTRACT_VERSION
from src.validation.crm_contract import CRM_FIELDS
from src.utils.lineage import crm_batch_id
from src.utils.storage import (
    write_gzip_csv,
    fingerprint,
    publish_object
)
from src.ingestion.crm_serializer import (
    RAW_FIELDS,
    NULL_TOKEN,
    serialize_crm_row
)
from src.validation.crm_contract import validate_crm_row
from src.utils.storage import verify_object
QUARANTINE_FIELDS = (
    "batch_id",
    "archive_record_ordinal",
    "source_payload",
    "error_codes"
)


def archive_row(row):
    if set(row) != set(CRM_FIELDS):
        raise ValueError("Unexpected CRM source schema")

    return {
        field: json.dumps(
            row[field].isoformat()
            if isinstance(row[field], datetime)
            else row[field],
            ensure_ascii=True
        )
        for field in CRM_FIELDS
    }


def capture_crm_snapshot(
    rows_factory,
    cutoff,
    previous_watermark=None,
    root=STAGING_DIR
):
    batch_id = crm_batch_id(
        previous_watermark,
        cutoff,
        CONTRACT_VERSION
    )

    root = Path(root)

    directory = root / "source_archive" / "crm" / batch_id
    archive = directory / "records.csv.gz"
    receipt = directory / "receipt.json"

    # Reuse an existing immutable snapshot.
    if receipt.exists():
        metadata = json.loads(
            receipt.read_text(encoding="utf-8")
        )

        if (
            metadata["batch_id"] != batch_id
            or not archive.is_file()
            or archive.stat().st_size != metadata["size_bytes"]
            or fingerprint(archive) != metadata["sha256"]
        ):
            raise RuntimeError("CRM archive integrity failure")

        return metadata

    if archive.exists():
        raise RuntimeError("Incomplete CRM archive publication")

    directory.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=directory) as temp:
        temp = Path(temp)

        data_file = temp / "records.csv.gz"

        metadata = write_gzip_csv(
            data_file,
            CRM_FIELDS,
            (archive_row(row) for row in rows_factory())
        )

        metadata.update({
            "batch_id": batch_id,
            "source_system": "crm",
            "contract_version": CONTRACT_VERSION,
            "object_key": archive.relative_to(root).as_posix()
        })

        receipt_file = temp / "receipt.json"

        receipt_file.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8"
        )

        publish_object(data_file, archive)
        publish_object(receipt_file, receipt)

    return metadata
def iter_crm_archive(metadata, root=STAGING_DIR):
    batch_id = metadata["batch_id"]

    object_key = (
        f"source_archive/crm/{batch_id}/records.csv.gz"
    )

    if metadata["object_key"] != object_key:
        raise RuntimeError("Invalid CRM archive location")

    archive = Path(root) / object_key

    if (
        not archive.is_file()
        or archive.stat().st_size != metadata["size_bytes"]
        or fingerprint(archive) != metadata["sha256"]
    ):
        raise RuntimeError("CRM archive integrity failure")

    count = 0

    with gzip.open(
        archive, "rt", encoding="utf-8", newline=""
    ) as file:

        reader = csv.reader(file, strict=True)

        if next(reader, None) != list(CRM_FIELDS):
            raise RuntimeError("CRM archive schema mismatch")

        for values in reader:
            if len(values) != len(CRM_FIELDS):
                raise RuntimeError("Invalid archive record")

            row = {
                field: json.loads(value)
                for field, value in zip(CRM_FIELDS, values)
            }

            for field in ("created_at", "updated_at"):
                if isinstance(row[field], str):
                    try:
                        row[field] = datetime.fromisoformat(
                            row[field]
                        )
                    except ValueError:
                        pass

            count += 1
            yield row

    if count != metadata["record_count"]:
        raise RuntimeError("CRM archive count mismatch")
    QUARANTINE_FIELDS = (
    "batch_id",
    "archive_record_ordinal",
    "source_payload",
    "error_codes"
)


def publish_crm_snapshot(
    metadata,
    cutoff,
    previous_watermark=None,
    root=STAGING_DIR
):
    batch_id = crm_batch_id(
        previous_watermark,
        cutoff,
        CONTRACT_VERSION
    )

    if metadata["batch_id"] != batch_id:
        raise ValueError("CRM batch identity mismatch")

    root = Path(root)
    accepted = []
    rejected = []
    version_keys = set()
    last_watermark = None

    for ordinal, row in enumerate(
        iter_crm_archive(metadata, root), start=1
    ):
        errors = validate_crm_row(row)

        if any(value == NULL_TOKEN for value in row.values()):
            errors.append("RESERVED_NULL_TOKEN")

        if errors:
            rejected.append({
                "batch_id": batch_id,
                "archive_record_ordinal": ordinal,
                "source_payload": json.dumps(archive_row(row)),
                "error_codes": json.dumps(errors)
            })
            continue

        record = serialize_crm_row(
            row, batch_id, CONTRACT_VERSION
        )

        key = record["source_occurrence_key"]

        if key in version_keys:
            raise RuntimeError("Duplicate CRM version")

        version_keys.add(key)
        accepted.append(record)

        watermark = (
            record["updated_at"],
            record["crm_customer_id"]
        )

        if last_watermark is None or watermark > last_watermark:
            last_watermark = watermark

    if len(accepted) + len(rejected) != metadata["record_count"]:
        raise RuntimeError("CRM reconciliation failure")

    with TemporaryDirectory(dir=root) as directory:
        temp = Path(directory)

        raw_file = temp / "raw.csv.gz"
        quarantine_file = temp / "quarantine.csv.gz"

        raw = write_gzip_csv(
            raw_file, RAW_FIELDS, accepted
        )

        quarantine = write_gzip_csv(
            quarantine_file,
            QUARANTINE_FIELDS,
            rejected
        )

        for name, obj in (
            ("raw", raw),
            ("quarantine", quarantine)
        ):
            obj["filename"] = "records.csv.gz"
            obj["object_key"] = (
                f"{name}/crm/{batch_id}/records.csv.gz"
            )

        manifest = {
            "batch_id": batch_id,
            "source_system": "crm",
            "contract_version": CONTRACT_VERSION,
            "cutoff": cutoff.isoformat(),
            "previous_watermark": (
                [previous_watermark[0].isoformat(),
                 previous_watermark[1]]
                if previous_watermark else None
            ),
            "candidate_watermark": (
                list(last_watermark)
                if last_watermark else None
            ),
            "input_count": metadata["record_count"],
            "accepted_count": raw["record_count"],
            "rejected_count": quarantine["record_count"],
            "objects": {
                "archive": metadata,
                "raw": raw,
                "quarantine": quarantine
            }
        }

        manifest_file = temp / "manifest.json"

        manifest_file.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8"
        )

        destination = (
            root / "manifests" / "crm" / f"{batch_id}.json"
        )

        objects = [
            (raw_file, root / raw["object_key"]),
            (quarantine_file, root / quarantine["object_key"])
        ]

        if destination.exists():
            verify_object(manifest_file, destination)

            for source, target in objects:
                verify_object(source, target)
        else:
            for source, target in objects:
                publish_object(source, target)

            publish_object(manifest_file, destination)

    return manifest