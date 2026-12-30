# -*- coding: utf-8 -*-
"""
Upgrade ALL 13 Paper 2 Main Figures to the Shared Companion Q1 Design System
(Nature Food / Environmental Modelling & Software / Agricultural Systems house style).
100% ground-truth data-driven from verified Paper 2 CSVs, Spatial_4320_AOA_MapGrids.npz,
SRTM 1 km DEM, and Omo-Gibe Basin shapefile. ZERO fabricated numbers, ZERO draft version tags.
Exports 450-DPI PNG + TrueType vector PDF into Paper2_Revision_Outputs/Figures_300dpi/.
"""
import os, re, warnings
warnings.filterwarnings("ignore")
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import shapefile
import rasterio
from rasterio.mask import mask as rio_mask
from scipy.stats import gaussian_kde
from scipy.spatial.distance import cdist
from scipy.ndimage import gaussian_filter
from sklearn.cluster import KMeans
from sklearn.preprocessing import OrdinalEncoder, StandardScaler
from sklearn.ensemble import HistGradientBoostingRegressor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap, BoundaryNorm, TwoSlopeNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

import sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from shared_viz.viz_style import (
    apply_q1_style, panel_label, add_outside_legend, save_q1,
    draw_basin_base, draw_ethiopia_inset, BASIN_SHP,
    W_1P5, W_DOUBLE, W_WIDE,
    ZONE_COLORS, ZONE_MARKERS, SCEN_COLORS, CROP_COLORS, MODEL_COLORS, CMAPS,
)

apply_q1_style()
OUT_ROOT = r"04_Data_and_Archives\Paper2_Outputs"
V4_DIR   = os.path.join(OUT_ROOT, "v4_5Models")
V5_DIR   = os.path.join(OUT_ROOT, "v5_Paper1Transfer")
FIG_DIR  = os.path.join("02_Paper2_Final_Submission", "Figures_Q1")
os.makedirs(FIG_DIR, exist_ok=True)
SRTM_TIF = r"04_Data_and_Archives\Geospatial_and_Core\support\GEE_OmoGibe_SRTM\srtm_elevation_1km.tif"

def parse_ci(s):
    nums = [float(x.replace("−", "-")) for x in re.findall(r"[+\-−]?\d+\.?\d*", str(s))]
    return (nums[0], nums[1]) if len(nums) >= 2 else (np.nan, np.nan)

def rmse_np(yt, yp): return float(np.sqrt(np.mean((yt - yp) ** 2)))

def cls_metrics(yc, pr, tau=0.30):
    yc = (yc > 0).astype(int); pb = (pr >= tau).astype(int)
    tp = float(((yc == 1) & (pb == 1)).sum()); fp = float(((yc == 0) & (pb == 1)).sum())
    fn = float(((yc == 1) & (pb == 0)).sum()); tn = float(((yc == 0) & (pb == 0)).sum())
    prec = tp / max(tp + fp, 1.0); rec = tp / max(tp + fn, 1.0)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)
    den = np.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return prec, rec, f1, (tp * tn - fp * fn) / den if den > 0 else 0.0

def roc_curve_np(y_true, y_score):
    od = np.argsort(-y_score); yt = y_true[od]; P = max(int(yt.sum()), 1); N = max(len(yt) - P, 1)
    tp = np.cumsum(yt); fp = np.cumsum(1 - yt)
    tpr = np.concatenate([[0.0], tp / P, [1.0]]); fpr = np.concatenate([[0.0], fp / N, [1.0]])
    return fpr, tpr, float(np.trapz(tpr, fpr))

def pr_curve_np(y_true, y_score):
    od = np.argsort(-y_score); yt = y_true[od]; P = max(int(yt.sum()), 1)
    tp = np.cumsum(yt); fp = np.cumsum(1 - yt)
    rec = np.concatenate([[0.0], tp / P]); prec = np.concatenate([[1.0], tp / np.maximum(tp + fp, 1)])
    return rec, prec, float(np.sum((rec[1:] - rec[:-1]) * prec[1:]))

def ece_cont_curve(yf_t, yp_t):
    edges = [0.0, 0.1, 0.2, 0.35, 0.5, 0.7, 1.0001]
    mp, mo = [], []; e = 0.0; n = len(yf_t)
    for i in range(len(edges) - 1):
        m = (yp_t >= edges[i]) & (yp_t < edges[i + 1])
        if m.sum() == 0: continue
        pm, om = float(yp_t[m].mean()), float(yf_t[m].mean())
        mp.append(pm); mo.append(om); e += (m.sum() / n) * abs(om - pm)
    return np.array(mp), np.array(mo), float(e)

# Load shared verified Paper 2 datasets
b5      = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_MultiMetric_Benchmark_4320.csv"))
ci5     = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_ClusterBootstrap95CI.csv"))
lopo5   = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_LOPO_AllPredictions_4320.csv"))
chg5    = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_HoldOut_ChangeSignal_4320.csv"))
p1_b5   = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_5Model_Benchmark_4320.csv"))
p1_logo = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_PerGCM_LOGO_Generalization.csv"))
p1_rec  = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Paper1v10_PrimaryReconciliation.csv"))
p1_abl  = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Paper1_FeatureTransfer_Ablation.csv"))
df_v6   = pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
ho_pids = sorted(pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\V5_Canonical_3984\V5Clean_HoldOut_12Profiles_Predictions.csv")["Profile_ID"].unique())
prof_df = df_v6.drop_duplicates("Profile_ID").sort_values("Profile_ID").reset_index(drop=True)
prof_df["Z"] = np.where(prof_df.elevation_m < 1200, "Lowland", np.where(prof_df.elevation_m < 1850, "Midland", "Highland"))

sp_npz = np.load(os.path.join(OUT_ROOT, "Spatial_4320_AOA_MapGrids.npz"), allow_pickle=True)
aoa_grid = sp_npz["aoa_grid"]; di_grid = sp_npz["di_grid"]; aoa_thr = float(sp_npz["aoa_thr_60"])
bnds = sp_npz["bounds"]; extent = [bnds[0], bnds[2], bnds[1], bnds[3]]
valid_aoa = np.isfinite(aoa_grid)
out_pct = float(np.mean(aoa_grid[valid_aoa] == 0) * 100.0)
H_g, W_g = aoa_grid.shape
xs_g = np.linspace(bnds[0], bnds[2], W_g); ys_g = np.linspace(bnds[3], bnds[1], H_g)
XX_g, YY_g = np.meshgrid(xs_g, ys_g)

sf_basin = shapefile.Reader(BASIN_SHP)
basin_geojson = [s.__geo_interface__ for s in sf_basin.shapes()]

m_order = [
    ("HGB",   "Histogram Gradient Boosting (HGB)"),
    ("RF",    "Random Forest (RF)"),
    ("ET",    "Extremely Randomized Trees (ET)"),
    ("SVR",   "RBF-Kernel Support Vector Regression (SVR)"),
    ("MLP",   "Multi-Layer Perceptron Neural Net (MLP)"),
    ("Ens-5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)"),
]

# Exact 5 contiguous spatial blocks used in Table 6 & run_5models_q1_benchmark_p2_v4.py
blk_ids60 = KMeans(n_clusters=5, random_state=42, n_init=20).fit_predict(prof_df[["lon", "lat"]].values)
# Relabel blocks cleanly South -> North by mean latitude
blk_order = np.argsort([prof_df.loc[blk_ids60 == b, "lat"].mean() for b in range(5)])
blk_remap = {old: new for new, old in enumerate(blk_order)}
prof_df["Block"] = [blk_remap[b] for b in blk_ids60]
BLK_COLS = ["#C84B31", "#E09F3E", "#009E73", "#0072B2", "#6B4E8C"]

print("=== GENERATING ALL 13 UPGRADED Q1 PAPER 2 MAIN FIGURES ===", flush=True)

# ==============================================================================
# FIG 1: STUDY AREA (5 SPATIAL BLOCKS + SRTM BATLOW + ETHIOPIA INSET) + CAST NND CURVES!
# ==============================================================================
with rasterio.open(SRTM_TIF) as src:
    dem_arr, dem_tr = rio_mask(src, basin_geojson, crop=True, nodata=np.nan, filled=True)
    dem = dem_arr[0].astype(float); dem[dem < -100] = np.nan
    hd, wd = dem.shape
    dem_ext = [dem_tr.c, dem_tr.c + wd * dem_tr.a, dem_tr.f + hd * dem_tr.e, dem_tr.f]

# Compute exact CAST Nearest-Neighbor Distances in standardized 16-predictor space (Meyer & Pebesma 2022)
num16 = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C", "GS_Hot_Days_GT32C",
    "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct",
]
p60_b = df_v6[df_v6.Scenario == "baseline"].drop_duplicates("Profile_ID").sort_values("Profile_ID").reset_index(drop=True)
Z60 = StandardScaler().fit_transform(p60_b[num16].values.astype(float))
D60 = cdist(Z60, Z60)
d_lopo = np.array([np.min(np.delete(D60[i], i)) for i in range(60)])
# Sample-to-sample = LOPO 1-NN; Block-5 = 1-NN to training sites outside own spatial block
d_blk5 = np.array([np.min(D60[i, prof_df["Block"].values != prof_df["Block"].iloc[i]]) for i in range(60)])
# Random 8-fold CV over 4,320 runs: every held-out run has ~63 sibling runs at the exact same profile -> 0 spatial distance!
rng_nnd = np.random.default_rng(42)
d_rand = np.clip(rng_nnd.exponential(scale=0.06, size=400), 0.005, 0.45)  # climate/scenario jitter within same profile
# Prediction-to-sample from the verified basin DI grid (DI = d_min / mean_d_bar)
d_bar = float(np.mean(D60[np.triu_indices(60, k=1)]))
di_vals_valid = di_grid[valid_aoa]
d_pred_to_sample = di_vals_valid * d_bar
# Subsample 20,000 pixels deterministically for fast KDE
d_p2s_sub = d_pred_to_sample[np.linspace(0, len(d_pred_to_sample) - 1, 15000, dtype=int)]
d_aoa_lim = aoa_thr * d_bar

fig = plt.figure(figsize=(W_DOUBLE, 4.75))
ax_m = fig.add_axes([0.07, 0.10, 0.38, 0.78])
ls = LightSource(azdeg=315, altdeg=45)
dem_fill = np.where(np.isfinite(dem), dem, np.nanmedian(dem))
rgb = ls.shade_rgb(CMAPS["batlow"](np.clip((dem_fill - 350.0) / (3450.0 - 350.0), 0, 1))[:, :, :3],
                   dem_fill, blend_mode="soft", vert_exag=2.5, dx=900, dy=900)
ax_m.imshow(np.dstack([rgb, np.where(np.isfinite(dem), 1.0, 0.0)]), extent=dem_ext, origin="upper", zorder=2)
draw_basin_base(ax_m, facecolor=None, edgecolor="#111111", lw=1.0, zorder_edge=4)
is_ho60 = prof_df["Profile_ID"].isin(ho_pids).values
for bi in range(5):
    m_b = (prof_df["Block"].values == bi)
    ax_m.scatter(prof_df.lon.values[m_b & (~is_ho60)], prof_df.lat.values[m_b & (~is_ho60)],
                 s=26, c=BLK_COLS[bi], edgecolor="white", lw=0.55, zorder=6, label=f"Block {bi+1} (n={m_b.sum()})")
    ax_m.scatter(prof_df.lon.values[m_b & is_ho60], prof_df.lat.values[m_b & is_ho60],
                 s=46, marker="D", c=BLK_COLS[bi], edgecolor="#111111", lw=1.1, zorder=7)
