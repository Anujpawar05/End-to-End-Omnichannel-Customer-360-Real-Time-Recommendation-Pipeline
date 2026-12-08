import json

from src.ingestion.pos_reader import read_pos_batches
from src.ingestion.pos_publisher import publish_pos_batch


def main():
    totals = {
        "batches": 0,
        "input_count": 0,
        "accepted_count": 0,
        "rejected_count": 0
    }

    for batch in read_pos_batches():
        manifest = publish_pos_batch(batch)

        totals["batches"] += 1

        for field in (
            "input_count",
            "accepted_count",
            "rejected_count"
        ):
            totals[field] += manifest[field]

        print(
            f"Batch {totals['batches']}: "
            f"{manifest['batch_id']} | "
            f"accepted={manifest['accepted_count']:,} | "
            f"rejected={manifest['rejected_count']:,}"
        )

    if (
        totals["input_count"]
        != totals["accepted_count"] + totals["rejected_count"]
    ):
        raise RuntimeError("POS reconciliation failed")

    print(json.dumps(totals, indent=2))
    print("POS PIPELINE RECONCILIATION: PASSED")


if __name__ == "__main__":
    main()
