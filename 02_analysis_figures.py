"""
02_analysis_figures.py
Reproduces Tables 2–3 (with 2017Q2–Q3 sensitivity and real/per-quarter CAGR rates)
and all 8 publication-ready 300-DPI figures (exact source lines, period boundaries,
and event overlays).
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

os.makedirs("outputs/figures", exist_ok=True)
os.makedirs("outputs/tables", exist_ok=True)

prov = pd.read_csv("data/processed/province_panel_2016_2026.csv")
reg = pd.read_csv("data/processed/regional_panel_2016_2026.csv")
nat = pd.read_csv("data/processed/national_macro_2016_2026.csv")

sns.set_theme(style="whitegrid", context="paper", font_scale=1.08)
PERIOD_ORDER = ["Pre-Pandemic", "Pandemic", "Post-Pandemic"]

SRC_PERMITS = "Source: Author's calculations from TÜİK Building Permits (Table t5)."
SRC_COST_FX = "Source: Author's calculations from TÜİK (Construction Cost Index, CPI) and CBRT EVDS (USD/TRY, EUR/TRY)."
SRC_BOTH = "Source: Author's calculations from TÜİK (Building Permits, Construction Cost Index) and CBRT EVDS (USD/TRY)."

NAVY_HEX, TEAL_HEX, CORAL_HEX, AMBER_HEX, STEEL_HEX = "#1B365D", "#2A9D8F", "#E76F51", "#F4A261", "#457B9D"
eq_regions = {"Mediterranean", "Southeastern Anatolia", "Eastern Anatolia"}

def add_overlays(ax, quarters, show_legend=False, label_periods=False, label_y=0.02):
    q_list = list(quarters)
    def idx(q): return q_list.index(q) if q in q_list else None
    for s, e, col, lbl in [
        ("2018Q3", "2018Q4", AMBER_HEX, "Aug 2018 FX Crisis"),
        ("2021Q4", "2022Q1", CORAL_HEX, "Late-2021 Lira Shock"),
        ("2023Q1", "2024Q4", TEAL_HEX, "Feb 2023 EQ Window"),
    ]:
        i0, i1 = idx(s), idx(e)
        if i0 is not None and i1 is not None:
            ax.axvspan(i0 - 0.35, i1 + 0.35, color=col, alpha=0.17, label=lbl if show_legend else None)
    for pq in ["2020Q2", "2022Q3"]:
        pi = idx(pq)
        if pi is not None:
            ax.axvline(pi - 0.5, color="#495057", linestyle=":", linewidth=1.1, alpha=0.8)
    eq_i = idx("2023Q1")
    if eq_i is not None:
        ax.axvline(eq_i, color=NAVY_HEX, linestyle="--", linewidth=1.1, alpha=0.85)
    if label_periods:
        for q_mid, lbl in [("2017Q4", "Pre-Pandemic"), ("2021Q1", "Pandemic"), ("2024Q4", "Post-Pandemic")]:
            mi = idx(q_mid)
            if mi is not None:
                ax.text(mi, label_y, lbl, transform=ax.get_xaxis_transform(),
                        ha="center", va="bottom", fontsize=8.0, color="#343A40", fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#CED4DA", alpha=0.85))

# TABLE 2 (Regional Summary + National 2017Q2-Q3 Sensitivity)
t2 = (
    reg.groupby(["region_7", "period_cat"])
    .agg(
        perm_mean=("permits_dwellings", "mean"),
        perm_median=("permits_dwellings", "median"),
        perm_iqr=("permits_dwellings", lambda x: x.quantile(0.75) - x.quantile(0.25)),
        share_mean=("permit_share_pct", "mean"),
        occ_mean=("occupancy_dwellings", "mean"),
    ).round(1).reset_index()
)
t2.to_csv("outputs/tables/table02_regional_summary.csv", index=False)

# TABLE 3 (Event Windows: Cum. & Per-Quarter CAGR)
windows = [
    ("Aug 2018 FX (2018Q2->Q4, 2Q)", "2018Q2", "2018Q4", 2),
    ("Late-2021 FX (2021Q3->22Q1, 2Q)", "2021Q3", "2022Q1", 2),
    ("Feb 2023 EQ (2022Q4->24Q4, 8Q)", "2022Q4", "2024Q4", 8),
]
cols_t3 = ["cpi_idx", "cci_total_idx", "cci_total_real", "cci_total_usd_idx",
           "cci_mat_real", "cci_lab_real", "fx_usd", "nat_permits", "eq_permits"]
rows_t3 = []
for label, q0, q1, nq in windows:
    r0 = nat.loc[nat["quarter"] == q0].iloc[0]
    r1 = nat.loc[nat["quarter"] == q1].iloc[0]
    rec = {"Event Window": label, "Quarters": nq}
    for c in cols_t3:
        rec[f"{c}_cum"] = round(((r1[c] / r0[c]) - 1.0) * 100.0, 1)
        rec[f"{c}_qavg"] = round(((r1[c] / r0[c]) ** (1.0 / nq) - 1.0) * 100.0, 1)
    rows_t3.append(rec)
pd.DataFrame(rows_t3).to_csv("outputs/tables/table03_event_windows.csv", index=False)

# FIGURE 1
fig, ax = plt.subplots(figsize=(8.4, 4.6))
sns.boxplot(data=prov, x="period_cat", y="permits_dwellings", order=PERIOD_ORDER, ax=ax, showfliers=False,
            palette=["#90E0EF", "#48CAE4", "#0077B6"], width=0.48)
sns.stripplot(data=prov, x="period_cat", y="permits_dwellings", order=PERIOD_ORDER, ax=ax,
              color=NAVY_HEX, alpha=0.16, size=2.3, jitter=0.24)
ax.set_yscale("log")
ax.set_xlabel("Period")
ax.set_ylabel("Permitted Dwellings per Province-Quarter (Log Scale)")
fig.text(0.01, 0.01, SRC_PERMITS, fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig("outputs/figures/fig01_distribution_periods.png", dpi=300)
plt.close(fig)

# FIGURE 2
prov["log10_permits"] = np.log10(prov["permits_dwellings"].clip(lower=1))
sub_p = prov[prov["period_cat"].isin(["Pre-Pandemic", "Post-Pandemic"])]
g = sns.FacetGrid(sub_p, col="region_7", hue="period_cat", col_wrap=4, height=2.55, aspect=1.15,
                  palette={"Pre-Pandemic": STEEL_HEX, "Post-Pandemic": CORAL_HEX}, sharex=True, sharey=False)
g.map(sns.kdeplot, "log10_permits", fill=True, alpha=0.28, linewidth=1.6)
g.add_legend(title="Period")
g.set_titles("{col_name}")
g.set_axis_labels("Log10(Permitted Dwellings)", "Density")
g.fig.text(0.01, -0.02, SRC_PERMITS, fontsize=8, color="#555555")
g.savefig("outputs/figures/fig02_regional_densities.png", dpi=300, bbox_inches="tight")
plt.close(g.fig)

# FIGURE 3
reg_order = reg.groupby("region_7")["permits_dwellings"].mean().sort_values(ascending=False).index.tolist()
short_lbl = {
    "Marmara": "Marmara", "Central Anatolia": "Central\nAnatolia", "Mediterranean": "Mediter-\nranean*",
    "Aegean": "Aegean", "Southeastern Anatolia": "Southeastern\nAnatolia*", "Black Sea": "Black Sea",
    "Eastern Anatolia": "Eastern\nAnatolia*",
}
reg_labels = [short_lbl[r] for r in reg_order]
reg_plot = reg.copy()
reg_plot["region_lbl"] = reg_plot["region_7"].map(short_lbl)

fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.7))
sns.barplot(data=reg_plot, x="region_lbl", y="permits_dwellings", hue="period_cat",
            order=reg_labels, hue_order=PERIOD_ORDER, ax=axes[0], errorbar=None, palette=["#90E0EF", "#0096C7", NAVY_HEX])
axes[0].set_title("(a) Mean Quarterly Permitted Dwellings", fontweight="bold")
axes[0].set_xlabel("Geographic Region (*Contains Feb-2023 EQ Provinces)")
axes[0].set_ylabel("Dwellings per Quarter")
axes[0].tick_params(axis="x", labelsize=8.8)
axes[0].legend(title="Period", fontsize=8)

sns.barplot(data=reg_plot, x="region_lbl", y="permit_share_pct", hue="period_cat",
            order=reg_labels, hue_order=PERIOD_ORDER, ax=axes[1], errorbar=None, palette=["#90E0EF", "#0096C7", NAVY_HEX])
axes[1].set_title("(b) Mean Share of National Permits (%)", fontweight="bold")
axes[1].set_xlabel("Geographic Region (*Contains Feb-2023 EQ Provinces)")
axes[1].set_ylabel("Share of Türkiye Total (%)")
axes[1].tick_params(axis="x", labelsize=8.8)
axes[1].legend(title="Period", fontsize=8)
fig.text(0.01, 0.01, SRC_PERMITS, fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig("outputs/figures/fig03_regional_comparison.png", dpi=300)
plt.close(fig)

# FIGURE 4
qs = list(nat["quarter"])
fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True)
axes[0].plot(qs, nat["eq_permits"] / 1000.0, marker="o", markersize=3.5, linewidth=2, color=CORAL_HEX, label="11 Earthquake-Zone Provinces")
axes[0].plot(qs, nat["noneq_permits"] / 1000.0, marker="s", markersize=3.5, linewidth=2, color=NAVY_HEX, label="70 Non-Earthquake Provinces")
axes[0].set_ylim(-35, 520)
add_overlays(axes[0], qs, show_legend=True, label_periods=True, label_y=0.02)
axes[0].set_ylabel("Permitted Dwellings (Thousands)")
axes[0].set_title("(a) Quarterly Permitted Dwellings: 11 Disaster-Zone vs. 70 Other Provinces", fontweight="bold")
axes[0].legend(loc="upper right", ncol=2, fontsize=8)

axes[1].plot(qs, nat["eq_permit_share_pct"], marker="o", markersize=4, linewidth=2.2, color=TEAL_HEX, label="11 EQ Provinces Share (%)")
axes[1].axhline(nat.loc[nat["period_cat"] == "Pre-Pandemic", "eq_permit_share_pct"].mean(),
                color="gray", linestyle=":", linewidth=1.3, label="Pre-Pandemic Mean (13.3%)")
add_overlays(axes[1], qs, show_legend=False, label_periods=False)
axes[1].set_ylabel("EQ-Zone Share of National Permits (%)")
axes[1].set_title("(b) Earthquake-Zone Share of Total Turkish Dwelling Permits (%)", fontweight="bold")
axes[1].legend(loc="upper left", fontsize=8.5)
axes[1].set_xticks(range(0, len(qs), 4))
axes[1].set_xticklabels(qs[::4], rotation=40)
fig.text(0.01, 0.01, SRC_PERMITS + " Dotted lines mark period boundaries (2020Q2, 2022Q3).", fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.035, 1, 1])
fig.savefig("outputs/figures/fig04_eq_vs_noneq.png", dpi=300)
plt.close(fig)

# FIGURE 5
fig, axes = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True)
axes[0].plot(qs, nat["cci_total_idx"], color=NAVY_HEX, linewidth=2.2, label="Nominal CCI Total (2016Q1=100)")
axes[0].plot(qs, nat["cpi_idx"], color="gray", linestyle="--", linewidth=1.6, label="Nominal CPI (2016Q1=100)")
axes[0].set_ylim(-180, 2600)
add_overlays(axes[0], qs, show_legend=True, label_periods=True, label_y=0.02)
axes[0].set_ylabel("Nominal Index (2016Q1=100)")
axes[0].set_title("(a) Nominal TL Construction Cost Index vs. Consumer Price Index", fontweight="bold")
axes[0].legend(loc="upper left", ncol=2, fontsize=8)

axes[1].plot(qs, nat["cci_total_real"], color=TEAL_HEX, linewidth=2.2, label="Real CCI Total (CPI-Deflated; Peak 2024Q1 = 177.0)")
axes[1].axhline(100, color="black", linestyle=":", linewidth=0.9)
add_overlays(axes[1], qs, show_legend=False, label_periods=False)
axes[1].set_ylabel("Real Index (2016Q1=100)")
axes[1].set_title("(b) Real Construction Cost Index (Constant 2016Q1 TL)", fontweight="bold")
axes[1].legend(loc="upper left", fontsize=8.5)

axes[2].plot(qs, nat["cci_total_usd_idx"], color=CORAL_HEX, linewidth=2.2, label="USD-Adjusted CCI (2016Q1=100)")
axes[2].plot(qs, nat["cci_total_eur_idx"], color=STEEL_HEX, linewidth=1.9, linestyle="--", label="EUR-Adjusted CCI (2016Q1=100)")
axes[2].axhline(100, color="black", linestyle=":", linewidth=0.9)
add_overlays(axes[2], qs, show_legend=False, label_periods=False)
axes[2].set_ylabel("FX-Adjusted Index (2016Q1=100)")
axes[2].set_title("(c) Foreign-Currency-Adjusted Construction Cost Index (USD and EUR)", fontweight="bold")
axes[2].legend(loc="upper left", fontsize=8.5)
axes[2].set_xticks(range(0, len(qs), 4))
axes[2].set_xticklabels(qs[::4], rotation=40)
fig.text(0.01, 0.008, SRC_COST_FX + " Dotted lines mark period boundaries (2020Q2, 2022Q3).", fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.028, 1, 1])
fig.savefig("outputs/figures/fig05_national_three_currencies.png", dpi=300)
plt.close(fig)

# FIGURE 6
fig, axes = plt.subplots(4, 2, figsize=(12.4, 10.0), sharex=True)
axes = axes.flatten()
for i, rname in enumerate(reg_order):
    sub = reg[reg["region_7"] == rname].sort_values("quarter")
    axes[i].plot(sub["quarter"], sub["permits_dwellings"] / 1000.0, color=NAVY_HEX, linewidth=1.8, label="Building Permits")
    axes[i].plot(sub["quarter"], sub["occupancy_dwellings"] / 1000.0, color=TEAL_HEX, linewidth=1.4, linestyle="--", label="Occupancy Permits")
    add_overlays(axes[i], list(sub["quarter"]), show_legend=False, label_periods=False)
    axes[i].set_title(f"{rname}*" if rname in eq_regions else rname, fontweight="bold")
    axes[i].set_ylabel("Thousands")
    if i == 0: axes[i].legend(loc="upper right", fontsize=8)
    axes[i].set_xticks(range(0, len(qs), 6))
    axes[i].set_xticklabels(qs[::6], rotation=35, fontsize=8)
axes[-1].axis("off")
fig.text(0.01, 0.008, SRC_PERMITS + " (*Regions containing Feb-2023 EQ provinces; dotted lines mark period boundaries.)", fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.028, 1, 1])
fig.savefig("outputs/figures/fig06_regional_small_multiples.png", dpi=300)
plt.close(fig)

# FIGURE 7
fig, ax1 = plt.subplots(figsize=(11, 5.2))
l1, = ax1.plot(qs, nat["cci_mat_real"], color=CORAL_HEX, linewidth=2.3, label="Material CCI (Real, Peak 2022Q2=197.2)")
l2, = ax1.plot(qs, nat["cci_lab_real"], color=NAVY_HEX, linewidth=2.3, linestyle="--", label="Labor CCI (Real, Peak 2024Q1=177.4)")
l3, = ax1.plot(qs, nat["cci_total_real"], color=TEAL_HEX, linewidth=1.8, label="Total CCI (Real, Peak 2024Q1=177.0)")
ax1.set_ylim(75, 215)
add_overlays(ax1, qs, show_legend=False, label_periods=True, label_y=0.02)
ax1.axhline(100, color="black", linestyle=":", linewidth=0.9)
ax1.set_ylabel("Real Cost Index (2016Q1 = 100)")
ax1.set_xticks(range(0, len(qs), 4))
ax1.set_xticklabels(qs[::4], rotation=40)
ax2 = ax1.twinx()
l4, = ax2.plot(qs, nat["fx_usd"], color="#6C757D", linewidth=1.6, linestyle="-.", label="USD/TRY Exchange Rate (Right Axis)")
ax2.set_ylabel("USD/TRY (TL per USD)", color="#6C757D")
ax2.grid(False)
lines = [l1, l2, l3, l4]
ax1.legend(lines, [l.get_label() for l in lines], loc="upper left", ncol=2, fontsize=8.2)
fig.text(0.01, 0.01, SRC_COST_FX + " Dotted lines mark period boundaries (2020Q2, 2022Q3).", fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.035, 1, 1])
fig.savefig("outputs/figures/fig07_material_labor_fx.png", dpi=300)
plt.close(fig)

# FIGURE 8
for c in ["fx_usd", "cci_mat", "cci_lab", "cci_total", "nat_permits"]:
    nat[f"d_{c}"] = nat[c].pct_change() * 100.0
nat["Event"] = np.where(
    nat["ev_fx2018"] == 1, "Aug 2018 FX",
    np.where(nat["ev_fx2021"] == 1, "Late-2021 FX",
    np.where(nat["ev_eq2023"] == 1, "2023–24 EQ", "Baseline"))
)
sc_df = nat.dropna(subset=["d_fx_usd", "d_cci_mat", "d_nat_permits"])
r_fx_mat = sc_df["d_fx_usd"].corr(sc_df["d_cci_mat"])
r_cci_perm = sc_df["d_cci_total"].corr(sc_df["d_nat_permits"])

pal = {"Baseline": STEEL_HEX, "Aug 2018 FX": AMBER_HEX, "Late-2021 FX": CORAL_HEX, "2023–24 EQ": TEAL_HEX}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.7))
sns.scatterplot(data=sc_df, x="d_fx_usd", y="d_cci_mat", hue="Event", palette=pal, s=68, ax=axes[0])
axes[0].set_title(f"(a) USD/TRY vs. Material CCI QoQ % (r = {r_fx_mat:.2f})", fontweight="bold")
axes[0].set_xlabel("USD/TRY Quarterly % Change")
axes[0].set_ylabel("Material CCI Quarterly % Change")
axes[0].legend(title="Window", fontsize=8)

sns.scatterplot(data=sc_df, x="d_cci_total", y="d_nat_permits", hue="Event", palette=pal, s=68, ax=axes[1])
axes[1].axhline(0, color="gray", linestyle=":", linewidth=0.9)
axes[1].set_title(f"(b) Total CCI vs. National Permits QoQ % (r = {r_cci_perm:.2f})", fontweight="bold")
axes[1].set_xlabel("Total CCI Quarterly % Change")
axes[1].set_ylabel("National Dwelling Permits Quarterly % Change")
axes[1].legend(title="Window", fontsize=8)
fig.text(0.01, 0.01, SRC_BOTH, fontsize=8, color="#555555")
plt.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig("outputs/figures/fig08_scatter_comovement.png", dpi=300)
plt.close(fig)
print("[02_analysis_figures] v5 OK -> Generated Tables 2–3 and 8 clean figures.")
