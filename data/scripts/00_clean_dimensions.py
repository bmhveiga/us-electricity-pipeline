import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"
OUT_DIR = BASE_DIR / "data" / "processed"

def clean_location_city():
    """Extracts City-level (Place) mapping to fix the Gold Join."""
    path = RAW_DIR / "dim_location_raw.csv"
    if not path.exists(): return

    print("Targeting City-level coordinates (GEOID.2 block)...")
    df = pd.read_csv(path, encoding="latin1", low_memory=False)
    df.columns = [c.strip() for c in df.columns]

    # Target the Place/City columns specifically
    # We find the second instance of INTPTLONG by position
    long_indices = [i for i, c in enumerate(df.columns) if c == "INTPTLONG"]
    place_long_col = df.iloc[:, long_indices[-1]] 

    city_dim = pd.DataFrame({
        "city_id": pd.to_numeric(df["GEOID.2"], errors="coerce"),
        "city_name_dim": df["NAME.2"].astype(str).str.strip(),
        "loc_latitude": pd.to_numeric(df["INTPTLAT.2"], errors="coerce"),
        "loc_longitude": pd.to_numeric(place_long_col, errors="coerce"),
    }).dropna(subset=["city_id"])

    # Cast city_id to int to ensure a perfect join with fact_energy
    city_dim["city_id"] = city_dim["city_id"].astype(int)

    out_path = OUT_DIR / "dim_location_city_clean.csv"
    city_dim.to_csv(out_path, index=False)
    print(f"  [✓] Created City Dimension: {out_path.name}")

if __name__ == "__main__":
    clean_location_city()

def clean_egrid():
    rates = pd.read_csv(RAW_DIR / "dim_egrid_raw.csv", header=1, thousands=",")
    rates = rates.dropna(subset=["SUBRGN"])
    rates["SRC2ERTA"] = pd.to_numeric(rates["SRC2ERTA"], errors="raise")
    if rates.SUBRGN.duplicated().any() or rates.SRC2ERTA.isna().any():
        raise ValueError("Invalid subregion rates")
    rates.to_csv(OUT_DIR / "dim_egrid_clean.csv", index=False)


if __name__ == "__main__":
    clean_egrid()