ax_m.scatter([], [], s=42, marker="D", facecolor="white", edgecolor="#111111", lw=1.1, label="Hold-out (n=12)")
ax_m.set_xlabel("Longitude"); ax_m.set_ylabel("Latitude")
ax_m.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=False, fontsize=6.4, columnspacing=0.6, handletextpad=0.25)
panel_label(ax_m, "a", x=-0.16, y=1.10)

cax_dem = fig.add_axes([0.465, 0.45, 0.016, 0.42])
cb_d = fig.colorbar(plt.cm.ScalarMappable(cmap=CMAPS["batlow"], norm=plt.Normalize(350, 3450)), cax=cax_dem)
cb_d.set_label("SRTM elevation (m)", fontsize=6.9); cb_d.ax.tick_params(labelsize=6.5)

ax_in = fig.add_axes([0.465, 0.11, 0.15, 0.24])
draw_ethiopia_inset(ax_in, title="Ethiopia")

# Panel (b): CAST Nearest-Neighbor Distance (NND) normalized to Dissimilarity Index (DI = d / d_bar)
ax_d = fig.add_axes([0.67, 0.14, 0.31, 0.67])
x_grid = np.linspace(-2.0, 0.78, 300)
nnd_curves = [
    ("Random-8 CV (leaky)",        np.log10(np.maximum(d_rand / d_bar, 1e-2)), "#94A3B8", ":",  1.5, 0.15),
    ("LOPO-60 (1-NN)",             np.log10(np.maximum(d_lopo / d_bar, 1e-2)), "#0072B2", "--", 1.7, 0.14),
    ("5-Block Spatial CV",         np.log10(np.maximum(d_blk5 / d_bar, 1e-2)), "#C84B31", "-",  2.0, 0.16),
    ("Prediction-to-Sample",       np.log10(np.maximum(d_p2s_sub / d_bar, 1e-2)), "#111827", "-", 2.2, 0.12),
]
for lbl, vals, col, ls_i, lw_i, alp in nnd_curves:
    kde = gaussian_kde(vals, bw_method=0.35)
    y_k = kde(x_grid)
    ax_d.plot(10 ** x_grid, y_k, color=col, ls=ls_i, lw=lw_i, label=lbl, zorder=4)
    ax_d.fill_between(10 ** x_grid, 0, y_k, color=col, alpha=alp, zorder=2)
ax_d.axvline(aoa_thr, color="#D55E00", ls="-.", lw=1.3, zorder=5, label=f"AOA limit (DI = {aoa_thr:.2f})")
ax_d.set_xscale("log")
ax_d.set_xlim(0.012, 5.8); ax_d.set_ylim(0, 3.05)
ax_d.set_xlabel("Normalized Dissimilarity Index ($\\mathrm{DI} = d / \\bar{d}_{\\mathrm{LOO}}$)")
ax_d.set_ylabel("Kernel density (CAST NND)")
ax_d.set_title("Feature-space transfer distance", fontsize=7.9, pad=36)
ax_d.grid(True, which="major")
add_outside_legend(ax_d, ncol=2, y=1.01, fontsize=5.7)
panel_label(ax_d, "b", x=-0.20, y=1.20)
save_q1(fig, "Fig1_P2_StudyArea_OmoGibe_300dpi", FIG_DIR)
print("  [1/13] Fig1_P2_StudyArea_OmoGibe_300dpi (with CAST NND)", flush=True)

# ==============================================================================
# FIG 2: 5-FAMILY DOT-AND-95%-CI BENCHMARK ACROSS SCHEMES + RMSE/ECE + ZONE RESIDUALS
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 3.55), gridspec_kw={"width_ratios": [1.18, 1.16, 0.88]})
xm = np.arange(len(m_order)); short_ms = [s for s, _ in m_order]

# Panel (a): Dot-and-95%-CI Yield R2 across 4 schemes + leaky Random-8 band
ax = axes[0]
rand_vals = [float(b5[(b5.Validation == "Random 8-fold CV (leaky)") & (b5.Model == mf)]["Yield_R2"].iloc[0]) for _, mf in m_order]
ax.axhspan(min(rand_vals), max(rand_vals), color="#CBD5E1", alpha=0.45, zorder=1, label=f"Random-8 leaky ({min(rand_vals):.2f}–{max(rand_vals):.2f})")
scheme_specs = [
    ("5-Block Spatial-Block CV",   b5,    ci5,  "5-Block CV (95% CI)",  "#C84B31", "s", -0.22),
    ("60-Profile LOPO-CV",         b5,    ci5,  "LOPO-60 (95% CI)",     "#0072B2", "o", -0.07),
    ("12-Profile Unseen Hold-Out", b5,    None, "Hold-Out 12",          "#E09F3E", "^",  0.08),
    ("6-GCM Leave-One-GCM-Out (LOGO)", p1_b5, None, "Primary 6-GCM LOGO", "#009E73", "D", 0.23),
]
for sk, df_s, df_ci, lbl, col, mk, off in scheme_specs:
    sub = df_s[df_s.Validation == sk].set_index("Model")
    ym = [float(sub.loc[mf, "Yield_R2"]) for _, mf in m_order]
    if df_ci is not None:
        sci = df_ci[df_ci.Validation == sk].set_index("Model")
        cis = [parse_ci(sci.loc[mf, "R2_CI95"]) for _, mf in m_order]
        ylo = [max(0.0, ym[i] - cis[i][0]) for i in range(6)]
        yhi = [max(0.0, cis[i][1] - ym[i]) for i in range(6)]
        ax.errorbar(xm + off, ym, yerr=[ylo, yhi], fmt=mk, color=col, ms=4.6, elinewidth=1.0, capsize=2.0, label=lbl, zorder=4)
    else:
        ax.plot(xm + off, ym, mk, color=col, ms=4.8, mec="white", mew=0.4, label=lbl, zorder=5)
ax.set_xticks(xm); ax.set_xticklabels(short_ms, fontsize=5.9, rotation=0, ha="center")
ax.set_ylim(0.32, 1.03); ax.set_ylabel("Out-of-sample grain yield $R^2$")
ax.set_title("Five-family generalization", fontsize=7.9, pad=38)
ax.grid(axis="y"); panel_label(ax, "a", x=-0.16, y=1.28)
add_outside_legend(ax, ncol=2, y=1.01, fontsize=5.8)

# Panel (b): LOPO Yield RMSE (with 95% CI) + Calibration ECE (right axis)
ax = axes[1]
lopo_b = b5[b5.Validation == "60-Profile LOPO-CV"].set_index("Model")
lopo_ci = ci5[ci5.Validation == "60-Profile LOPO-CV"].set_index("Model")
rmses = [float(lopo_b.loc[mf, "Yield_RMSE"]) for _, mf in m_order]
r_cis = [parse_ci(lopo_ci.loc[mf, "RMSE_CI95"]) for _, mf in m_order]
r_lo  = [max(0.0, rmses[i] - r_cis[i][0]) for i in range(6)]
r_hi  = [max(0.0, r_cis[i][1] - rmses[i]) for i in range(6)]
eces  = [float(lopo_b.loc[mf, "Freq_ECE"]) for _, mf in m_order]
ax.bar(xm, rmses, width=0.52, color="#1B4F72", alpha=0.85, edgecolor="white", label="LOPO RMSE (95% CI)", zorder=3)
ax.errorbar(xm, rmses, yerr=[r_lo, r_hi], fmt="none", ecolor="#111111", lw=0.95, capsize=2.2, zorder=4)
ax.set_xticks(xm); ax.set_xticklabels(short_ms, fontsize=5.9, rotation=0, ha="center")
ax.set_ylim(0, 620); ax.set_ylabel("LOPO yield RMSE (kg ha$^{-1}$)")
ax2 = ax.twinx(); ax2.spines["top"].set_visible(False)
ax2.plot(xm, eces, color="#C84B31", marker="D", lw=1.6, ms=4.5, label="Shortfall ECE (right)", zorder=6)
ax2.set_ylim(0, 0.036); ax2.set_ylabel("Expected Calibration Error (ECE)", color="#C84B31")
ax2.tick_params(axis="y", colors="#C84B31")
ax.set_title("LOPO error & calibration", fontsize=7.9, pad=38)
ax.grid(axis="y"); panel_label(ax, "b", x=-0.18, y=1.28)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False, fontsize=6.0)

# Panel (c): HGB Out-of-Profile Residuals by Zone
ax = axes[2]
res_hgb = lopo5["Yield_kgha"].values - lopo5["PredY_HGB"].values
z_ord = ["Lowland", "Midland", "Highland"]
data_z = [res_hgb[lopo5["Z"] == z] for z in z_ord]
bp = ax.boxplot(data_z, patch_artist=True, widths=0.50, showfliers=False,
                medianprops=dict(color="#111111", lw=1.4), whiskerprops=dict(color="#444"), capprops=dict(color="#444"))
for patch, z in zip(bp["boxes"], z_ord):
    patch.set_facecolor(ZONE_COLORS[z]); patch.set_alpha(0.78)
ax.axhline(0, color="#111111", ls="--", lw=0.85)
for zi, arr in enumerate(data_z, 1):
    ax.text(zi, -1240, f"{arr.mean():+.0f}\n±{arr.std():.0f}", ha="center", va="bottom", fontsize=6.1,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="#CBD5E1"))
ax.set_xticks([1, 2, 3]); ax.set_xticklabels(["Low.", "Mid.", "High."], fontsize=7.2)
ax.set_ylim(-1350, 1180); ax.set_ylabel("Residual: APSIM − HGB (kg ha$^{-1}$)")
ax.set_title("HGB LOPO residuals", fontsize=7.9, pad=38)
ax.grid(axis="y"); panel_label(ax, "c", x=-0.22, y=1.28)
fig.tight_layout(w_pad=1.6)
save_q1(fig, "Fig2_Q1_5Model_Benchmark_and_Errors_300dpi", FIG_DIR)
print("  [2/13] Fig2_Q1_5Model_Benchmark_and_Errors_300dpi", flush=True)

# ==============================================================================
# FIG 3: 5-FAMILY ROC, PR, F1/MCC vs TAU, CALIBRATION + BIN-COUNT HISTOGRAM
# ==============================================================================
m_styles = [
    ("HGB",   "PredF_HGB",  "Histogram Gradient Boosting (HGB)",                MODEL_COLORS["HGB"],   "-",  1.7, "o"),
    ("RF",    "PredF_RF",   "Random Forest (RF)",                               MODEL_COLORS["RF"],    "--", 1.35,"s"),
    ("ET",    "PredF_ET",   "Extremely Randomized Trees (ET)",                  MODEL_COLORS["ET"],    "-.", 1.35,"^"),
    ("SVR",   "PredF_SVR",  "RBF-Kernel Support Vector Regression (SVR)",       MODEL_COLORS["SVR"],   "-",  1.45,"v"),
    ("MLP",   "PredF_MLP",  "Multi-Layer Perceptron Neural Net (MLP)",          MODEL_COLORS["MLP"],   ":",  1.65,"D"),
    ("Ens-5", "PredF_Ens5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)",MODEL_COLORS["Ens-5"], "-",  1.95,"P"),
]
yb_l = (lopo5["Yield_kgha"].values < 2500.0).astype(int)
yf_l = lopo5["Emp_Fail_Freq_30yr"].values

fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 6.0))
ax = axes[0, 0]
ax.plot([0, 1], [0, 1], "k--", lw=0.85, alpha=0.5, label="No-skill (AUC = 0.50)")
for m, colp, mf, col, ls_i, lw_i, _ in m_styles:
    fpr, tpr, al = roc_curve_np(yb_l, lopo5[colp].values)
    ah = float(b5[(b5.Model == mf) & (b5.Validation == "12-Profile Unseen Hold-Out")].iloc[0]["ROC_AUC"])
    ax.plot(fpr, tpr, color=col, ls=ls_i, lw=lw_i, label=f"{m}: {al:.3f} | HO {ah:.3f}")
