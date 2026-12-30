# -*- coding: utf-8 -*-
"""
Upgrade ALL 13 Paper 1 Main Figures to the Shared Companion Q1 Design System
(Nature Food / Agricultural Systems / Agricultural Water Management house style).
100% ground-truth data-driven from verified CSVs, SRTM DEM, and Omo-Gibe Basin shapefile.
Exports 450-DPI PNG + TrueType vector PDF into Paper1_Figures_Q1/.
"""
import os, re, warnings
warnings.filterwarnings("ignore")
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import rasterio
from rasterio.mask import mask as rio_mask
from scipy.interpolate import RBFInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, TwoSlopeNorm
from matplotlib.patches import FancyBboxPatch, Polygon as MplPolygon
from matplotlib.lines import Line2D
import shapefile
import geopandas as gpd

import sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from shared_viz.viz_style import (
    apply_q1_style, panel_label, add_outside_legend, save_q1,
    draw_basin_base, draw_ethiopia_inset, get_basin_polygons, BASIN_SHP,
    W_1P5, W_DOUBLE, W_WIDE,
    ZONE_COLORS, ZONE_MARKERS, SCEN_COLORS, CROP_COLORS, CMAPS, GREY,
)

apply_q1_style()
OUT_DIR = os.path.join("01_Paper1_Final_Submission", "Figures_Q1")
os.makedirs(OUT_DIR, exist_ok=True)

def parse_ci(s):
    nums = [float(x.replace("−", "-")) for x in re.findall(r"[+-−]?\d+\.?\d*", str(s))]
    return (nums[0], nums[1]) if len(nums) >= 2 else (np.nan, np.nan)

# Load shared verified datasets
v6      = pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
meta60  = v6.drop_duplicates("Profile_ID")[["Profile_ID", "lat", "lon", "elevation_m", "Soil_Mean_OC_pct"]].sort_values("Profile_ID").reset_index(drop=True)
meta60["Zone"] = np.where(meta60.elevation_m < 1200, "Lowland", np.where(meta60.elevation_m < 1850, "Midland", "Highland"))

h6      = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2    = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
m6      = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v6\P1_v6_ModelByModel_6GCM_Summary.csv")
a6      = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v6\P1_v6_Adaptation_DirectYield_and_DiD.csv")
xc7     = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v7\P1_v7_CrossCrop_Harmonized_Table10.csv")
var16   = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v8\P1_v8_Primary6GCM_VarianceDecomp_Table16.csv")
dfac_u  = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v9\P1_v9_6GCM_DeltaFactorial_Summary.csv")
dfac_s  = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\P1_Diagnostics_v10\P1_v10_6GCM_SpunUp_DeltaFactorial_Summary.csv")
met1080 = pd.read_csv(r"04_Data_and_Archives\Paper2_Outputs\v5_Paper1Transfer\P2_v5_SingleGCM_1080Met_WeatherFeatures.csv").merge(
    meta60[["Profile_ID", "Zone"]], on="Profile_ID")
val_ds  = pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\OmoGibe_Complete_Validation_Dataset.csv")
exp2    = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\Paper1_Rev_Exp2_TempSensitivity.csv")
exp3    = pd.read_csv(r"04_Data_and_Archives\P1_Diagnostics\Paper1_Rev_Exp3_NRate_and_SowingSplitN.csv")

sf_basin = shapefile.Reader(BASIN_SHP)
basin_geojson = [s.__geo_interface__ for s in sf_basin.shapes()]

SRTM_TIF = r"04_Data_and_Archives\Geospatial_and_Core\support\GEE_OmoGibe_SRTM\srtm_elevation_1km.tif"
print("=== GENERATING ALL 13 UPGRADED Q1 PAPER 1 MAIN FIGURES ===", flush=True)

# ==============================================================================
# FIG 1: STUDY AREA MAP (SRTM hillshade + Crameri batlow + 60 profiles + Ethiopia inset)
# ==============================================================================
with rasterio.open(SRTM_TIF) as src:
    dem_arr, dem_tr = rio_mask(src, basin_geojson, crop=True, nodata=np.nan, filled=True)
    dem = dem_arr[0].astype(float)
    dem[dem < -100] = np.nan
    h_d, w_d = dem.shape
    dem_ext = [dem_tr.c, dem_tr.c + w_d * dem_tr.a, dem_tr.f + h_d * dem_tr.e, dem_tr.f]

fig = plt.figure(figsize=(W_1P5, 5.2))
ax = fig.add_axes([0.10, 0.08, 0.56, 0.84])
ls = LightSource(azdeg=315, altdeg=45)
dem_fill = np.where(np.isfinite(dem), dem, np.nanmedian(dem))
hs = ls.hillshade(dem_fill, vert_exag=2.5, dx=900, dy=900)
rgb = ls.shade_rgb(CMAPS["batlow"](np.clip((dem_fill - 350.0) / (3450.0 - 350.0), 0, 1))[:, :, :3],
                   dem_fill, blend_mode="soft", vert_exag=2.5, dx=900, dy=900)
rgba = np.dstack([rgb, np.where(np.isfinite(dem), 1.0, 0.0)])
ax.imshow(rgba, extent=dem_ext, origin="upper", zorder=2)
draw_basin_base(ax, facecolor=None, edgecolor="#111111", lw=1.05, zorder_edge=4)

for z in ["Lowland", "Midland", "Highland"]:
    sub = meta60[meta60.Zone == z]
    ax.scatter(sub.lon, sub.lat, s=26, marker=ZONE_MARKERS[z], facecolor=ZONE_COLORS[z],
               edgecolor="white", linewidth=0.55, zorder=6,
               label=f"{z} ({'<1,200' if z=='Lowland' else ('1,200–1,850' if z=='Midland' else '≥1,850')} m; n = 20)")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")

# Colorbar cleanly on right
cax = fig.add_axes([0.70, 0.44, 0.028, 0.44])
sm = plt.cm.ScalarMappable(cmap=CMAPS["batlow"], norm=plt.Normalize(350, 3450))
cb = fig.colorbar(sm, cax=cax)
cb.set_label("SRTM Elevation (m a.s.l.)", fontsize=7.6)
cb.ax.tick_params(labelsize=7.0)

# Crisp Ethiopia locator inset (bottom-right)
ax_in = fig.add_axes([0.67, 0.11, 0.31, 0.26])
draw_ethiopia_inset(ax_in, title="Ethiopia & Omo–Gibe Basin")

# Legend cleanly above map
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=1, frameon=False, fontsize=7.3, handletextpad=0.4)
save_q1(fig, "Fig1_StudyArea_Q1", OUT_DIR)
print("  [1/13] Fig1_StudyArea_Q1", flush=True)

# ==============================================================================
# FIG 2: MODULAR 6-BOX WORKFLOW DIAGRAM (Reconciled 16,974 runs / 522,180 site-years)
# ==============================================================================
fig, ax = plt.subplots(figsize=(W_DOUBLE, 3.05))
ax.set_xlim(0, 10.8); ax.set_ylim(0, 4.25); ax.axis("off")
def draw_box(x, y, w, h, title, body, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.10",
                                facecolor=fc, edgecolor=ec, linewidth=1.1, zorder=2))
    ax.text(x + w/2, y + h - 0.14, title, ha="center", va="top", fontsize=6.9, fontweight="bold", color="#111827", zorder=3)
    ax.text(x + w/2, y + h - 0.46, body, ha="center", va="top", fontsize=6.15, color="#334155", linespacing=1.36, zorder=3)

