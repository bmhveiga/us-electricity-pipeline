# U.S. Electricity & Emissions Pipeline

How much electricity do households and businesses use, and how do regional electricity generation patterns affect estimated emissions? This Python project turns wide, multi-header city and county CSVs into cleaned tables, city-level emissions estimates and a searchable Streamlit dashboard.

**Try it locally** with the included Alabama sample. It contains 45 city rows, 12 county rows and one intentionally blank city row to exercise the rejection path. The national results below come from a separate full run. The sample is for testing and does not represent the country.

## Run the project

Use Python 3.11 or 3.12. From the repository root, preferably inside a virtual environment, run:

```bash
python -m pip install -r requirements.txt
python run.py
python check_results.py
python -m streamlit run app.py
```

The pipeline rebuilds data/processed/ on each run. The dashboard ranks cities by estimated residential electricity emissions per resident and lets you filter and sort electricity tables. Lower the population cutoff to include smaller cities.

## Pipeline design

```mermaid
flowchart TD
  A[City and county electricity CSVs] --> B[Flatten headers and normalize values]
  B --> C[Audit duplicate IDs and isolate missing city keys]
  C --> D[Validate city and county tables]
  C --> R[Rejected rows and audit reports]
  E[Location and eGRID tables] --> F[Clean lookup keys and rates]
  D --> G[Join city data to regional rates and coordinates]
  F --> G
  G --> H[Calculate emissions and per capita metrics]
  H --> I[Rank eligible cities]
  H --> J[Streamlit dashboard]
  D --> J
```

- **Bronze** — Four input files under [data/raw](data/raw). The energy files use one metadata row followed by four header levels.
- **Silver** — [Cleaning and validation scripts](data/scripts) normalize numeric values, audit duplicate IDs and check keys by geography and cohort. The city and county datasets cover overlapping areas. Never sum them together.
- **Gold** — The city table joins to the eGRID primary subregion and place-level coordinates. Many-to-one checks prevent lookup duplicates from multiplying observations. Cities without matching location records stay in the table.
- **Reporting** — The CSV ranking includes up to 20 cities with at least 5,000 residents. The dashboard also exposes both cleaned tables.

## Results from the full input files

| Check | Result |
|---|---:|
| City rows read | 23,477 |
| County rows read | 3,142 |
| City rows quarantined for missing keys | 45 |
| City rows retained | 23,432 |
| Gold columns | 177 |
| City rows without an eGRID factor | 0 |
| City rows without matched lookup coordinates | 4,161 (17.76%) |
| City rows without a residential per-capita estimate | 12 |

The full run produced a **WARN** validation status. The city and county inputs use different industrial electricity headers, and some transportation values exceed the configured screening ranges. These warnings remain visible for review. Missing key and duplicate key checks passed after quarantine. Review data/processed/reports/ for details.

## Interpreting the estimates

Multiply residential or commercial consumption in MWh by the eGRID SRC2ERTA output rate in pounds of CO₂ equivalent per MWh. Divide residential emissions by positive population for the per-capita measure. Historical output names such as co2_per_capita refer to **lb CO₂e per resident**. These estimates use one primary subregion per city. They do not measure all emissions in a city or identify electricity used by data centers.

## Data and reproducibility

The sample is drawn from the project's U.S. city and county energy profile exports, location lookup and [EPA eGRID](https://www.epa.gov/egrid) factors. Exact source vintages were not confirmed. Only a subset of the geographic data is included to keep the repository lightweight. To reproduce the national run, replace all four sample CSVs with the matching full exports using the same filenames, column order and header structure. Keep the original inputs separate from generated outputs.

The scripts use local files and require no credentials. The project includes AI-assisted development and documentation.