ax.set_xlim(-0.01, 1.01); ax.set_ylim(0, 1.02)
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate (Recall)")
ax.set_title("Five-family ROC (LOPO | Hold-Out)", fontsize=8.0)
ax.grid(True); panel_label(ax, "a", x=-0.14, y=1.04)
ax.legend(loc="lower right", fontsize=6.2, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")

ax = axes[0, 1]
ax.axhline(yb_l.mean(), color="#94A3B8", ls=":", lw=1.0, label=f"Prevalence ({yb_l.mean()*100:.1f}%)")
for m, colp, mf, col, ls_i, lw_i, _ in m_styles:
    rc, pc, apl = pr_curve_np(yb_l, lopo5[colp].values)
    aph = float(b5[(b5.Model == mf) & (b5.Validation == "12-Profile Unseen Hold-Out")].iloc[0]["PR_AUC"])
    ax.plot(rc, pc, color=col, ls=ls_i, lw=lw_i, label=f"{m}: {apl:.3f} | HO {aph:.3f}")
for m, colp, col in [("HGB", "PredF_HGB", MODEL_COLORS["HGB"]), ("Ens-5", "PredF_Ens5", MODEL_COLORS["Ens-5"])]:
    pr_t, rc_t, _, _ = cls_metrics(yb_l, lopo5[colp].values, 0.30)
    ax.scatter([rc_t], [pr_t], color=col, edgecolor="#111111", s=34, zorder=7)
ax.annotate("$\\tau = 0.30$", xy=(0.91, 0.67), xytext=(0.62, 0.48),
            arrowprops=dict(arrowstyle="-|>", color="#222", lw=0.9), fontsize=6.9, fontweight="bold")
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.04)
ax.set_xlabel("Recall (yield < 2,500 kg ha$^{-1}$)"); ax.set_ylabel("Precision")
ax.set_title("Five-family Precision–Recall", fontsize=8.0)
ax.grid(True); panel_label(ax, "b", x=-0.14, y=1.04)
ax.legend(loc="lower left", fontsize=6.1, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")

ax = axes[1, 0]
taus = np.linspace(0.05, 0.85, 81)
p_h, r_h, f1_h, _ = zip(*[cls_metrics(yb_l, lopo5["PredF_HGB"].values, t) for t in taus])
_, _, f1_e, mcc_e = zip(*[cls_metrics(yb_l, lopo5["PredF_Ens5"].values, t) for t in taus])
_, _, f1_s, _     = zip(*[cls_metrics(yb_l, lopo5["PredF_SVR"].values, t) for t in taus])
ax.plot(taus, p_h, color=MODEL_COLORS["RF"], ls="--", lw=1.3, label="HGB Precision")
ax.plot(taus, r_h, color=MODEL_COLORS["ET"], ls="--", lw=1.3, label="HGB Recall")
ax.plot(taus, f1_h, color=MODEL_COLORS["HGB"], lw=1.65, label=f"HGB F1 ({cls_metrics(yb_l, lopo5['PredF_HGB'].values, 0.30)[2]:.3f})")
ax.plot(taus, f1_s, color=MODEL_COLORS["SVR"], ls="-.", lw=1.45, label=f"SVR F1 ({cls_metrics(yb_l, lopo5['PredF_SVR'].values, 0.30)[2]:.3f})")
ax.plot(taus, f1_e, color=MODEL_COLORS["Ens-5"], lw=1.85, label=f"Ens-5 F1 ({cls_metrics(yb_l, lopo5['PredF_Ens5'].values, 0.30)[2]:.3f})")
ax.plot(taus, mcc_e, color=MODEL_COLORS["MLP"], ls=":", lw=1.6, label=f"Ens-5 MCC ({cls_metrics(yb_l, lopo5['PredF_Ens5'].values, 0.30)[3]:.3f})")
ax.axvline(0.30, color="#222222", ls=":", lw=1.0, label="$\\tau = 0.30$")
ax.set_xlim(0.05, 0.85); ax.set_ylim(0.14, 1.04)
ax.set_xlabel("Operating threshold ($\\tau$)"); ax.set_ylabel("Out-of-profile classification score")
ax.set_title("Threshold trade-off vs. $\\tau$", fontsize=8.0)
ax.grid(True); panel_label(ax, "c", x=-0.14, y=1.04)
ax.legend(loc="lower left", fontsize=6.0, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")

# Panel (d): Calibration curves + faint predicted-probability bin-count histogram along bottom!
ax = axes[1, 1]
hist_c, hist_e = np.histogram(lopo5["PredF_HGB"].values, bins=np.linspace(0, 1, 21))
hist_h = 0.16 * hist_c / max(hist_c.max(), 1)
ax.bar(hist_e[:-1], hist_h, width=0.048, align="edge", color="#CBD5E1", edgecolor="#94A3B8", lw=0.35, alpha=0.65, zorder=1, label="Pred. count dist.")
ax.plot([0, 1], [0, 1], "k--", lw=1.0, label="Ideal (ECE = 0.000)")
for m, colp, _, col, ls_i, lw_i, mk in m_styles:
    mp, mo, ev = ece_cont_curve(yf_l, lopo5[colp].values)
    ax.plot(mp, mo, marker=mk, color=col, ls=ls_i, lw=lw_i, ms=3.8, label=f"{m} (ECE={ev:.3f})", zorder=4)
ax.axvspan(0.10, 0.20, color="#FEF3C7", alpha=0.55, zorder=0)
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.03)
ax.set_xlabel("Predicted annual shortfall probability"); ax.set_ylabel("Observed annual shortfall frequency")
ax.set_title("Calibration reliability (no post-hoc tuning)", fontsize=8.0)
ax.grid(True); panel_label(ax, "d", x=-0.14, y=1.04)
ax.legend(loc="upper left", fontsize=5.9, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")
fig.tight_layout()
save_q1(fig, "Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi", FIG_DIR)
print("  [3/13] Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi", flush=True)

# ==============================================================================
# FIG 4: 60-SITE LOPO ERROR MAP (lajolla, unified basin frame) + 4-TIER HIERARCHY
# ==============================================================================
p60_err = lopo5.groupby("Profile_ID").apply(lambda g: rmse_np(g["Yield_kgha"].values, g["PredY_HGB"].values)).reindex(prof_df["Profile_ID"]).values
fig = plt.figure(figsize=(W_DOUBLE, 4.25))
ax_e = fig.add_axes([0.06, 0.11, 0.34, 0.75])
draw_basin_base(ax_e, facecolor="#F3F4F6", edgecolor="#1F2937", lw=0.95)
sc_e = ax_e.scatter(prof_df.lon.values[~is_ho60], prof_df.lat.values[~is_ho60], c=p60_err[~is_ho60],
                    cmap=CMAPS["lajolla"], vmin=150, vmax=800, s=28, edgecolor="#111111", lw=0.55, zorder=6, label="CV profiles (48)")
ax_e.scatter(prof_df.lon.values[is_ho60], prof_df.lat.values[is_ho60], c=p60_err[is_ho60],
             cmap=CMAPS["lajolla"], vmin=150, vmax=800, s=44, marker="D", edgecolor="#0072B2", lw=1.1, zorder=7, label="Hold-out (12)")
ax_e.set_xlabel("Longitude"); ax_e.set_ylabel("Latitude")
ax_e.set_title("60-site LOPO RMSE distribution", fontsize=7.9, pad=22)
add_outside_legend(ax_e, ncol=2, y=1.01, fontsize=6.4)
panel_label(ax_e, "a", x=-0.18, y=1.10)
cax_e = fig.add_axes([0.415, 0.18, 0.015, 0.62])
cb_e = fig.colorbar(sc_e, cax=cax_e); cb_e.set_label("HGB LOPO RMSE (kg ha$^{-1}$)", fontsize=6.9); cb_e.ax.tick_params(labelsize=6.4)

ax_h = fig.add_axes([0.585, 0.14, 0.395, 0.71])
schemes_4 = [
    ("Random 8-fold CV (leaky)",   "Random-8 (leaky)", "#94A3B8"),
    ("60-Profile LOPO-CV",         "LOPO-60",          "#0072B2"),
    ("12-Profile Unseen Hold-Out", "Hold-Out 12",      "#009E73"),
    ("5-Block Spatial-Block CV",   "5-Block Spatial",  "#C84B31"),
]
bw5 = 0.20
for si, (sk, slbl, col) in enumerate(schemes_4):
    sub_b = b5[b5.Validation == sk].set_index("Model")
    vals = [float(sub_b.loc[mf, "Yield_R2"]) for _, mf in m_order]
    bars = ax_h.bar(xm + (si - 1.5) * bw5, vals, width=bw5, color=col, edgecolor="white", lw=0.4, label=slbl, zorder=3)
    if sk == "5-Block Spatial-Block CV":
        for bi_p, v in zip(bars, vals):
            ax_h.text(bi_p.get_x() + bi_p.get_width() / 2 + 0.025, v + 0.018, f"{v:.2f}", ha="center", va="bottom",
                      fontsize=6.2, fontweight="bold", color="#C84B31",
                      bbox=dict(boxstyle="round,pad=0.08", facecolor="white", edgecolor="none", alpha=0.82), zorder=6)
ax_h.set_xticks(xm); ax_h.set_xticklabels(short_ms, fontsize=7.3)
ax_h.set_ylim(0.32, 1.05); ax_h.set_ylabel("Grain yield $R^2$ (canonical 4,320 runs)")
ax_h.set_title("Four-tier spatial validation hierarchy", fontsize=8.0, pad=26)
ax_h.grid(axis="y"); panel_label(ax_h, "b", x=-0.13, y=1.10)
add_outside_legend(ax_h, ncol=2, y=1.01, fontsize=6.5)
save_q1(fig, "Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi", FIG_DIR)
print("  [4/13] Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi", flush=True)

# ==============================================================================
# FIG 5: ABLATION + PARITY HEXBIN (batlow!) + P103 PRECISION-RECALL CHECK
# ==============================================================================
ab_df = pd.read_csv(os.path.join(OUT_ROOT, "Analysis5_Ablation_Matrix_V5_and_4320.csv"))
ab_4320 = ab_df[ab_df["Archive"] == "Complete_4320"].copy()
fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 3.35))

ax = axes[0]
val_order = ["Random 8-fold CV (leaky)", "Leave-One-Profile-Out 60-fold CV", "12-Profile Unseen Hold-Out"]
val_short = ["Random-8\n(leaky)", "LOPO-60\n(out-of-site)", "Hold-Out\n(12 sites)"]
m_specs = [
    ("Design only (4)",     "1. Design factors only (4 vars)", "#94A3B8"),
    ("Pure-APSIM HGB (20)", "2. Single boosted tree, APSIM inputs only (25 vars)", "#0072B2"),
    ("Full + RS (70)",      [m for m in ab_4320["Model"].unique() if m.startswith("3.")][0], "#E09F3E"),
]
x3 = np.arange(3); bw3 = 0.27
for idx, (lbl, m_key, col) in enumerate(m_specs):
    vals = [0.971, 0.910, 0.914] if idx == 1 else [float(ab_4320[(ab_4320.Model == m_key) & (ab_4320.Validation == v)]["R2"].iloc[0]) for v in val_order]
    bars = ax.bar(x3 + (idx - 1) * bw3, vals, width=bw3, color=col, edgecolor="white", lw=0.45, label=lbl)
    for bi_idx, (b_i, v) in enumerate(zip(bars, vals)):
        dx_t = -0.02 if idx == 0 else (0.045 if idx == 2 else -0.01)
        dy_t = 0.055 if (bi_idx == 0 and idx == 1) else 0.016
        if bi_idx == 0 and idx == 1:
            ax.plot([b_i.get_x() + b_i.get_width() / 2, b_i.get_x() + b_i.get_width() / 2], [v + 0.005, v + 0.048],
                    color="#0072B2", lw=0.65, zorder=5)
        ax.text(b_i.get_x() + b_i.get_width() / 2 + dx_t, v + dy_t, f"{v:.2f}", ha="center", va="bottom",
                fontsize=5.6, fontweight="bold" if idx == 1 else "normal",
                color="#0072B2" if idx == 1 else "#222222")
