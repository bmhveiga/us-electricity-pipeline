import pandas as pd
from pathlib import Path

# --- CONFIG ---
BASE_DIR = Path(__file__).resolve().parents[2]
GOLD_PATH = BASE_DIR / "data" / "processed" / "gold_master_analytics.csv"

def main():
    if not GOLD_PATH.exists():
        print(f"Error: {GOLD_PATH.name} not found. Run script 05 first.")
        return

    print("🔍 Validating Gold Layer Integrity...")
    df = pd.read_csv(GOLD_PATH, low_memory=False)
    total_rows = len(df)

    # 1. Measure Coverage Rates
    # Note: Using 'loc_latitude' because that's our clean dimension column
    missing_co2_rate = df['SRC2ERTA'].isna().mean() * 100
    missing_coord_rate = df[['loc_latitude','loc_longitude']].isna().any(axis=1).mean() * 100
    zero_pop_rate = (df['population'].fillna(0) <= 0).mean() * 100

    print("\n" + "="*45)
    print("      GOLD LAYER QUALITY REPORT")
    print("="*45)
    print(f"Total Municipalities:     {total_rows:,}")
    print(f"Missing Emissions Factors: {missing_co2_rate:.2f}%")
    print(f"Missing Lat/Long Coords:   {missing_coord_rate:.2f}%")
    print(f"Zero/Null Population:      {zero_pop_rate:.2f}%")
    print("="*45)

    if missing_co2_rate:
        raise ValueError("Missing eGRID factors")
    if df.co2_per_capita.abs().eq(float("inf")).any():
        raise ValueError("Infinite per-capita estimate")
    print("Missing coordinates are retained for non-spatial analysis.")


if __name__ == "__main__":
    main()
