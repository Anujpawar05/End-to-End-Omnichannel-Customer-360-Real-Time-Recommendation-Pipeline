AUDIT_IDENTITY_FIELDS = (
    "source_system",
    "batch_id",
    "contract_version",
    "target_table",
    "object_key",
    "object_sha256",
    "object_size_bytes",
    "expected_records",
    "rejected_records"
)


def decide_load_action(plan, audit_rows, warehouse_count):

    if (
        type(warehouse_count) is not int
        or warehouse_count < 0
    ):
        raise ValueError("Invalid warehouse record count")

    expected = plan["expected_records"]

    if type(expected) is not int or expected < 0:
        raise ValueError("Invalid expected record count")

    if len(audit_rows) > 1:
        return "BLOCK_DUPLICATE_AUDIT"

    if not audit_rows:

        if warehouse_count != 0:
            return "BLOCK_UNAUDITED"

        if expected == 0:
            return "SKIP_EMPTY"

        return "COPY"

    audit = audit_rows[0]

    for field in AUDIT_IDENTITY_FIELDS:
        if audit[field] != plan[field]:
            return "BLOCK_CONFLICT"

    expected_status = (
        "SKIPPED_EMPTY" if expected == 0 else "LOADED"
    )

    if audit["load_status"] != expected_status:
        return "BLOCK_RECONCILIATION"

    if (
        audit["loaded_records"] != expected
        or warehouse_count != expected
    ):
        return "BLOCK_RECONCILIATION"

    return "SKIP_LOADED"
