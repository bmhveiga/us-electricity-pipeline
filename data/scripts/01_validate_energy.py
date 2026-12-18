from __future__ import annotations

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd


# -------------------------
# Paths (project-root safe)
# -------------------------
BASE_DIR = Path(__file__).resolve().parents[2]  # <root>
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = PROCESSED_DIR / "reports"

CITY_PATH = PROCESSED_DIR / "fact_energy_city_clean.csv"
COUNTY_PATH = PROCESSED_DIR / "fact_energy_county_clean.csv"


# -------------------------
# Config: Keys + thresholds
# -------------------------
CITY_KEY = ["city_id", "cohort"]
COUNTY_KEY = ["county_id", "cohort"]

# metric-specific sanity ranges (tune later; these are reasonable starters)
RANGES = {
    "latitude": (-90, 90),
    "longitude": (-180, 180),
    # VMT per capita can be large; keep this as WARN not FAIL
    "on_road_transportation_vmt_miles_per_capita": (0, 100000),
    # gallons per capita can be >1000 in some rural places; loosen
    "on_road_transportation_gasoline_consumption_gallons_per_capita": (0, 20000),
    "on_road_transportation_diesel_consumption_gallons_per_capita": (0, 20000),
}

# columns that are expected to differ between city and county
EXPECTED_CITY_ONLY = {"city_id", "city_name", "city_state_name"}
EXPECTED_COUNTY_ONLY = {"county_id", "county_name", "county_state_name"}


def now_stamp() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        print(f"Missing file: {path}")
        sys.exit(1)
    return pd.read_csv(path, low_memory=False)


def summarize(df: pd.DataFrame) -> dict:
    n_rows, n_cols = df.shape
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    non_numeric_cols = [c for c in df.columns if c not in numeric_cols]
    # average null ratio across all cells
    avg_null = float(df.isna().mean().mean()) * 100
    return {
        "rows": n_rows,
        "cols": n_cols,
        "numeric_cols": len(numeric_cols),
        "non_numeric_cols": len(non_numeric_cols),
        "avg_cell_null_ratio": avg_null,
        "numeric_colnames": numeric_cols,
        "non_numeric_colnames": non_numeric_cols,
    }


def key_check(df: pd.DataFrame, key_cols: list[str]) -> dict:
    out = {"missing_key_cols": [], "nulls": None, "dups": None, "ok": False}

    for k in key_cols:
        if k not in df.columns:
            out["missing_key_cols"].append(k)

    if out["missing_key_cols"]:
        return out

    key_df = df[key_cols]
    out["nulls"] = int(key_df.isna().any(axis=1).sum())

    # only evaluate duplicates for rows where key is fully present
    non_null = key_df.dropna()
    out["dups"] = int(non_null.duplicated().sum())
    out["ok"] = (out["nulls"] == 0 and out["dups"] == 0)
    return out


def geo_sanity(df: pd.DataFrame) -> dict:
    flags = []
    for col, (lo, hi) in [("latitude", (-90, 90)), ("longitude", (-180, 180))]:
        if col not in df.columns:
            continue
        s = df[col]
        bad = s.notna() & ((s < lo) | (s > hi))
        cnt = int(bad.sum())
        if cnt > 0:
            flags.append(f"{col}: {cnt} rows outside [{lo}, {hi}]")
    return {"ok": len(flags) == 0, "flags": flags}


def range_flags(df: pd.DataFrame) -> list[str]:
    msgs = []
    for col, (lo, hi) in RANGES.items():
        if col not in df.columns:
            continue
        s = df[col]
        bad = s.notna() & ((s < lo) | (s > hi))
        cnt = int(bad.sum())
        if cnt > 0:
            msgs.append(f"{col}: {cnt} rows outside [{lo}, {hi}] (sanity warn)")
    return msgs


def top_null_cols(df: pd.DataFrame, n: int = 25) -> list[tuple[str, float]]:
    null_pct = (df.isna().mean() * 100).sort_values(ascending=False)
    return [(c, float(null_pct.loc[c])) for c in null_pct.head(n).index]


