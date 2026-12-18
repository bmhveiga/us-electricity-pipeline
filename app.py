
# app.py
import re
from pathlib import Path

import pandas as pd
import streamlit as st


# =========================
# Page config + simple theme
# =========================
st.set_page_config(
    page_title="U.S. Electricity & Emissions",
    page_icon="⚡",
    layout="wide",
)

st.title("U.S. Electricity & Emissions")
st.caption("Tables only • City + County • Sectors: Residential, Commercial • Metric: Electricity (MWh)")


# =========================
# Paths (repo-safe)
# =========================
def find_repo_root(start: Path) -> Path:
    for p in [start] + list(start.parents):
        if (p / "data").exists():
            return p
    return start


BASE_DIR = find_repo_root(Path.cwd())
PROCESSED_DIR = BASE_DIR / "data" / "processed"

COUNTY_PATH = PROCESSED_DIR / "fact_energy_county_clean.csv"
CITY_PATH = PROCESSED_DIR / "fact_energy_city_clean.csv"


# =========================

def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def require_file(path: Path, label: str):
    if not path.exists():
        st.error(f"Missing {label} file: {path}")
        st.stop()


require_file(COUNTY_PATH, "county")
require_file(CITY_PATH, "city")

df_county = load_csv(COUNTY_PATH)
df_city = load_csv(CITY_PATH)

# Columns (electricity only)
COL_RES = "residential_electricity_consumption_mwh"
COL_COM = "commercial_electricity_consumption_mwh"



def ensure_cols(df: pd.DataFrame, label: str, needed: list[str]):
    missing = [c for c in needed if c not in df.columns]
    if missing:
        st.error(f"{label} dataset is missing required columns: {missing}")
        st.stop()


ensure_cols(
    df_county,
    "County",
    ["county_name", "state_abbr", COL_RES, COL_COM],
)
ensure_cols(
    df_city,
    "City",
    ["city_name", "state_abbr", COL_RES, COL_COM],
)


# =========================
# Small utilities
# =========================
def format_table(df: pd.DataFrame, name_col: str) -> pd.DataFrame:
    cols = [name_col, "state_abbr", COL_RES, COL_COM]
    out = df.loc[:, cols].copy()
    # Keep as numeric; Streamlit will format via column_config
    return out


def apply_search(df: pd.DataFrame, query: str, cols: list[str]) -> pd.DataFrame:
    q = (query or "").strip().lower()
    if not q:
        return df
    mask = False
    for c in cols:
        if c in df.columns:
            mask = mask | df[c].astype(str).str.lower().str.contains(q, na=False, regex=False)
    return df.loc[mask].copy()


def sortable_table_controls(valid_sort_cols: list[str], default_sort: str):
    c1, c2, c3 = st.columns([2.2, 1.2, 1.0])
    with c1:
        search = st.text_input("Search (name, state)", value="", key="search_"+valid_sort_cols[2], placeholder="e.g., loudoun, va, dallas")
    with c2:
        sort_by = st.selectbox("Sort by", options=valid_sort_cols, index=valid_sort_cols.index(default_sort))
    with c3:
        descending = st.toggle("Descending", value=True, key="desc_"+valid_sort_cols[2])
    return search, sort_by, descending


def render_df(df: pd.DataFrame, name_col: str):
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            name_col: st.column_config.TextColumn(name_col.replace("_", " ").title()),
            "state_abbr": st.column_config.TextColumn("State"),
            COL_RES: st.column_config.NumberColumn("Residential (MWh)", format="%.0f"),
            COL_COM: st.column_config.NumberColumn("Commercial (MWh)", format="%.0f"),
    
        },
    )


# =========================
# UI
# =========================
tab_focus, tab_all = st.tabs(["City emissions", "Electricity tables"])
with tab_focus:
    gold = pd.read_csv(PROCESSED_DIR / "gold_master_analytics.csv", low_memory=False)
    if len(gold) < 1000:
        st.info("Small dataset. Rankings reflect only the loaded cities.")
    st.subheader("Estimated residential electricity emissions per resident")
    st.caption("Residential MWh × primary eGRID factor (lb CO₂e/MWh) ÷ population. Excludes missing estimates.")
    threshold = st.number_input("Minimum population", min_value=0, value=5000)
    rows = gold.loc[gold.population.ge(threshold)].dropna(subset=["co2_per_capita"])
    ranked = rows.nlargest(20, "co2_per_capita")[["city_name","state_abbr","population","co2_per_capita"]]
    st.dataframe(ranked.rename(columns={"co2_per_capita":"lb CO₂e per resident"}),hide_index=True,use_container_width=True)

with tab_all:
    subtab_counties, subtab_cities = st.tabs(["Counties (all)", "Cities (all)"])

    # --- Counties: all ---
    with subtab_counties:
        st.subheader("County electricity (MWh) — Residential / Commercial")

        search, sort_by, descending = sortable_table_controls(
            valid_sort_cols=[COL_COM, COL_RES, "county_name", "state_abbr"],
            default_sort=COL_COM,
        )

        df_tbl = format_table(df_county, "county_name")
        df_tbl = apply_search(df_tbl, search, cols=["county_name", "state_abbr"])
        df_tbl = df_tbl.sort_values(sort_by, ascending=not descending)

        render_df(df_tbl, "county_name")

    # --- Cities: all ---
    with subtab_cities:
        st.subheader("City electricity (MWh) — Residential / Commercial")

        search, sort_by, descending = sortable_table_controls(
            valid_sort_cols=[COL_COM, COL_RES, "city_name", "state_abbr"],
            default_sort=COL_COM,
        )

        df_tbl = format_table(df_city, "city_name")
        df_tbl = apply_search(df_tbl, search, cols=["city_name", "state_abbr"])
        df_tbl = df_tbl.sort_values(sort_by, ascending=not descending)

        render_df(df_tbl, "city_name")


# =========================
# Footer notes (short)
# =========================
st.caption("City and county totals overlap. Do not add them together.")
