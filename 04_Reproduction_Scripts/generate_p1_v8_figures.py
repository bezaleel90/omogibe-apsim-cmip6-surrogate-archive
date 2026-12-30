# -*- coding: utf-8 -*-
"""
Generate Upgraded Publication-Grade Figures (300 DPI) & Table 15 Primary 6-GCM Sub-Stratum Summary for Paper 1 v8:
  1. Fig2_Workflow_v8_300dpi.png  (16,074 unique 30-yr runs = 482,220 site-years; CHIRPS + CHIRTS >35 C + closed N balance)
  2. Fig12_Primary6GCM_VarianceDecomp_v8_300dpi.png (Primary 6-GCM Exact-df Nested Variance Decomposition incl. GCM [5 df]!)
  3. P1_Diagnostics_v8/P1_v8_Primary6GCM_LowlandSubstrata_Table15.csv (Primary 6-GCM Lowland All-20 vs 15 Upper-Low vs 5 Rift-Floor)
"""
import os
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial"],
    "font.size": 9.1,
    "axes.edgecolor": "#262626",
    "axes.linewidth": 0.85,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": "#E2E6EA",
    "grid.linewidth": 0.65,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "pdf.fonttype": 42,
})

# ==============================================================================
# 1. COMPUTE EXACT PRIMARY 6-GCM LOWLAND SUB-STRATUM SUMMARY (TABLE 15 UPGRADE)
# ==============================================================================
h6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
f350 = pd.read_csv(r"P1_T5_Sorghum30N_v3\P1_T5_6GCM_Full30Yr_4320runs_v3.csv")
f350 = f350[f350.Crop_N.isin(["Maize_30N", "Sorghum_30N"])].copy()

low_all = [f"P{i}" for i in range(100, 120)]
low_up  = [f"P{i}" for i in range(105, 120)]
low_rf  = [f"P{i}" for i in range(100, 105)]

rng = np.random.default_rng(42)
t15_rows = []
for bas, co2_h, fdf in [("TransientCO2", 369, fco2), ("Const350ppm", 350, f350)]:
    for cn in ["Maize_30N", "Sorghum_30N"]:
        for sc in ["ssp245_end", "ssp585_end"]:
            for mg in ["adapted", "fixed"]:
                if cn == "Sorghum_30N" and mg == "fixed" and bas == "Const350ppm":
                    continue
                sh = h6[(h6.CO2_ppm==co2_h)&(h6.Crop_N==cn)&(h6.Management==mg)&(h6.Profile_ID.isin(low_all))]
                sf = fdf[(fdf.Scenario==sc)&(fdf.Crop_N==cn)&(fdf.Management==mg)&(fdf.Profile_ID.isin(low_all))]
                m_df = sh.merge(sf[["Profile_ID","GCM","Mean_Yield"]], on=["Profile_ID","GCM"])
                res = dict(Basis=bas, Crop_N=cn, Scenario=sc, Management=mg)
                for tag, pids in [("All20", low_all), ("Upper15", low_up), ("Rift5", low_rf)]:
                    sub = m_df[m_df.Profile_ID.isin(pids)]
                    # Model-by-model 6-GCM ROM (%)
                    g_grp = sub.groupby("GCM")[["Hist_Yield","Mean_Yield"]].mean()
                    g_roms = 100.0 * (g_grp["Mean_Yield"] - g_grp["Hist_Yield"]) / g_grp["Hist_Yield"]
                    res[f"{tag}_Base_kgha"] = round(float(g_grp["Hist_Yield"].mean()), 0)
                    res[f"{tag}_Fut_kgha"]  = round(float(g_grp["Mean_Yield"].mean()), 0)
                    res[f"{tag}_Mean_pct"]  = round(float(g_roms.mean()), 1)
                    res[f"{tag}_GCM_Range"] = f"[{g_roms.min():+.1f}, {g_roms.max():+.1f}]"
                    res[f"{tag}_Pos_GCMs"]  = f"{int((g_roms > 0).sum())}/6"
                    # Paired profile-cluster bootstrap CI (conditional on 6-GCM set)
                    p_tab = sub.pivot_table(index="Profile_ID", columns="GCM", values=["Hist_Yield","Mean_Yield"])
                    H_mat = p_tab["Hist_Yield"].values  # (n_prof, 6)
                    F_mat = p_tab["Mean_Yield"].values
                    n_p = len(pids)
                    idx_b = rng.integers(0, n_p, size=(2000, n_p))
                    Hb = H_mat[idx_b].mean(axis=1)  # (2000, 6)
                    Fb = F_mat[idx_b].mean(axis=1)
                    rom_b = (100.0 * (Fb - Hb) / Hb).mean(axis=1)
                    lo_b, hi_b = np.percentile(rom_b, [2.5, 97.5])
                    res[f"{tag}_BootCI"] = f"[{lo_b:+.1f}, {hi_b:+.1f}]"
                t15_rows.append(res)