def schema_diff(city: pd.DataFrame, county: pd.DataFrame) -> dict:
    city_cols = set(city.columns)
    county_cols = set(county.columns)

    only_city = city_cols - county_cols
    only_county = county_cols - city_cols

    # remove expected differences so the report focuses on unexpected ones
    unexpected_city = sorted(list(only_city - EXPECTED_CITY_ONLY))
    unexpected_county = sorted(list(only_county - EXPECTED_COUNTY_ONLY))

    return {
        "only_in_city": sorted(list(only_city)),
        "only_in_county": sorted(list(only_county)),
        "unexpected_only_in_city": unexpected_city,
        "unexpected_only_in_county": unexpected_county,
    }


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ts = now_stamp().replace(":", "-")
    report_path = REPORT_DIR / f"validation_report_{ts}.txt"

    city = load_csv(CITY_PATH)
    county = load_csv(COUNTY_PATH)

    city_sum = summarize(city)
    county_sum = summarize(county)

    city_key = key_check(city, CITY_KEY)
    county_key = key_check(county, COUNTY_KEY)

    geo_city = geo_sanity(city)
    geo_county = geo_sanity(county)

    ranges_city = range_flags(city)
    ranges_county = range_flags(county)

    diff = schema_diff(city, county)

    # Decide status
    hard_fail_reasons = []
    warn_reasons = []

    # hard fail only if key columns missing or composite key invalid
    if city_key["missing_key_cols"]:
        hard_fail_reasons.append(f"CITY missing key cols: {city_key['missing_key_cols']}")
    elif not city_key["ok"]:
        hard_fail_reasons.append(f"CITY key not unique or has nulls: null_rows={city_key['nulls']}, dup_rows={city_key['dups']}")

    if county_key["missing_key_cols"]:
        hard_fail_reasons.append(f"COUNTY missing key cols: {county_key['missing_key_cols']}")
    elif not county_key["ok"]:
        hard_fail_reasons.append(f"COUNTY key not unique or has nulls: null_rows={county_key['nulls']}, dup_rows={county_key['dups']}")

    # warnings: unexpected schema drift, geo out of bounds, range warnings
    if diff["unexpected_only_in_city"]:
        warn_reasons.append(f"Unexpected cols only in CITY: {diff['unexpected_only_in_city'][:10]}")
    if diff["unexpected_only_in_county"]:
        warn_reasons.append(f"Unexpected cols only in COUNTY: {diff['unexpected_only_in_county'][:10]}")
    if not geo_city["ok"]:
        warn_reasons.extend([f"CITY {m}" for m in geo_city["flags"]])
    if not geo_county["ok"]:
        warn_reasons.extend([f"COUNTY {m}" for m in geo_county["flags"]])
    if ranges_city:
        warn_reasons.extend([f"CITY {m}" for m in ranges_city[:10]])
    if ranges_county:
        warn_reasons.extend([f"COUNTY {m}" for m in ranges_county[:10]])

    if hard_fail_reasons:
        status = "FAIL"
    elif warn_reasons:
        status = "WARN"
    else:
        status = "PASS"

    lines = []
    lines.append("ENERGY PIPELINE VALIDATION REPORT")
    lines.append(f"timestamp: {now_stamp()}")
    lines.append("")
    lines.append("== CITY SUMMARY ==")
    lines.append(f"rows: {city_sum['rows']}")
    lines.append(f"cols: {city_sum['cols']}")
    lines.append(f"numeric_cols: {city_sum['numeric_cols']}")
    lines.append(f"non_numeric_cols: {city_sum['non_numeric_cols']}")
    lines.append(f"avg_cell_null_ratio: {city_sum['avg_cell_null_ratio']:.2f}%")
    lines.append("")
    lines.append("== COUNTY SUMMARY ==")
    lines.append(f"rows: {county_sum['rows']}")
    lines.append(f"cols: {county_sum['cols']}")
    lines.append(f"numeric_cols: {county_sum['numeric_cols']}")
    lines.append(f"non_numeric_cols: {county_sum['non_numeric_cols']}")
    lines.append(f"avg_cell_null_ratio: {county_sum['avg_cell_null_ratio']:.2f}%")
    lines.append("")
    lines.append("== SCHEMA DIFF ==")
    lines.append(f"only_in_city: {len(diff['only_in_city'])}")
    lines.append(f"only_in_county: {len(diff['only_in_county'])}")
    lines.append(f"unexpected_only_in_city: {len(diff['unexpected_only_in_city'])}")
    lines.append(f"unexpected_only_in_county: {len(diff['unexpected_only_in_county'])}")
    lines.append("")
    lines.append("== KEY INTEGRITY ==")
    lines.append(f"CITY key {CITY_KEY}: missing={city_key['missing_key_cols']} null_rows={city_key['nulls']} dup_rows={city_key['dups']} ok={city_key['ok']}")
    lines.append(f"COUNTY key {COUNTY_KEY}: missing={county_key['missing_key_cols']} null_rows={county_key['nulls']} dup_rows={county_key['dups']} ok={county_key['ok']}")
    lines.append("")
    lines.append("== GEO SANITY ==")
    lines.append(f"CITY: {'OK' if geo_city['ok'] else 'WARN'}")
    for m in geo_city["flags"]:
        lines.append(f"  - {m}")
    lines.append(f"COUNTY: {'OK' if geo_county['ok'] else 'WARN'}")
    for m in geo_county["flags"]:
        lines.append(f"  - {m}")
    lines.append("")
    lines.append("== RANGE FLAGS (SANITY WARN) ==")
    if not ranges_city and not ranges_county:
        lines.append("None")
    else:
        for m in ranges_city:
            lines.append(f"CITY: {m}")
        for m in ranges_county:
            lines.append(f"COUNTY: {m}")
    lines.append("")
    lines.append("== TOP NULL COLUMNS ==")
    lines.append("CITY (top 15):")
    for c, p in top_null_cols(city, 15):
        lines.append(f"  {c}: {p:.2f}%")
    lines.append("COUNTY (top 15):")
    for c, p in top_null_cols(county, 15):
        lines.append(f"  {c}: {p:.2f}%")
    lines.append("")
    lines.append(f"VALIDATION STATUS: {status}")
    if hard_fail_reasons:
        lines.append("== FAIL REASONS ==")
        for r in hard_fail_reasons:
            lines.append(f"- {r}")
    if warn_reasons:
        lines.append("== WARNINGS (first 15) ==")
        for r in warn_reasons[:15]:
            lines.append(f"- {r}")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Saved report: {report_path}")
    if hard_fail_reasons:
        raise ValueError(hard_fail_reasons)
    print("Validation complete.")
    print(f"\nVALIDATION STATUS: {status}")


if __name__ == "__main__":
    main()