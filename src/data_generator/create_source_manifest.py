import hashlib
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "rees46"

sources = [
    ("2019-Oct.csv", "real", "web_source"),
    ("web_user_cohort.csv", "real_derived", "customer_reference"),
    ("product_catalog.csv", "real_derived", "product_reference"),
    ("synthetic_crm.csv", "mixed", "crm_fixture"),
    ("synthetic_pos.csv", "mixed", "pos_source"),
    ("synthetic_mobile.jsonl", "mixed", "mobile_source"),
    ("pos_identity_truth.csv", "synthetic", "evaluation_only"),
    ("mobile_identity_truth.csv", "synthetic", "evaluation_only")
]


def fingerprint(path):
    before = path.stat()
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8 * 1024 * 1024), b""):
            digest.update(chunk)

    after = path.stat()

    if (before.st_size, before.st_mtime_ns) != (
        after.st_size, after.st_mtime_ns
    ):
        raise RuntimeError(f"Source changed: {path.name}")

    return {
        "size_bytes": after.st_size,
        "sha256": digest.hexdigest()
    }


manifest = {
    "project": "Customer360",
    "manifest_version": 1,
    "web_source_records": 42_448_764,
    "web_selected_records": 10_000_000,
    "files": []
}

for filename, classification, purpose in sources:
    manifest["files"].append({
        "filename": filename,
        "classification": classification,
        "purpose": purpose,
        **fingerprint(DATA / filename)
    })

    print(f"Fingerprint completed: {filename}")

output = DATA / "source_manifest.json"

output.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)

print(f"Files registered: {len(sources)}")
print(f"Manifest: {output}")