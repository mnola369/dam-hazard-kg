import pandas as pd
from pathlib import Path


CSV_FILE = "data/clean/dams_clean.csv"
TTL_FILE = "data/rdf/dams_test.ttl"


# ------------------------------------------------------------
# Load CSV
# ------------------------------------------------------------

df = pd.read_csv(
    CSV_FILE,
    dtype=str,
    keep_default_na=False
)

expected_ids = set(
    "dh:dam_" + value.strip()
    for value in df["rdfId"]
    if value.strip()
)


# ------------------------------------------------------------
# Read RDF subjects
# ------------------------------------------------------------

actual_ids = set()

with open(
    TTL_FILE,
    "r",
    encoding="utf-8"
) as f:

    for line in f:

        line = line.strip()

        if line.startswith("dh:dam_"):
            subject = line.split()[0]
            actual_ids.add(subject)


# ------------------------------------------------------------
# Compare
# ------------------------------------------------------------

missing = sorted(
    expected_ids - actual_ids
)

extra = sorted(
    actual_ids - expected_ids
)


print("=" * 70)
print("DAM RDF VALIDATION")
print("=" * 70)

print("CSV rows:", len(df))
print("Expected RDF subjects:", len(expected_ids))
print("Actual RDF subjects:", len(actual_ids))

print("\nMissing RDF subjects:", len(missing))
print("Extra RDF subjects:", len(extra))


# ------------------------------------------------------------
# Show missing records
# ------------------------------------------------------------

if missing:

    print("\n" + "=" * 70)
    print("MISSING RDF RECORDS")
    print("=" * 70)

    missing_ids = [
        x.replace("dh:dam_", "", 1)
        for x in missing
    ]

    print(
        df[
            df["rdfId"].isin(missing_ids)
        ][
            [
                "rdfId",
                "nidId",
                "federalId",
                "name",
                "isAssociatedStructure",
                "fipsStatus"
            ]
        ].to_string(index=False)
    )

else:

    print("\nAll CSV records have RDF subjects.")


# ------------------------------------------------------------
# Check associated structures
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("ASSOCIATED STRUCTURES")
print("=" * 70)

expected_associated = (
    df["isAssociatedStructure"]
    .eq("Yes")
    .sum()
)

print(
    "Expected associated structures:",
    expected_associated
)


# Count in TTL
associated_count = 0

with open(
    TTL_FILE,
    "r",
    encoding="utf-8"
) as f:

    for line in f:

        if "dh:isAssociatedStructure true" in line:
            associated_count += 1

print(
    "RDF associated structures:",
    associated_count
)


# ------------------------------------------------------------
# Check county links
# ------------------------------------------------------------

expected_matched = (
    df["fipsStatus"]
    .eq("matched")
    .sum()
)

county_links = 0

with open(
    TTL_FILE,
    "r",
    encoding="utf-8"
) as f:

    for line in f:

        if "dh:locatedInCounty" in line:
            county_links += 1

print("\n" + "=" * 70)
print("COUNTY LINKS")
print("=" * 70)

print(
    "Expected matched county links:",
    expected_matched
)

print(
    "RDF county links:",
    county_links
)


# ------------------------------------------------------------
# Final result
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("RESULT")
print("=" * 70)

if (
    len(missing) == 0
    and len(extra) == 0
    and associated_count == expected_associated
    and county_links == expected_matched
):

    print("PASS - RDF matches the expected record counts.")

else:

    print(
        "CHECK REQUIRED - one or more counts do not match."
    )