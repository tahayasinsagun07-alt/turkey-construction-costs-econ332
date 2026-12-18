# Construction Costs and Regional Residential Permits in Türkiye (2016–2026)

**Author:** Taha Yasin Sağun  
**Course:** ECON 332 Big Data Analytics — Istanbul 29 Mayıs University (Fall 2026)  
**Analysis Type:** Exploratory, Descriptive Data Analysis (Non-Causal)

## Repository Contents
- `ECON332_Analysis.ipynb` — Complete Jupyter Notebook reproducing all cleaning, tables, and figures.
- `01_prepare_data.py` — Standalone data-cleaning and panel-building script.
- `02_analysis_figures.py` — Standalone script reproducing Tables 2–3 and Figures 1–8.
- `data/raw/` — Unmodified official TÜİK (`Table t5`) and CBRT EVDS Excel exports.
- `data/lookups/province_to_region_7.csv` — Verified 81-province to 7-region mapping + 11 Feb-2023 earthquake-zone flags (SBB, 2023).
- `data/processed/` — Clean province, regional, and national panels (`2016Q1–2026Q3`).
- `outputs/tables/` — Tables 2 and 3 in CSV format.
- `outputs/figures/` — All 8 publication-ready 300-DPI figures (`fig01`–`fig08`).

## How to Reproduce
```bash
pip install -r requirements.txt
python 01_prepare_data.py
python 02_analysis_figures.py
# Or open and run all cells in ECON332_Analysis.ipynb
```