df_t15 = pd.DataFrame(t15_rows)
df_t15.to_csv(r"P1_Diagnostics_v8\P1_v8_Primary6GCM_LowlandSubstrata_Table15.csv", index=False)
print("=== TABLE 15: PRIMARY 6-GCM LOWLAND SUB-STRATA (TRANSIENT CO2 & 350 ppm) ===")
print(df_t15[["Basis","Crop_N","Scenario","Management","All20_Mean_pct","Upper15_Mean_pct","Upper15_GCM_Range","Rift5_Mean_pct","Rift5_GCM_Range","Upper15_Base_kgha","Rift5_Base_kgha"]].to_string(index=False))

# Also summarize Sowing-Rule Threshold Sensitivity ROM % (Hist369 -> SSP585_936)
thr = pd.read_csv(r"P1_Diagnostics_v8\P1_v8_SowingRule_ThresholdSensitivity_72runs.csv")
sub9 = sorted(thr.Profile_ID.unique())
print("\n=== SOWING-RULE THRESHOLD ROM % (HIST 369 -> SSP5-8.5 936 ON MRI-ESM2-0) ===")
for cr, cn in [("Maize","Maize_30N"), ("Sorghum","Sorghum_30N")]:
    for zn in ["Lowland", "Midland", "Highland"]:
        sh_a = h6[(h6.GCM=="MRI-ESM2-0")&(h6.CO2_ppm==369)&(h6.Crop_N==cn)&(h6.Management=="adapted")&(h6.Profile_ID.isin(sub9))&(h6.Zone==zn)].Hist_Yield.mean()
        sf_a = fco2[(fco2.GCM=="MRI-ESM2-0")&(fco2.Scenario=="ssp585_end")&(fco2.Crop_N==cn)&(fco2.Management=="adapted")&(fco2.Profile_ID.isin(sub9))&(fco2.Zone==zn)].Mean_Yield.mean()
        sh_x = h6[(h6.GCM=="MRI-ESM2-0")&(h6.CO2_ppm==369)&(h6.Crop_N==cn)&(h6.Management=="fixed")&(h6.Profile_ID.isin(sub9))&(h6.Zone==zn)].Hist_Yield.mean()
        sf_x = fco2[(fco2.GCM=="MRI-ESM2-0")&(fco2.Scenario=="ssp585_end")&(fco2.Crop_N==cn)&(fco2.Management=="fixed")&(fco2.Profile_ID.isin(sub9))&(fco2.Zone==zn)].Mean_Yield.mean()
        ph = thr[(thr.Crop==cr)&(thr.Zone==zn)&(thr.Rule=="Permissive_15mm_20ESW")&(thr.Period=="Hist369")].Mean_Yield.mean()
        pf = thr[(thr.Crop==cr)&(thr.Zone==zn)&(thr.Rule=="Permissive_15mm_20ESW")&(thr.Period=="SSP585_936")].Mean_Yield.mean()
        ch = thr[(thr.Crop==cr)&(thr.Zone==zn)&(thr.Rule=="Conservative_35mm_45ESW")&(thr.Period=="Hist369")].Mean_Yield.mean()
        cf = thr[(thr.Crop==cr)&(thr.Zone==zn)&(thr.Rule=="Conservative_35mm_45ESW")&(thr.Period=="SSP585_936")].Mean_Yield.mean()
        print(f"  {cr:7s} {zn:8s}: Fixed ROM={100*(sf_x-sh_x)/sh_x:+.1f}% | 15/20 ROM={100*(pf-ph)/ph:+.1f}% | 25/30 ROM={100*(sf_a-sh_a)/sh_a:+.1f}% | 35/45 ROM={100*(cf-ch)/ch:+.1f}%")

# ==============================================================================
# 2. FIGURE 2 (v8): Clean Workflow (16,074 Unique Runs = 482,220 Site-Years)
# ==============================================================================
fig, ax = plt.subplots(figsize=(10.5, 3.98), dpi=300)
ax.set_xlim(0, 10.6); ax.set_ylim(0, 4.20); ax.axis("off")

