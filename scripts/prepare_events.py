import pandas as pd

RAW = "data/raw/kwg_events_raw.csv"
COUNTIES = "data/mappings/county_fips.csv"
OUT = "data/clean/events_clean.csv"

events = pd.read_csv(
    RAW,
    dtype=str,
    keep_default_na=False
)

counties = pd.read_csv(
    COUNTIES,
    dtype=str,
    keep_default_na=False
)

# -----------------------------
# Basic cleanup
# -----------------------------

for col in events.columns:
    events[col] = events[col].str.strip()

events["fips"] = events["fips"].str.zfill(5)

# -----------------------------
# Valid Census county FIPS
# -----------------------------

valid_fips = set(
    counties["full_fips"]
    .str.strip()
    .str.zfill(5)
)

# -----------------------------
# Remap territory-style codes
# -----------------------------

territory_map = {
    "99": "72",   # Puerto Rico
    "96": "78",   # U.S. Virgin Islands
}

def normalize_fips(fips):
    prefix = fips[:2]

    if prefix in territory_map:
        candidate = territory_map[prefix] + fips[2:]

        if candidate in valid_fips:
            return candidate

    if fips in valid_fips:
        return fips

    return None

events["fips"] = events["fips"].apply(normalize_fips)

# -----------------------------
# Drop unresolved geography
# -----------------------------

before = len(events)

events = events[events["fips"].notna()].copy()

after = len(events)

# -----------------------------
# Keep final schema only
# -----------------------------

events = events[
    [
        "kwgEventId",
        "eventType",
        "eventDate",
        "eventYear",
        "fips",
    ]
].copy()

# -----------------------------
# Remove exact duplicate rows
# -----------------------------

events = events.drop_duplicates()

# -----------------------------
# Save
# -----------------------------

events.to_csv(
    OUT,
    index=False
)

print("Raw rows:", before)
print("Rows dropped because county FIPS could not be resolved:", before - after)
print("Clean rows:", len(events))
print()
print("Event types:")
print(events["eventType"].value_counts())
print()
print("Years:")
print(events["eventYear"].value_counts().sort_index())
print()
print("Unique FIPS:", events["fips"].nunique())
print("Unique events:", events["kwgEventId"].nunique())
print()
print("Saved:", OUT)