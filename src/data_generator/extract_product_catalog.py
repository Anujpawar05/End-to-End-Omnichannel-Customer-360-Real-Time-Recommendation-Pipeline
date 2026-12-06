import csv
from pathlib import Path
from itertools import islice

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "rees46" / "2019-Oct.csv"
OUTPUT = ROOT / "rees46" / "product_catalog.csv"

MAX_EVENTS = 10_000_000
products = {}

with SOURCE.open(encoding="utf-8", newline="") as file:
    for row in islice(csv.DictReader(file), MAX_EVENTS):
        product_id = int(row["product_id"])

        if product_id not in products:
            products[product_id] = (
                product_id,
                row["category_id"],
                row["category_code"],
                row["brand"]
            )

with OUTPUT.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow([
        "product_id", "category_id", "category_code", "brand"
    ])
    writer.writerows(products.values())

print(f"Unique products: {len(products):,}")
print(f"Output: {OUTPUT}")