def draw_box(x, y, w, h, title, body, fc, ec):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12",
                         facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h - 0.20, title, ha="center", va="top",
            fontsize=9.0, fontweight="bold", color="#1A2634", zorder=3)
    ax.text(x + w/2, y + h - 0.50, body, ha="center", va="top",
            fontsize=7.60, color="#26323F", linespacing=1.34, zorder=3)

draw_box(0.18, 2.30, 3.04, 1.64, "Inputs",
         "CHIRPS v2.0, CHIRTS, ERA5-Land\nNEX-GDDP-CMIP6 (6 GCMs, hist+fut)\nSoilGrids v2.0 (2 m), SRTM,\nMapSPAM 2020 V2R0 (IFPRI, 2024)",
         fc="#EDF3F8", ec="#2B6A94")

draw_box(3.78, 2.30, 3.04, 1.64, "Experimental design",
         "60 profiles, 3 elevation zones\nModel-by-model hist vs. future\nLead: transient SSP CO₂ (369→575/936)\n+ 350 ppm & 9-prof N/SOM/trigger tests",
         fc="#EDF6F4", ec="#4A9386")

draw_box(7.38, 2.30, 3.04, 1.64, "APSIM NextGen (16,074 runs)",
         "2,880 6-GCM historical (1985–2014)\n+ 7,440 6-GCM future (SSP CO₂ & 350)\n+ 4,800 secondary Ens-6 runs\n+ 954 9-profile sensitivity runs",
         fc="#FBF0ED", ec="#B5432E")

draw_box(0.18, 0.20, 3.04, 1.62, "Quality & ledger control",
         "100% 30-yr Gregorian (482,220 yr)\n0 Tmax < Tmin (1,080 GCM + 240 Ens)\nCHIRPS wet-day & CHIRTS >35 °C check\nPer-GCM×zone EQM & closed N balance",
         fc="#F4F0F8", ec="#7B5EA7")

draw_box(3.78, 0.20, 3.04, 1.62, "Three-tier paired metrics",
         "Model-by-model ROM (%) & ΔY\nDirect Ad/Fx future ratio & DiD\nViability cutoffs (2.2/2.4/2.6 km)\nMapSPAM area-weighted basin",
         fc="#FBF6EB", ec="#DDA032")

draw_box(7.38, 0.20, 3.04, 1.62, "Uncertainty & evaluation",
         "Inter-GCM spread [min, max]\nPaired spatial boot CI & BH-FDR\nTAMASA (n=329), CSA & HarvestStat",
         fc="#EDF2F6", ec="#234E70")

akw = dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color="#26323F", lw=1.35)
ax.annotate("", xy=(3.70, 3.12), xytext=(3.30, 3.12), arrowprops=akw)
ax.annotate("", xy=(7.30, 3.12), xytext=(6.90, 3.12), arrowprops=akw)
ax.annotate("", xy=(8.90, 1.88), xytext=(8.90, 2.22), arrowprops=akw)
ax.text(9.05, 2.05, "archive", ha="left", va="center", fontsize=8.2, style="italic", color="#26323F")
ax.annotate("", xy=(6.90, 1.01), xytext=(7.30, 1.01), arrowprops=akw)
ax.annotate("", xy=(3.30, 1.01), xytext=(3.70, 1.01), arrowprops=akw)