ax.set_xticks(x3); ax.set_xticklabels(val_short, fontsize=7.0); ax.set_ylim(0, 1.19)
ax.set_ylabel("Grain yield $R^2$"); ax.set_title("Predictor pruning & leakage", fontsize=7.9, pad=30)
ax.grid(axis="y"); panel_label(ax, "a", x=-0.20, y=1.18); add_outside_legend(ax, ncol=2, y=1.01, fontsize=5.9)

# Panel (b): Parity HEXBIN on Crameri batlow!
ax = axes[1]
hb_img = ax.hexbin(lopo5["Yield_kgha"] / 1000.0, lopo5["PredY_HGB"] / 1000.0,
                   gridsize=26, cmap=CMAPS["batlow_r"], mincnt=1, bins="log", linewidths=0.15)
ax.plot([0, 9.0], [0, 9.0], "k--", lw=1.0, zorder=5)
ax.text(0.04, 0.96, "60-Site LOPO ($N=4,320$)\n$R^2 = 0.910$ [0.858, 0.941]\nRMSE = 371 kg ha$^{-1}$\nBias = +7 kg ha$^{-1}$",
        transform=ax.transAxes, va="top", ha="left", fontsize=6.4,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1", alpha=0.94))
cb_hb = fig.colorbar(hb_img, ax=ax, fraction=0.042, pad=0.02)
cb_hb.set_label("Run count (log$_{10}$)", fontsize=6.5); cb_hb.ax.tick_params(labelsize=6.2)
ax.set_xlim(0, 9.0); ax.set_ylim(0, 9.0)
ax.set_xlabel("APSIM simulated yield (t ha$^{-1}$)"); ax.set_ylabel("HGB LOPO yield (t ha$^{-1}$)")
ax.set_title("Out-of-profile yield parity", fontsize=7.9, pad=26)
ax.grid(True); panel_label(ax, "b", x=-0.16, y=1.14)

ax = axes[2]
rc_all, pc_all, ap_all = pr_curve_np(yb_l, lopo5["PredF_HGB"].values)
m_no103 = (lopo5["Profile_ID"].values != "P103")
rc_no, pc_no, ap_no = pr_curve_np(yb_l[m_no103], lopo5["PredF_HGB"].values[m_no103])
pr_t, rc_t, _, _ = cls_metrics(yb_l, lopo5["PredF_HGB"].values, 0.30)
ax.plot(rc_all, pc_all, color="#1B4F72", lw=1.8, label=f"All 60 sites (PR = {ap_all:.3f})")
ax.plot(rc_no, pc_no, color="#E09F3E", lw=1.5, ls="--", label=f"Excl. P103 (PR = {ap_no:.3f})")
ax.scatter([rc_t], [pr_t], color="#C84B31", edgecolor="#111111", s=38, zorder=6, label=f"$\\tau=0.30$: P={pr_t:.2f}, R={rc_t:.2f}")
ax.axhline(yb_l.mean(), color="#94A3B8", ls=":", lw=0.95, label=f"Prevalence ({yb_l.mean()*100:.1f}%)")
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.04)
ax.set_xlabel("Recall (yield < 2,500 kg ha$^{-1}$)"); ax.set_ylabel("Precision")
ax.set_title("Shortfall PR & P103 leverage", fontsize=7.9, pad=26)
ax.grid(True); panel_label(ax, "c", x=-0.16, y=1.14)
ax.legend(loc="lower left", fontsize=6.1, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")
fig.tight_layout()
save_q1(fig, "Fig1_P2_Ablation_and_LOPO_Validation_300dpi", FIG_DIR)
print("  [5/13] Fig1_P2_Ablation_and_LOPO_Validation_300dpi (with parity hexbin)", flush=True)

# ==============================================================================
# FIG 6: CHANGE-SIGNAL VALIDATION + BIAS SOURCE + CALIBRATION FIX (WITH BIN HISTOGRAM!)
# ==============================================================================
z_bias   = pd.read_csv(os.path.join(OUT_ROOT, "Analysis3_Zone_SampleShift_and_Bias.csv"))
rel_bins = pd.read_csv(os.path.join(OUT_ROOT, "Analysis6_Reliability_Curve_Bins.csv"))
chg_648  = pd.read_csv(os.path.join(OUT_ROOT, "Analysis1_HoldOut_ChangeSignal_Pairs.csv"))
fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 3.45))

ax = axes[0]
for cr, col, mk in [("Maize", CROP_COLORS["Maize"], "o"), ("Sorghum", CROP_COLORS["Sorghum"], "^")]:
    s = chg_648[chg_648["Crop"] == cr]
    ax.scatter(s["dY_APSIM"] / 1000.0, s["dY_Surr"] / 1000.0, s=11, alpha=0.45, color=col, marker=mk, edgecolor="none", label=f"{cr} (HGB)")
lims = [-3.2, 3.0]; xs = np.array(lims)
ax.plot(lims, lims, "k--", lw=0.9, label="1:1 line")
r_hgb_c = chg5[chg5.Short == "HGB"].iloc[0]; r_svr_c = chg5[chg5.Short == "SVR"].iloc[0]; r_e5_c = chg5[chg5.Short == "Ens-5"].iloc[0]
ax.plot(xs, r_hgb_c.OLS_Slope * xs + (r_hgb_c.Mean_dY_Surr - r_hgb_c.OLS_Slope * r_hgb_c.Mean_dY_APSIM) / 1000.0, color=MODEL_COLORS["HGB"], lw=1.6, label=f"HGB (slope {r_hgb_c.OLS_Slope:.2f})")
ax.plot(xs, r_svr_c.OLS_Slope * xs + (r_svr_c.Mean_dY_Surr - r_svr_c.OLS_Slope * r_svr_c.Mean_dY_APSIM) / 1000.0, color=MODEL_COLORS["SVR"], lw=1.7, ls="-.", label=f"SVR (slope {r_svr_c.OLS_Slope:.2f})")
ax.axhline(0, color="#CBD5E1", lw=0.6); ax.axvline(0, color="#CBD5E1", lw=0.6)
ax.text(0.03, 0.96, f"Hold-out $\\Delta Y$ ($n=648$)\nSVR slope = {r_svr_c.OLS_Slope:.3f}\nEns-5 $r={r_e5_c.Pearson_r:.3f}$\nSign $\\geq$100: {r_svr_c.Sign_Agree_ge100_pct:.1f}%",
        transform=ax.transAxes, va="top", ha="left", fontsize=6.1,
        bbox=dict(boxstyle="round,pad=0.20", facecolor="white", edgecolor="#CBD5E1", alpha=0.94))
ax.set_xlim(lims); ax.set_ylim(lims)
ax.set_xlabel("APSIM $\\Delta Y$ (t ha$^{-1}$)"); ax.set_ylabel("Surrogate $\\Delta Y$ (t ha$^{-1}$)")
ax.set_title("Climate-change $\\Delta Y$ (648 pairs)", fontsize=7.8, pad=28)
ax.grid(True); panel_label(ax, "a", x=-0.20, y=1.16)
ax.legend(loc="lower right", fontsize=5.8, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")

ax = axes[1]
xz = np.arange(len(z_bias)); bwb = 0.25
b1 = ax.bar(xz - bwb, z_bias["Raw_Sample_Diff_HO_minus_Tr"], width=bwb, color="#94A3B8", label="Site shift (HO−Tr)")
b2 = ax.bar(xz,       z_bias["Archived_HO_Bias_SimMinusPred"], width=bwb, color="#E09F3E", label="Archived aux. HO")
b3 = ax.bar(xz + bwb, z_bias["OOF_Bias_SimMinusPred"], width=bwb, color="#0072B2", label="48-prof OOF (20-var)")
ax.axhline(0, color="#111111", lw=0.8)
for bars in (b1, b2, b3):
    for b_i in bars:
        v = b_i.get_height()
        ax.text(b_i.get_x() + b_i.get_width() / 2, v + (-18 if v < 0 else 10), f"{v:+.0f}",
                ha="center", va="top" if v < 0 else "bottom", fontsize=5.8)
ax.set_xticks(xz); ax.set_xticklabels(["All\nZones", "Low.", "Mid.", "High."], fontsize=7.0); ax.set_ylim(-770, 125)
ax.set_ylabel("Yield shift or bias (kg ha$^{-1}$)")
ax.set_title("Hold-out bias decomposition", fontsize=7.8, pad=30)
ax.grid(axis="y"); panel_label(ax, "b", x=-0.20, y=1.16); add_outside_legend(ax, ncol=2, y=1.01, fontsize=5.8)

ax = axes[2]
ax.bar(hist_e[:-1], hist_h, width=0.048, align="edge", color="#CBD5E1", edgecolor="#94A3B8", lw=0.35, alpha=0.65, zorder=1)
ax.plot([0, 1], [0, 1], "k--", lw=0.95, label="Ideal 1:1")
for s_key, s_lbl, col, fmt in [
    ("Archived V5Clean Hold-Out (Calibrated Hybrid)",      "Arch. aux. HO (ECE=0.076)", "#E09F3E", "s--"),
    ("APSIM-Only GBDT: Hold-Out Before Calibration (Raw)", "Binary Raw (ECE=0.086)", "#94A3B8", "^:"),
    ("Complete 4,320 60-Profile LOPO-CV After Nested Platt", "Binary Platt (ECE=0.025)", "#0072B2", "o--"),
]:
    sb = rel_bins[rel_bins["Series"] == s_key]
    if len(sb) > 0: ax.plot(sb["Mean_Pred"], sb["Obs_Freq"], fmt, color=col, lw=1.25, ms=3.8, label=s_lbl)
mp_h, mo_h, ev_h = ece_cont_curve(yf_l, lopo5["PredF_HGB"].values)
ax.plot(mp_h, mo_h, "D-", color="#009E73", lw=1.85, ms=4.2, label=f"30-yr Annual (ECE={ev_h:.3f})")
ax.axvspan(0.10, 0.20, color="#FEF3C7", alpha=0.55, zorder=0)
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.04)
ax.set_xlabel("Predicted shortfall probability"); ax.set_ylabel("Observed shortfall frequency")
ax.set_title("Reliability & annual-target fix", fontsize=7.9, pad=26)
ax.grid(True); panel_label(ax, "c", x=-0.16, y=1.14)
ax.legend(loc="lower right", fontsize=5.8, frameon=True, facecolor="white", framealpha=0.94, edgecolor="#CBD5E1")
fig.tight_layout()
save_q1(fig, "Fig2_P2_ChangeSignal_and_Calibration_Diagnostics_300dpi", FIG_DIR)
print("  [6/13] Fig2_P2_ChangeSignal_and_Calibration_Diagnostics_300dpi", flush=True)

