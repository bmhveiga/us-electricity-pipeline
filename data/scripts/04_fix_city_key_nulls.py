from __future__ import annotations

from pathlib import Path
from datetime import datetime
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = PROCESSED_DIR / "reports"
LOG_FILE = PROCESSED_DIR / "pipeline_log.txt"

CITY_IN = PROCESSED_DIR / "fact_energy_city_clean.csv"
CITY_OUT = PROCESSED_DIR / "fact_energy_city_clean.csv"   # overwrite in-place
REJECTS_OUT = REPORT_DIR / "city_rejects_missing_key.csv"

KEY_COLS = ["city_id", "cohort"]

def log(msg: str):
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")

def main():
    if not CITY_IN.exists():
        raise FileNotFoundError(f"Missing: {CITY_IN}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(CITY_IN, low_memory=False)

    missing_cols = [c for c in KEY_COLS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing key columns in CITY file: {missing_cols}")

    # rows where any key column is null
    bad_mask = df[KEY_COLS].isna().any(axis=1)
    bad = df.loc[bad_mask].copy()
    good = df.loc[~bad_mask].copy()

    # Write outputs
    good.to_csv(CITY_OUT, index=False, encoding="utf-8")
    bad.to_csv(REJECTS_OUT, index=False, encoding="utf-8")

    print(f"CITY rows total: {len(df)}")
    print(f"GOOD rows kept: {len(good)}")
    print(f"BAD rows rejected (missing key): {len(bad)}")
    print(f"Saved cleaned CITY: {CITY_OUT}")
    print(f"Saved rejects: {REJECTS_OUT}")

    log(f"CITY key-null fix: total={len(df)} kept={len(good)} rejected={len(bad)} -> {CITY_OUT.name}; rejects={REJECTS_OUT.name}")

if __name__ == "__main__":
    main()