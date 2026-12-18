import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]  # project root
CITY_CLEAN = BASE_DIR / "data" / "processed" / "fact_energy_city_clean.csv"

df = pd.read_csv(CITY_CLEAN, low_memory=False)

# Find all rows where city_id is duplicated (keep=False returns ALL dup rows)
dups = df[df.duplicated("city_id", keep=False)].copy()

print("Total duplicate rows:", len(dups))
print("Unique duplicated city_ids:", dups["city_id"].nunique())

# Show a small, readable view
cols_to_show = [c for c in ["city_id", "city_name", "city_state_name", "state_abbr"] if c in df.columns]
print("\nSample duplicates:")
print(dups[cols_to_show].sort_values(["city_id"] if "city_id" in dups.columns else cols_to_show).head(60).to_string(index=False))

# Optional: save to CSV so you can open it in Excel
OUT = BASE_DIR / "data" / "processed" / "reports" / "city_id_duplicates.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)
dups.to_csv(OUT, index=False)
print(f"\nSaved full duplicates list to: {OUT}")