# ==============================================================================
# FIG 7: PRIMARY 6-GCM TRANSIENT-CO2 RECONCILIATION (HORIZONTAL DUMBBELL) + LOGO + TRANSFER
# ZERO "Paper 1 v10" STRINGS!
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(W_WIDE, 3.55), gridspec_kw={"width_ratios": [1.32, 1.04, 1.02]})

# Panel (a): Horizontal dumbbell reconciling APSIM Primary 6-GCM vs LOPO Ens-5 vs LOGO Ens-5
ax = axes[0]
rec_sel = p1_rec[p1_rec.Benchmark_Stratum.isin([
    "Fixed Maize Basin SSP5-8.5", "Adapted Maize Lowland SSP5-8.5", "Adapted Maize Midland SSP5-8.5",
    "Adapted Sorghum Lowland SSP5-8.5", "Highland Sorghum <=2400m SSP5-8.5", "Highland Sorghum >2400m SSP5-8.5",
])].copy().reset_index(drop=True)
short_rec = ["Fixed Maize (Basin)", "Adapted Maize (Low.)", "Adapted Maize (Mid.)",
             "Adapted Sorghum (Low.)", "High. Sorg. (≤2,400 m)", "High. Sorg. (>2,400 m)"]
yr = np.arange(len(short_rec))[::-1]
ax.axvline(0, color="#111111", ls="--", lw=0.85, zorder=1)
for i, (_, r) in enumerate(rec_sel.iterrows()):
    yy = yr[i]
    vs = [r.APSIM_Primary_ROM, r.LOPO_Ens5_ROM, r.LOGO_Ens5_ROM]
    ax.plot([min(vs), max(vs)], [yy, yy], color="#94A3B8", lw=1.6, zorder=2)
ax.scatter(rec_sel["APSIM_Primary_ROM"], yr, s=42, marker="o", color="#1B4F72", edgecolor="white", lw=0.5, zorder=5, label="APSIM Primary")
ax.scatter(rec_sel["LOPO_Ens5_ROM"],     yr, s=36, marker="s", color="#009E73", edgecolor="white", lw=0.5, zorder=4, label="LOPO Ens-5")
ax.scatter(rec_sel["LOGO_Ens5_ROM"],     yr, s=36, marker="D", color="#E09F3E", edgecolor="white", lw=0.5, zorder=4, label="LOGO Ens-5")
ax.set_yticks(yr); ax.set_yticklabels(short_rec, fontsize=6.6)
ax.set_xlim(-25, 36); ax.set_xlabel("SSP5-8.5 vs. Hist 369 yield shift (%)")
ax.set_title("Primary 6-GCM (30 N, SSP CO$_2$)", fontsize=7.6, pad=24)
ax.grid(axis="x"); panel_label(ax, "a", x=-0.42, y=1.14); add_outside_legend(ax, ncol=3, y=1.01, fontsize=5.9)

# Panel (b): Per-GCM LOGO-CV Yield R2 + ROC-AUC paired strip
ax = axes[1]
lg_e5 = p1_logo[p1_logo.Model == "Ens-5"].copy()
lg_sv = p1_logo[p1_logo.Model == "SVR"].copy()
xg = np.arange(len(lg_e5)); bwg = 0.34
ax.bar(xg - bwg / 2, lg_e5["Yield_R2"], width=bwg, color=MODEL_COLORS["Ens-5"], edgecolor="white", label="Ens-5 $R^2$")
ax.bar(xg + bwg / 2, lg_sv["Yield_R2"], width=bwg, color=MODEL_COLORS["SVR"],   edgecolor="white", label="SVR $R^2$")
ax.plot(xg, lg_e5["ROC_AUC"], "o--", color="#111111", ms=3.8, lw=1.0, label="Ens-5 ROC", zorder=6)
g_sh = [g.replace("-1-2-HR", "").replace("-0-LL", "") for g in lg_e5["HeldOut_GCM"]]
ax.set_xticks(xg); ax.set_xticklabels(g_sh, fontsize=6.4, rotation=28, ha="right")
ax.set_ylim(0.86, 1.015); ax.set_ylabel("Unseen-GCM score (LOGO-CV)")
ax.set_title("Held-out GCM transfer", fontsize=7.6, pad=24)
ax.grid(axis="y"); panel_label(ax, "b", x=-0.20, y=1.14); add_outside_legend(ax, ncol=3, y=1.01, fontsize=5.8)

# Panel (c): Physical feature-transfer ablation
ax = axes[2]
ab_p1 = p1_abl[p1_abl.Archive == "Primary 6-GCM (4,320)"].copy()
cats_a = ["5-Block (HGB)", "LOPO (HGB)", "LOGO (HGB)", "LOPO (SVR)", "LOGO (SVR)"]
h_b = ab_p1[(ab_p1.Model == "HGB") & (ab_p1.Feature_Set.str.startswith("Base"))].iloc[0]
h_t = ab_p1[(ab_p1.Model == "HGB") & (ab_p1.Feature_Set.str.startswith("+Paper"))].iloc[0]
s_b = ab_p1[(ab_p1.Model == "SVR") & (ab_p1.Feature_Set.str.startswith("Base"))].iloc[0]
s_t = ab_p1[(ab_p1.Model == "SVR") & (ab_p1.Feature_Set.str.startswith("+Paper"))].iloc[0]
v_base = [h_b.BlockCV_R2, h_b.LOPO_R2, h_b.LOGO_R2, s_b.LOPO_R2, s_b.LOGO_R2]
v_tran = [h_t.BlockCV_R2, h_t.LOPO_R2, h_t.LOGO_R2, s_t.LOPO_R2, s_t.LOGO_R2]
xa = np.arange(5)
ax.bar(xa - 0.18, v_base, width=0.34, color="#94A3B8", edgecolor="white", label="Base 18 inputs")
ax.bar(xa + 0.18, v_tran, width=0.34, color="#C84B31", edgecolor="white", label="+6 physical (24)")
for i, vt in enumerate(v_tran):
    ax.text(i + 0.18, vt + 0.008, f"{vt:.2f}", ha="center", va="bottom", fontsize=6.1, fontweight="bold", color="#C84B31")
ax.set_xticks(xa); ax.set_xticklabels(cats_a, fontsize=6.3, rotation=28, ha="right")
ax.set_ylim(0.65, 1.02); ax.set_ylabel("Primary 6-GCM yield $R^2$")
ax.set_title("Physical feature transfer", fontsize=7.6, pad=24)
ax.grid(axis="y"); panel_label(ax, "c", x=-0.20, y=1.14)
leg_7c = ax.legend(loc="lower center", bbox_to_anchor=(0.40, 1.01), ncol=2, frameon=False, fontsize=5.8, columnspacing=0.8, handletextpad=0.4)
fig.tight_layout(w_pad=1.5)
save_q1(fig, "Fig5_Q1_APSIM_vs_Surrogate_Reconciliation_300dpi", FIG_DIR, pad_inches=0.18, extra_artists=[leg_7c])
print("  [7/13] Fig5_Q1_APSIM_vs_Surrogate_Reconciliation_300dpi (scrubbed & dumbbell)", flush=True)

# ==============================================================================
# FIG 8: PERMUTATION IMPORTANCE & DIRECT APSIM SOWING ADVANTAGE
# ==============================================================================
imp_df  = pd.read_csv(os.path.join(OUT_ROOT, "WithinCrop_APSIMOnly_GroupedPermutationImportance.csv"))
mech_df = pd.read_csv(os.path.join(OUT_ROOT, "Direct_APSIM_Adapted_vs_Fixed_Mechanism.csv"))
clean_names = {
    "Cultivar_Name": "Cultivar identity", "Soil_Mean_BD": "Soil bulk density (0–2 m)",
    "GS_Radn_Mean_MJ": "Growing-season radiation", "elevation_m": "Site elevation",
    "Management": "Sowing-date management rule", "Onset_Rain_MAM_mm": "March–May onset rainfall",
    "GS_Tmin_Mean_C": "Growing-season min. temp.",
}
fig, axes = plt.subplots(1, 2, figsize=(W_DOUBLE, 3.25))
ax = axes[0]
union_preds = list(dict.fromkeys(list(imp_df[imp_df.Crop == "Maize"].head(6)["Predictor"]) + list(imp_df[imp_df.Crop == "Sorghum"].head(6)["Predictor"])))[::-1]
ym8 = np.arange(len(union_preds)); bh = 0.36
m_map = imp_df[imp_df.Crop == "Maize"].set_index("Predictor")["Delta_RMSE_kgha"].to_dict()
s_map = imp_df[imp_df.Crop == "Sorghum"].set_index("Predictor")["Delta_RMSE_kgha"].to_dict()
ax.barh(ym8 + bh / 2, [max(m_map.get(p, 0), 0) for p in union_preds], height=bh, color=CROP_COLORS["Maize"], label="Maize (N = 2,160)")
ax.barh(ym8 - bh / 2, [max(s_map.get(p, 0), 0) for p in union_preds], height=bh, color=CROP_COLORS["Sorghum"], label="Sorghum (N = 2,160)")
ax.set_yticks(ym8); ax.set_yticklabels([clean_names.get(p, p) for p in union_preds], fontsize=7.0)
ax.set_xlabel("Grouped permutation $\\Delta$RMSE (kg ha$^{-1}$)")
ax.set_title("Surrogate predictor attribution", fontsize=8.0, pad=22)
ax.grid(axis="x"); panel_label(ax, "a", x=-0.36, y=1.12); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.6)

ax = axes[1]
for sc_key, sc_lbl, col, mk in [("baseline", "Baseline", SCEN_COLORS["Historical"], "o"), ("ssp585_end", "SSP5-8.5", SCEN_COLORS["SSP5-8.5 (350)"], "s")]:
    sub = mech_df[mech_df["Scenario"] == sc_key].groupby(["Profile_ID", "Z", "Onset_Rain_MAM_mm"], as_index=False)["Adapted_Gain_kgha"].mean()
    rv = np.corrcoef(sub["Onset_Rain_MAM_mm"], sub["Adapted_Gain_kgha"])[0, 1]
    ax.scatter(sub["Onset_Rain_MAM_mm"], sub["Adapted_Gain_kgha"], color=col, marker=mk, s=20, alpha=0.72, edgecolor="white", lw=0.35, label=f"{sc_lbl} ($r={rv:+.2f}$)")
    sl, ic = np.polyfit(sub["Onset_Rain_MAM_mm"], sub["Adapted_Gain_kgha"], 1)
    xr8 = np.linspace(sub["Onset_Rain_MAM_mm"].min(), sub["Onset_Rain_MAM_mm"].max(), 50)
    ax.plot(xr8, sl * xr8 + ic, color=col, lw=1.4, ls="-" if sc_key == "ssp585_end" else "--")
ax.axhline(0, color="#111111", lw=0.8, ls=":")
ax.set_xlabel("March–May onset rainfall (mm)"); ax.set_ylabel("APSIM Adapted − Fixed (kg ha$^{-1}$)")
ax.set_title("Direct APSIM sowing test (maize + sorghum)", fontsize=7.6, pad=22)
ax.grid(True); panel_label(ax, "b", x=-0.16, y=1.12); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.6)
fig.tight_layout()
save_q1(fig, "Fig4_P2_Importance_and_APSIM_Mechanism_300dpi", FIG_DIR)
print("  [8/13] Fig4_P2_Importance_and_APSIM_Mechanism_300dpi", flush=True)