draw_box(0.14, 2.30, 3.16, 1.72, "1. Inputs & Forcing",
         "CHIRPS v2.0, CHIRTS, ERA5-Land\nNEX-GDDP-CMIP6 (6 GCMs, hist+fut)\nSoilGrids v2.0 (2 m), SRTM,\nMapSPAM 2020 V2R0 (IFPRI, 2024)",
         fc="#EEF4F8", ec="#2B5C8F")
draw_box(3.82, 2.30, 3.16, 1.72, "2. Factorial Design",
         "60 profiles, 3 elevation zones\nModel-by-model hist vs. future\nTransient SSP CO$_2$ (369→575/936)\n6-GCM ΔT/ΔP, 20-yr spin-up & triggers",
         fc="#EDF7F4", ec="#009E73")
draw_box(7.50, 2.30, 3.16, 1.72, "3. APSIM NextGen (16,974)",
         "2,880 6-GCM historical (1985–2014)\n+ 7,440 6-GCM future (SSP CO$_2$ & 350)\n+ 4,800 secondary Ens-6 runs\n+ 1,854 9-prof suites (648 × 50-yr)",
         fc="#FDF1EE", ec="#C84B31")
draw_box(0.14, 0.20, 3.16, 1.70, "6. Quality & Ledger Control",
         "100% completion (522,180 site-years)\n0 $T_{\\max}<T_{\\min}$ (1,320 unique series)\nCHIRPS wet-day & CHIRTS >35 °C\nNear-closed N budget (93–95%, denit.)",
         fc="#F4F1F8", ec="#6B4E8C")
draw_box(3.82, 0.20, 3.16, 1.70, "5. Three-Tier Paired Metrics",
         "Model-by-model ROM (%) & ΔY\nDirect Ad/Fx (%) & DiD (kg ha$^{-1}$)\nViability cutoffs (2.2 / 2.4 / 2.6 km)\nMapSPAM area-weighted basin",
         fc="#FCF7EC", ec="#E09F3E")
draw_box(7.50, 0.20, 3.16, 1.70, "4. Uncertainty & Evaluation",
         "Inter-GCM spread & LOGO / Mod-4\nPaired profile bootstrap & BH-FDR\nTAMASA ($n = 329$), CSA & HarvestStat",
         fc="#EEF2F6", ec="#1B4F72")
akw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#334155", lw=1.05)
ax.annotate("", xy=(3.76, 3.16), xytext=(3.36, 3.16), arrowprops=akw)
ax.annotate("", xy=(7.44, 3.16), xytext=(7.04, 3.16), arrowprops=akw)
ax.annotate("", xy=(9.08, 1.96), xytext=(9.08, 2.25), arrowprops=akw)
ax.annotate("", xy=(7.04, 1.05), xytext=(7.44, 1.05), arrowprops=akw)
ax.annotate("", xy=(3.36, 1.05), xytext=(3.76, 1.05), arrowprops=akw)
save_q1(fig, "Fig2_Workflow_Q1", OUT_DIR)
print("  [2/13] Fig2_Workflow_Q1", flush=True)

# ==============================================================================
# FIG 3: CLIMATE TRAJECTORIES BY ZONE (Individual-GCM spaghetti + bold mean + [min,max] envelope)
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(W_DOUBLE, 2.95))
sc_ord = ["historical", "ssp245_end", "ssp585_end"]
sc_lbl = ["Historical\n(1985–2014)", "SSP2-4.5\n(2070–2099)", "SSP5-8.5\n(2070–2099)"]
x_sc = np.arange(3)
panels_f3 = [
    ("Annual_Rain_mm", "Annual rainfall (mm yr$^{-1}$)", "a"),
    ("GS_Tmax_Mean_C", "Growing-season mean $T_{\\max}$ (°C)", "b"),
    ("GS_Extreme_Heat_Days_GT35C", "Growing-season days >35 °C (d yr$^{-1}$)", "c"),
]
gz_met = met1080.groupby(["Zone", "GCM", "Scenario"], as_index=False)[[c for c, _, _ in panels_f3]].mean()
for ax, (col, ylab, let) in zip(axes, panels_f3):
    for z in ["Lowland", "Midland", "Highland"]:
        c = ZONE_COLORS[z]
        sub_z = gz_met[gz_met.Zone == z]
        piv = sub_z.pivot(index="GCM", columns="Scenario", values=col)[sc_ord]
        # Spaghetti lines per GCM
        for _, row in piv.iterrows():
            ax.plot(x_sc, row.values, color=c, lw=0.65, alpha=0.35, zorder=2)
        # Envelope & bold mean
        ax.fill_between(x_sc, piv.min(axis=0).values, piv.max(axis=0).values, color=c, alpha=0.14, zorder=1)
        ax.plot(x_sc, piv.mean(axis=0).values, color=c, marker=ZONE_MARKERS[z], lw=1.9, markersize=4.5,
                markeredgecolor="white", markeredgewidth=0.5, label=z, zorder=4)
    ax.set_xticks(x_sc); ax.set_xticklabels(sc_lbl, fontsize=6.9)
    ax.set_ylabel(ylab); ax.grid(axis="y")
    panel_label(ax, let, x=-0.16, y=1.04)
h_l, l_l = axes[0].get_legend_handles_labels()
fig.legend(h_l, [f"{z} (6 GCMs: mean & [min, max])" for z in l_l], loc="upper center",
           bbox_to_anchor=(0.5, 0.955), ncol=3, frameon=False, fontsize=7.1)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.84])
save_q1(fig, "Fig3_ClimateTrajectories_Q1", OUT_DIR, pad_inches=0.18)
print("  [3/13] Fig3_ClimateTrajectories_Q1", flush=True)

# ==============================================================================
# FIG 4: INDIVIDUAL-GCM CLIMATE STRUCTURE BY ZONE (6 panels, SSP5-8.5 vs Hist across 6 GCMs)
# ==============================================================================
gcms = sorted(met1080["GCM"].unique())
g_short = [g.replace("-1-2-HR", "").replace("-0-LL", "") for g in gcms]
m_h = met1080[met1080.Scenario == "historical"].groupby(["Zone", "GCM"], as_index=False).mean(numeric_only=True)
m_f = met1080[met1080.Scenario == "ssp585_end"].groupby(["Zone", "GCM"], as_index=False).mean(numeric_only=True)
mg_c = m_f.merge(m_h, on=["Zone", "GCM"], suffixes=("_f", "_h"))
mg_c["dTmean"] = mg_c["GS_Tmean_C_f"] - mg_c["GS_Tmean_C_h"]
mg_c["dRain_pct"] = 100.0 * (mg_c["Annual_Rain_mm_f"] - mg_c["Annual_Rain_mm_h"]) / mg_c["Annual_Rain_mm_h"]

