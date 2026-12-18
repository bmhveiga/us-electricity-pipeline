import re
import sys
import pandas as pd
from pathlib import Path
from datetime import datetime

# -------------------------
# Paths (project-root safe)
# -------------------------
# This script lives in:  <root>/data/scripts/00_clean_energy.py
BASE_DIR = Path(__file__).resolve().parents[2]        # <root>
RAW_DIR = BASE_DIR / "data" / "raw"
OUT_DIR = BASE_DIR / "data" / "processed"
LOG_FILE = OUT_DIR / "pipeline_log.txt"

HEADER_LEVELS = [1, 2, 3, 4]  # skip row 0 metadata; use rows 1-4 as multiheader


def clean_col_tuple(col_tuple) -> str:
    """Flatten a MultiIndex column tuple into a clean snake_case name."""
    parts = []
    for x in col_tuple:
        if pd.isna(x):
            continue
        s = str(x).strip()
        if not s:
            continue
        if s.lower().startswith("unnamed:"):
            continue
        parts.append(s)

    name = "_".join(parts).lower()
    name = name.replace(" ", "_").replace("-", "_")
    name = re.sub(r"[()']", "", name)          # remove (), apostrophes
    name = re.sub(r"__+", "_", name).strip("_")

    # Standardize common patterns
    name = name.replace("expenditures_000_$", "expenditures_kusd")
    name = name.replace("expenditures_000_$/capita", "expenditures_kusd_per_capita")
    name = name.replace("consumption_mwh/capita", "consumption_mwh_per_capita")
    name = name.replace("consumption_mcf/capita", "consumption_mcf_per_capita")
    name = name.replace("consumption_gallons/capita", "consumption_gallons_per_capita")
    name = name.replace("vehicle_miles_traveled_miles/capita", "vmt_miles_per_capita")
    name = name.replace("vehicle_miles_traveled_miles", "vmt_miles")

    return name or "unknown"


def make_unique(cols):
    """Ensure column names are unique by suffixing _1, _2, ..."""
    seen = {}
    out = []
    for c in cols:
        if c not in seen:
            seen[c] = 0
            out.append(c)
        else:
            seen[c] += 1
            out.append(f"{c}_{seen[c]}")
    return out


def log_msg(msg: str):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")


def clean_energy_file(kind: str, label: str):
    """
    Engine: cleans any file shaped like:
      data/raw/fact_energy_<kind>_raw.csv
    and writes:
      data/processed/fact_energy_<kind>_clean.csv
    """
    input_path = RAW_DIR / f"fact_energy_{kind}_raw.csv"
    output_path = OUT_DIR / f"fact_energy_{kind}_clean.csv"

    if not input_path.exists():
        print(f"Skipping {label}: missing {input_path}")
        log_msg(f"{label} SKIP (missing file): {input_path}")
        return

    # 1) Read multi-row header
    df = pd.read_csv(
        input_path,
        header=HEADER_LEVELS,
        encoding="latin1",
        low_memory=False
    )
    raw_rows = len(df)

    # 2) Clean + dedup columns
    df.columns = make_unique([clean_col_tuple(c) for c in df.columns])

    # 3) Clean cell values (dash-only -> NA, remove thousands commas)
    df = df.replace(r"^\s*-\s*$", pd.NA, regex=True)
    df = df.replace({",": ""}, regex=True)

    # 4) Force some columns to stay text (avoid turning codes into NaN)
    text_cols = {
        "state_abbr",
        "city_state_name",
        "city_name",
        "county_name",
        "consolidated_city_county",
        "emissions_factors_electricity_egrid_primary_subregion",
    }
    for c in text_cols:
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip()

    # 5) Convert everything else to numeric where possible
    numeric_cols = [c for c in df.columns if c not in text_cols]

    # IMPORTANT: apply to_numeric column-wise safely (avoids your TypeError)
    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")

    # 6) Save
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")

    # 7) Log + print
    print(f"Saved: {output_path}")
    print(f"Done {label}. rows={raw_rows}, cols={df.shape[1]}")
    log_msg(f"Cleaned {label}. rows={raw_rows}, cols={df.shape[1]} -> {output_path.name}")


def main():
    clean_energy_file("city", "CITY")
    clean_energy_file("county", "COUNTY")


if __name__ == "__main__":
    main()