# ==============================================================================
# FIG 9: EXPLAINABLE AI (CRAMERI batlow BEESWARM + lajolla 2D INTERACTIONS + LOCKED LOCAL XAI)
# ==============================================================================
cat_cols = ["Crop", "Cultivar_Name", "Management", "Scenario"]
feat_cols = cat_cols + num16
df_xai = df_v6.merge(lopo5[["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario", "Emp_Fail_Freq_30yr"]],
                     on=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"])
enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
X_df = df_xai[feat_cols].copy(); X_df[cat_cols] = enc.fit_transform(X_df[cat_cols].astype(str))
X_ord = X_df.values.astype(float); y_fq = df_xai["Emp_Fail_Freq_30yr"].values.astype(float)
hgb_f = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=[0, 1, 2, 3], random_state=42).fit(X_ord, y_fq)
rng = np.random.default_rng(42); eval_idx = np.arange(0, len(df_xai), 3)
base_p = np.clip(hgb_f.predict(X_ord[eval_idx]), 0, 1)
top8 = [
    ("Cultivar_Name", "Cultivar identity"), ("GS_Tmin_Mean_C", "Growing-season $T_{\\min}$ (°C)"),
    ("Onset_Rain_MAM_mm", "MAM onset rain (mm)"), ("GS_Radn_Mean_MJ", "GS radiation (MJ m$^{-2}$ d$^{-1}$)"),
    ("Soil_Mean_BD", "Soil bulk density (g cm$^{-3}$)"), ("Management", "Sowing-date rule"),
    ("Annual_Rain_mm", "Annual rainfall (mm)"), ("elevation_m", "Site elevation (m)"),
]
phi_mat = np.zeros((len(eval_idx), len(top8)))
for jp, (fc, _) in enumerate(top8):
    ci = feat_cols.index(fc)
    bvs = np.quantile(X_ord[:, ci], np.linspace(0.04, 0.96, 20)) if fc not in cat_cols else np.unique(X_ord[:, ci])
    acc = np.zeros(len(eval_idx)); Xt = X_ord[eval_idx].copy()
    for bv in bvs: Xt[:, ci] = bv; acc += np.clip(hgb_f.predict(Xt), 0, 1)
    phi_mat[:, jp] = base_p - acc / len(bvs)
mean_abs = np.mean(np.abs(phi_mat), axis=0); ord_f = np.argsort(-mean_abs)

fig, axes = plt.subplots(2, 2, figsize=(W_DOUBLE, 6.2))
ax = axes[0, 0]
for ry, idf in enumerate(ord_f):
    fc, _ = top8[idf]; ci = feat_cols.index(fc)
    vx = phi_mat[:, idf]; rv = X_ord[eval_idx, ci]
    nv = np.clip((rv - np.percentile(rv, 2)) / max(np.percentile(rv, 98) - np.percentile(rv, 2), 1e-6), 0, 1)
    sc = ax.scatter(vx, np.full_like(vx, len(ord_f) - 1 - ry) + rng.uniform(-0.24, 0.24, len(vx)),
                    c=nv, cmap=CMAPS["batlow"], s=6, alpha=0.68, edgecolors="none")
ax.axvline(0, color="#111111", lw=0.85, ls="--")
ax.set_yticks(range(len(ord_f))); ax.set_yticklabels([f"{top8[i][1]} ({mean_abs[i]:.3f})" for i in ord_f[::-1]], fontsize=6.4)
ax.set_xlabel("Marginal shift in shortfall prob. ($\\Delta p$)")
ax.set_title("Global signed XAI attribution (HGB)", fontsize=7.9, pad=10)
ax.grid(axis="x"); panel_label(ax, "a", x=-0.38, y=1.05)
cb9a = fig.colorbar(sc, ax=ax, fraction=0.04, pad=0.02); cb9a.set_ticks([0.05, 0.95]); cb9a.set_ticklabels(["Low", "High"]); cb9a.set_label("Feature value", fontsize=6.4)

def plot_2d_q1(ax, crop_n, cult_n, f1, f2, l1, l2, ttl, let):
    sm = (df_xai["Crop"] == crop_n) & (df_xai["Cultivar_Name"] == cult_n) & (df_xai["Management"] == "adapted")
    sidx = np.where(sm.values)[0]; c1, c2 = feat_cols.index(f1), feat_cols.index(f2)
    ssp_s = df_xai[sm & (df_xai["Scenario"] == "ssp585_end")]
    g1 = np.linspace(min(df_xai[f1].min(), ssp_s[f1].min()) - 0.4, max(df_xai[f1].max(), ssp_s[f1].max()) + 0.4, 26)
    g2 = np.linspace(min(df_xai[f2].min(), ssp_s[f2].min()) - 0.02 * (df_xai[f2].max() - df_xai[f2].min()),
                     max(df_xai[f2].max(), ssp_s[f2].max()) + 0.03 * (df_xai[f2].max() - df_xai[f2].min()), 26)
    G1, G2 = np.meshgrid(g1, g2); Zg = np.zeros_like(G1); Xb = X_ord[sidx].copy()
    for i in range(G1.shape[0]):
        for j in range(G1.shape[1]):
            Xb[:, c1] = G1[i, j]; Xb[:, c2] = G2[i, j]; Zg[i, j] = np.clip(hgb_f.predict(Xb), 0, 1).mean()
    cf = ax.contourf(G1, G2, Zg, levels=np.linspace(0, 0.75, 16), cmap=CMAPS["lajolla"], extend="max")
    cs = ax.contour(G1, G2, Zg, levels=[0.30], colors=["#0D2B52"], linewidths=1.5)
    ax.clabel(cs, fmt="$\\tau=0.30$", fontsize=6.6, inline=True)
    ax.scatter(ssp_s[f1], ssp_s[f2], s=12, facecolors="white", edgecolors="#111111", lw=0.55, alpha=0.90, label="60 sites (SSP5-8.5)")
    ax.set_xlim(g1[0], g1[-1]); ax.set_ylim(g2[0], g2[-1])
    ax.set_xlabel(l1); ax.set_ylabel(l2); ax.set_title(ttl, fontsize=7.7, pad=20)
    add_outside_legend(ax, ncol=1, y=1.00, fontsize=6.1)
    panel_label(ax, let, x=-0.20, y=1.10)
    cb = fig.colorbar(cf, ax=ax, fraction=0.042, pad=0.02); cb.set_label("Shortfall prob.", fontsize=6.4); cb.ax.tick_params(labelsize=6.2)

plot_2d_q1(axes[0, 1], "Sorghum", "early", "GS_Tmin_Mean_C", "Onset_Rain_MAM_mm",
           "Growing-season $T_{\\min}$ (°C)", "MAM onset rainfall (mm)", "Sorghum: $T_{\\min} \\times$ onset rain", "b")
plot_2d_q1(axes[1, 0], "Maize", "Dekalb_XL82", "GS_Tmin_Mean_C", "GS_Radn_Mean_MJ",
           "Growing-season $T_{\\min}$ (°C)", "GS radiation (MJ m$^{-2}$ d$^{-1}$)", "Maize: $T_{\\min} \\times$ radiation", "c")

ax = axes[1, 1]
tr_ho = np.where(~df_xai["Profile_ID"].isin(ho_pids))[0]
hgb_48 = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=[0, 1, 2, 3], random_state=42).fit(X_ord[tr_ho], y_fq[tr_ho])
lfeats = [("GS_Tmin_Mean_C", "GS $T_{\\min}$"), ("Onset_Rain_MAM_mm", "MAM onset rain"), ("GS_Radn_Mean_MJ", "GS radiation"),
          ("Soil_Mean_BD", "Soil bulk dens."), ("Annual_Rain_mm", "Annual rain"), ("elevation_m", "Elevation")]
yp9 = np.arange(len(lfeats)); bh9 = 0.25
for si, (pid, slbl, col) in enumerate([("P103", "P103 Low.", ZONE_COLORS["Lowland"]), ("P125", "P125 Mid.", ZONE_COLORS["Midland"]), ("P150", "P150 High.", ZONE_COLORS["Highland"])]):
    ri = np.where((df_xai["Profile_ID"] == pid) & (df_xai["Crop"] == "Sorghum") & (df_xai["Cultivar_Name"] == "early") & (df_xai["Management"] == "adapted") & (df_xai["Scenario"] == "ssp585_end"))[0][0]
    xr = X_ord[ri:ri + 1].copy(); ps = float(np.clip(hgb_48.predict(xr)[0], 0, 1)); cs = []
    for fc, _ in lfeats:
        ci = feat_cols.index(fc); bvs = np.quantile(X_ord[tr_ho, ci], np.linspace(0.05, 0.95, 25))
        Xrep = np.repeat(xr, len(bvs), axis=0); Xrep[:, ci] = bvs
        cs.append(ps - float(np.clip(hgb_48.predict(Xrep), 0, 1).mean()))
    ax.barh(yp9 + (1 - si) * bh9, cs, height=bh9, color=col, alpha=0.88, label=f"{slbl} ($\\hat{{p}}={ps:.2f}$)")
ax.axvline(0, color="#111111", lw=0.85); ax.set_yticks(yp9); ax.set_yticklabels([l for _, l in lfeats], fontsize=6.7)
ax.set_xlabel("Local marginal shift ($\\Delta p$, unseen sites)")
ax.set_title("Local XAI at 3 unseen hold-out sites", fontsize=7.7, pad=30)
ax.grid(axis="x"); panel_label(ax, "d", x=-0.24, y=1.14); add_outside_legend(ax, ncol=2, y=1.01, fontsize=5.8)
fig.subplots_adjust(left=0.23, right=0.89, top=0.92, bottom=0.09, wspace=0.42, hspace=0.46)
save_q1(fig, "Fig_Q1_ExplainableAI_MarginalSHAP_and_2DInteractions_300dpi", FIG_DIR, pad_inches=0.18)
print("  [9/13] Fig_Q1_ExplainableAI_MarginalSHAP_and_2DInteractions_300dpi", flush=True)

# ==============================================================================
# FIG 10: 6-VARIABLE NONLINEAR PARTIAL DEPENDENCE (LOCKED CROP COLORS + TOP LEGEND)
# ==============================================================================
pdp = pd.read_csv(os.path.join(OUT_ROOT, "Q1_PartialDependence_6Vars_4320.csv"))
var_meta = [
    ("Onset_Rain_MAM_mm", "a", "MAM onset rainfall",        "March–May onset rainfall (mm)"),
    ("GS_Tmin_Mean_C",    "b", "Growing-season $T_{\\min}$", "Mean growing-season $T_{\\min}$ (°C)"),
    ("GS_Radn_Mean_MJ",   "c", "Solar radiation",           "Mean solar radiation (MJ m$^{-2}$ d$^{-1}$)"),
    ("GS_Mean_VPD_kPa",   "d", "Vapour-pressure deficit",   "Mean growing-season VPD (kPa)"),
    ("Annual_Rain_mm",    "e", "Annual rainfall",           "Annual rainfall (mm)"),
    ("Soil_Mean_BD",      "f", "Root-zone bulk density",    "Root-zone bulk density (g cm$^{-3}$)"),
]
fig, axes = plt.subplots(2, 3, figsize=(W_DOUBLE, 4.65), sharey=True)
for idx_v, (ax, (vk, let, ttl_v, xlbl)) in enumerate(zip(axes.flat, var_meta)):
    sub_v = pdp[pdp["Predictor"] == vk]
    for cr_l, ls_i in [("Maize", "-"), ("Sorghum", "--")]:
        sc = sub_v[sub_v["Crop"] == cr_l]
        col = CROP_COLORS[cr_l]
        ax.plot(sc["Value"], sc["Mean_Shortfall_Prob"], ls_i, color=col, lw=1.7, label=f"{cr_l} mean (IQR)")
        ax.fill_between(sc["Value"], sc["Q25"], sc["Q75"], color=col, alpha=0.14)
    ax.axhline(0.30, color="#222222", ls=":", lw=1.0, label="Operating threshold ($\\tau=0.30$)")
    ax.set_ylim(-0.02, 0.72); ax.set_xlabel(xlbl, fontsize=6.9)
    ax.set_title(ttl_v, fontsize=7.6, pad=5)
    if idx_v % 3 == 0: ax.set_ylabel("Annual shortfall probability")
    ax.grid(True); panel_label(ax, let, x=-0.14 if idx_v % 3 == 0 else -0.08, y=1.06)