fig, axes = plt.subplots(2, 3, figsize=(W_DOUBLE, 4.35))
f4_specs = [
    ("dTmean", "Δ Growing-season $T_{\\mathrm{mean}}$ (°C)", "a"),
    ("GS_Extreme_Heat_Days_GT35C_f", "SSP5-8.5 days >35 °C (d yr$^{-1}$)", "b"),
    ("dRain_pct", "Δ Annual rainfall (%)", "c"),
    ("DryDays_yr_f", "SSP5-8.5 dry days (<1 mm, d yr$^{-1}$)", "d"),
    ("Max5Day_Rain_mm_f", "SSP5-8.5 max 5-day rain (mm)", "e"),
    ("GS_Mean_VPD_kPa_f", "SSP5-8.5 growing-season VPD (kPa)", "f"),
]
xg = np.arange(len(gcms)); bw = 0.25
for ax, (col, ylab, let) in zip(axes.flat, f4_specs):
    for zi, z in enumerate(["Lowland", "Midland", "Highland"]):
        vals = [float(mg_c[(mg_c.Zone == z) & (mg_c.GCM == g)][col].iloc[0]) for g in gcms]
        ax.bar(xg + (zi - 1) * bw, vals, width=bw, color=ZONE_COLORS[z], edgecolor="white", lw=0.4, label=z)
    ax.set_xticks(xg); ax.set_xticklabels(g_short, rotation=28, ha="right", fontsize=6.6)
    ax.set_ylabel(ylab, fontsize=7.2); ax.grid(axis="y")
    panel_label(ax, let, x=-0.16, y=1.04)
h4, l4 = axes[0, 0].get_legend_handles_labels()
fig.legend(h4, l4, loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=False, fontsize=7.5)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.92])
save_q1(fig, "Fig4_IndividualGCM_Structure_Q1", OUT_DIR)
print("  [4/13] Fig4_IndividualGCM_Structure_Q1", flush=True)

# ==============================================================================
# FIG 5: BASELINE PRODUCTIVITY (STRIP+MEDIAN) & ELEVATION CURVES (DUAL OLS + 2,400 m LINE)
# ==============================================================================
hb369 = h6[(h6.CO2_ppm == 369) & (h6.Management == "adapted")].groupby(["Profile_ID", "Zone", "Crop_N"], as_index=False)["Hist_Yield"].mean()
hb369 = hb369.merge(meta60[["Profile_ID", "elevation_m"]], on="Profile_ID")

fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 5.05))
rng = np.random.default_rng(42)
for ci, (ck, clbl, let_top, let_bot) in enumerate([
    ("Maize_30N", "Maize (Dekalb_XL82, 30 N)", "a", "c"),
    ("Sorghum_30N", "Sorghum (early, 30 N)", "b", "d"),
]):
    sub = hb369[hb369.Crop_N == ck]
    # Top row: jittered strip + mean diamond & median bar
    ax = axes[0, ci]
    for zi, z in enumerate(["Lowland", "Midland", "Highland"]):
        yv = sub[sub.Zone == z]["Hist_Yield"].values / 1000.0
        jit = rng.uniform(-0.18, 0.18, len(yv))
        ax.scatter(zi + jit, yv, s=18, color=ZONE_COLORS[z], alpha=0.72, edgecolor="white", lw=0.35, zorder=3)
        q25, med, q75 = np.percentile(yv, [25, 50, 75])
        ax.plot([zi - 0.24, zi + 0.24], [med, med], color="#111111", lw=1.6, zorder=5)
        ax.plot([zi, zi], [q25, q75], color="#111111", lw=1.1, zorder=4)
        ax.scatter([zi], [yv.mean()], marker="D", s=26, facecolor="white", edgecolor="#111111", lw=0.9, zorder=6)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["Lowland", "Midland", "Highland"])
    ax.set_ylim(0, 6.8); ax.set_ylabel("Baseline yield (t ha$^{-1}$)"); ax.set_title(clbl, fontsize=8.2)
    ax.grid(axis="y"); panel_label(ax, let_top, x=-0.12, y=1.05)

    # Bottom row: elevation scatter + dual quadratic OLS + 2,400 m ceiling (NO lower-left legend occlusion!)
    ax = axes[1, ci]
    for z in ["Lowland", "Midland", "Highland"]:
        sz = sub[sub.Zone == z]
        ax.scatter(sz.elevation_m, sz.Hist_Yield / 1000.0, s=19, marker=ZONE_MARKERS[z],
                   color=ZONE_COLORS[z], edgecolor="white", lw=0.35, alpha=0.85, label=z, zorder=3)
    xe = np.linspace(365, 3428, 200)
    c60 = np.polyfit(sub.elevation_m, sub.Hist_Yield / 1000.0, 2)
    y60 = np.polyval(c60, xe)
    r2_60 = 1.0 - np.sum((sub.Hist_Yield/1000.0 - np.polyval(c60, sub.elevation_m))**2) / np.sum((sub.Hist_Yield/1000.0 - (sub.Hist_Yield/1000.0).mean())**2)
    ax.plot(xe, y60, color="#111111", lw=1.5, label="All 60 (quadratic OLS)", zorder=4)
    sub55 = sub[~sub.Profile_ID.isin(["P100", "P101", "P102", "P103", "P104"])]
    c55 = np.polyfit(sub55.elevation_m, sub55.Hist_Yield / 1000.0, 2)
    xe55 = np.linspace(sub55.elevation_m.min(), 3428, 180)
    r2_55 = 1.0 - np.sum((sub55.Hist_Yield/1000.0 - np.polyval(c55, sub55.elevation_m))**2) / np.sum((sub55.Hist_Yield/1000.0 - (sub55.Hist_Yield/1000.0).mean())**2)
    ax.plot(xe55, np.polyval(c55, xe55), color="#64748B", lw=1.4, ls="--", label="Excl. P100–P104 (n = 55)", zorder=4)
    ax.axvline(2400, color="#C84B31", ls=":", lw=1.1, zorder=2)
    ax.text(2440, 0.35, "2,400 m\nceiling", fontsize=6.5, color="#C84B31", va="bottom", ha="left")
    # Place concise R^2 summary cleanly in open upper-right corner (zero point occlusion!)
    ax.text(0.97, 0.95, f"All 60: $R^2={r2_60:.2f}$\nExcl. rift: $R^2={r2_55:.2f}$",
            transform=ax.transAxes, ha="right", va="top", fontsize=6.5,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1", alpha=0.92))
    ax.set_xlim(250, 3550); ax.set_ylim(0, 6.8)
    ax.set_xlabel("Profile elevation (m a.s.l.)"); ax.set_ylabel("Baseline yield (t ha$^{-1}$)")
    ax.grid(True); panel_label(ax, let_bot, x=-0.12, y=1.05)

h5, l5 = axes[1, 0].get_legend_handles_labels()
fig.legend(h5, l5, loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=5, frameon=False, fontsize=6.8, columnspacing=0.9, handletextpad=0.35)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.93])
save_q1(fig, "Fig5_Baseline_Elevation_Q1", OUT_DIR)
print("  [5/13] Fig5_Baseline_Elevation_Q1", flush=True)

