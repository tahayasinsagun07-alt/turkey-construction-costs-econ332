"""
01_prepare_data.py
Reproduces cleaned province, regional, and national panels (2016Q1–2026Q3)
directly from raw TÜİK (Table t5) and CBRT EVDS Excel exports.
"""
import os
import pandas as pd

os.makedirs("data/processed", exist_ok=True)

evds_raw = pd.read_excel("data/raw/EVDS_17-12-2026 (1).xlsx")
evds = evds_raw[evds_raw["Tarih"].astype(str).str.match(r"^\d{4}-\d{2}$")].copy()
num_cols = [
    "TP_TUKFIYARND_OKTG01", "TP_INSMALYEND_ISC_F", "TP_INSMALYEND_MLZ_F",
    "TP_INSMALYEND_TPL_F", "TP_DK_USD_A_YTL", "TP_DK_EUR_A_YTL"
]
for c in num_cols:
    evds[c] = pd.to_numeric(evds[c], errors="coerce")

evds["date"] = pd.to_datetime(evds["Tarih"] + "-01")
evds["quarter"] = evds["date"].dt.to_period("Q").astype(str)

evds_q = (
    evds[evds["quarter"] <= "2026Q3"]
    .groupby("quarter", as_index=False)[num_cols].mean()
    .rename(columns={
        "TP_TUKFIYARND_OKTG01": "cpi_raw",
        "TP_INSMALYEND_ISC_F": "cci_lab",
        "TP_INSMALYEND_MLZ_F": "cci_mat",
        "TP_INSMALYEND_TPL_F": "cci_total",
        "TP_DK_USD_A_YTL": "fx_usd",
        "TP_DK_EUR_A_YTL": "fx_eur"
    })
    .sort_values("quarter").reset_index(drop=True)
)

b = evds_q.iloc[0]
evds_q["cpi_idx"] = (evds_q["cpi_raw"] / b["cpi_raw"]) * 100.0
for col in ["cci_total", "cci_mat", "cci_lab"]:
    evds_q[f"{col}_idx"] = (evds_q[col] / b[col]) * 100.0
    evds_q[f"{col}_real"] = (evds_q[f"{col}_idx"] / evds_q["cpi_idx"]) * 100.0
    evds_q[f"{col}_usd_idx"] = ((evds_q[col] / evds_q["fx_usd"]) / (b[col] / b["fx_usd"])) * 100.0
    evds_q[f"{col}_eur_idx"] = ((evds_q[col] / evds_q["fx_eur"]) / (b[col] / b["fx_eur"])) * 100.0

def assign_period(q):
    p = pd.Period(q, freq="Q")
    if p <= pd.Period("2020Q1", freq="Q"):
        return "Pre-Pandemic"
    elif p <= pd.Period("2022Q2", freq="Q"):
        return "Pandemic"
    return "Post-Pandemic"

evds_q["period_cat"] = evds_q["quarter"].apply(assign_period)
evds_q["ev_fx2018"] = evds_q["quarter"].isin(["2018Q3", "2018Q4"]).astype(int)
evds_q["ev_fx2021"] = evds_q["quarter"].isin(["2021Q4", "2022Q1"]).astype(int)
evds_q["ev_eq2023"] = evds_q["quarter"].isin(
    ["2023Q1", "2023Q2", "2023Q3", "2023Q4", "2024Q1", "2024Q2", "2024Q3", "2024Q4"]
).astype(int)

t5 = pd.read_excel("data/raw/İllere göre yapı belgesi verilen daire sayısı (1).xls", sheet_name="t5", header=None)
prov_cols = [str(c).strip() for c in t5.iloc[2, 4:85].tolist()]
q_map = {"I": "Q1", "II": "Q2", "III": "Q3", "IV": "Q4"}

def parse_t5(df_raw, r0, r1, name):
    blk = df_raw.iloc[r0:r1+1, 1:85].copy()
    blk.columns = ["year", "q_roman", "total_tr"] + prov_cols
    blk["year"] = blk["year"].ffill().astype(int)
    blk["quarter"] = blk["year"].astype(str) + blk["q_roman"].astype(str).str.strip().map(q_map)
    out = blk.melt(id_vars=["quarter"], value_vars=prov_cols, var_name="province_name", value_name=name)
    out[name] = pd.to_numeric(out[name], errors="coerce")
    return out

perm_df = parse_t5(t5, 43, 85, "permits_dwellings")
occ_df = parse_t5(t5, 126, 168, "occupancy_dwellings")
prov = perm_df.merge(occ_df, on=["quarter", "province_name"], how="inner")

lkp = pd.read_csv("data/lookups/province_to_region_7.csv", dtype={"province_code": str})
lkp["province_name"] = lkp["province_name"].replace({"Hakkâri": "Hakkari"})
prov = prov.merge(lkp, on="province_name", how="left").merge(evds_q, on="quarter", how="inner")
assert prov["region_7"].isna().sum() == 0, "Unmatched province!"

reg = (
    prov.groupby(["region_7", "quarter", "period_cat", "ev_fx2018", "ev_fx2021", "ev_eq2023"], as_index=False)
    .agg(permits_dwellings=("permits_dwellings", "sum"), occupancy_dwellings=("occupancy_dwellings", "sum"))
    .merge(evds_q.drop(columns=["period_cat", "ev_fx2018", "ev_fx2021", "ev_eq2023"]), on="quarter", how="left")
)
nat_tot = reg.groupby("quarter", as_index=False)[["permits_dwellings", "occupancy_dwellings"]].sum().rename(
    columns={"permits_dwellings": "nat_permits", "occupancy_dwellings": "nat_occupancy"}
)
reg = reg.merge(nat_tot, on="quarter", how="left")
reg["permit_share_pct"] = (reg["permits_dwellings"] / reg["nat_permits"]) * 100.0

eq_q = prov[prov["eq_zone_flag"] == 1].groupby("quarter", as_index=False)[["permits_dwellings", "occupancy_dwellings"]].sum().rename(
    columns={"permits_dwellings": "eq_permits", "occupancy_dwellings": "eq_occupancy"}
)
noneq_q = prov[prov["eq_zone_flag"] == 0].groupby("quarter", as_index=False)[["permits_dwellings", "occupancy_dwellings"]].sum().rename(
    columns={"permits_dwellings": "noneq_permits", "occupancy_dwellings": "noneq_occupancy"}
)
nat = evds_q.merge(nat_tot, on="quarter").merge(eq_q, on="quarter").merge(noneq_q, on="quarter")
nat["eq_permit_share_pct"] = (nat["eq_permits"] / nat["nat_permits"]) * 100.0

prov.to_csv("data/processed/province_panel_2016_2026.csv", index=False, encoding="utf-8-sig")
reg.to_csv("data/processed/regional_panel_2016_2026.csv", index=False, encoding="utf-8-sig")
nat.to_csv("data/processed/national_macro_2016_2026.csv", index=False, encoding="utf-8-sig")
print("[01_prepare_data] OK ->", len(prov), "province rows,", len(reg), "region rows,", len(nat), "national rows.")
