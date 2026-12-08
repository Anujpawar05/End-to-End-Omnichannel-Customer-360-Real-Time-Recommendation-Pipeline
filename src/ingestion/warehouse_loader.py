from src.ingestion.warehouse_planner import TARGET_TABLES
from src.ingestion.warehouse_replay import (
    AUDIT_IDENTITY_FIELDS,
    decide_load_action
)

AUDIT_TABLE = "CUSTOMER360.AUDIT.INGESTION_BATCH_AUDIT"

AUDIT_FIELDS = AUDIT_IDENTITY_FIELDS + (
    "loaded_records",
    "load_status"
)


def read_audit(cursor, plan):
    columns = ", ".join(AUDIT_FIELDS)

    cursor.execute(
        f"""
        SELECT {columns}
        FROM {AUDIT_TABLE}
        WHERE source_system = %s
          AND batch_id = %s
        """,
        (
            plan["source_system"],
            plan["batch_id"]
        )
    )

    return [
        dict(zip(AUDIT_FIELDS, row, strict=True))
        for row in cursor.fetchall()
    ]


def warehouse_count(cursor, plan):
    table = (
        f"CUSTOMER360.RAW."
        f"{TARGET_TABLES[plan['source_system']]}"
    )

    if plan["target_table"] != table:
        raise ValueError("Unexpected warehouse target table")

    cursor.execute(
        f"""
        SELECT COUNT(*)
        FROM {table}
        WHERE batch_id = %s
        """,
        (plan["batch_id"],)
    )

    return int(cursor.fetchone()[0])


def insert_audit(cursor, plan, loaded, status, query_id):
    fields = AUDIT_FIELDS + ("copy_query_id",)

    values = tuple(
        plan[field]
        for field in AUDIT_IDENTITY_FIELDS
    ) + (
        loaded,
        status,
        query_id
    )

    columns = ", ".join(fields)
    placeholders = ", ".join(["%s"] * len(fields))

    cursor.execute(
        f"""
        INSERT INTO {AUDIT_TABLE} (
            {columns}, completed_at
        )
        SELECT
            {placeholders},
            CONVERT_TIMEZONE(
                'UTC', CURRENT_TIMESTAMP()
            )::TIMESTAMP_NTZ(6)
        """,
        values
    )


def load_batch(connection, plan):
    """
    Execute one validated loading plan.

    Requires a dedicated, configured warehouse connection
    and externally enforced single-writer execution.
    """

    cursor = connection.cursor()

    try:
        cursor.execute("BEGIN TRANSACTION")

        audit_rows = read_audit(cursor, plan)
        existing_count = warehouse_count(cursor, plan)

        action = decide_load_action(
            plan, audit_rows, existing_count
        )

        if action.startswith("BLOCK_"):
            raise RuntimeError(action)

        if action == "SKIP_LOADED":
            cursor.execute("ROLLBACK")

            return {
                "action": action,
                "loaded_records": 0
            }

        query_id = None

        if action == "COPY":
            if not plan["copy_sql"]:
                raise ValueError("Missing COPY statement")

            cursor.execute(plan["copy_sql"])
            query_id = cursor.sfqid

            if not query_id:
                raise RuntimeError("Missing COPY query ID")

        elif action != "SKIP_EMPTY":
            raise RuntimeError("Unexpected loading action")

        loaded = warehouse_count(cursor, plan)

        if loaded != plan["expected_records"]:
            raise RuntimeError(
                "Warehouse reconciliation failed: "
                f"expected={plan['expected_records']}, "
                f"actual={loaded}"
            )

        status = (
            "SKIPPED_EMPTY"
            if action == "SKIP_EMPTY"
            else "LOADED"
        )

        insert_audit(
            cursor, plan, loaded, status, query_id
        )

        final_audit = read_audit(cursor, plan)

        if decide_load_action(
            plan, final_audit, loaded
        ) != "SKIP_LOADED":
            raise RuntimeError("Audit reconciliation failed")

        cursor.execute("COMMIT")

        return {
            "action": action,
            "loaded_records": loaded
        }

    except Exception:
        cursor.execute("ROLLBACK")
        raise

    finally:
        cursor.close()
