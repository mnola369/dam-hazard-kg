import pandas as pd
from pathlib import Path

# Paths
raw_file = "data/raw/nid_raw.csv"
output_file = "data/cleaned/nid_selected.csv"

# Make sure cleaned folder exists
Path("data/cleaned").mkdir(parents=True, exist_ok=True)

# Load NID
df = pd.read_csv(
    raw_file,
    skiprows=1,
    low_memory=False
)

# Fields relevant to DamHazardKG
selected_columns = [
    "NID ID",
    "Dam Name",
    "State",
    "County",
    "City",
    "Latitude",
    "Longitude",
    "River or Stream Name",
    "Primary Purpose",
    "Primary Dam Type",
    "NID Height (Ft)",
    "NID Storage (Acre-Ft)",
    "Max Storage (Acre-Ft)",
    "Year Completed",
    "Last Inspection Date",
    "Inspection Frequency",
    "Hazard Potential Classification",
    "Condition Assessment",
    "Condition Assessment Date",
    "Operational Status",
    "EAP Prepared",
    "EAP Last Revision Date"
]

nid = df[selected_columns].copy()

# Save smaller working dataset
nid.to_csv(output_file, index=False)

print("Original dataset shape:", df.shape)
print("Selected dataset shape:", nid.shape)

print("\nFirst 5 rows:")
print(nid.head())

print("\nSaved to:")
print(output_file)