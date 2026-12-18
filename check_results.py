"""Check row counts, lookup joins and computed metrics after running run.py."""
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent / "data"
out = root / "processed"
gold = pd.read_csv(out / "gold_master_analytics.csv", low_memory=False)
city = pd.read_csv(out / "fact_energy_city_clean.csv", low_memory=False)
rejects = pd.read_csv(out / "reports/city_rejects_missing_key.csv")
raw = pd.read_csv(root / "raw/fact_energy_city_raw.csv", header=[1,2,3,4],
                  encoding="latin1", low_memory=False)
assert len(raw) == len(city) + len(rejects)
assert len(city) == len(gold) > 0
assert not gold.duplicated(["city_id", "cohort"]).any()
assert gold.SRC2ERTA.notna().all()
assert gold.loc_latitude.notna().any() and gold.loc_longitude.notna().any()
for sector, result in [("residential", "res_co2_lbs"), ("commercial", "com_co2_lbs")]:
    mwh = gold[f"{sector}_electricity_consumption_mwh"]
    np.testing.assert_allclose(gold[result], mwh * gold.SRC2ERTA, equal_nan=True)
denominator = gold.population.where(gold.population > 0)
np.testing.assert_allclose(gold.co2_per_capita, gold.res_co2_lbs / denominator, equal_nan=True)
print(f"Verified {len(gold):,} city rows and {len(rejects):,} rejected rows.")