# ==============================================================================
# FIG 6: PRIMARY 6-GCM CLIMATE-CHANGE IMPACTS (POINT + [MIN, MAX] WHISKERS)
# ==============================================================================
z_ord6 = ["Lowland", "Midland", "Highland", "Basin"]
z_lbl6 = ["Lowland", "Midland", "Highland", "Basin"]
fig, axes = plt.subplots(1, 2, figsize=(W_DOUBLE, 3.55), sharey=True)
series_f6 = [
    ("TransientCO2", "ssp245_end", "adapted", "SSP2-4.5 (575 ppm) Adapted", SCEN_COLORS["SSP2-4.5"], "o", True,  -0.275),
    ("TransientCO2", "ssp245_end", "fixed",   "SSP2-4.5 (575 ppm) Fixed",   SCEN_COLORS["SSP2-4.5"], "o", False, -0.165),
    ("TransientCO2", "ssp585_end", "adapted", "SSP5-8.5 (936 ppm) Adapted", SCEN_COLORS["SSP5-8.5 (936)"], "s", True,  -0.055),
    ("TransientCO2", "ssp585_end", "fixed",   "SSP5-8.5 (936 ppm) Fixed",   SCEN_COLORS["SSP5-8.5 (936)"], "s", False,  0.055),
    ("Const350ppm",  "ssp585_end", "adapted", "SSP5-8.5 (350 ppm) Adapted", SCEN_COLORS["SSP5-8.5 (350)"], "^", True,   0.165),
    ("Const350ppm",  "ssp585_end", "fixed",   "SSP5-8.5 (350 ppm) Fixed",   SCEN_COLORS["SSP5-8.5 (350)"], "^", False,  0.275),
]
x6 = np.arange(len(z_ord6))
for ax, (ck, ttl, let) in zip(axes, [("Maize_30N", "Maize (Dekalb_XL82, 30 N)", "a"), ("Sorghum_30N", "Sorghum (early, 30 N)", "b")]):
    ax.axhline(0, color="#111111", ls="--", lw=0.85, zorder=1)
    for bas, sc, mg, lbl, col, mk, filled, off in series_f6:
        sub = m6[(m6.Basis == bas) & (m6.Scenario == sc) & (m6.Crop_N == ck) & (m6.Management == mg)].set_index("Zone")
        ym = [float(sub.loc[z, "GCM_Mean_pct"]) for z in z_ord6]
        ylo = [ym[i] - float(sub.loc[z_ord6[i], "GCM_Min_pct"]) for i in range(4)]
        yhi = [float(sub.loc[z_ord6[i], "GCM_Max_pct"]) - ym[i] for i in range(4)]
        ax.errorbar(x6 + off, ym, yerr=[ylo, yhi], fmt=mk, color=col,
                    mfc=col if filled else "white", mec=col, mew=1.0, ms=4.4,
                    elinewidth=0.95, capsize=1.9, label=lbl, zorder=4)
    ax.set_xticks(x6); ax.set_xticklabels(z_lbl6)
    ax.set_ylim(-43, 22); ax.set_title(ttl, fontsize=8.3, pad=6); ax.grid(axis="y")
    panel_label(ax, let, x=-0.12, y=1.07)
axes[0].set_ylabel("Yield change vs. baseline\n(%; 6-GCM mean & [min, max])")
h6_l, l6_l = axes[0].get_legend_handles_labels()
fig.legend(h6_l, l6_l, loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=False, fontsize=6.9)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.84])
save_q1(fig, "Fig6_Primary6GCM_Impacts_Q1", OUT_DIR)
print("  [6/13] Fig6_Primary6GCM_Impacts_Q1", flush=True)

# ==============================================================================
# FIG 7: MATCHED-N CROSS-CROP CONTRASTS (SORGHUM MINUS MAIZE, 95% PROFILE BOOTSTRAP CIs)
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(W_DOUBLE, 3.55), sharey=True)
z_xc = ["Lowland", "Midland", "Highland", "Basin"]
z_xcl = ["Lowland", "Midland", "Highland", "Basin"]
xx = np.arange(4)
for ax, (bas, ttl, let) in zip(axes, [
    ("TransientCO2", "Transient SSP CO$_2$ (575 / 936 vs. 369 ppm)", "a"),
    ("Const350ppm",  "Constant CO$_2$ (350 ppm hydro-thermal isolate)", "b"),
]):
    ax.axhline(0, color="#111111", ls="--", lw=0.85, zorder=1)
    s5_col = SCEN_COLORS["SSP5-8.5 (936)"] if bas == "TransientCO2" else SCEN_COLORS["SSP5-8.5 (350)"]
    s5_tag = "SSP5-8.5 (936)" if bas == "TransientCO2" else "SSP5-8.5 (350)"
    for sc, mg, lbl, col, mk, filled, off in [
        ("ssp245_end", "adapted", "SSP2-4.5 Adapted", SCEN_COLORS["SSP2-4.5"], "o", True, -0.18),
        ("ssp245_end", "fixed",   "SSP2-4.5 Fixed",   SCEN_COLORS["SSP2-4.5"], "o", False,-0.06),
        ("ssp585_end", "adapted", f"{s5_tag} Adapted", s5_col, "s", True,  0.06),
        ("ssp585_end", "fixed",   f"{s5_tag} Fixed",   s5_col, "s", False, 0.18),
    ]:
        sub = xc7[(xc7.Basis == bas) & (xc7.Scenario == sc) & (xc7.Management == mg)].set_index("Zone")
        ym = [float(sub.loc[z, "Sorg_minus_Maize_pp"]) for z in z_xc]
        cis = [parse_ci(sub.loc[z, "CI95"]) for z in z_xc]
        ylo = [max(0.0, ym[i] - cis[i][0]) for i in range(4)]
        yhi = [max(0.0, cis[i][1] - ym[i]) for i in range(4)]
        ax.errorbar(xx + off, ym, yerr=[ylo, yhi], fmt=mk, color=col,
                    mfc=col if filled else "white", mec=col, mew=1.0, ms=4.8,
                    elinewidth=1.0, capsize=2.2, label=lbl, zorder=4)
    ax.set_xticks(xx); ax.set_xticklabels(z_xcl)
    ax.set_ylim(-6, 26); ax.set_title(ttl, fontsize=8.0, pad=28); ax.grid(axis="y")
    add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.5)
    panel_label(ax, let, x=-0.13, y=1.18)
axes[0].set_ylabel("Sorghum − Maize response\n(pp; 95% bootstrap CI)")
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.96])
save_q1(fig, "Fig7_CrossCrop_Contrasts_Q1", OUT_DIR)
print("  [7/13] Fig7_CrossCrop_Contrasts_Q1", flush=True)

