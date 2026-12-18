"""Rebuild the processed datasets from the four original CSV exports."""
from pathlib import Path
import subprocess
import sys
import os

root = Path(__file__).resolve().parent
(root / "data/processed/reports").mkdir(exist_ok=True, parents=True)
for name in ("dim_location", "dim_egrid", "fact_energy_city", "fact_energy_county"):
    path = root / "data/raw" / (name + "_raw.csv")
    if not path.is_file():
        raise FileNotFoundError(path)
scripts = root / "data/scripts"
# Audit raw duplicates and isolate missing keys before validating Silver.
for name in ["00_clean_energy", "00_clean_dimensions", "02_check_city_id_dups",
             "03_audit_city_duplicates", "04_fix_city_key_nulls", "01_validate_energy",
             "05_create_master_gold", "05b_validate_gold", "06_generate_insights"]:
    script = scripts / (name + ".py")
    print("Running", script.name, flush=True)
    subprocess.run([sys.executable, str(script)], cwd=root, check=True,
                   env=dict(os.environ, PYTHONUTF8="1"))