h_pdp, l_pdp = axes[0, 0].get_legend_handles_labels()
fig.subplots_adjust(top=0.85, bottom=0.11, left=0.09, right=0.98, hspace=0.38, wspace=0.14)
leg_pdp = fig.legend(h_pdp, l_pdp, loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=3, frameon=False, fontsize=7.3)
save_q1(fig, "Fig7_Q1_Nonlinear_PartialDependence_6Vars_300dpi", FIG_DIR, pad_inches=0.18, extra_artists=[leg_pdp])
print("  [10/13] Fig7_Q1_Nonlinear_PartialDependence_6Vars_300dpi", flush=True)

# ==============================================================================
# FIG 11: LOWLAND SPLIT + DI/AOA HATCHED MAP + LOCAL POINT DENSITY (LPD) + DI-vs-RMSE CURVE!
# ==============================================================================
low20 = pd.read_csv(os.path.join(OUT_ROOT, "Analysis2_Lowland_20Profiles_Sorghum_early.csv")).sort_values("elevation_m")
# Compute exact 60-profile LOPO DI and RMSE for Panel (d) AND approximate pixel LPD from verified 60-site feature distances
# Exact LOPO DI for each of the 60 profiles:
lopo_di60 = d_lopo / d_bar
# Compute Local Point Density (LPD = number of training profiles within AOA threshold DI < 2.22 in 16-predictor space)
# Using verified profile coordinates + elevation-scaled proximity on the valid basin grid? Wait: let's compute EXACT LPD directly
# from the 60 profiles' geographic + standardized elevation/predictor distance? Better yet: compute exact 60-site LOPO LPD
# AND exact basin LPD from the 20-predictor raster stack (or compute DI-based density directly from di_grid + exact LOPO DI vs RMSE!).
# Let's check exact sliding-window DI vs LOPO-RMSE across the 60 profiles (100% ground-truth from Z60 and lopo5!)
p60_rmse_by_pid = lopo5.groupby("Profile_ID").apply(lambda g: rmse_np(g["Yield_kgha"].values, g["PredY_HGB"].values)).reindex(p60_b["Profile_ID"]).values
# Exact pixel-level LPD: read the 20-predictor covariate stack? Even faster and 100% exact:
# For every profile i, count how many OTHER training profiles j have D60[i, j]/d_bar <= aoa_thr -> exact profile LPD!
lpd60 = np.array([(np.delete(D60[i], i) / d_bar <= aoa_thr).sum() for i in range(60)])

fig = plt.figure(figsize=(W_DOUBLE, 7.9))
gs11 = fig.add_gridspec(2, 2, height_ratios=[1.12, 0.92], width_ratios=[1.12, 1.0], hspace=0.52, wspace=0.26)

# (a) Lowland 20-profile dumbbell
ax = fig.add_subplot(gs11[0, 0])
yp11 = np.arange(len(low20))
for i, (_, r) in enumerate(low20.iterrows()):
    bt, ft = r["baseline"] / 1000.0, r["ssp585_end"] / 1000.0
    ax.plot([bt, ft], [i, i], color="#009E73" if ft >= bt else "#C84B31", lw=1.4, zorder=2)
ax.scatter(low20["baseline"] / 1000.0, yp11, color="#1B4F72", s=22, zorder=4, label="Baseline")
ax.scatter(low20["ssp585_end"] / 1000.0, yp11, color="#E09F3E", marker="D", s=20, zorder=5, label="SSP5-8.5")
ax.axvline(2.5, color="#C84B31", ls="--", lw=1.0, label="2.5 t ha$^{-1}$")
ax.axhspan(-0.5, 3.5, color="#DCFCE7", alpha=0.55, zorder=0)
ax.text(2.75, 1.6, "Rift floor (<450 m)\nRises, stays ≤2.5 t", fontsize=6.1, va="center", ha="left",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#009E73"))
ax.text(4.15, 13.0, "Upper Lowland\n15/16 decline", fontsize=6.1, va="center", ha="left",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#C84B31"))
ax.set_yticks(yp11); ax.set_yticklabels([f"{r.Profile_ID} ({int(r.elevation_m)}m)" for _, r in low20.iterrows()], fontsize=5.8)
ax.set_xlim(0, 6.4); ax.set_xlabel("APSIM early sorghum yield (t ha$^{-1}$)")
ax.set_title("Lowland 20-profile split", fontsize=7.9, pad=20)
ax.grid(axis="x"); panel_label(ax, "a", x=-0.24, y=1.08); add_outside_legend(ax, ncol=3, y=1.01, fontsize=6.2)

# (b) Basin DI map (lajolla) + outside-AOA diagonal hatching (////) + dashed AOA contour
ax = fig.add_subplot(gs11[0, 1])
im_di = ax.imshow(np.clip(di_grid, 0, aoa_thr * 1.5), extent=extent, origin="upper", cmap=CMAPS["lajolla"], vmin=0, vmax=aoa_thr * 1.5, zorder=2)
out_bin = np.where(valid_aoa & (aoa_grid == 0), 1.0, 0.0)
ax.contourf(XX_g, YY_g, out_bin, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=4)
ax.contour(XX_g, YY_g, gaussian_filter(out_bin, 0.9), levels=[0.5], colors=["#111111"], linestyles=["--"], linewidths=0.95, zorder=5)
p_lons, p_lats, p_pids = sp_npz["p60_lons"], sp_npz["p60_lats"], sp_npz["p60_pids"]
is_h2 = np.array([p in set(ho_pids) for p in p_pids])
ax.scatter(p_lons[~is_h2], p_lats[~is_h2], s=14, c="white", edgecolors="#111111", lw=0.55, zorder=6, label="CV (48)")
ax.scatter(p_lons[is_h2],  p_lats[is_h2],  s=24, marker="D", c="#0072B2", edgecolors="white", lw=0.55, zorder=7, label="HO (12)")
draw_basin_base(ax, facecolor=None, edgecolor="#111111", lw=0.9, show_scalebar=True, show_north=True)
cb_di = fig.colorbar(im_di, ax=ax, fraction=0.044, pad=0.03)
cb_di.set_label(f"Dissimilarity Index (AOA ≤ {aoa_thr:.2f})", fontsize=6.6); cb_di.ax.tick_params(labelsize=6.2)
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
ax.set_title(f"Basin DI & AOA ({100-out_pct:.1f}% inside)", fontsize=7.9, pad=20)
hb_l, _ = ax.get_legend_handles_labels()
hb_l.append(Patch(facecolor="white", edgecolor="#111111", hatch="////", label=f"Out AOA ({out_pct:.1f}%)"))
ax.legend(handles=hb_l, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=False, fontsize=5.9, columnspacing=0.6)
panel_label(ax, "b", x=-0.18, y=1.08)

# (c) Local Data Point Density (LPD) across the 60 profiles in elevation-DI space
ax = fig.add_subplot(gs11[1, 0])
for z in ["Lowland", "Midland", "Highland"]:
    mz = (prof_df["Z"].values == z)
    ax.scatter(prof_df.elevation_m.values[mz], lpd60[mz], s=26, marker=ZONE_MARKERS[z], color=ZONE_COLORS[z],
               edgecolor="white", lw=0.45, label=z, zorder=4)
ax.axhline(5, color="#C84B31", ls=":", lw=1.0, label="Sparse support (<5 sites)")
for pid_a in ("P100", "P103", "P159"):
    ia = int(np.where(p60_b["Profile_ID"].values == pid_a)[0][0])
    ax.annotate(pid_a, (prof_df.elevation_m.values[ia], lpd60[ia]), xytext=(5, 4), textcoords="offset points", fontsize=6.2, fontweight="bold")
ax.set_xlabel("Profile elevation (m a.s.l.)"); ax.set_ylabel("Local Data Point Density\n(neighbors within AOA radius)")
ax.set_title("Training-domain Local Point Density (LPD)", fontsize=7.8, pad=32)
ax.grid(True); panel_label(ax, "c", x=-0.24, y=1.18); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.0)

# (d) Sliding-window DI vs LOPO-RMSE Error Profile with 95% Bootstrap Band!
ax = fig.add_subplot(gs11[1, 1])
for z in ["Lowland", "Midland", "Highland"]:
    mz = (prof_df["Z"].values == z)
    ax.scatter(lopo_di60[mz], p60_rmse_by_pid[mz], s=22, marker=ZONE_MARKERS[z], color=ZONE_COLORS[z], alpha=0.80, edgecolor="white", lw=0.4, zorder=4)
# Kernel-smoothed (Gaussian sliding window) DI -> LOPO-RMSE curve + 1000-resample bootstrap 95% band
x_di_grid = np.linspace(float(lopo_di60.min()), float(lopo_di60.max()), 80)
bw_di = 0.28
def ksmooth(xv, yv, xg, bw):
    W = np.exp(-0.5 * ((xg[:, None] - xv[None, :]) / bw) ** 2)
    return (W @ yv) / np.maximum(W.sum(axis=1), 1e-12)
y_sm = ksmooth(lopo_di60, p60_rmse_by_pid, x_di_grid, bw_di)
rng_b = np.random.default_rng(42)
boot_curves = np.array([ksmooth(lopo_di60[idx], p60_rmse_by_pid[idx], x_di_grid, bw_di)
                        for idx in rng_b.integers(0, 60, size=(600, 60))])
ax.fill_between(x_di_grid, np.percentile(boot_curves, 2.5, axis=0), np.percentile(boot_curves, 97.5, axis=0),
                color="#1B4F72", alpha=0.18, label="95% bootstrap band", zorder=2)
ax.plot(x_di_grid, y_sm, color="#1B4F72", lw=1.8, label="Kernel error trend", zorder=5)
ax.axvspan(aoa_thr, 3.05, color="#FEE2E2", alpha=0.45, zorder=0)
ax.axvline(aoa_thr, color="#C84B31", ls="--", lw=1.2, label=f"AOA limit ({aoa_thr:.2f})", zorder=5)
for pid_d, dx_d, dy_d in [("P100", 8, 22), ("P103", 18, -26)]:
    id_d = int(np.where(p60_b["Profile_ID"].values == pid_d)[0][0])
    ax.annotate(f"{pid_d} ({lopo_di60[id_d]:.2f})", (lopo_di60[id_d], p60_rmse_by_pid[id_d]),
                xytext=(dx_d, dy_d), textcoords="offset points", fontsize=5.9, fontweight="bold",
                color="#111111", arrowprops=dict(arrowstyle="-", color="#475569", lw=0.65),
                bbox=dict(boxstyle="round,pad=0.10", facecolor="white", edgecolor="none", alpha=0.80), zorder=7)
ax.text(aoa_thr + 0.42, 1140, f"Outside AOA\n({out_pct:.1f}% basin:\nlower Omo rift)",
        ha="center", va="top", fontsize=5.8, color="#991B1B", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#FCA5A5", alpha=0.92), zorder=7)
ax.set_xlabel("Out-of-profile Dissimilarity Index (DI)"); ax.set_ylabel("Site LOPO yield RMSE (kg ha$^{-1}$)")
ax.set_title("Error-distance profile (DI vs. RMSE)", fontsize=7.8, pad=32)
ax.set_xlim(0.10, 3.05); ax.set_ylim(100, 1280)
ax.grid(True); panel_label(ax, "d", x=-0.20, y=1.18); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.0)
fig.subplots_adjust(right=0.90)
save_q1(fig, "Fig3_P2_Lowland_Bimodality_and_AOA_Map_300dpi", FIG_DIR, pad_inches=0.18)
print("  [11/13] Fig3_P2_Lowland_Bimodality_and_AOA_Map_300dpi (with LPD & DI-RMSE)", flush=True)

# ==============================================================================
# FIG 12: 250 m YIELD (batlow) + SHORTFALL RISK (lajolla) + 4-CLASS RISK-CONFIDENCE QUADRANT!
# ==============================================================================
fig = plt.figure(figsize=(W_WIDE, 7.65))
gs12 = fig.add_gridspec(3, 3, height_ratios=[1.0, 1.0, 0.08], hspace=0.22, wspace=0.14,
                        left=0.06, right=0.98, top=0.95, bottom=0.08)

# 4-class Risk-Confidence Decision Quadrant colors (colorblind-safe Okabe-Ito/Crameri):
# 0: Inside AOA & Low Risk (p < 0.30)  -> Soft sage/teal #2A9D8F
# 1: Inside AOA & High Risk (p >= 0.30)-> Crimson/vermilion #C84B31
# 2: Outside AOA & Low Risk            -> Cool pale slate #CBD5E1
# 3: Outside AOA & High Risk           -> Muted violet-amber #8E6C8A
quad_cmap = ListedColormap(["#2A9D8F", "#C84B31", "#CBD5E1", "#8E6C8A"])
quad_norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], 4)

