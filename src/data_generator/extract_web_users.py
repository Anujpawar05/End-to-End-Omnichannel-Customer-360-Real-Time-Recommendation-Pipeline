import csv
from pathlib import Path
from itertools import islice

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "rees46" / "2019-Oct.csv"
OUTPUT = ROOT / "rees46" / "web_user_cohort.csv"

MAX_EVENTS = 10_000_000
TARGET_USERS = 70_000

users = {}

with SOURCE.open("r", encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)

    for row in islice(reader, MAX_EVENTS):
        user_id = int(row["user_id"])
        users[user_id] = None

        if len(users) == TARGET_USERS:
            break

if len(users) != TARGET_USERS:
    raise ValueError("Insufficient distinct web users")

with OUTPUT.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["web_user_id"])
    writer.writerows((user_id,) for user_id in users)

print(f"Unique web users: {len(users):,}")
print(f"Output: {OUTPUT}")