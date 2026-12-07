import pandas as pd

# ============================================================
# 1. LOAD DATA
# ============================================================

# Load NID working dataset
nid = pd.read_csv(
    "data/cleaned/nid_selected.csv",
    low_memory=False
)

# Load Census county/FIPS mapping
fips = pd.read_csv(
    "data/mappings/county_fips.csv",
    dtype=str
)


# ============================================================
# 2. STATE NAME -> STATE ABBREVIATION
# ============================================================

state_map = {
    "Alabama": "AL",
    "Alaska": "AK",
    "Arizona": "AZ",
    "Arkansas": "AR",
    "California": "CA",
    "Colorado": "CO",
    "Connecticut": "CT",
    "Delaware": "DE",
    "District of Columbia": "DC",
    "Florida": "FL",
    "Georgia": "GA",
    "Hawaii": "HI",
    "Idaho": "ID",
    "Illinois": "IL",
    "Indiana": "IN",
    "Iowa": "IA",
    "Kansas": "KS",
    "Kentucky": "KY",
    "Louisiana": "LA",
    "Maine": "ME",
    "Maryland": "MD",
    "Massachusetts": "MA",
    "Michigan": "MI",
    "Minnesota": "MN",
    "Mississippi": "MS",
    "Missouri": "MO",
    "Montana": "MT",
    "Nebraska": "NE",
    "Nevada": "NV",
    "New Hampshire": "NH",
    "New Jersey": "NJ",
    "New Mexico": "NM",
    "New York": "NY",
    "North Carolina": "NC",
    "North Dakota": "ND",
    "Ohio": "OH",
    "Oklahoma": "OK",
    "Oregon": "OR",
    "Pennsylvania": "PA",
    "Rhode Island": "RI",
    "South Carolina": "SC",
    "South Dakota": "SD",
    "Tennessee": "TN",
    "Texas": "TX",
    "Utah": "UT",
    "Vermont": "VT",
    "Virginia": "VA",
    "Washington": "WA",
    "West Virginia": "WV",
    "Wisconsin": "WI",
    "Wyoming": "WY",
    "Puerto Rico": "PR",
    "Guam": "GU"
}

nid["state_abbr"] = nid["State"].map(state_map)


# ============================================================
# 3. CHECK STATE MAPPING
# ============================================================

print("\nNID STATE VALUES:")
print(sorted(nid["State"].dropna().unique()))

print("\nMISSING STATE ABBREVIATION MAPPINGS:")
print(
    nid[nid["state_abbr"].isna()]["State"]
    .value_counts(dropna=False)
)


# ============================================================
# 4. BASIC COUNTY NORMALIZATION
# ============================================================

def normalize_county(name):
    """
    Basic normalization:
    - lowercase
    - remove extra spaces
    - remove periods
    """

    if pd.isna(name):
        return None

    name = str(name).strip().lower()

    name = name.replace(".", "")

    # Convert multiple spaces into one space
    name = " ".join(name.split())

    return name


# ============================================================
# 5. REMOVE COMMON CENSUS SUFFIXES
# ============================================================

def county_match_key(name):
    """
    Makes names such as:

    Autauga County -> autauga
    Orleans Parish -> orleans
    Adjuntas Municipio -> adjuntas

    while leaving other geographic terms intact.
    """

    if pd.isna(name):
        return None

    name = normalize_county(name)

    suffixes = [
        " county",
        " parish",
        " municipio"
    ]

    for suffix in suffixes:
        if name.endswith(suffix):
            name = name[:-len(suffix)]

    return name.strip()


# ============================================================
# 6. SPECIAL ALASKA NAMING DIFFERENCES
# ============================================================

def normalize_special_names(state, county):
    """
    Handle known cases where NID and Census use different
    word ordering for the same Alaska county-equivalent.
    """

    if pd.isna(county):
        return None

    name = normalize_county(county)

    if state == "Alaska":

        alaska_map = {
            "city and borough of juneau":
                "juneau city and borough",

            "city and borough of sitka":
                "sitka city and borough",

            "city and borough of wrangell":
                "wrangell city and borough",

            "municipality of anchorage":
                "anchorage municipality",

            "municipality of skagway":
                "skagway municipality"
        }

        name = alaska_map.get(name, name)

    return name


