import json
import re
from pathlib import Path

from src.ingestion.config import PROJECT_ROOT, STAGING_DIR
from src.ingestion.warehouse_manifest import (
    discover_manifests,
    require
)

COPY_TEMPLATE = (
    PROJECT_ROOT /
    "infrastructure/snowflake/11_copy_into.sql"
)

TARGET_TABLES = {
    "web": "RAW_WEB_EVENTS",
    "crm": "RAW_CRM_CUSTOMERS",
    "pos": "RAW_POS_TRANSACTIONS",
    "mobile": "RAW_MOBILE_EVENTS"
}


def read_copy_templates(path=COPY_TEMPLATE):
    sql = Path(path).read_text(encoding="utf-8-sig")

    templates = {}

    for source, table in TARGET_TABLES.items():

        matches = re.findall(
            rf"COPY INTO {table}\s*\(.*?;",
            sql,
            flags=re.DOTALL
        )

        require(
            len(matches) == 1,
            f"Missing or duplicate COPY template: {source}"
        )

        statement = matches[0]

        require(
            statement.count("<BATCH_ID>") == 1,
            f"Invalid batch placeholder: {source}"
        )

        require(
            f"@CUSTOMER360.RAW.STG_{source.upper()}"
            in statement,
            f"Invalid stage reference: {source}"
        )

        for option in (
            "ON_ERROR = ABORT_STATEMENT",
            "FORCE = FALSE",
            "PURGE = FALSE",
            "LOAD_UNCERTAIN_FILES = FALSE"
        ):
            require(
                option in statement,
                f"Missing COPY safety option: {option}"
            )

        templates[source] = statement

    return templates


def build_load_plan(root=STAGING_DIR,
                    template_path=COPY_TEMPLATE):

    templates = read_copy_templates(template_path)

    plans = []
    identities = set()

    for manifest in discover_manifests(root):

        source = manifest["source_system"]
        batch_id = manifest["batch_id"]
        raw = manifest["objects"]["raw"]

        identity = (source, batch_id)

        require(
            identity not in identities,
            f"Duplicate batch identity: {identity}"
        )

        identities.add(identity)

        relative_file = f"{batch_id}/records.csv.gz"

        statement = templates[source].replace(
            "<BATCH_ID>", batch_id
        )

        require(
            f"FILES = ('{relative_file}')" in statement,
            f"Invalid COPY file selection: {identity}"
        )

        require(
            "<BATCH_ID>" not in statement,
            "Unresolved batch placeholder"
        )

        empty = manifest["accepted_count"] == 0

        plans.append({
            "source_system": source,
            "batch_id": batch_id,
            "contract_version": manifest["contract_version"],
            "target_table": (
                f"CUSTOMER360.RAW.{TARGET_TABLES[source]}"
            ),
            "object_key": raw["object_key"],
            "object_sha256": raw["sha256"],
            "object_size_bytes": raw["size_bytes"],
            "expected_records": manifest["accepted_count"],
            "rejected_records": manifest["rejected_count"],
            "action": "SKIP_EMPTY" if empty else "COPY",
            "copy_sql": None if empty else statement
        })

    return plans


def main():
    plans = build_load_plan()

    for plan in plans:
        print(
            f"{plan['source_system'].upper()} | "
            f"{plan['batch_id'][:16]}... | "
            f"{plan['action']} | "
            f"records={plan['expected_records']:,}"
        )

    print(json.dumps({
        "planned_batches": len(plans),
        "copy_operations": sum(
            plan["action"] == "COPY"
            for plan in plans
        ),
        "expected_records": sum(
            plan["expected_records"]
            for plan in plans
        ),
        "rejected_records": sum(
            plan["rejected_records"]
            for plan in plans
        ),
        "warehouse_connections": 0,
        "executed_statements": 0,
        "execution_mode": "DRY_RUN"
    }, indent=2))

    print("WAREHOUSE LOAD PLAN GENERATION: PASSED")


if __name__ == "__main__":
    main()
