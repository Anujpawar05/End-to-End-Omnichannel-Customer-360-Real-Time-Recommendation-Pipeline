import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "rees46"


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def check(condition, message):
    if not condition:
        raise ValueError(message)


crm = {
    row["crm_customer_id"]: row
    for row in read_csv("synthetic_crm.csv")
}


def validate_truth(filename, identity, evidence):
    mappings = {}
    linked = set()
    crm_evidence = {row[evidence] for row in crm.values()}

    for row in read_csv(filename):
        customer_id = row[identity]
        crm_id = row["crm_customer_id"]
        value = row[evidence]

        check(customer_id not in mappings, "Duplicate identity")

        if crm_id:
            check(crm_id in crm, "Unknown CRM customer")
            check(crm[crm_id][evidence] == value,
                  "Identity evidence mismatch")
            check(crm_id not in linked, "Duplicate CRM mapping")
            linked.add(crm_id)
        else:
            check(value not in crm_evidence,
                  "Unexpected CRM evidence collision")

        mappings[customer_id] = (value, crm_id)

    check(len(mappings) == 100000, "Invalid identity count")
    check(len(linked) == 80000, "Invalid linked count")

    return mappings


pos = validate_truth(
    "pos_identity_truth.csv", "pos_customer_id", "loyalty_id"
)

mobile = validate_truth(
    "mobile_identity_truth.csv", "app_user_id", "email"
)


def reconcile(rows, mappings, identity, evidence, source):
    observed = set()

    for row in rows:
        customer_id = row[identity]

        check(customer_id in mappings, "Unknown identity")
        check(row[evidence] == mappings[customer_id][0],
              "Source identity mismatch")

        observed.add(customer_id)

    linked = sum(bool(mappings[i][1]) for i in observed)

    print(f"{source} identity validation: PASSED")
    print(f"Observed linked customers: {linked:,}")
    print(f"Observed unmatched customers: {len(observed) - linked:,}")


reconcile(
    read_csv("synthetic_pos.csv"),
    pos, "pos_customer_id", "loyalty_id", "POS"
)

with (DATA / "synthetic_mobile.jsonl").open(
    encoding="utf-8"
) as file:
    reconcile(
        (json.loads(line) for line in file),
        mobile, "app_user_id", "email", "Mobile"
    )

print("Identity reconciliation: PASSED")