import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from src.ingestion.config import STAGING_DIR, WEB_SOURCE
from src.ingestion.web_reader import read_web_batches, verify_source
from src.ingestion.web_publisher import (
    publish_web_batch,
    publish_object,
    verify_object
)


def source_signature():
    stat = WEB_SOURCE.stat()
    return stat.st_size, stat.st_mtime_ns


def run_web_ingestion(limit, staging_dir=STAGING_DIR):
    if type(limit) is not int or limit < 1:
        raise ValueError("Invalid record limit")

    started = perf_counter()
    before = source_signature()

    root = Path(staging_dir)
    root.mkdir(parents=True, exist_ok=True)

    manifests = []

    with TemporaryDirectory(dir=root) as directory:
        temporary = Path(directory)

        for batch in read_web_batches(limit):
            manifests.append(
                publish_web_batch(batch, temporary)
            )

        total = sum(m["input_count"] for m in manifests)

        if total != limit:
            raise RuntimeError("Incomplete source extraction")

        checksum = verify_source()

        if source_signature() != before or any(
            m["source_file_sha256"] != checksum
            for m in manifests
        ):
            raise RuntimeError("Source changed during ingestion")

        for manifest in manifests:
            batch_id = manifest["batch_id"]
            key = f"manifests/web/{batch_id}.json"

            committed = (root / key).exists()

            if committed:
                verify_object(temporary / key, root / key)

            for metadata in manifest["objects"].values():
                object_key = metadata["object_key"]

                if committed:
                    verify_object(
                        temporary / object_key,
                        root / object_key
                    )
                else:
                    publish_object(
                        temporary / object_key,
                        root / object_key
                    )

            publish_object(temporary / key, root / key)

    print(f"Input records: {total:,}")
    print(f"Accepted: {sum(m['accepted_count'] for m in manifests):,}")
    print(f"Rejected: {sum(m['rejected_count'] for m in manifests):,}")
    print(f"Batches: {len(manifests)}")
    print(f"Elapsed seconds: {perf_counter() - started:.2f}")
    print("Web ingestion: SUCCESS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("--limit", type=int, required=True)

    parser.add_argument(
        "--staging-dir", type=Path, default=STAGING_DIR
    )

    args = parser.parse_args()

    run_web_ingestion(args.limit, args.staging_dir)