# ==============================================================================
# FIG 8: SOWING-DATE ADAPTATION (DIRECT FUTURE RATIO % vs CLIMATE-SPECIFIC DiD kg/ha)
# ==============================================================================
z_ad = ["UpperLowland_15", "Midland", "Highland", "Basin"]
z_adl = ["Upper-Lowland\n(n = 15)", "Midland\n(n = 20)", "Highland\n(n = 20)", "Basin\n(n = 60)"]
xa = np.arange(4)
fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 4.7), sharex=True)
for ci, (ck, clbl, let_t, let_b) in enumerate([
    ("Maize_30N", "Maize (Dekalb_XL82, 30 N)", "a", "c"),
    ("Sorghum_30N", "Sorghum (early, 30 N)", "b", "d"),
]):
    # Top: Direct future ratio (%) with 95% bootstrap CI
    ax = axes[0, ci]; ax.axhline(0, color="#111111", ls="--", lw=0.85, zorder=1)
    for bas, sc, lbl, col, mk, off in [
        ("TransientCO2", "ssp245_end", "SSP2-4.5 (575 ppm)", SCEN_COLORS["SSP2-4.5"], "o", -0.16),
        ("TransientCO2", "ssp585_end", "SSP5-8.5 (936 ppm)", SCEN_COLORS["SSP5-8.5 (936)"], "s", 0.0),
        ("Const350ppm",  "ssp585_end", "SSP5-8.5 (350 ppm)", SCEN_COLORS["SSP5-8.5 (350)"], "^", 0.16),
    ]:
        sub = a6[(a6.Basis == bas) & (a6.Scenario == sc) & (a6.Crop_N == ck)].set_index("Zone")
        ym = [float(sub.loc[z, "Direct_AdVsFx_pct"]) for z in z_ad]
        cis = [parse_ci(sub.loc[z, "Direct_CI95"]) for z in z_ad]
        ylo = [max(0.0, ym[i] - cis[i][0]) for i in range(4)]
        yhi = [max(0.0, cis[i][1] - ym[i]) for i in range(4)]
        ax.errorbar(xa + off, ym, yerr=[ylo, yhi], fmt=mk, color=col, ms=4.8, elinewidth=1.0, capsize=2.2, label=lbl, zorder=4)
    ax.set_ylim(-14, 29); ax.set_title(clbl, fontsize=8.3); ax.grid(axis="y")
    panel_label(ax, let_t, x=-0.12, y=1.05)

    # Bottom: Climate-specific DiD (kg/ha) bars
    ax = axes[1, ci]; ax.axhline(0, color="#111111", ls="--", lw=0.85, zorder=1)
    bwa = 0.24
    for bi, (bas, sc, col) in enumerate([
        ("TransientCO2", "ssp245_end", SCEN_COLORS["SSP2-4.5"]),
        ("TransientCO2", "ssp585_end", SCEN_COLORS["SSP5-8.5 (936)"]),
        ("Const350ppm",  "ssp585_end", SCEN_COLORS["SSP5-8.5 (350)"]),
    ]):
        sub = a6[(a6.Basis == bas) & (a6.Scenario == sc) & (a6.Crop_N == ck)].set_index("Zone")
        vals = [float(sub.loc[z, "DiD_kgha"]) for z in z_ad]
        ax.bar(xa + (bi - 1) * bwa, vals, width=bwa, color=col, edgecolor="white", lw=0.45, zorder=3)
    ax.set_xticks(xa); ax.set_xticklabels(z_adl, fontsize=7.0)
    ax.set_ylim(-380, 480); ax.grid(axis="y")
    panel_label(ax, let_b, x=-0.12, y=1.05)
axes[0, 0].set_ylabel("Direct future advantage\nAd vs. Fx (%)")
axes[1, 0].set_ylabel("Climate-specific DiD\n(kg ha$^{-1}$)")
h8, l8 = axes[0, 0].get_legend_handles_labels()
fig.legend(h8, l8, loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=False, fontsize=7.4)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.92])
save_q1(fig, "Fig8_Adaptation_Direct_vs_DiD_Q1", OUT_DIR)
print("  [8/13] Fig8_Adaptation_Direct_vs_DiD_Q1", flush=True)

# ==============================================================================
# FIG 9: ILLUSTRATIVE BASIN SPATIAL SURFACE (60 EXACT SITES + TPS, batlow + vik w/ 0 CONTOUR!)
# ==============================================================================
# Compute exact 6-GCM mean baseline and SSP5-8.5 Ad-Fx difference at all 60 profiles
b_m = h6[(h6.CO2_ppm == 369) & (h6.Management == "adapted") & (h6.Crop_N == "Maize_30N")].groupby("Profile_ID")["Hist_Yield"].mean()
b_s = h6[(h6.CO2_ppm == 369) & (h6.Management == "adapted") & (h6.Crop_N == "Sorghum_30N")].groupby("Profile_ID")["Hist_Yield"].mean()
f_ma = fco2[(fco2.Scenario == "ssp585_end") & (fco2.Management == "adapted") & (fco2.Crop_N == "Maize_30N")].groupby("Profile_ID")["Mean_Yield"].mean()
f_mf = fco2[(fco2.Scenario == "ssp585_end") & (fco2.Management == "fixed")   & (fco2.Crop_N == "Maize_30N")].groupby("Profile_ID")["Mean_Yield"].mean()
f_sa = fco2[(fco2.Scenario == "ssp585_end") & (fco2.Management == "adapted") & (fco2.Crop_N == "Sorghum_30N")].groupby("Profile_ID")["Mean_Yield"].mean()
f_sf = fco2[(fco2.Scenario == "ssp585_end") & (fco2.Management == "fixed")   & (fco2.Crop_N == "Sorghum_30N")].groupby("Profile_ID")["Mean_Yield"].mean()

p60 = meta60.set_index("Profile_ID").copy()
p60["Base_M"] = b_m; p60["Base_S"] = b_s
p60["Diff_M"] = f_ma - f_mf; p60["Diff_S"] = f_sa - f_sf

# Elevation-informed thin-plate spline on masked SRTM 1 km grid (purely illustrative visual interpolation)
ys_g = np.linspace(dem_ext[3], dem_ext[2], h_d)
xs_g = np.linspace(dem_ext[0], dem_ext[1], w_d)
XX, YY = np.meshgrid(xs_g, ys_g)
vm = np.isfinite(dem)
X_tr_pts = np.column_stack([p60.lon.values, p60.lat.values, p60.elevation_m.values / 1000.0])
X_gr_pts = np.column_stack([XX[vm], YY[vm], dem[vm] / 1000.0])

def interp_grid(vals):
    rbf = RBFInterpolator(X_tr_pts, vals, kernel="thin_plate_spline", smoothing=0.35)
    g = np.full(dem.shape, np.nan)
    g[vm] = rbf(X_gr_pts)
    return g

g_bm = np.clip(interp_grid(p60["Base_M"].values), 500, 6500)
g_bs = np.clip(interp_grid(p60["Base_S"].values), 500, 5000)
g_dm = np.clip(interp_grid(p60["Diff_M"].values), -1200, 1200)
g_ds = np.clip(interp_grid(p60["Diff_S"].values), -1200, 1200)

fig = plt.figure(figsize=(W_DOUBLE, 8.4))
gs9 = fig.add_gridspec(4, 2, height_ratios=[1.0, 0.055, 1.0, 0.055], hspace=0.34, wspace=0.16,
                       left=0.09, right=0.97, top=0.96, bottom=0.055)
ax9_00 = fig.add_subplot(gs9[0, 0]); ax9_01 = fig.add_subplot(gs9[0, 1])
cax1   = fig.add_subplot(gs9[1, :])
ax9_10 = fig.add_subplot(gs9[2, 0]); ax9_11 = fig.add_subplot(gs9[2, 1])
cax2   = fig.add_subplot(gs9[3, :])

