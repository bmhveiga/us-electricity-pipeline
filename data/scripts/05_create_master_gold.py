import pandas as pd
from pathlib import Path

# --- MODULAR CONFIGURATION ---
# Using .where(df["population"] > 0) ensures we get NaN instead of 'inf' 
# for cities with zero population, making the data much cleaner.
ANALYSIS_CONFIG = {
    "res_co2_lbs": lambda df: df["residential_electricity_consumption_mwh"] * df["SRC2ERTA"],
    "com_co2_lbs": lambda df: df["commercial_electricity_consumption_mwh"] * df["SRC2ERTA"],
    "co2_per_capita": lambda df: df["res_co2_lbs"] / df["population"].where(df["population"] > 0),
    "energy_intensity_mwh_per_capita": lambda df: df["residential_electricity_consumption_mwh"] / df["population"].where(df["population"] > 0)
}

BASE_DIR = Path(__file__).resolve().parents[2]

# Paths to our Silver (Cleaned) files
SILVER_FACT   = BASE_DIR / "data" / "processed" / "fact_energy_city_clean.csv"
SILVER_EGRID  = BASE_DIR / "data" / "processed" / "dim_egrid_clean.csv"
SILVER_LOC_CITY = BASE_DIR / "data" / "processed" / "dim_location_city_clean.csv"

def main():
    # 1. Load Silver Files
    print("Loading Silver Layer files...")
    df = pd.read_csv(SILVER_FACT, low_memory=False)
    egrid = pd.read_csv(SILVER_EGRID)
    loc_city = pd.read_csv(SILVER_LOC_CITY)

    # 2. Sequential Joins (Building the Star Schema)
    
    # Join A: Energy + Emissions Factors
    # This adds the 'SRC2ERTA' factor needed for carbon math
    master_df = df.merge(
        egrid[['SUBRGN', 'SRC2ERTA']], 
        left_on="emissions_factors_electricity_egrid_primary_subregion",
        right_on="SUBRGN", 
        how="left", validate="many_to_one"
    )

    # Join B: Energy + City coordinates
    # We use 'loc_latitude' and 'loc_longitude' to avoid column name collisions
    master_df = master_df.merge(
        loc_city[['city_id', 'loc_latitude', 'loc_longitude']],
        on="city_id",
        how="left", validate="many_to_one"
    )

    # 3. The Execution Loop
    print("Executing Analysis Suite (Gold Layer Calculations)...")
    for metric_name, formula in ANALYSIS_CONFIG.items():
        master_df[metric_name] = formula(master_df)

    # 4. Save Master Gold Table
    OUT = BASE_DIR / "data" / "processed" / "gold_master_analytics.csv"
    master_df.to_csv(OUT, index=False)
    
    # 5. Final Confirmation Stats
    print(f"\nSuccess! Master Gold Table saved: {OUT.name}")
    print(f"Total Rows: {len(master_df)}")
    print(f"Total Columns: {len(master_df.columns)}")
    
    # Quick Check: Are coordinates populated?
    null_coords = master_df['loc_latitude'].isna().sum()
    print(f"Rows missing coordinates: {null_coords}")

if __name__ == "__main__":
    main()