# ============================================================
# 7. VIRGINIA INDEPENDENT CITIES
# ============================================================

# Census represents Virginia independent cities with "city"
# while NID often gives only the city name.

virginia_cities = [
    "suffolk",
    "newport news",
    "staunton",
    "manassas",
    "danville",
    "williamsburg",
    "harrisonburg",
    "fredericksburg",
    "colonial heights",
    "norton",
    "martinsville",
    "lynchburg",
    "waynesboro",
    "chesapeake",
    "hampton",
    "buena vista",
    "emporia",
    "norfolk",
    "petersburg",
    "virginia beach",
    "bristol"
]


def adjust_virginia_city(row):
    """
    Example:

    Virginia + Suffolk
    becomes
    suffolk city

    so it matches the Census geographic name.
    """

    key = row["county_match"]

    if pd.isna(key):
        return key

    if (
        row["state_abbr"] == "VA"
        and key in virginia_cities
    ):
        return key + " city"

    return key


# ============================================================
# 8. CREATE NID COUNTY MATCH KEY
# ============================================================

# First apply special-name handling
nid["county_match"] = nid.apply(
    lambda row: normalize_special_names(
        row["State"],
        row["County"]
    ),
    axis=1
)

# Then remove County / Parish / Municipio suffixes
nid["county_match"] = nid["county_match"].apply(
    county_match_key
)

# Then correct Virginia independent cities
nid["county_match"] = nid.apply(
    adjust_virginia_city,
    axis=1
)


# ============================================================
# 9. CREATE CENSUS COUNTY MATCH KEY
# ============================================================

fips["county_match"] = fips["COUNTYNAME"].apply(
    county_match_key
)


# ============================================================
# 10. MERGE NID WITH CENSUS FIPS
# ============================================================

matched = nid.merge(
    fips[
        [
            "STATE",
            "COUNTYNAME",
            "full_fips",
            "county_match"
        ]
    ],
    left_on=[
        "state_abbr",
        "county_match"
    ],
    right_on=[
        "STATE",
        "county_match"
    ],
    how="left"
)


# ============================================================
# 11. CREATE MATCH STATUS
# ============================================================

matched["fips_match_status"] = "matched"

# County is missing in original NID data
matched.loc[
    matched["County"].isna(),
    "fips_match_status"
] = "missing_county"

# County exists but did not match Census
matched.loc[
    matched["County"].notna()
    & matched["full_fips"].isna(),
    "fips_match_status"
] = "unmatched"


# ============================================================
# 12. PRINT MATCH RESULTS
# ============================================================

print("\n" + "=" * 70)
print("FIPS MATCH STATUS")
print("=" * 70)

print(
    matched["fips_match_status"]
    .value_counts(dropna=False)
)


# ============================================================
# 13. PRINT MATCH PERCENTAGE
# ============================================================

total = len(matched)

matched_count = (
    matched["fips_match_status"] == "matched"
).sum()

match_percentage = (
    matched_count / total
) * 100

print("\nTOTAL NID RECORDS:", total)
print("MATCHED RECORDS:", matched_count)

print(
    f"MATCH PERCENTAGE: "
    f"{match_percentage:.2f}%"
)


# ============================================================
# 14. PRINT REMAINING UNMATCHED COUNTIES
# ============================================================

print("\n" + "=" * 70)
print("REMAINING UNMATCHED STATE / COUNTY VALUES")
print("=" * 70)

remaining_unmatched = (
    matched[
        matched["fips_match_status"] == "unmatched"
    ][
        ["State", "County"]
    ]
    .value_counts()
)

print(
    remaining_unmatched.to_string()
)


# ============================================================
# 15. PRINT NUMBER OF UNIQUE UNMATCHED COMBINATIONS
# ============================================================

unique_unmatched = (
    matched[
        matched["fips_match_status"] == "unmatched"
    ][
        ["State", "County"]
    ]
    .drop_duplicates()
)

print(
    "\nUnique unmatched State/County combinations:",
    len(unique_unmatched)
)


# ============================================================
# 16. SAVE FINAL FILE
# ============================================================

output_file = "data/cleaned/nid_with_fips.csv"

matched.to_csv(
    output_file,
    index=False
)

print("\n" + "=" * 70)
print("FILE SAVED")
print("=" * 70)

print(output_file)