# Use vik_r so POSITIVE sowing gains (+1000 kg/ha) are BLUE and NEGATIVE penalties (-1000 kg/ha) are RED/BROWN!
f9_specs = [
    (ax9_00, g_bm, p60["Base_M"].values, CMAPS["batlow"], plt.Normalize(1000, 6200), "Maize: Historical Baseline (369 ppm)", "a", False),
    (ax9_01, g_bs, p60["Base_S"].values, CMAPS["batlow"], plt.Normalize(1000, 6200), "Sorghum: Historical Baseline (369 ppm)", "b", False),
    (ax9_10, g_dm, p60["Diff_M"].values, CMAPS["vik_r"],  TwoSlopeNorm(vcenter=0, vmin=-1100, vmax=1100), "Maize: SSP5-8.5 Adapted − Fixed", "c", True),
    (ax9_11, g_ds, p60["Diff_S"].values, CMAPS["vik_r"],  TwoSlopeNorm(vcenter=0, vmin=-1100, vmax=1100), "Sorghum: SSP5-8.5 Adapted − Fixed", "d", True),
]
ims = []
for ax, grd, pts, cmap, norm, ttl, let, is_div in f9_specs:
    im = ax.imshow(grd, extent=dem_ext, origin="upper", cmap=cmap, norm=norm, zorder=2)
    ims.append(im)
    if is_div:
        ax.contour(XX, YY, np.where(vm, grd, np.nan), levels=[0.0], colors=["#111111"], linestyles=["--"], linewidths=0.9, zorder=4)
    ax.scatter(p60.lon.values, p60.lat.values, c=pts, cmap=cmap, norm=norm, s=16, edgecolor="#111111", lw=0.45, zorder=6)
    draw_basin_base(ax, facecolor=None, edgecolor="#111111", lw=0.9, show_scalebar=(let=="c"), show_north=(let=="a"))
    ax.set_title(ttl, fontsize=7.5, pad=6)
    panel_label(ax, let, x=-0.22, y=1.05)
    if let in ("c", "d"): ax.set_xlabel("Longitude")
    if let in ("a", "c"): ax.set_ylabel("Latitude")

# Center & trim colorbar widths cleanly inside their dedicated gridspec rows (footnote stays in manuscript caption!)
for cax_i, im_i, lbl_i in [
    (cax1, ims[0], "Mean dry-grain yield (kg ha$^{-1}$; 6-GCM historical baseline, 30 kg N ha$^{-1}$)"),
    (cax2, ims[2], "SSP5-8.5 sowing advantage: Adapted − Fixed (kg ha$^{-1}$; blue = gain, red = loss; dashed = 0)"),
]:
    pos = cax_i.get_position()
    cax_i.set_position([pos.x0 + 0.14, pos.y0 + 0.008, pos.width - 0.28, pos.height * 0.65])
    cb_i = fig.colorbar(im_i, cax=cax_i, orientation="horizontal")
    cb_i.set_label(lbl_i, fontsize=7.1, labelpad=3)
    cb_i.ax.tick_params(labelsize=6.9)
save_q1(fig, "Fig9_SpatialSurface_Illustrative_Q1", OUT_DIR)
print("  [9/13] Fig9_SpatialSurface_Illustrative_Q1", flush=True)

# ==============================================================================
# FIG 10: EXPLORATORY CULTIVAR COMPARISON (SECONDARY ENSEMBLE-MEAN FORCING, 0-N SORGHUM)
# ==============================================================================
v6["Z"] = np.where(v6.elevation_m < 1200, "Lowland", np.where(v6.elevation_m < 1850, "Midland", "Highland"))
fig, axes = plt.subplots(1, 2, figsize=(W_DOUBLE, 3.05), sharey=True)
for ax, (cr, cults, ttl, let) in zip(axes, [
    ("Maize",   ["Dekalb_XL82", "GH_5009", "malawi_local"], "Maize cultivars (30 N; secondary Ens-6)", "a"),
    ("Sorghum", ["early", "medium", "Buster"],              "Sorghum cultivars (archived 0 N; secondary Ens-6)", "b"),
]):
    sub = v6[(v6.Crop == cr) & (v6.Management.isin(["adapted", "fixed"])) & (v6.Scenario.isin(["baseline", "ssp585_end"]))]
    xc = np.arange(len(cults)); bwc = 0.19
    for bi, (sc, mg, lbl, col, alpha) in enumerate([
        ("baseline",   "adapted", "Baseline Adapted", SCEN_COLORS["Historical"], 1.0),
        ("baseline",   "fixed",   "Baseline Fixed",   SCEN_COLORS["Historical"], 0.45),
        ("ssp585_end", "adapted", "SSP5-8.5 Adapted", SCEN_COLORS["SSP5-8.5 (350)"], 1.0),
        ("ssp585_end", "fixed",   "SSP5-8.5 Fixed",   SCEN_COLORS["SSP5-8.5 (350)"], 0.45),
    ]):
        vals = [sub[(sub.Cultivar_Name == c) & (sub.Scenario == sc) & (sub.Management == mg)]["Yield_kgha"].mean() / 1000.0 for c in cults]
        ax.bar(xc + (bi - 1.5) * bwc, vals, width=bwc, color=col, alpha=alpha, edgecolor="#222222", lw=0.4, label=lbl)
    ax.set_xticks(xc); ax.set_xticklabels(cults)
    ax.set_ylim(0, 6.2); ax.set_title(ttl, fontsize=8.0); ax.grid(axis="y")
    panel_label(ax, let, x=-0.10, y=1.05)
axes[0].set_ylabel("Basin-mean yield\n(t ha$^{-1}$; constant 350 ppm)")
h10, l10 = axes[0].get_legend_handles_labels()
fig.legend(h10, l10, loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=4, frameon=False, fontsize=7.1)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.88])
save_q1(fig, "Fig10_Cultivar_Exploratory_Q1", OUT_DIR)
print("  [10/13] Fig10_Cultivar_Exploratory_Q1", flush=True)

# ==============================================================================
# FIG 11: MULTI-SCALE EMPIRICAL EVALUATION (TAMASA + HARVESTSTAT/CSA + 20-ZONE DUMBBELL)
# ==============================================================================
tam = val_ds[val_ds["Source"].str.contains("TAMASA", na=False)].copy()
hs  = val_ds[val_ds["Source"].str.contains("HarvestStat", na=False)].copy()
csa = val_ds[val_ds["Source"].str.contains("CSA", na=False)].copy()

fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 4.15), gridspec_kw={"width_ratios": [1.02, 1.12, 1.16]})
# Panel (a): TAMASA observed mean +/- SD vs APSIM primary 6-GCM (12.5% moisture = dry / 0.875)
ax = axes[0]
z_t = ["East Wollega", "West Shoa", "Jimma"]
obs_m = [tam[tam.Admin_2_Zone == z]["Yield_kgha"].mean() / 1000.0 for z in z_t]
obs_s = [tam[tam.Admin_2_Zone == z]["Yield_kgha"].std()  / 1000.0 for z in z_t]
p_mid = h6[(h6.CO2_ppm == 369) & (h6.Crop_N == "Maize_30N") & (h6.Management == "adapted") & (h6.Zone == "Midland")]["Hist_Yield"].mean() / 0.875 / 1000.0
p_hi  = h6[(h6.CO2_ppm == 369) & (h6.Crop_N == "Maize_30N") & (h6.Management == "adapted") & (h6.Zone == "Highland")]["Hist_Yield"].mean() / 0.875 / 1000.0
sim_m = [p_mid, p_hi, p_mid]
xt = np.arange(3)
ax.bar(xt - 0.19, obs_m, width=0.35, color="#64748B", edgecolor="white", label="TAMASA 2016 (±SD)")
ax.errorbar(xt - 0.19, obs_m, yerr=obs_s, fmt="none", ecolor="#111111", elinewidth=0.9, capsize=2.2)
ax.bar(xt + 0.19, sim_m, width=0.35, color=CROP_COLORS["Maize"], edgecolor="white", label="APSIM 6-GCM (12.5%)")
for i in range(3):
    bias_p = 100.0 * (sim_m[i] - obs_m[i]) / obs_m[i]
    top = max(obs_m[i] + obs_s[i], sim_m[i]) + 0.25
    ax.text(i, top, f"{bias_p:+.1f}%", ha="center", va="bottom", fontsize=6.8, fontweight="bold",
            color="#C84B31" if abs(bias_p) > 20 else "#009E73")
