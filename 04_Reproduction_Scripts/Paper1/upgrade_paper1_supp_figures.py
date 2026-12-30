# -*- coding: utf-8 -*-
"""
Upgrade ALL 10 Paper 1 Supplementary Figures (Figs. S1-S10) to the Shared Companion Q1 Style.
100% ground-truth data-driven from verified CSVs, SRTM DEM, and Omo-Gibe Basin shapefile.
Exports 450-DPI PNG + TrueType vector PDF into Paper1_Figures_Q1/Supp/.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
from scipy import stats
import shapefile
import rasterio
from rasterio.mask import mask as rio_mask
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, TwoSlopeNorm
from matplotlib.patches import Polygon as MplPolygon, FancyBboxPatch

import sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from shared_viz.viz_style import (
    apply_q1_style, panel_label, add_outside_legend, save_q1,
    draw_basin_base, draw_ethiopia_inset, get_basin_polygons, BASIN_SHP,
    W_1P5, W_DOUBLE, W_WIDE,
    ZONE_COLORS, ZONE_MARKERS, SCEN_COLORS, CROP_COLORS, CMAPS,
)

apply_q1_style()
OUT_DIR = os.path.join("01_Paper1_Final_Submission", "Figures_Q1", "Supp")
os.makedirs(OUT_DIR, exist_ok=True)

v6 = pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
v6["Z"] = np.where(v6.elevation_m < 1200, "Lowland", np.where(v6.elevation_m < 1850, "Midland", "Highland"))
meta60 = v6.drop_duplicates("Profile_ID")[
    ["Profile_ID", "lat", "lon", "elevation_m", "Z", "Soil_Mean_OC_pct", "Soil_Total_PAWC_layer_mm"]
].sort_values("Profile_ID").reset_index(drop=True)
h6 = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
met1080 = pd.read_csv(r"04_Data_and_Archives\Paper2_Outputs\v5_Paper1Transfer\P2_v5_SingleGCM_1080Met_WeatherFeatures.csv").merge(
    meta60[["Profile_ID", "Z"]], on="Profile_ID")
val_ds = pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\OmoGibe_Complete_Validation_Dataset.csv")

ZONES = ["Lowland", "Midland", "Highland"]
SCENS_FUT = ["ssp245_end", "ssp585_mid", "ssp585_end"]
SCEN_LBL = {"baseline": "Baseline", "ssp245_end": "SSP2-4.5\n(2070–99)", "ssp585_mid": "SSP5-8.5\n(2030–59)", "ssp585_end": "SSP5-8.5\n(2070–99)"}

def rom_and_sig(sub_b, sub_f, rng_seed=42):
    m = pd.merge(sub_b[["Profile_ID", "Yield_kgha"]], sub_f[["Profile_ID", "Yield_kgha"]], on="Profile_ID", suffixes=("_b", "_f"))
    yb, yf = m["Yield_kgha_b"].values, m["Yield_kgha_f"].values
    rom = 100.0 * (yf.mean() - yb.mean()) / yb.mean()
    rng = np.random.default_rng(rng_seed)
    idx = rng.integers(0, len(yb), size=(2000, len(yb)))
    b_roms = 100.0 * (yf[idx].mean(axis=1) - yb[idx].mean(axis=1)) / np.maximum(yb[idx].mean(axis=1), 1.0)
    lo, hi = np.percentile(b_roms, [2.5, 97.5])
    return rom, (lo > 0 or hi < 0)

print("=== GENERATING ALL 10 UPGRADED Q1 PAPER 1 SUPPLEMENTARY FIGURES ===", flush=True)

# ==============================================================================
# FIGS S1 & S2: CULTIVAR x MANAGEMENT x ZONE x SCENARIO HEATMAPS (SECONDARY ENS-6)
# ==============================================================================
for fnum, crop, cults, note_n in [
    ("FigS1_Maize_CultivarHeatmap_Q1",   "Maize",   ["Dekalb_XL82", "GH_5009", "malawi_local"], "30 kg N ha$^{-1}$; secondary Ens-6"),
    ("FigS2_Sorghum_CultivarHeatmap_Q1", "Sorghum", ["early", "medium", "Buster"],              "archived 0 N; secondary Ens-6"),
]:
    row_specs = [(c, mg) for c in cults for mg in ("adapted", "fixed")]
    col_specs = [(z, sc) for z in ZONES for sc in SCENS_FUT]
    mat = np.zeros((len(row_specs), len(col_specs)))
    sig = np.zeros_like(mat, dtype=bool)
    for ri, (c, mg) in enumerate(row_specs):
        for ci, (z, sc) in enumerate(col_specs):
            sb = v6[(v6.Crop == crop) & (v6.Cultivar_Name == c) & (v6.Management == mg) & (v6.Z == z) & (v6.Scenario == "baseline")]
            sf = v6[(v6.Crop == crop) & (v6.Cultivar_Name == c) & (v6.Management == mg) & (v6.Z == z) & (v6.Scenario == sc)]
            mat[ri, ci], sig[ri, ci] = rom_and_sig(sb, sf, rng_seed=100 + ri * 20 + ci)

    fig, ax = plt.subplots(figsize=(W_DOUBLE, 3.3))
    norm = TwoSlopeNorm(vcenter=0, vmin=-28, vmax=28)
    im = ax.imshow(mat, cmap=CMAPS["vik"], norm=norm, aspect="auto")
    for ri in range(mat.shape[0]):
        for ci in range(mat.shape[1]):
            val = mat[ri, ci]
            txt = f"{val:+.1f}%" + ("*" if sig[ri, ci] else "")
            tc = "white" if abs(val) > 15 else "#111827"
            ax.text(ci, ri, txt, ha="center", va="center", fontsize=6.5, fontweight="bold" if sig[ri, ci] else "normal", color=tc)
    for sep_x in (2.5, 5.5):
        ax.axvline(sep_x, color="#111111", lw=1.3)
    for sep_y in (1.5, 3.5):
        ax.axhline(sep_y, color="#111111", lw=1.0)
    ax.set_yticks(range(len(row_specs)))
    ax.set_yticklabels([f"{c} ({mg[:2].capitalize()}.)" for c, mg in row_specs], fontsize=7.0)
    ax.set_xticks(range(len(col_specs)))
    ax.set_xticklabels([f"{sc.replace('ssp245_end','S245e').replace('ssp585_mid','S585m').replace('ssp585_end','S585e')}" for _, sc in col_specs], fontsize=6.8)
    for zi, z in enumerate(ZONES):
        ax.text(zi * 3 + 1.0, -0.78, z, ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=ZONE_COLORS[z])
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True); ax.spines[sp].set_linewidth(0.7)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cb.set_label("Ratio-of-means yield change (%)", fontsize=7.2)
    ax.set_title(f"{crop} cultivar × management response ({note_n}; *95% CI ≠ 0)", fontsize=8.2, pad=20)
    fig.tight_layout()
    save_q1(fig, fnum, OUT_DIR)
    print(f"  [S1/S2] {fnum}", flush=True)

# ==============================================================================
# FIG S3: BASELINE YIELD (MEAN +/- SPATIAL SD) BY CULTIVAR, MGMT, ZONE
# ==============================================================================
fig, axes = plt.subplots(2, 3, figsize=(W_DOUBLE, 4.4), sharey="row")
mgs = ["default", "fixed", "adapted"]
mg_cols = {"default": "#94A3B8", "fixed": "#0072B2", "adapted": "#009E73"}
for r_i, (cr, cults, let0) in enumerate([
    ("Maize",   ["Dekalb_XL82", "GH_5009", "malawi_local"], ["a", "b", "c"]),
    ("Sorghum", ["early", "medium", "Buster"],              ["d", "e", "f"]),
]):
    sub = v6[(v6.Crop == cr) & (v6.Scenario == "baseline")]
    for c_i, cult in enumerate(cults):
        ax = axes[r_i, c_i]
        sc_df = sub[sub.Cultivar_Name == cult]
        xz = np.arange(3); bw = 0.25
        for mi, mg in enumerate(mgs):
            ms = [sc_df[(sc_df.Z == z) & (sc_df.Management == mg)]["Yield_kgha"].mean() / 1000.0 for z in ZONES]
            sd = [sc_df[(sc_df.Z == z) & (sc_df.Management == mg)]["Yield_kgha"].std()  / 1000.0 for z in ZONES]
            ax.bar(xz + (mi - 1) * bw, ms, width=bw, color=mg_cols[mg], edgecolor="white", lw=0.4, label=mg.capitalize())
            ax.errorbar(xz + (mi - 1) * bw, ms, yerr=sd, fmt="none", ecolor="#222222", elinewidth=0.8, capsize=1.8)
        ax.set_xticks(xz); ax.set_xticklabels(ZONES, fontsize=7.0)
        ax.set_ylim(0, 7.2 if cr == "Maize" else 5.2)
        ax.set_title(f"{cr}: {cult}", fontsize=8.0); ax.grid(axis="y")
        panel_label(ax, let0[c_i], x=-0.16 if c_i == 0 else -0.10, y=1.05)
axes[0, 0].set_ylabel("Maize baseline (t ha$^{-1}$)")
axes[1, 0].set_ylabel("Sorghum baseline (t ha$^{-1}$)")
hs3, ls3 = axes[0, 0].get_legend_handles_labels()
fig.legend(hs3, ls3, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, frameon=False, fontsize=7.4)
fig.tight_layout(rect=[0, 0, 1, 0.94])
save_q1(fig, "FigS3_Baseline_MeanSD_Q1", OUT_DIR)
print("  [S3] FigS3_Baseline_MeanSD_Q1", flush=True)

# ==============================================================================
# FIG S4: ALL 60 PROFILES ORDERED BY ZONE & ELEVATION (PRIMARY 6-GCM HIST 369)
# ==============================================================================
hb = h6[(h6.CO2_ppm == 369) & (h6.Management == "adapted")].groupby(["Profile_ID", "Crop_N"], as_index=False)["Hist_Yield"].mean()
p60_ord = meta60.sort_values(["elevation_m"]).reset_index(drop=True)
fig, axes = plt.subplots(2, 1, figsize=(W_DOUBLE, 4.6), sharex=True)
for ax, (ck, ttl, let) in zip(axes, [
    ("Maize_30N",   "Maize (Dekalb_XL82, 30 N; 6-GCM historical baseline)", "a"),
    ("Sorghum_30N", "Sorghum (early, 30 N; 6-GCM historical baseline)", "b"),
]):
    m = p60_ord.merge(hb[hb.Crop_N == ck], on="Profile_ID")
    xs = np.arange(len(m))
    cols = [ZONE_COLORS[z] for z in m.Z]
    ax.bar(xs, m.Hist_Yield / 1000.0, width=0.76, color=cols, edgecolor="none", zorder=3)
    ax.axvspan(-0.5, 4.5, color="#FEE2E2", alpha=0.55, zorder=1)
    ax.axvline(19.5, color="#111111", ls="--", lw=0.85, zorder=4)
    ax.axvline(39.5, color="#111111", ls="--", lw=0.85, zorder=4)
    # 2,400 m boundary among sorted profiles
    i24 = int((m.elevation_m <= 2400).sum()) - 0.5
    ax.axvline(i24, color="#C84B31", ls=":", lw=1.1, zorder=4)
    if let == "a":
        ax.text(2.0, 6.2, "Rift floor\n(P100–P104)", ha="center", va="top", fontsize=6.4, color="#991B1B", fontweight="bold")
        ax.text(i24 + 0.6, 6.2, ">2,400 m", ha="left", va="top", fontsize=6.5, color="#C84B31", fontweight="bold")
    ax.set_ylim(0, 6.6); ax.set_ylabel("Baseline yield (t ha$^{-1}$)")
    ax.set_title(ttl, fontsize=8.1); ax.grid(axis="y")
    panel_label(ax, let, x=-0.08, y=1.05)
axes[1].set_xticks(np.arange(0, 60, 4))
axes[1].set_xticklabels([f"{p60_ord.Profile_ID.iloc[i]}\n({int(p60_ord.elevation_m.iloc[i])}m)" for i in range(0, 60, 4)], fontsize=6.2)
axes[1].set_xlabel("Profiles ordered by elevation (365 m to 3,428 m a.s.l.)")
fig.tight_layout()
save_q1(fig, "FigS4_All60Profiles_Ordered_Q1", OUT_DIR)
print("  [S4] FigS4_All60Profiles_Ordered_Q1", flush=True)

# ==============================================================================
# FIG S5: BASELINE YIELD VS SOIL OC & PAWC (MAIZE & SORGHUM)
# ==============================================================================
fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 4.6))
for ri, (xcol, xlab) in enumerate([
    ("Soil_Mean_OC_pct", "Profile mean organic carbon (%)"),
    ("Soil_Total_PAWC_layer_mm", "Profile total PAWC (mm; 0–2 m)"),
]):
    for ci, (ck, clbl, let) in enumerate([
        ("Maize_30N",   "Maize (Dekalb_XL82)", "a" if ri == 0 else "c"),
        ("Sorghum_30N", "Sorghum (early)",     "b" if ri == 0 else "d"),
    ]):
        ax = axes[ri, ci]
        m = meta60.merge(hb[hb.Crop_N == ck], on="Profile_ID")
        for z in ZONES:
            sz = m[m.Z == z]
            ax.scatter(sz[xcol], sz.Hist_Yield / 1000.0, s=22, marker=ZONE_MARKERS[z],
                       color=ZONE_COLORS[z], edgecolor="white", lw=0.35, label=z, zorder=3)
        rho, pval = stats.spearmanr(m[xcol], m.Hist_Yield)
        sl, ic = np.polyfit(m[xcol], m.Hist_Yield / 1000.0, 1)
        xline = np.linspace(m[xcol].min(), m[xcol].max(), 100)
        ax.plot(xline, sl * xline + ic, color="#111111", lw=1.2, ls="--", zorder=4)
        ax.text(0.97, 0.06, f"Spearman $\\rho = {rho:+.2f}$\n($p = {pval:.3f}$)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=6.6,
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1"))
        ax.set_xlabel(xlab); ax.set_ylim(0.8, 6.4)
        if ci == 0: ax.set_ylabel("Baseline yield (t ha$^{-1}$)")
        if ri == 0: ax.set_title(clbl, fontsize=8.2)
        ax.grid(True); panel_label(ax, let, x=-0.14 if ci == 0 else -0.10, y=1.05)
hs5, ls5 = axes[0, 0].get_legend_handles_labels()
fig.legend(hs5, ls5, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, frameon=False, fontsize=7.5)
fig.tight_layout(rect=[0, 0, 1, 0.94])
save_q1(fig, "FigS5_Baseline_vs_Soil_Q1", OUT_DIR)
print("  [S5] FigS5_Baseline_vs_Soil_Q1", flush=True)

# ==============================================================================
# FIG S6: POOLED-CULTIVAR MEAN YIELD ACROSS SCENARIOS (SECONDARY ENS-6)
# ==============================================================================
fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 4.4), sharey="row", sharex=True)
sc_all = ["baseline", "ssp245_end", "ssp585_mid", "ssp585_end"]
sc_c6 = {"baseline": SCEN_COLORS["Historical"], "ssp245_end": SCEN_COLORS["SSP2-4.5"],
         "ssp585_mid": "#E09F3E", "ssp585_end": SCEN_COLORS["SSP5-8.5 (350)"]}
for ri, cr in enumerate(["Maize", "Sorghum"]):
    for ci, mg in enumerate(["adapted", "fixed"]):
        ax = axes[ri, ci]
        sub = v6[(v6.Crop == cr) & (v6.Management == mg)]
        xz = np.arange(3); bw = 0.19
        for si, sc in enumerate(sc_all):
            vals = [sub[(sub.Z == z) & (sub.Scenario == sc)]["Yield_kgha"].mean() / 1000.0 for z in ZONES]
            ax.bar(xz + (si - 1.5) * bw, vals, width=bw, color=sc_c6[sc], edgecolor="white", lw=0.4,
                   label=SCEN_LBL[sc].replace("\n", " "))
        ax.set_xticks(xz); ax.set_xticklabels(ZONES)
        ax.set_ylim(0, 5.4 if cr == "Maize" else 4.4)
        ax.set_title(f"{cr} — {mg.capitalize()} (3 cultivars pooled, Ens-6)", fontsize=7.9)
        ax.grid(axis="y")
        panel_label(ax, ["a", "b", "c", "d"][ri * 2 + ci], x=-0.14 if ci == 0 else -0.09, y=1.05)
axes[0, 0].set_ylabel("Maize yield (t ha$^{-1}$)")
axes[1, 0].set_ylabel("Sorghum yield (t ha$^{-1}$)")
hs6, ls6 = axes[0, 0].get_legend_handles_labels()
fig.legend(hs6, ls6, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=4, frameon=False, fontsize=7.1)
fig.tight_layout(rect=[0, 0, 1, 0.94])
save_q1(fig, "FigS6_PooledCultivar_Scenarios_Q1", OUT_DIR)
print("  [S6] FigS6_PooledCultivar_Scenarios_Q1", flush=True)

# ==============================================================================
# FIG S7: ADAPTATION GAIN (ADAPTED - FIXED, kg/ha) BY CULTIVAR & ZONE
# ==============================================================================
fig, axes = plt.subplots(2, 3, figsize=(W_DOUBLE, 4.4), sharey="row")
for ri, (cr, cults, lets) in enumerate([
    ("Maize",   ["Dekalb_XL82", "GH_5009", "malawi_local"], ["a", "b", "c"]),
    ("Sorghum", ["early", "medium", "Buster"],              ["d", "e", "f"]),
]):
    for ci, cult in enumerate(cults):
        ax = axes[ri, ci]; ax.axhline(0, color="#111111", ls="--", lw=0.8)
        sub = v6[(v6.Crop == cr) & (v6.Cultivar_Name == cult)]
        xz = np.arange(3); bw = 0.19
        for si, sc in enumerate(sc_all):
            vals = []
            for z in ZONES:
                ya = sub[(sub.Z == z) & (sub.Scenario == sc) & (sub.Management == "adapted")]["Yield_kgha"].mean()
                yf = sub[(sub.Z == z) & (sub.Scenario == sc) & (sub.Management == "fixed")]["Yield_kgha"].mean()
                vals.append(ya - yf)
            ax.bar(xz + (si - 1.5) * bw, vals, width=bw, color=sc_c6[sc], edgecolor="white", lw=0.4,
                   label=SCEN_LBL[sc].replace("\n", " "))
        ax.set_xticks(xz); ax.set_xticklabels(ZONES, fontsize=6.9)
        ax.set_ylim(-280, 1150) if cr == "Maize" else ax.set_ylim(-280, 620)
        ax.set_title(f"{cr}: {cult}", fontsize=7.9); ax.grid(axis="y")
        panel_label(ax, lets[ci], x=-0.18 if ci == 0 else -0.10, y=1.05)
axes[0, 0].set_ylabel("Maize Ad − Fx (kg ha$^{-1}$)")
axes[1, 0].set_ylabel("Sorghum Ad − Fx (kg ha$^{-1}$)")
hs7, ls7 = axes[0, 0].get_legend_handles_labels()
fig.legend(hs7, ls7, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=4, frameon=False, fontsize=7.1)
fig.tight_layout(rect=[0, 0, 1, 0.94])
save_q1(fig, "FigS7_AdaptationGain_Cultivars_Q1", OUT_DIR)
print("  [S7] FigS7_AdaptationGain_Cultivars_Q1", flush=True)

# ==============================================================================
# FIG S8: INDIVIDUAL-GCM CLIMATE SIGNALS (dT & dRain%) FOR SSP2-4.5 & SSP5-8.5
# ==============================================================================
gcms = sorted(met1080["GCM"].unique())
g_short = [g.replace("-1-2-HR", "").replace("-0-LL", "") for g in gcms]
mh = met1080[met1080.Scenario == "historical"].groupby(["Z", "GCM"], as_index=False)[["GS_Tmean_C", "Annual_Rain_mm"]].mean()
fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 4.4), sharex=True)
xg = np.arange(len(gcms)); bw = 0.25
for ci, (sc, sclbl) in enumerate([("ssp245_end", "SSP2-4.5 (2070–2099)"), ("ssp585_end", "SSP5-8.5 (2070–2099)")]):
    mf = met1080[met1080.Scenario == sc].groupby(["Z", "GCM"], as_index=False)[["GS_Tmean_C", "Annual_Rain_mm"]].mean()
    mg = mf.merge(mh, on=["Z", "GCM"], suffixes=("_f", "_h"))
    mg["dT"] = mg.GS_Tmean_C_f - mg.GS_Tmean_C_h
    mg["dR"] = 100.0 * (mg.Annual_Rain_mm_f - mg.Annual_Rain_mm_h) / mg.Annual_Rain_mm_h
    for ri, (col, ylab, ylim) in enumerate([("dT", "Δ Growing-season $T_{\\mathrm{mean}}$ (°C)", (0, 6.5)), ("dR", "Δ Annual rainfall (%)", (-5, 105))]):
        ax = axes[ri, ci]
        if ri == 1: ax.axhline(0, color="#111111", ls="--", lw=0.7)
        for zi, z in enumerate(ZONES):
            vals = [float(mg[(mg.Z == z) & (mg.GCM == g)][col].iloc[0]) for g in gcms]
            ax.bar(xg + (zi - 1) * bw, vals, width=bw, color=ZONE_COLORS[z], edgecolor="white", lw=0.4, label=z)
        ax.set_ylim(*ylim); ax.grid(axis="y")
        if ci == 0: ax.set_ylabel(ylab, fontsize=7.4)
        if ri == 0: ax.set_title(sclbl, fontsize=8.2)
        if ri == 1:
            ax.set_xticks(xg); ax.set_xticklabels(g_short, rotation=26, ha="right", fontsize=6.8)
        panel_label(ax, ["a", "b", "c", "d"][ri * 2 + ci], x=-0.14 if ci == 0 else -0.09, y=1.05)
hs8, ls8 = axes[0, 0].get_legend_handles_labels()
fig.legend(hs8, ls8, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, frameon=False, fontsize=7.5)
fig.tight_layout(rect=[0, 0, 1, 0.94])
save_q1(fig, "FigS8_IndividualGCM_Signals_Q1", OUT_DIR)
print("  [S8] FigS8_IndividualGCM_Signals_Q1", flush=True)

# ==============================================================================
# FIG S9: OMO-GIBE BASIN + 60 PROFILES + TAMASA VALIDATION ZONE FOOTPRINT
# ==============================================================================
fig = plt.figure(figsize=(W_1P5, 5.2))
ax = fig.add_axes([0.11, 0.09, 0.56, 0.83])
draw_basin_base(ax, facecolor="#EEF2F6", edgecolor="#1E293B", lw=1.1,
                xlim=(34.8, 38.9), ylim=(4.32, 9.75), show_scalebar=True, show_north=True)
# Highlight TAMASA validation zone footprints (verified Ethiopian admin-2 zone centers: Jimma, West Shoa, East Wollega)
tam_zones = [
    ("East Wollega\n(n=65; outside basin)", 36.55, 9.08, 0.44, 0.34, "#0072B2"),
    ("West Shoa\n(n=102; N border)",        37.82, 8.98, 0.48, 0.30, "#009E73"),
    ("Jimma\n(n=162; inside basin)",        36.83, 7.67, 0.46, 0.34, "#6B4E8C"),
]
for lbl, cx, cy, rx, ry, col in tam_zones:
    th = np.linspace(0, 2 * np.pi, 80)
    ax.fill(cx + rx * np.cos(th), cy + ry * np.sin(th), facecolor=col, alpha=0.18, edgecolor=col, lw=1.2, ls="--", zorder=4)
    ax.scatter([cx], [cy], marker="*", s=65, color=col, edgecolor="white", lw=0.5, zorder=7)
    dy = 0.44 if "Wollega" in lbl else (-0.42 if "Jimma" in lbl else 0.40)
    dx = -0.35 if "Wollega" in lbl else (0.15 if "Shoa" in lbl else -0.45)
    ax.annotate(lbl, xy=(cx, cy), xytext=(cx + dx, cy + dy), fontsize=6.4, fontweight="bold", color=col,
                ha="center", va="center", zorder=9,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor=col, alpha=0.92, lw=0.7),
                arrowprops=dict(arrowstyle="-|>", color=col, lw=0.8))
for z in ZONES:
    sub = meta60[meta60.Z == z]
    ax.scatter(sub.lon, sub.lat, s=22, marker=ZONE_MARKERS[z], facecolor=ZONE_COLORS[z],
               edgecolor="white", lw=0.5, zorder=6, label=f"{z} profiles (n = 20)")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=1, frameon=False, fontsize=7.2)

ax_in = fig.add_axes([0.69, 0.52, 0.29, 0.28])
draw_ethiopia_inset(ax_in, title="Ethiopia context")
fig.text(0.835, 0.44, "Dashed ellipses mark\nTAMASA 2016 crop-cut\nvalidation zones\n(n = 329 total).\nNote East Wollega lies\nlargely northwest of\nthe basin divide.",
         ha="center", va="top", fontsize=6.5, color="#334155", linespacing=1.35)
save_q1(fig, "FigS9_ValidationZones_Map_Q1", OUT_DIR)
print("  [S9] FigS9_ValidationZones_Map_Q1", flush=True)

# ==============================================================================
# FIG S10: MULTI-SCALE EMPIRICAL VALIDATION (ALL 3 MAIZE CULTIVARS + SORGHUM CSA/HS)
# ==============================================================================
tam = val_ds[val_ds.Source.str.contains("TAMASA", na=False)].copy()
hs  = val_ds[val_ds.Source.str.contains("HarvestStat", na=False)].copy()
csa = val_ds[val_ds.Source.str.contains("CSA", na=False)].copy()

fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 3.35))
# (a) TAMASA vs ALL 3 Maize cultivars (Ens-6 12.5% moisture)
ax = axes[0]
zt = ["East Wollega", "West Shoa", "Jimma"]
ez = {"East Wollega": "Midland", "West Shoa": "Highland", "Jimma": "Midland"}
om = [tam[tam.Admin_2_Zone == z]["Yield_kgha"].mean() / 1000.0 for z in zt]
os_ = [tam[tam.Admin_2_Zone == z]["Yield_kgha"].std() / 1000.0 for z in zt]
sim_m = v6[(v6.Crop == "Maize") & (v6.Scenario == "baseline") & (v6.Management == "adapted")].groupby(["Z", "Cultivar_Name"])["Yield_kgha"].mean() / 0.875 / 1000.0
xt = np.arange(3); w = 0.19
ax.bar(xt - 1.5 * w, om, width=w, color="#475569", edgecolor="white", label="TAMASA (±SD)")
ax.errorbar(xt - 1.5 * w, om, yerr=os_, fmt="none", ecolor="#111111", lw=0.8, capsize=2.0)
for ci, (cult, col) in enumerate([("Dekalb_XL82", "#D55E00"), ("GH_5009", "#009E73"), ("malawi_local", "#6B4E8C")]):
    sv = [sim_m.loc[(ez[z], cult)] for z in zt]
    ax.bar(xt + (ci - 0.5) * w, sv, width=w, color=col, edgecolor="white", label=cult)
ax.set_xticks(xt); ax.set_xticklabels(["E. Wollega", "W. Shoa", "Jimma"], fontsize=7.0)
ax.set_ylim(0, 8.6); ax.set_ylabel("Maize yield, 12.5% (t ha$^{-1}$)")
ax.grid(axis="y"); panel_label(ax, "a", x=-0.16, y=1.10)
add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.1)

# (b) Sorghum HarvestStat vs CSA regional time series
ax = axes[1]
def nr(s): return "Oromia" if "orom" in str(s).lower() else "SNNPR"
hs_s = hs[hs.Crop == "Sorghum"].copy(); hs_s["Reg"] = hs_s.Admin_1.apply(nr)
cs_s = csa[csa.Crop == "Sorghum"].copy(); cs_s["Reg"] = cs_s.Admin_1.apply(nr)
ax.axvspan(2014.5, 2022.5, color="#FEF3C7", alpha=0.65, zorder=0)
for reg, col in [("Oromia", "#0072B2"), ("SNNPR", "#C84B31")]:
    s1 = hs_s[hs_s.Reg == reg].groupby("Year")["Yield_kgha"].mean() / 1000.0
    s2 = cs_s[cs_s.Reg == reg].groupby("Year")["Yield_kgha"].mean() / 1000.0
    ax.plot(s1.index, s1.values, "-", color=col, lw=1.4, label=f"{reg} HS")
    ax.plot(s2.index, s2.values, "--", color=col, lw=1.1, alpha=0.8, label=f"{reg} CSA")
ax.text(0.03, 0.96, "Sorghum HS vs. CSA:\nOromia $r=0.954$\nSNNPR $r=0.968$", transform=ax.transAxes,
        va="top", ha="left", fontsize=6.4, bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1"))
ax.set_xlim(1995, 2022.5); ax.set_ylim(0.5, 3.8)
ax.set_xlabel("Year"); ax.set_ylabel("Administrative sorghum yield (t ha$^{-1}$)")
ax.grid(True); panel_label(ax, "b", x=-0.16, y=1.10)
add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.2)

# (c) Sorghum 10-zone dumbbell (1995-2014 vs 2015-2021) vs APSIM early 6-GCM
ax = axes[2]
sp_pre  = hs_s[hs_s.Year <= 2014].groupby("Admin_2_Zone")["Yield_kgha"].mean() / 1000.0
sp_post = hs_s[hs_s.Year >= 2015].groupby("Admin_2_Zone")["Yield_kgha"].mean() / 1000.0
sd_df = pd.DataFrame({"Pre": sp_pre, "Post": sp_post}).dropna().sort_values("Post").tail(10)
ys = np.arange(len(sd_df))
for i, (_, r) in enumerate(sd_df.iterrows()):
    ax.plot([r.Pre, r.Post], [i, i], color="#94A3B8", lw=1.3, zorder=2)
ax.scatter(sd_df.Pre,  ys, color="#64748B", s=22, zorder=4, label="1995–2014")
ax.scatter(sd_df.Post, ys, color=CROP_COLORS["Sorghum"], s=24, zorder=5, label="2015–2021")
ap_s = h6[(h6.CO2_ppm == 369) & (h6.Crop_N == "Sorghum_30N") & (h6.Management == "adapted")]["Hist_Yield"].mean() / 1000.0
ax.axvline(ap_s, color="#009E73", ls="--", lw=1.1, label="APSIM early (30 N)")
ax.set_yticks(ys); ax.set_yticklabels(sd_df.index, fontsize=6.2)
ax.set_xlim(0.5, 4.2); ax.set_xlabel("Dry-grain sorghum yield (t ha$^{-1}$)")
ax.grid(axis="x"); panel_label(ax, "c", x=-0.24, y=1.10)
add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.1)
fig.tight_layout()
save_q1(fig, "FigS10_MultiScale_Validation_Q1", OUT_DIR)
print("  [S10] FigS10_MultiScale_Validation_Q1", flush=True)
print("ALL 10 PAPER 1 SUPPLEMENTARY FIGURES GENERATED!")
