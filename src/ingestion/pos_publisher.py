import json
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.config import STAGING_DIR, CONTRACT_VERSION
from src.ingestion.pos_router import route_pos_batch
from src.ingestion.pos_serializer import (
    RAW_FIELDS,
    QUARANTINE_FIELDS,
    serialize_accepted,
    serialize_rejected
)
from src.ingestion.pos_manifest import build_pos_manifest
from src.utils.lineage import pos_batch_id, pos_occurrence_key
from src.utils.storage import (
    write_gzip_csv,
    verify_object,
    publish_object
)


def publish_pos_batch(batch, root=STAGING_DIR):
    if not batch:
        raise ValueError("Empty POS batch")

    checksum = batch[0]["source_file_sha256"]
    start = batch[0]["source_record_ordinal"]
    end = start + len(batch) - 1

    for ordinal, record in enumerate(batch, start):
        if (
            record["source_file_sha256"] != checksum
            or record["source_record_ordinal"] != ordinal
            or record["source_occurrence_key"]
            != pos_occurrence_key(checksum, ordinal)
        ):
            raise ValueError("Invalid POS batch lineage")

    batch_id = pos_batch_id(
        checksum, start, end, CONTRACT_VERSION
    )

    accepted, rejected = route_pos_batch(batch)

    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=root) as directory:
        temp = Path(directory)

        raw_file = temp / "raw.csv.gz"
        quarantine_file = temp / "quarantine.csv.gz"

        raw = write_gzip_csv(
            raw_file,
            RAW_FIELDS,
            (serialize_accepted(r, batch_id) for r in accepted)
        )

        quarantine = write_gzip_csv(
            quarantine_file,
            QUARANTINE_FIELDS,
            (serialize_rejected(r, batch_id) for r in rejected)
        )

        raw["filename"] = "records.csv.gz"
        quarantine["filename"] = "records.csv.gz"

        manifest = build_pos_manifest(
            checksum, start, end, raw, quarantine
        )

        manifest_file = temp / "manifest.json"

        manifest_file.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8"
        )

        destination = (
            root / "manifests" / "pos" / f"{batch_id}.json"
        )

        objects = [
            (
                raw_file,
                root / manifest["objects"]["raw"]["object_key"]
            ),
            (
                quarantine_file,
                root / manifest["objects"]["quarantine"]["object_key"]
            )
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
