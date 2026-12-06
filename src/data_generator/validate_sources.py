import csv
import json
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal
from collections import Counter

DATA = Path(__file__).resolve().parents[2] / "rees46"


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def valid_timestamp(value):
    timestamp = datetime.fromisoformat(value)
    return (
        timestamp.utcoffset() == timezone.utc.utcoffset(None)
        and timestamp.year == 2019
        and timestamp.month == 10
    )


products = [
    int(row["product_id"])
    for row in read_csv("product_catalog.csv")
]

check(len(products) == len(set(products)) == 121903,
      "Invalid product catalog")
products = set(products)

crm = list(read_csv("synthetic_crm.csv"))

check(len(crm) == 100000, "Invalid CRM count")

loyalty_ids = {row["loyalty_id"] for row in crm}
emails = {row["email"] for row in crm}

check(len(loyalty_ids) == len(emails) == 100000,
      "Duplicate CRM identity evidence")

# POS validation
pos_keys = set()
pos_users = set()
transactions = Counter()

for row in read_csv("synthetic_pos.csv"):
    key = (row["transaction_id"], row["line_id"])

    check(key not in pos_keys, "Duplicate POS line")
    check(int(row["product_id"]) in products,
          "Unknown POS product")
    check(1 <= int(row["quantity"]) <= 5,
          "Invalid quantity")
    check(Decimal(row["unit_price"]) > 0,
          "Invalid POS price")
    check(not row["loyalty_id"] or row["loyalty_id"] in loyalty_ids,
          "Unknown loyalty ID")
    check(valid_timestamp(row["transaction_time"]),
          "Invalid POS timestamp")

    pos_keys.add(key)
    pos_users.add(row["pos_customer_id"])
    transactions[row["transaction_id"]] += 1

check(len(pos_keys) == 500000, "Invalid POS count")
check(len(transactions) == 250000, "Invalid transaction count")
check(all(n == 2 for n in transactions.values()),
      "Invalid transaction line count")

print("POS validation: PASSED")
print(f"Observed POS customers: {len(pos_users):,}")

# Release POS validation memory
del pos_keys, transactions

# Mobile validation
event_ids = set()
mobile_users = set()
sessions = Counter()
event_types = Counter()

with (DATA / "synthetic_mobile.jsonl").open(
    encoding="utf-8"
) as file:
    for line in file:
        row = json.loads(line, parse_float=Decimal)

        check(row["event_id"] not in event_ids,
              "Duplicate mobile event")
        check(row["product_id"] in products,
              "Unknown mobile product")
        check(row["price"] > 0, "Invalid mobile price")
        check(row["event_type"] in {"view", "cart", "purchase"},
              "Invalid event type")
        check(row["device_type"] in {"Android", "iOS"},
              "Invalid device type")
        check(row["email"].endswith("@example.invalid"),
              "Invalid synthetic email")
        check(valid_timestamp(row["event_time"]),
              "Invalid mobile timestamp")

        event_ids.add(row["event_id"])
        mobile_users.add(row["app_user_id"])
        sessions[row["session_id"]] += 1
        event_types[row["event_type"]] += 1

check(len(event_ids) == 1000000, "Invalid mobile count")
check(len(sessions) == 200000, "Invalid session count")
check(all(n == 5 for n in sessions.values()),
      "Invalid session event count")

print("Mobile validation: PASSED")
print(f"Observed mobile customers: {len(mobile_users):,}")
print("Mobile event distribution:", dict(event_types))

print("Baseline source checks: PASSED")
from itertools import groupby

# POS transaction consistency
for transaction_id, rows in groupby(
    read_csv("synthetic_pos.csv"),
    key=lambda row: row["transaction_id"]
):
    rows = list(rows)

    check(len(rows) == 2, "Invalid transaction size")
    check({r["line_id"] for r in rows} == {"1", "2"},
          "Invalid line IDs")

    for field in [
        "pos_customer_id", "loyalty_id",
        "store_id", "transaction_time"
    ]:
        check(len({r[field] for r in rows}) == 1,
              f"Inconsistent POS {field}")

    check(len({r["product_id"] for r in rows}) == 2,
          "Duplicate transaction product")

print("POS transaction consistency: PASSED")

# Mobile session consistency
with (DATA / "synthetic_mobile.jsonl").open(
    encoding="utf-8"
) as file:
    events = (json.loads(line) for line in file)

    for session_id, rows in groupby(
        events, key=lambda row: row["session_id"]
    ):
        rows = list(rows)

        check(len(rows) == 5, "Invalid session size")

        for field in [
            "app_user_id", "email", "device_type",
            "product_id", "price"
        ]:
            check(len({r[field] for r in rows}) == 1,
                  f"Inconsistent mobile {field}")

        times = [
            datetime.fromisoformat(r["event_time"])
            for r in rows
        ]

        check(all(
            (b - a).total_seconds() == 30
            for a, b in zip(times, times[1:])
        ), "Invalid session chronology")

        pattern = tuple(r["event_type"] for r in rows)

        check(pattern in {
            ("view", "view", "view", "view", "view"),
            ("view", "view", "view", "view", "cart"),
            ("view", "view", "view", "cart", "purchase")
        }, "Invalid event sequence")

print("Mobile session consistency: PASSED")