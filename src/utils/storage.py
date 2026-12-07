import csv
import gzip
import hashlib
import io
import os
from pathlib import Path


def write_gzip_csv(path, fields, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("xb") as raw:
        try:
            with gzip.GzipFile(
                filename="",
                fileobj=raw,
                mode="wb",
                mtime=0
            ) as compressed:
                with io.TextIOWrapper(
                    compressed,
                    encoding="utf-8",
                    newline=""
                ) as text:
                    writer = csv.DictWriter(
                        text,
                        fieldnames=fields,
                        lineterminator="\n"
                    )
                    writer.writeheader()

                    count = 0

                    for row in rows:
                        writer.writerow(row)
                        count += 1

        except Exception:
            raw.close()
            path.unlink()
            raise

    with path.open("rb") as file:
        checksum = hashlib.file_digest(
            file, "sha256"
        ).hexdigest()

    return {
        "filename": path.name,
        "record_count": count,
        "size_bytes": path.stat().st_size,
        "sha256": checksum
    }


def fingerprint(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify_object(source, destination):
    if (
        source.stat().st_size != destination.stat().st_size
        or fingerprint(source) != fingerprint(destination)
    ):
        raise RuntimeError(f"Object conflict: {destination.name}")


def publish_object(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        os.link(source, destination)
    except FileExistsError:
        pass

    verify_object(source, destination)
