import pandas as pd


CSV_FILE = "data/clean/counties_clean.csv"
TTL_FILE = "data/rdf/counties_test.ttl"


# ------------------------------------------------------------
# Load CSV
# ------------------------------------------------------------

df = pd.read_csv(
    CSV_FILE,
    dtype=str,
    keep_default_na=False
)

expected_fips = set(
    "dh:county_" + value.strip()
    for value in df["fips"]
    if value.strip()
)


expected_states = set(
    "dh:state_" + value.strip()
    for value in df["stateAbbr"]
    if value.strip()
)


# ------------------------------------------------------------
# Read RDF subjects
# ------------------------------------------------------------

county_subjects = set()
state_subjects = set()

county_fips_count = 0
county_name_count = 0
county_state_links = 0

state_abbr_count = 0
state_fips_count = 0


with open(
    TTL_FILE,
    "r",
    encoding="utf-8"
) as f:

    for line in f:

        line = line.strip()

        # County subjects
        if line.startswith("dh:county_"):
            subject = line.split()[0]
            county_subjects.add(subject)

        # State subjects
        if line.startswith("dh:state_"):
            subject = line.split()[0]
            state_subjects.add(subject)

        # County properties
        if "dh:fipsCode" in line:
            county_fips_count += 1

        if "dh:countyName" in line:
            county_name_count += 1

        if "dh:inState" in line:
            county_state_links += 1

        # State properties
        if "dh:stateAbbreviation" in line:
            state_abbr_count += 1

        if "dh:stateFipsCode" in line:
            state_fips_count += 1


# ------------------------------------------------------------
# Compare County subjects
# ------------------------------------------------------------

missing_counties = sorted(
    expected_fips - county_subjects
)

extra_counties = sorted(
    county_subjects - expected_fips
)


# ------------------------------------------------------------
# Compare State subjects
# ------------------------------------------------------------

missing_states = sorted(
    expected_states - state_subjects
)

extra_states = sorted(
    state_subjects - expected_states
)


# ------------------------------------------------------------
# Print results
# ------------------------------------------------------------

print("=" * 70)
print("COUNTY RDF VALIDATION")
print("=" * 70)

print("CSV county rows:", len(df))
print("Expected county subjects:", len(expected_fips))
print("Actual county subjects:", len(county_subjects))

print()
print("Missing county subjects:", len(missing_counties))
print("Extra county subjects:", len(extra_counties))

print()
print("=" * 70)
print("STATE RDF VALIDATION")
print("=" * 70)

print("Expected states:", len(expected_states))
print("Actual state subjects:", len(state_subjects))

print()
print("Missing state subjects:", len(missing_states))
print("Extra state subjects:", len(extra_states))

print()
print("=" * 70)
print("COUNTY PROPERTIES")
print("=" * 70)

print("Expected FIPS codes:", len(expected_fips))
print("RDF fipsCode statements:", county_fips_count)

print("Expected county names:", len(expected_fips))
print("RDF countyName statements:", county_name_count)

print("Expected inState links:", len(expected_fips))
print("RDF inState links:", county_state_links)

print()
print("=" * 70)
print("STATE PROPERTIES")
print("=" * 70)

print(
    "RDF stateAbbreviation statements:",
    state_abbr_count
)

print(
    "RDF stateFipsCode statements:",
    state_fips_count
)


# ------------------------------------------------------------
# Show missing records if any
# ------------------------------------------------------------

if missing_counties:

    print()
    print("=" * 70)
    print("MISSING COUNTY RECORDS")
    print("=" * 70)

    print(
        "\n".join(missing_counties)
    )


if missing_states:

    print()
    print("=" * 70)
    print("MISSING STATE RECORDS")
    print("=" * 70)

    print(
        "\n".join(missing_states)
    )


# ------------------------------------------------------------
# Final result
# ------------------------------------------------------------

county_ok = (
    len(missing_counties) == 0
    and len(extra_counties) == 0
    and county_fips_count == len(expected_fips)
    and county_name_count == len(expected_fips)
    and county_state_links == len(expected_fips)
)

state_ok = (
    len(missing_states) == 0
    and len(extra_states) == 0
    and state_abbr_count == len(expected_states)
    and state_fips_count == len(expected_states)
)


print()
print("=" * 70)
print("RESULT")
print("=" * 70)

if county_ok and state_ok:

    print(
        "PASS - County and State RDF matches the expected records."
    )

else:

    print(
        "CHECK REQUIRED - one or more counts do not match."
    )