import csv
import random
from pathlib import Path
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "rees46"

rng = random.Random(43)

TOTAL_LINES = 500_000
LINKED_CUSTOMERS = 80_000
POS_ONLY_CUSTOMERS = 20_000

with (DATA / "synthetic_crm.csv").open(newline="", encoding="utf-8") as file:
    crm = list(csv.DictReader(file))

with (DATA / "product_catalog.csv").open(newline="", encoding="utf-8") as file:
    products = [
        int(row["product_id"])
        for row in csv.DictReader(file)
    ]

linked = rng.sample(crm, LINKED_CUSTOMERS)

customers = [
    (
        f"POS{i:07d}",
        row["loyalty_id"],
        row["crm_customer_id"]
    )
    for i, row in enumerate(linked, 1)
]

customers.extend(
    (f"POS{i:07d}", "", "")
    for i in range(
        LINKED_CUSTOMERS + 1,
        LINKED_CUSTOMERS + POS_ONLY_CUSTOMERS + 1
    )
)

stores = [f"STORE{i:03d}" for i in range(1, 21)]
start = datetime(2019, 10, 1, tzinfo=timezone.utc)

fields = [
    "transaction_id", "line_id", "pos_customer_id",
    "loyalty_id", "store_id", "product_id",
    "quantity", "unit_price", "transaction_time"
]

with (DATA / "synthetic_pos.csv").open(
    "w", newline="", encoding="utf-8"
) as file:
    writer = csv.writer(file)
    writer.writerow(fields)

    for i in range(1, TOTAL_LINES // 2 + 1):
        customer, loyalty, _ = rng.choice(customers)
        store = rng.choice(stores)

        timestamp = start + timedelta(
            seconds=rng.randrange(31 * 86400)
        )

        for line_id, product in enumerate(rng.sample(products, 2), 1):
            cents = rng.randint(100, 50000)

            writer.writerow([
                f"TXN{i:08d}",
                line_id,
                customer,
                loyalty,
                store,
                product,
                rng.randint(1, 5),
                f"{cents // 100}.{cents % 100:02d}",
                timestamp.isoformat()
            ])

with (DATA / "pos_identity_truth.csv").open(
    "w", newline="", encoding="utf-8"
) as file:
    writer = csv.writer(file)
    writer.writerow([
        "pos_customer_id", "loyalty_id", "crm_customer_id"
    ])
    writer.writerows(customers)

print(f"POS transaction lines: {TOTAL_LINES:,}")
print(f"Transactions: {TOTAL_LINES // 2:,}")
print(f"Eligible customer identities: {len(customers):,}")
print(f"Stores: {len(stores)}")
print("POS generation completed.")