ax.set_xticks(xt); ax.set_xticklabels(["E. Wollega\n(n=65)", "W. Shoa\n(n=102)", "Jimma\n(n=162)"], fontsize=6.8)
ax.set_ylim(0, 8.8); ax.set_ylabel("Maize yield, 12.5% moisture (t ha$^{-1}$)")
ax.grid(axis="y"); panel_label(ax, "a", x=-0.18, y=1.10)
add_outside_legend(ax, ncol=1, y=1.01, fontsize=6.4)

# Panel (b): HarvestStat vs CSA regional Maize time series + post-2014 structural break
ax = axes[1]
def norm_r(s): return "Oromia" if "orom" in str(s).lower() else "SNNPR"
hs_m = hs[hs.Crop == "Maize"].copy(); hs_m["Reg"] = hs_m["Admin_1"].apply(norm_r)
cs_m = csa[csa.Crop == "Maize"].copy(); cs_m["Reg"] = cs_m["Admin_1"].apply(norm_r)
ax.axvspan(2014.5, 2022.5, color="#FEF3C7", alpha=0.65, zorder=0, label="Post-2014 break")
for reg, col in [("Oromia", "#0072B2"), ("SNNPR", "#C84B31")]:
    s_hs = hs_m[hs_m.Reg == reg].groupby("Year")["Yield_kgha"].mean() / 1000.0
    s_cs = cs_m[cs_m.Reg == reg].groupby("Year")["Yield_kgha"].mean() / 1000.0
    ax.plot(s_hs.index, s_hs.values, "-",  color=col, lw=1.4, label=f"{reg} HS")
    ax.plot(s_cs.index, s_cs.values, "--", color=col, lw=1.1, alpha=0.8, label=f"{reg} CSA")
ax.text(0.03, 0.96, "HS vs. CSA (20 yr):\nOromia $r=0.955$\nSNNPR $r=0.969$", transform=ax.transAxes,
        va="top", ha="left", fontsize=6.4, bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1"))
ax.set_xlim(1995, 2022.5); ax.set_ylim(0.5, 5.2)
ax.set_xlabel("Year"); ax.set_ylabel("Administrative maize yield (t ha$^{-1}$)")
ax.grid(True); panel_label(ax, "b", x=-0.16, y=1.10)
add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.0)

# Panel (c): ALL 20 HarvestStat zones dumbbell (<=2014 vs >=2015) with standardized Wollega/Shoa spelling!
ax = axes[2]
def norm_zname(z):
    return (str(z).replace("Wellega", "Wollega").replace("Shewa", "Shoa")
                  .replace("Special Woreda", "Sp. Woreda"))
hs_m["Z_Clean"] = hs_m["Admin_2_Zone"].apply(norm_zname)
z_pre  = hs_m[hs_m.Year <= 2014].groupby("Z_Clean")["Yield_kgha"].mean() / 1000.0
z_post = hs_m[hs_m.Year >= 2015].groupby("Z_Clean")["Yield_kgha"].mean() / 1000.0
zd = pd.DataFrame({"Pre": z_pre, "Post": z_post}).dropna().sort_values("Post")
yz = np.arange(len(zd))
for i, (zn, r) in enumerate(zd.iterrows()):
    ax.plot([r.Pre, r.Post], [i, i], color="#94A3B8", lw=1.1, zorder=2)
ax.scatter(zd.Pre,  yz, color="#64748B", s=16, zorder=4, label="1995–2014")
ax.scatter(zd.Post, yz, color=CROP_COLORS["Maize"], s=18, zorder=5, label="2015–2021")
ap_lo = v6[(v6.Crop=="Maize")&(v6.Cultivar_Name=="malawi_local")&(v6.Scenario=="baseline")&(v6.Management=="adapted")]["Yield_kgha"].mean()/1000.0
ap_hi = h6[(h6.CO2_ppm==369)&(h6.Crop_N=="Maize_30N")&(h6.Management=="adapted")]["Hist_Yield"].mean()/1000.0
ax.axvline(ap_lo, color="#E09F3E", ls=":", lw=1.1, label="Landrace")
ax.axvline(ap_hi, color="#009E73", ls="--", lw=1.1, label="Hybrid 6-GCM")
ax.set_yticks(yz); ax.set_yticklabels([z for z in zd.index], fontsize=5.6)
ax.set_xlim(0.4, 5.45); ax.set_xlabel("Dry-grain maize yield (t ha$^{-1}$)")
ax.grid(axis="x"); panel_label(ax, "c", x=-0.28, y=1.10)
add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.0)
fig.tight_layout(rect=[0.0, 0.0, 0.99, 0.92])
save_q1(fig, "Fig11_EmpiricalEvaluation_Q1", OUT_DIR)
print("  [11/13] Fig11_EmpiricalEvaluation_Q1", flush=True)

# ==============================================================================
# FIG 12: NESTED TYPE III VARIANCE DECOMPOSITION (HORIZONTAL PAIRED BARS)
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(W_DOUBLE, 3.4), sharey=True)
keep_src = [
    ("Profile within Zone", "Profile within zone (57 df)"),
    ("Zone (elevation band)", "Elevation zone (2 df)"),
    ("GCM (climate model)", "Climate model — GCM (5 df)"),
    ("Climate horizon / SSP", "Climate horizon / SSP"),
    ("Management (sowing)", "Sowing management (1 df)"),
    ("Zone × GCM", "Zone × GCM"),
    ("GCM × Climate", "GCM × Climate"),
    ("Residual (higher-order profile × GCM × mgmt)", "Higher-order residual"),
]
ys12 = np.arange(len(keep_src))[::-1]
for ax, (cr, let) in zip(axes, [("Maize", "a"), ("Sorghum", "b")]):
    sub = var16[var16.Crop == cr].set_index("Source")
    v_abs = [float(sub.loc[k, "Abs_Share_pct"]) for k, _ in keep_src]
    v_dy  = [float(sub.loc[k, "DeltaY_Share_pct"]) for k, _ in keep_src]
    ax.barh(ys12 + 0.18, v_abs, height=0.34, color="#64748B", edgecolor="white", lw=0.4, label="Absolute yield")
    ax.barh(ys12 - 0.18, v_dy,  height=0.34, color=CROP_COLORS[cr], edgecolor="white", lw=0.4, label=f"{cr} ΔYield")
    for y_i, va, vd in zip(ys12, v_abs, v_dy):
        if vd >= 5.0:
            ax.text(vd + 0.9, y_i - 0.18, f"{vd:.1f}%", va="center", ha="left", fontsize=6.5, fontweight="bold", color=CROP_COLORS[cr])
    ax.set_yticks(ys12); ax.set_yticklabels([lbl for _, lbl in keep_src], fontsize=7.0)
    ax.set_xlim(0, 72); ax.set_xlabel("Share of Type III variance (%)")
    ax.set_title(f"{cr} (30 kg N ha$^{{-1}}$, transient CO$_2$)", fontsize=8.1, pad=22)
    ax.grid(axis="x"); panel_label(ax, let, x=-0.10 if let=="b" else -0.36, y=1.12)
    add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.9)