fig.savefig("Fig2_Workflow_v8_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.08)
fig.savefig("Fig2_Workflow_v8_300dpi.pdf", bbox_inches="tight", pad_inches=0.08)
plt.close(fig)

# ==============================================================================
# 3. FIGURE 12 (v8): PRIMARY 6-GCM EXACT-df NESTED VARIANCE DECOMPOSITION
#    Includes GCM (5 df) [28.3% Maize ΔY, 13.9% Sorghum ΔY] & Zone [8.0% Maize, 33.8% Sorghum ΔY]!
# ==============================================================================
vd = pd.read_csv(r"P1_Diagnostics_v8\P1_v8_Primary6GCM_VarianceDecomp_Table16.csv")

# Group small 2-way interactions cleanly or show top sources + pooled 2-way interactions so plot is crisp & readable
# Let's show the exact 9 meaningful rows matching Table 16:
#   Profile within Zone (57 df)
#   Zone (elevation band, 2 df)
#   GCM (climate model, 5 df)
#   Climate horizon / SSP (2 / 1 df)
#   Management (sowing, 1 df)
#   GCM × Climate (10 / 5 df)
#   Zone × Climate (4 / 2 df)
#   Zone × GCM (10 / 10 df)
#   Zone × Management + Mgmt × GCM (pooled minor mgmt interactions, or keep separate!)
# Actually keeping all 11 non-zero terms (excluding Management x Climate which is 0.0-0.1%) or all 12 exact rows from Table 16 is 100% transparent!
order_src = [
    ("Profile within Zone",                         "Profile within Zone (57 df)"),
    ("Zone (elevation band)",                       "Elevation Zone (2 df)"),
    ("GCM (climate model)",                         "GCM climate model (5 df)"),
    ("Climate horizon / SSP",                       "Climate horizon / SSP (2 / 1 df)"),
    ("GCM × Climate",                               "GCM × Climate (10 / 5 df)"),
    ("Zone × Climate",                              "Zone × Climate (4 / 2 df)"),
    ("Zone × GCM",                                  "Zone × GCM (10 df)"),
    ("Zone × Management",                           "Zone × Management (2 df)"),
    ("Management × GCM",                            "Management × GCM (5 df)"),
    ("Management (sowing)",                         "Sowing management (1 df)"),
    ("Residual (higher-order profile × GCM × mgmt)","Unexplained higher-order residual"),
][::-1]

C_MAIZE = "#234E70"
C_SORGH = "#C25938"

fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.15), sharey=True, gridspec_kw={"wspace": 0.10})
y = np.arange(len(order_src))
bh = 0.36

for ax, col_key, lt, ttl, xlim_max in [
    (axes[0], "Abs_Share_pct",    "a", "Absolute yield (N = 2,160 runs/crop, 6-GCM + SSP CO₂)", 70),
    (axes[1], "DeltaY_Share_pct", "b", "Climate-change delta ΔY (N = 1,440 runs/crop, 6-GCM + SSP CO₂)", 46),
]:
    mz_sub = vd[vd.Crop=="Maize"].set_index("Source")[col_key].to_dict()
    sg_sub = vd[vd.Crop=="Sorghum"].set_index("Source")[col_key].to_dict()
    mz_vals = [float(mz_sub.get(k, 0.0)) for k, _ in order_src]
    sg_vals = [float(sg_sub.get(k, 0.0)) for k, _ in order_src]
    b1 = ax.barh(y + bh/2, mz_vals, height=bh, color=C_MAIZE, edgecolor="white", lw=0.5, label="Maize (Dekalb_XL82, 30 kg N ha⁻¹)", zorder=3)
    b2 = ax.barh(y - bh/2, sg_vals, height=bh, color=C_SORGH, edgecolor="white", lw=0.5, label="Matched-N Sorghum (early, 30 kg N ha⁻¹)", zorder=3)
    for bar, v in zip(b1, mz_vals):
        if v >= 0.7:
            ax.text(v + 0.6, bar.get_y() + bar.get_height()/2, f"{v:.1f}%", va="center", ha="left", fontsize=7.6, color="#1A3650", fontweight=("bold" if v >= 8.0 else "normal"))
    for bar, v in zip(b2, sg_vals):
        if v >= 0.7:
            ax.text(v + 0.6, bar.get_y() + bar.get_height()/2, f"{v:.1f}%", va="center", ha="left", fontsize=7.6, color="#8E3B22", fontweight=("bold" if v >= 8.0 else "normal"))
    ax.set_yticks(y)
    ax.set_yticklabels([lbl for _, lbl in order_src], fontsize=8.6)
    ax.set_xlim(0, xlim_max)
    ax.set_xlabel("Share of total Type III sum of squares (%)")
    ax.grid(axis="x", zorder=0); ax.set_axisbelow(True)
    ax.set_title(ttl, loc="center", pad=10, fontsize=9.6, color="#1A1A1A")
    ax.text(-0.06, 1.04, lt, transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="bottom", ha="left", color="#111111")

h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=2, bbox_to_anchor=(0.55, -0.08), fontsize=8.8, columnspacing=2.2)
fig.savefig("Fig12_Primary6GCM_VarianceDecomp_v8_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig12_Primary6GCM_VarianceDecomp_v8_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

print("SAVED Fig2_Workflow_v8_300dpi.png AND Fig12_Primary6GCM_VarianceDecomp_v8_300dpi.png!")

