import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.ingestion.config import STAGING_DIR
from src.utils.storage import fingerprint


def load_checkpoint(root=STAGING_DIR):
    path = Path(root) / "checkpoints" / "crm.json"

    if not path.exists():
        return None

    return json.loads(path.read_text(encoding="utf-8"))


def parse_watermark(value):
    if value is None:
        return None

    timestamp, customer_id = value
    timestamp = datetime.fromisoformat(timestamp)

    if timestamp.utcoffset() is None or not customer_id:
        raise ValueError("Invalid CRM watermark")

    return timestamp.astimezone(timezone.utc), customer_id


def commit_checkpoint(batch_id, root=STAGING_DIR):
    root = Path(root)

    if not re.fullmatch(r"[0-9a-f]{64}", batch_id):
        raise ValueError("Invalid batch ID")

    manifest_path = root / "manifests" / "crm" / f"{batch_id}.json"
    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )

    if (
        manifest["batch_id"] != batch_id
        or manifest["source_system"] != "crm"
        or manifest["rejected_count"] != 0
        or manifest["input_count"] != manifest["accepted_count"]
    ):
        raise RuntimeError("CRM checkpoint quality gate failed")

    for name, prefix, count in (
        ("archive", "source_archive", manifest["input_count"]),
        ("raw", "raw", manifest["accepted_count"]),
        ("quarantine", "quarantine", 0)
    ):
        obj = manifest["objects"][name]
        key = f"{prefix}/crm/{batch_id}/records.csv.gz"

        if obj["object_key"] != key:
            raise RuntimeError("Invalid object location")

        path = root / key

        if (
            obj["record_count"] != count
            or path.stat().st_size != obj["size_bytes"]
            or fingerprint(path) != obj["sha256"]
        ):
            raise RuntimeError(f"Integrity failure: {name}")

    archive = root / manifest["objects"]["archive"]["object_key"]

    receipt = json.loads(
        (archive.parent / "receipt.json").read_text(
            encoding="utf-8"
        )
    )

    if receipt != manifest["objects"]["archive"]:
        raise RuntimeError("Archive receipt mismatch")

    current = load_checkpoint(root)

    if current and current["batch_id"] == batch_id:
        if current["manifest_sha256"] != fingerprint(manifest_path):
            raise RuntimeError("Committed manifest changed")

        return current

    previous = parse_watermark(
        current["watermark"] if current else None
    )

    if parse_watermark(manifest["previous_watermark"]) != previous:
        raise RuntimeError("Previous checkpoint mismatch")

    candidate = parse_watermark(manifest["candidate_watermark"])

    if candidate is None:
        candidate = previous

    cutoff = datetime.fromisoformat(manifest["cutoff"])

    if (
        candidate is None
        or candidate[0] > cutoff
        or (previous is not None and candidate < previous)
    ):
        raise RuntimeError("Invalid checkpoint advancement")

    checkpoint = {
        "source_system": "crm",
        "batch_id": batch_id,
        "watermark": [
            candidate[0].isoformat(timespec="microseconds"),
            candidate[1]
        ],
        "manifest_sha256": fingerprint(manifest_path)
    }

    path = root / "checkpoints" / "crm.json"
    path.parent.mkdir(parents=True, exist_ok=True)

    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        delete=False
    ) as file:
        temporary = Path(file.name)
        json.dump(checkpoint, file, indent=2)
        file.flush()
        os.fsync(file.fileno())

    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)

    return checkpoint