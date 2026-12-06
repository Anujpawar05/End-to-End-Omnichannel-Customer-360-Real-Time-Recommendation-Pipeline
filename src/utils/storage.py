import csv
import gzip
import hashlib
import io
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