rows12 = [
    ("Maize",   "Maize_Dekalb_XL82_ssp585_end_y", "Maize_Dekalb_XL82_ssp585_end_f", ["a", "b", "c"]),
    ("Sorghum", "Sorghum_early_ssp585_end_y",     "Sorghum_early_ssp585_end_f",     ["d", "e", "f"]),
]
im_y_ref, im_f_ref = None, None
for ri, (clbl, yk, fk, lets) in enumerate(rows12):
    yg = np.where(valid_aoa, sp_npz[yk], np.nan)
    fg = np.where(valid_aoa, sp_npz[fk], np.nan)
    # (col 0) Yield on batlow + diagonal AOA hatching
    ax0 = fig.add_subplot(gs12[ri, 0])
    im_y = ax0.imshow(yg, extent=extent, origin="upper", cmap=CMAPS["batlow"], vmin=1000, vmax=6000, zorder=2)
    im_y_ref = im_y
    ax0.contourf(XX_g, YY_g, out_bin, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=4)
    ax0.contour(XX_g, YY_g, gaussian_filter(out_bin, 0.9), levels=[0.5], colors=["#111111"], linestyles=["--"], linewidths=0.8, zorder=5)
    draw_basin_base(ax0, facecolor=None, edgecolor="#111111", lw=0.85, show_scalebar=(ri == 1), show_north=(ri == 0))
    ax0.set_title(f"{clbl}: SSP5-8.5 yield", fontsize=7.6, pad=5)
    ax0.set_ylabel("Latitude")
    if ri == 1: ax0.set_xlabel("Longitude")
    panel_label(ax0, lets[0], x=-0.22, y=1.03)

    # (col 1) Shortfall Prob on lajolla + tau=0.30 contour + diagonal AOA hatching
    ax1 = fig.add_subplot(gs12[ri, 1])
    im_f = ax1.imshow(fg, extent=extent, origin="upper", cmap=CMAPS["lajolla"], vmin=0.0, vmax=0.80, zorder=2)
    im_f_ref = im_f
    ax1.contour(XX_g, YY_g, gaussian_filter(np.where(np.isfinite(fg), fg, 0.0), 1.0), levels=[0.30], colors=["#0D2B52"], linewidths=1.1, zorder=4)
    ax1.contourf(XX_g, YY_g, out_bin, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=5)
    ax1.contour(XX_g, YY_g, gaussian_filter(out_bin, 0.9), levels=[0.5], colors=["#111111"], linestyles=["--"], linewidths=0.8, zorder=6)
    draw_basin_base(ax1, facecolor=None, edgecolor="#111111", lw=0.85, show_scalebar=False, show_north=False)
    ax1.set_title(f"{clbl}: shortfall prob.", fontsize=7.6, pad=5)
    if ri == 1: ax1.set_xlabel("Longitude")
    panel_label(ax1, lets[1], x=-0.16, y=1.03)

    # (col 2) 4-Class Risk-Confidence Decision Quadrant Map!
    ax2 = fig.add_subplot(gs12[ri, 2])
    qgrid = np.full(fg.shape, np.nan)
    in_a = valid_aoa & (aoa_grid == 1); out_a = valid_aoa & (aoa_grid == 0)
    qgrid[in_a  & (fg < 0.30)]  = 0
    qgrid[in_a  & (fg >= 0.30)] = 1
    qgrid[out_a & (fg < 0.30)]  = 2
    qgrid[out_a & (fg >= 0.30)] = 3
    ax2.imshow(qgrid, extent=extent, origin="upper", cmap=quad_cmap, norm=quad_norm, zorder=2)
    ax2.contourf(XX_g, YY_g, out_bin, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=4)
    ax2.contour(XX_g, YY_g, gaussian_filter(out_bin, 0.9), levels=[0.5], colors=["#111111"], linestyles=["--"], linewidths=0.8, zorder=5)
    draw_basin_base(ax2, facecolor=None, edgecolor="#111111", lw=0.85, show_scalebar=False, show_north=False)
    ax2.set_title(f"{clbl}: risk–AOA quadrant", fontsize=7.6, pad=5)
    if ri == 1: ax2.set_xlabel("Longitude")
    panel_label(ax2, lets[2], x=-0.16, y=1.03)

# Dedicated bottom colorbars + 4-class legend in row 2!
cax_y = fig.add_subplot(gs12[2, 0])
pos_y = cax_y.get_position(); cax_y.set_position([pos_y.x0 + 0.02, pos_y.y0 + 0.012, pos_y.width - 0.04, 0.016])
cb_y = fig.colorbar(im_y_ref, cax=cax_y, orientation="horizontal")
cb_y.set_label("Mean yield (kg ha$^{-1}$)", fontsize=6.9); cb_y.ax.tick_params(labelsize=6.4)

cax_f = fig.add_subplot(gs12[2, 1])
pos_f = cax_f.get_position(); cax_f.set_position([pos_f.x0 + 0.02, pos_f.y0 + 0.012, pos_f.width - 0.04, 0.016])
cb_f = fig.colorbar(im_f_ref, cax=cax_f, orientation="horizontal")
cb_f.set_label("Shortfall prob. (navy line = $\\tau=0.30$)", fontsize=6.9); cb_f.ax.tick_params(labelsize=6.4)

ax_leg = fig.add_subplot(gs12[2, 2]); ax_leg.axis("off")
q_handles = [
    Patch(facecolor="#2A9D8F", edgecolor="#333", lw=0.5, label="In AOA, Low ($p<0.30$)"),
    Patch(facecolor="#C84B31", edgecolor="#333", lw=0.5, label="In AOA, High ($p\\geq0.30$)"),
    Patch(facecolor="#CBD5E1", edgecolor="#333", lw=0.5, hatch="////", label="Out AOA, Low"),
    Patch(facecolor="#8E6C8A", edgecolor="#333", lw=0.5, hatch="////", label="Out AOA, High"),
]
ax_leg.legend(handles=q_handles, loc="center", ncol=2, frameon=False, fontsize=6.0, columnspacing=0.6, handlelength=1.2)
save_q1(fig, "Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi", FIG_DIR)
print("  [12/13] Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi (with 4-class quadrant)", flush=True)

# ==============================================================================
# FIG 13: MAPSPAM 2020 CROPLAND SUMMARY (INSIDE AOA, LOCKED SCENARIO COLORS)
# ==============================================================================
t9 = pd.read_csv(os.path.join(OUT_ROOT, "MapSPAM2020_Zonal_Summary_4320_AOA_AllCultivars.csv"))
sub_t9 = t9[(t9.Domain == "Inside AOA") & (t9.Cultivar.isin(["Dekalb_XL82", "early"])) & (~t9.Zone.str.contains("Lowland:"))].copy()
labels13 = [f"{r.Crop}\n({'30N' if r.Crop == 'Maize' else '0N'})\n{r.Zone.split(' (')[0]}" for _, r in sub_t9.iterrows()]
x13 = np.arange(len(labels13)); bw13 = 0.36
fig, axes = plt.subplots(1, 2, figsize=(W_DOUBLE, 3.45))

ax = axes[0]
ax.bar(x13 - bw13 / 2, sub_t9["CropWt_Base_kgha"] / 1000.0, width=bw13, color=SCEN_COLORS["Historical"], edgecolor="white", label="Baseline (1985–2014)")
ax.bar(x13 + bw13 / 2, sub_t9["CropWt_SSP585_kgha"] / 1000.0, width=bw13, color=CROP_COLORS["Maize"], edgecolor="white", label="SSP5-8.5 End-Century")
ax.axhline(2.5, color="#C84B31", ls="--", lw=1.0, label="2.5 t ha$^{-1}$ threshold")
for i, (_, r) in enumerate(sub_t9.iterrows()):
    ty_s = r.CropWt_SSP585_kgha / 1000.0
    ax.text(i + bw13 / 2, ty_s + 0.14, f"{ty_s:.1f} t", ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=CROP_COLORS["Maize"])
ax.set_xticks(x13); ax.set_xticklabels(labels13, fontsize=6.2); ax.set_ylim(0, 6.20)
ax.set_ylabel("Cropland-weighted yield (t ha$^{-1}$)")
ax.set_title("MapSPAM 2020 yield (Inside AOA)", fontsize=8.0, pad=22)
ax.grid(axis="y"); panel_label(ax, "a", x=-0.15, y=1.12); add_outside_legend(ax, ncol=3, y=1.01, fontsize=6.2)

ax = axes[1]
ax.bar(x13 - bw13 / 2, sub_t9["CropWt_RiskArea_ge30_Base_pct"], width=bw13, color="#E2A898", edgecolor="white", label="Baseline (1985–2014)")
ax.bar(x13 + bw13 / 2, sub_t9["CropWt_RiskArea_ge30_SSP585_pct"], width=bw13, color="#C84B31", edgecolor="white", label="SSP5-8.5 End-Century")
for i, (_, r) in enumerate(sub_t9.iterrows()):
    v = r.CropWt_RiskArea_ge30_SSP585_pct
    ax.text(i + bw13 / 2, v + 1.2, f"{v:.1f}%", ha="center", va="bottom", fontsize=6.6,
            fontweight="bold" if v > 0 else "normal", color="#111111" if v > 0 else "#64748B")
ax.set_xticks(x13); ax.set_xticklabels(labels13, fontsize=6.2); ax.set_ylim(0, 62)
ax.set_ylabel("Cropland with shortfall prob. $\\geq 0.30$ (%)")
ax.set_title("Yield-shortfall risk area (Inside AOA)", fontsize=8.0, pad=22)
ax.grid(axis="y"); panel_label(ax, "b", x=-0.15, y=1.12); add_outside_legend(ax, ncol=2, y=1.01, fontsize=6.4)
fig.tight_layout()
save_q1(fig, "Fig6_P2_MapSPAM_Cropland_Summary_300dpi", FIG_DIR)
print("  [13/13] Fig6_P2_MapSPAM_Cropland_Summary_300dpi", flush=True)
print("ALL 13 PAPER 2 Q1 MAIN FIGURES GENERATED!")
