import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
CITY = BASE_DIR / "data" / "processed" / "fact_energy_city_clean.csv"

df = pd.read_csv(CITY, low_memory=False)

# rows that have duplicate city_id (including NaN group, we'll remove later)
dups = df[df.duplicated("city_id", keep=False)].copy()

# ignore NaN city_id for duplicate analysis
dups = dups[dups["city_id"].notna()].copy()

print("Duplicate rows (excluding NaN city_id):", len(dups))
print("Unique duplicated city_ids:", dups["city_id"].nunique())

# Check if duplicates are EXACT duplicates across all columns
# For each city_id group, count unique rows (hashing by row content)
group_sizes = dups.groupby("city_id").size()
unique_row_counts = dups.drop_duplicates().groupby("city_id").size()

exact_dup_ids = unique_row_counts[unique_row_counts == 1].index
conflict_ids = unique_row_counts[unique_row_counts > 1].index

print("\nExact-duplicate city_ids:", len(exact_dup_ids))
print("Conflicting city_ids (same id, different row values):", len(conflict_ids))

if len(conflict_ids) > 0:
    print("\nSample conflicting city_ids:")
    sample = list(conflict_ids[:10])
    cols_show = [c for c in ["city_id", "city_name", "city_state_name", "state_abbr"] if c in df.columns]
    print(dups[dups["city_id"].isin(sample)][cols_show].sort_values(["city_id"]).to_string(index=False))

# Save lists
OUT_DIR = BASE_DIR / "data" / "processed" / "reports"
OUT_DIR.mkdir(parents=True, exist_ok=True)

exact_path = OUT_DIR / "city_id_exact_duplicates.csv"
conf_path = OUT_DIR / "city_id_conflicts.csv"

dups[dups["city_id"].isin(exact_dup_ids)].to_csv(exact_path, index=False)
dups[dups["city_id"].isin(conflict_ids)].to_csv(conf_path, index=False)

print(f"\nSaved exact duplicates list: {exact_path}")
print(f"Saved conflicts list: {conf_path}")