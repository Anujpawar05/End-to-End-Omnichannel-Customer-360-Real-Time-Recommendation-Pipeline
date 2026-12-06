import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COHORT = ROOT / "rees46" / "web_user_cohort.csv"
OUTPUT = ROOT / "rees46" / "synthetic_crm.csv"

TOTAL_CUSTOMERS = 100_000
LINKED_CUSTOMERS = 70_000

rng = random.Random(42)

with COHORT.open(encoding="utf-8", newline="") as file:
    web_users = [
        int(row["web_user_id"])
        for row in csv.DictReader(file)
    ]

if len(web_users) != LINKED_CUSTOMERS or len(set(web_users)) != LINKED_CUSTOMERS:
    raise ValueError("Invalid web customer cohort")

fields = [
    "crm_customer_id", "web_user_id", "customer_name",
    "email", "city", "loyalty_id", "loyalty_tier",
    "created_at", "updated_at"
]

with OUTPUT.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(fields)

    for i in range(1, TOTAL_CUSTOMERS + 1):
        web_id = web_users[i - 1] if i <= LINKED_CUSTOMERS else ""

        writer.writerow([
            f"CRM{i:07d}",
            web_id,
            f"Synthetic Customer {i:07d}",
            f"customer{i:07d}@example.invalid",
            rng.choice(["Nagpur", "Mumbai", "Pune", "Delhi", "Bengaluru"]),
            f"LOY{i:07d}",
            rng.choice(["Bronze", "Silver", "Gold", "Platinum"]),
            "2019-09-01T00:00:00+00:00",
            "2019-09-01T00:00:00+00:00"
        ])

print(f"CRM customers: {TOTAL_CUSTOMERS:,}")
print(f"Linked customers: {LINKED_CUSTOMERS:,}")
print(f"Synthetic-only: {TOTAL_CUSTOMERS - LINKED_CUSTOMERS:,}")
print(f"Output: {OUTPUT}")