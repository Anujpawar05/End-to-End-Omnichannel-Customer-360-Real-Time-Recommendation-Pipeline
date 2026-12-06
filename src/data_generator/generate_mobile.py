import csv
import json
import random
from pathlib import Path
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "rees46"

rng = random.Random(44)

TOTAL_SESSIONS = 200_000
LINKED_CUSTOMERS = 80_000
MOBILE_ONLY = 20_000

with (DATA / "synthetic_crm.csv").open(
    encoding="utf-8", newline=""
) as file:
    crm = list(csv.DictReader(file))

with (DATA / "product_catalog.csv").open(
    encoding="utf-8", newline=""
) as file:
    products = [
        int(row["product_id"])
        for row in csv.DictReader(file)
    ]

customers = [
    (f"APP{i:07d}", row["email"], row["crm_customer_id"])
    for i, row in enumerate(
        rng.sample(crm, LINKED_CUSTOMERS), 1
    )
]

customers.extend(
    (f"APP{i:07d}", f"mobile{i:07d}@example.invalid", "")
    for i in range(
        LINKED_CUSTOMERS + 1,
        LINKED_CUSTOMERS + MOBILE_ONLY + 1
    )
)

start = datetime(2019, 10, 1, tzinfo=timezone.utc)

patterns = [
    ["view", "view", "view", "view", "view"],
    ["view", "view", "view", "view", "cart"],
    ["view", "view", "view", "cart", "purchase"]
]

event_id = 0

with (DATA / "synthetic_mobile.jsonl").open(
    "w", encoding="utf-8"
) as file:

    for session in range(1, TOTAL_SESSIONS + 1):
        customer, email, _ = rng.choice(customers)
        product = rng.choice(products)
        device = rng.choice(["Android", "iOS"])
        cents = rng.randint(100, 50000)

        timestamp = start + timedelta(
            seconds=rng.randrange(31 * 86400 - 120)
        )

        events = rng.choices(
            patterns, weights=[70, 20, 10], k=1
        )[0]

        for index, event_type in enumerate(events):
            event_id += 1

            event = {
                "event_id": f"EVT{event_id:09d}",
                "app_user_id": customer,
                "email": email,
                "session_id": f"SES{session:08d}",
                "event_type": event_type,
                "product_id": product,
                "price": cents / 100,
                "device_type": device,
                "event_time": (
                    timestamp + timedelta(seconds=index * 30)
                ).isoformat()
            }

            file.write(json.dumps(event) + "\n")

with (DATA / "mobile_identity_truth.csv").open(
    "w", encoding="utf-8", newline=""
) as file:
    writer = csv.writer(file)
    writer.writerow([
        "app_user_id", "email", "crm_customer_id"
    ])
    writer.writerows(customers)

print(f"Mobile events: {event_id:,}")
print(f"Sessions: {TOTAL_SESSIONS:,}")
print(f"Eligible customer identities: {len(customers):,}")
print("Mobile generation completed.")
