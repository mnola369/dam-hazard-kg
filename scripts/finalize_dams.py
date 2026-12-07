import pandas as pd
from pathlib import Path


# ============================================================
# FILES
# ============================================================

raw_nid_file = "data/raw/nid_raw.csv"
current_dams_file = "data/cleaned/dams_clean.csv"

output_dir = Path("data/clean")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "dams_clean.csv"


# ============================================================
# LOAD DATA
# ============================================================

print("Loading original NID...")
raw = pd.read_csv(
    raw_nid_file,
    skiprows=1,
    dtype=str,
    low_memory=False
)

print("Loading current cleaned dams...")
dams = pd.read_csv(
    current_dams_file,
    dtype=str,
    low_memory=False
)


# ============================================================
# BASIC CHECKS
# ============================================================

print("\nOriginal NID rows:", len(raw))
print("Current cleaned dam rows:", len(dams))

if len(raw) != len(dams):
    raise ValueError(
        "Row counts do not match. Stop and investigate before continuing."
    )


# ============================================================
# VERIFY ROW ALIGNMENT
# ============================================================

checks = [
    ("state", "State"),
    ("county", "County"),
    ("latitude", "Latitude"),
    ("longitude", "Longitude")
]

for clean_col, raw_col in checks:

    same = (
        dams[clean_col].fillna("")
        == raw[raw_col].fillna("")
    ).all()

    print(
        f"{clean_col} alignment:",
        "OK" if same else "FAILED"
    )

    if not same:
        raise ValueError(
            f"Row alignment failed for {clean_col}."
        )




# ============================================================
# ADD NID STRUCTURE IDENTITY INFORMATION
# ============================================================

dams["nidId"] = (
    dams["nidId"]
    .fillna("")
    .astype(str)
    .str.strip()
)

dams["federalId"] = (
    raw["Federal ID"]
    .fillna("")
    .astype(str)
    .str.strip()
)

dams["otherStructureId"] = (
    raw["Other Structure ID"]
    .fillna("")
    .astype(str)
    .str.strip()
)

dams["isAssociatedStructure"] = (
    raw["Is Associated Structure?"]
    .fillna("")
    .astype(str)
    .str.strip()
)

# ============================================================
# CREATE UNIQUE RDF RESOURCE ID
# ============================================================

# Federal ID is unique across the NID dataset.
# We use it only as the RDF resource identifier.
# We do NOT add federalId as an ontology property.

if dams["federalId"].isna().any():
    raise ValueError(
        "Some records have no Federal ID."
    )

if dams["federalId"].duplicated().any():
    raise ValueError(
        "Federal ID is not unique. Stop before RDF generation."
    )

dams["rdfId"] = dams["federalId"]


# ============================================================
# NORMALIZE FIPS AS 5-CHARACTER TEXT
# ============================================================

def clean_fips(value):

    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value == "":
        return ""

    # Remove accidental .0
    if value.endswith(".0"):
        value = value[:-2]

    if value.isdigit():
        return value.zfill(5)

    return value


dams["fips"] = dams["fips"].apply(clean_fips)


# ============================================================
# FINAL COLUMN ORDER
# ============================================================

final_columns = [
    "rdfId",
    "nidId",
    "federalId",
    "otherStructureId",
    "isAssociatedStructure",
    "name",
    "state",
    "county",
    "fips",
    "latitude",
    "longitude",
    "damHeight",
    "maxStorage",
    "yearCompleted",
    "lastInspectionDate",
    "hazardPotential",
    "eapStatus",
    "conditionAssessment",
    "fipsStatus"
]

dams = dams[final_columns]


# ============================================================
# SAVE
# ============================================================

dams.to_csv(
    output_file,
    index=False
)

print("\nSaved:")
print(output_file)

print("\nFinal shape:")
print(dams.shape)

print("\nFIPS status:")
print(
    dams["fipsStatus"]
    .value_counts(dropna=False)
)

print("\nMissing NID:")
print(
    dams["nidId"].isna().sum()
)

print("\nAssociated structures:")
print(
    dams["isAssociatedStructure"]
    .value_counts(dropna=False)
)

print("\nUnique Federal IDs:")
print(
    dams["federalId"].nunique()
)