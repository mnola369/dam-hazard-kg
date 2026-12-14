import pandas as pd
import re

CSV_PATH = "data/clean/events_clean.csv"
TTL_PATH = "data/rdf/events_test.ttl"

events = pd.read_csv(
    CSV_PATH,
    dtype=str,
    keep_default_na=False
)

with open(TTL_PATH, "r", encoding="utf-8") as f:
    ttl = f.read()

expected_ids = set(
    events["kwgEventId"].str.extract(r"(\d+)$")[0].map(lambda x: f"event_{x}")
)

actual_ids = set(
    re.findall(r"dh:(event_\d+)\s+a\s+dh:", ttl)
)

print("CSV rows:", len(events))
print("Unique CSV event IDs:", len(expected_ids))
print("RDF event subjects:", len(actual_ids))

missing = expected_ids - actual_ids
extra = actual_ids - expected_ids

print("Missing RDF subjects:", len(missing))
print("Extra RDF subjects:", len(extra))

if missing:
    print("Missing examples:", sorted(missing)[:10])

if extra:
    print("Extra examples:", sorted(extra)[:10])

print()
print("Expected class counts:")
print(events["eventType"].value_counts().sort_index().to_string())

print()
print("Actual RDF class counts:")
for event_type in sorted(events["eventType"].unique()):
    count = len(
        re.findall(
            rf"dh:event_\d+\s+a\s+dh:{re.escape(event_type)}\s*;",
            ttl
        )
    )
    print(f"{event_type}: {count}")

print()
print("Property counts:")
print("kwgEventId:", ttl.count("dh:kwgEventId"))
print("eventDate:", ttl.count("dh:eventDate"))
print("eventYear:", ttl.count("dh:eventYear"))
print("affectedCounty:", ttl.count("dh:affectedCounty"))

print()
print("Expected property count:", len(events))
