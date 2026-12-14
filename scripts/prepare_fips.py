import pandas as pd
from pathlib import Path

# Input and output paths
input_file = "data/raw/national_county2020.txt"
output_file = "data/mappings/county_fips.csv"

# Make sure the mappings folder exists
Path("data/mappings").mkdir(parents=True, exist_ok=True)

# Read the Census file
fips = pd.read_csv(
    input_file,
    sep="|",
    dtype=str
)

# Show basic information
print("Rows, columns:", fips.shape)
print("\nFirst 5 rows:")
print(fips.head())

# Create the full 5-digit county FIPS code
fips["full_fips"] = (
    fips["STATEFP"].str.zfill(2)
    + fips["COUNTYFP"].str.zfill(3)
)

# Keep only the columns we need
fips_selected = fips[
    [
        "STATE",
        "STATEFP",
        "COUNTYFP",
        "COUNTYNAME",
        "full_fips"
    ]
].copy()

# Save the cleaned mapping file
fips_selected.to_csv(
    output_file,
    index=False
)

print("\nSaved to:")
print(output_file)

print("\nFirst 20 cleaned rows:")
print(fips_selected.head(20).to_string(index=False))