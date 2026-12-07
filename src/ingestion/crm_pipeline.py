import argparse
import getpass
import json
from datetime import datetime, timezone

import psycopg

from src.ingestion.crm_reader import read_crm_batches
from src.ingestion.crm_checkpoint import parse_watermark
from src.ingestion.crm_publisher import (
    capture_crm_snapshot,
    publish_crm_snapshot
)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--staging-dir", required=True)
    parser.add_argument("--cutoff", required=True)
    parser.add_argument("--previous-watermark", nargs=2)

    args = parser.parse_args()

    cutoff = datetime.fromisoformat(args.cutoff)

    if cutoff.utcoffset() is None:
        raise ValueError("Timezone-aware cutoff required")

    cutoff = cutoff.astimezone(timezone.utc)

    previous = parse_watermark(args.previous_watermark)

    def source_rows():
        with psycopg.connect(
            host="crm-postgres",
            port=5432,
            dbname="customer360_crm",
            user="crm_reader",
            password=getpass.getpass("CRM password: "),
            autocommit=True,
            connect_timeout=10
        ) as conn:

            for batch in read_crm_batches(
                conn,
                cutoff,
                previous_watermark=previous,
                batch_size=30000
            ):
                yield from batch

    metadata = capture_crm_snapshot(
        source_rows,
        cutoff,
        previous_watermark=previous,
        root=args.staging_dir
    )

    manifest = publish_crm_snapshot(
        metadata,
        cutoff,
        previous_watermark=previous,
        root=args.staging_dir
    )

    if (
        manifest["rejected_count"] != 0
        or manifest["input_count"] != manifest["accepted_count"]
    ):
        raise RuntimeError("CRM reconciliation failed")

    print(json.dumps(manifest, indent=2))
    print("CRM SNAPSHOT RECONCILIATION: PASSED")


if __name__ == "__main__":
    main()