fig.tight_layout()
save_q1(fig, "Fig12_VarianceDecomp_Q1", OUT_DIR)
print("  [12/13] Fig12_VarianceDecomp_Q1", flush=True)

# ==============================================================================
# FIG 13: PROCESS SENSITIVITIES (6-GCM ΔT/ΔP UNSPUN vs SPUN-UP + WARMING + N-RATE)
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 3.55))

# Panel (a): 6-GCM ΔT-only vs ΔP-only vs Full SSP5-8.5 (Unspun vs 20-yr Spun-Up, Fixed Maize, 9 profiles)
ax = axes[0]
du_fx = dfac_u[(dfac_u.Management == "fixed") & (dfac_u.Zone == "All9")].iloc[0]
ds_fx = dfac_s[(dfac_s.Management == "fixed") & (dfac_s.Zone == "All9")].iloc[0]
du_mi = dfac_u[(dfac_u.Management == "fixed") & (dfac_u.Zone == "Midland")].iloc[0]
ds_mi = dfac_s[(dfac_s.Management == "fixed") & (dfac_s.Zone == "Midland")].iloc[0]
cats13 = ["ΔT only\n(All-9)", "ΔT only\n(Midland)", "ΔP only\n(All-9)", "Full SSP5\n(All-9)"]
v_un = [du_fx.dT_only_pct, du_mi.dT_only_pct, du_fx.dP_only_pct, du_fx.Full_SSP585_pct]
v_sp = [ds_fx.Spun_dT_pct, ds_mi.Spun_dT_pct, ds_fx.Spun_dP_pct, ds_fx.Spun_Full_pct]
x13 = np.arange(4)
ax.axhline(0, color="#111111", ls="--", lw=0.8)
ax.bar(x13 - 0.19, v_un, width=0.35, color="#0072B2", edgecolor="white", label="Unspun (30-yr)")
ax.bar(x13 + 0.19, v_sp, width=0.35, color="#C84B31", edgecolor="white", label="20-yr Spun-up")
for i, (vu, vs) in enumerate(zip(v_un, v_sp)):
    ax.text(i - 0.19, vu + (0.8 if vu >= 0 else -1.1), f"{vu:+.1f}", ha="center", va="bottom" if vu >= 0 else "top", fontsize=6.2, color="#0072B2", fontweight="bold")
    ax.text(i + 0.19, vs + (0.8 if vs >= 0 else -1.1), f"{vs:+.1f}", ha="center", va="bottom" if vs >= 0 else "top", fontsize=6.2, color="#C84B31", fontweight="bold")
ax.set_xticks(x13); ax.set_xticklabels(cats13, fontsize=6.7); ax.set_ylim(-30, 10)
ax.set_ylabel("Fixed maize yield shift (%)"); ax.set_title("6-GCM ΔT vs. ΔP (9 prof, 350 ppm)", fontsize=7.8, pad=24)
ax.grid(axis="y"); panel_label(ax, "a", x=-0.16, y=1.10); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.6)

# Panel (b): Pure warming (+2 C, +4 C; secondary Ens-6)
ax = axes[1]
ax.axhline(0, color="#111111", ls="--", lw=0.8)
w_ad = exp2[exp2.Management == "adapted"].groupby(["Crop", "Zone", "dT_C"], as_index=False)[["Base_Yield", "Warm_Yield"]].mean()
w_ad["Chg"] = 100.0 * (w_ad.Warm_Yield - w_ad.Base_Yield) / w_ad.Base_Yield
xz13 = np.arange(3)
for zi, (cr, dt, lbl, col, mk, filled, off) in enumerate([
    ("Maize",   2.0, "Maize +2 °C",   CROP_COLORS["Maize"],   "o", False, -0.18),
    ("Maize",   4.0, "Maize +4 °C",   CROP_COLORS["Maize"],   "o", True,  -0.06),
    ("Sorghum", 2.0, "Sorghum +2 °C", CROP_COLORS["Sorghum"], "^", False,  0.06),
    ("Sorghum", 4.0, "Sorghum +4 °C", CROP_COLORS["Sorghum"], "^", True,   0.18),
]):
    vals = [float(w_ad[(w_ad.Crop == cr) & (w_ad.Zone == z) & (w_ad.dT_C == dt)]["Chg"].iloc[0]) for z in ["Lowland", "Midland", "Highland"]]
    ax.plot(xz13 + off, vals, marker=mk, ls="none", color=col, mfc=col if filled else "white", mec=col, ms=5.2, mew=1.0, label=lbl)
    for ii, vv in enumerate(vals):
        ax.plot([ii + off, ii + off], [0, vv], color=col, lw=1.1, alpha=0.6)
ax.set_xticks(xz13); ax.set_xticklabels(["Lowland", "Midland", "Highland"])
ax.set_ylim(-20, 26); ax.set_ylabel("Yield change vs. baseline (%)")
ax.set_title("Pure warming (Ens-6, 9 prof)", fontsize=7.8, pad=31)
ax.grid(axis="y"); panel_label(ax, "b", x=-0.16, y=1.12); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.3)

# Panel (c): Maize N-rate sensitivity (0, 30 split, 100 split under SSP5-8.5 adapted, Ens-6)
ax = axes[2]
ax.axhline(0, color="#111111", ls="--", lw=0.8)
e3_ad = exp3[exp3.Management == "adapted"].groupby(["Zone", "Scenario", "N_Regime"], as_index=False)["Mean_Yield"].mean()
e3_b = e3_ad[e3_ad.Scenario == "baseline"].set_index(["Zone", "N_Regime"])["Mean_Yield"]
e3_f = e3_ad[e3_ad.Scenario == "ssp585_end"].set_index(["Zone", "N_Regime"])["Mean_Yield"]
for ni, (nr, lbl, col) in enumerate([("0N", "0 kg N", "#C84B31"), ("30N_split", "30 kg N", "#E09F3E"), ("100N_split", "100 kg N", "#009E73")]):
    vals = [100.0 * (e3_f[(z, nr)] - e3_b[(z, nr)]) / e3_b[(z, nr)] for z in ["Lowland", "Midland", "Highland"]]
    ax.bar(xz13 + (ni - 1) * 0.25, vals, width=0.23, color=col, edgecolor="white", label=lbl)
ax.set_xticks(xz13); ax.set_xticklabels(["Lowland", "Midland", "Highland"])
ax.set_ylim(-34, 12); ax.set_ylabel("SSP5-8.5 yield change (%)")
ax.set_title("Maize N-rate check (Ens-6, 9 prof)", fontsize=7.8, pad=24)
ax.grid(axis="y"); panel_label(ax, "c", x=-0.16, y=1.10); add_outside_legend(ax, ncol=3, y=1.01, fontsize=6.5)

fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.94])
save_q1(fig, "Fig13_ProcessSensitivities_Q1", OUT_DIR)
print("  [13/13] Fig13_ProcessSensitivities_Q1", flush=True)
print("ALL 13 PAPER 1 Q1 MAIN FIGURES GENERATED!")
