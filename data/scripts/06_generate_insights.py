import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
GOLD_PATH = BASE_DIR / "data" / "processed" / "gold_master_analytics.csv"

def main():
    if not GOLD_PATH.exists(): return

    df = pd.read_csv(GOLD_PATH, low_memory=False)

    # 1. Filter for cities with a significant population (e.g., > 5,000)
    # This removes the 'tiny town' outliers and shows real infrastructure trends
    significant_df = df[df['population'] >= 5000].copy()

    # 2. Get the Top 20 most intense cities
    top_report = significant_df[[
        'city_name', 'state_abbr', 'population', 
        'res_co2_lbs', 'co2_per_capita'
    ]].dropna(subset=['co2_per_capita']).sort_values('co2_per_capita', ascending=False).head(20)

    # 3. SAVE THE FILE
    OUT_PATH = BASE_DIR / "data" / "processed" / "gold_top_emissions_report.csv"
    top_report.to_csv(OUT_PATH, index=False)

    print(f"\n[✓] Report generated: {OUT_PATH.name}")
    print("\n--- PREVIEW: TOP 5 SIGNIFICANT CITIES ---")
    print(top_report.head(5).to_string(index=False))

if __name__ == "__main__":
    main()