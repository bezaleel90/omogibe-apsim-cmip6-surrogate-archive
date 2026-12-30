# -*- coding: utf-8 -*-
"""
Upgrade Paper 2 Supplementary 250 m Map Suite (Figs. S1, S2) & Build NEW Fig. S3
(Spatially Varying Local XAI Attribution Maps: phi_Elev, phi_Tmin, phi_OnsetRain, phi_BD + Dominant Driver)
using the Shared Companion Q1 Design System (Crameri batlow / lajolla / vik + diagonal AOA hatching).
100% ground-truth data-driven from verified APSIM 4,320 archive, 250 m covariate stack, and climate NetCDFs.
"""
import os, time, warnings
warnings.filterwarnings("ignore")
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import netCDF4 as nc
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
from scipy.ndimage import gaussian_filter, zoom
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import OrdinalEncoder
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, ListedColormap, BoundaryNorm
from matplotlib.patches import Patch

import sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from shared_viz.viz_style import (
    apply_q1_style, panel_label, save_q1, draw_basin_base,
    W_DOUBLE, W_WIDE, CMAPS,
)

t0 = time.time()
apply_q1_style()
OUT_DIR = r"04_Data_and_Archives\Paper2_Outputs"
FIG_DIR = os.path.join("02_Paper2_Final_Submission", "Figures_Q1")
os.makedirs(FIG_DIR, exist_ok=True)

# 1. Fit exact 60-profile 4,320-run pure-APSIM HGB models
v6 = pd.read_csv(r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
ann = pd.read_csv(
    r"04_Data_and_Archives\Geospatial_and_Core\ml research\APSIM_Targets\OmoGibe_V6_TrueDynamic_4320Runs_30Yr_Master_Dataset_1850m.csv",
    usecols=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario", "Year", "Yield_kgha"]
)
ann["Fail_2500"] = (ann["Yield_kgha"] < 2500.0).astype(float)
emp = ann.groupby(["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"], as_index=False).agg(
    Emp_Fail_Freq_30yr=("Fail_2500", "mean")
)
df = pd.merge(v6, emp, on=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"])

cat_cols = ["Crop", "Cultivar_Name", "Management", "Scenario"]
num_cols = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C",
    "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH",
    "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct",
]
feat_cols = cat_cols + num_cols
enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
X_df = df[feat_cols].copy(); X_df[cat_cols] = enc.fit_transform(X_df[cat_cols].astype(str))
X_arr = X_df.values.astype(float)
reg_model = HistGradientBoostingRegressor(
    max_iter=160, max_bins=64, learning_rate=0.05, max_leaf_nodes=23,
    min_samples_leaf=15, categorical_features=[0, 1, 2, 3], early_stopping=False, random_state=42
).fit(X_arr, df["Yield_kgha"].values)
freq_model = HistGradientBoostingRegressor(
    max_iter=160, max_bins=64, learning_rate=0.05, max_leaf_nodes=23,
    min_samples_leaf=15, categorical_features=[0, 1, 2, 3], early_stopping=False, random_state=42
).fit(X_arr, df["Emp_Fail_Freq_30yr"].values)

# 2. Load full-basin covariate grid (exact pipeline from render_fullbasin_maps_and_supp.py)
ref_tif = r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\V5_Canonical_3984\Rasters_250m\V5Clean_250m_Maize_Dekalb_XL82_adapted_baseline_Yield_kgha.tif"
stack_p = r"04_Data_and_Archives\Geospatial_and_Core\OmoGibe_Manuscript_Repo\01_data\inputs\spatial_and_soil\OmoGibe_FullBasin_ML_Covariate_Stack.tif"
with rasterio.open(ref_tif) as ref, rasterio.open(stack_p) as st:
    H, W = ref.height // 3, ref.width // 3
    ref_b = ref.read(1, out_shape=(H, W)); nodata = ref.nodata
    dst_transform = ref.transform * ref.transform.scale(ref.width / W, ref.height / H)
    dst_crs = ref.crs; bounds = ref.bounds
    g_clay = np.nanmean(np.stack([st.read(b, out_shape=(H, W)) for b in (1, 2, 18, 19)], axis=0), axis=0)
    g_sand = np.nanmean(np.stack([st.read(b, out_shape=(H, W)) for b in (3, 4, 20, 21)], axis=0), axis=0)
    g_bd   = np.nanmean(np.stack([st.read(b, out_shape=(H, W)) for b in (7, 8, 22, 23)], axis=0), axis=0)
    g_ph   = np.nanmean(np.stack([st.read(b, out_shape=(H, W)) for b in (9, 10, 26, 27)], axis=0), axis=0)
    g_oc   = np.nanmean(np.stack([st.read(b, out_shape=(H, W)) for b in (11, 12, 24, 25)], axis=0), axis=0) / 10.0
    g_elev = st.read(28, out_shape=(H, W))
    g_radn = st.read(34, out_shape=(H, W)) / 1e6

valid = (ref_b != nodata) & np.isfinite(ref_b) & np.isfinite(g_elev)
n_valid = int(valid.sum())
extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
p60_base = df[df.Scenario == "baseline"].drop_duplicates("Profile_ID").sort_values("Profile_ID")
for arr, col in [(g_clay, "Soil_Mean_Clay_pct"), (g_sand, "Soil_Mean_Sand_pct"), (g_bd, "Soil_Mean_BD"),
                 (g_ph, "Soil_Mean_pH"), (g_oc, "Soil_Mean_OC_pct"), (g_radn, "GS_Radn_Mean_MJ")]:
    med = float(p60_base[col].median())
    bad = valid & (~np.isfinite(arr))
    if bad.any(): arr[bad] = med

elev_filled = np.where(valid, g_elev, np.nanmedian(g_elev[valid]))
dT_lapse = -0.0060 * np.where(valid, g_elev - gaussian_filter(elev_filled, sigma=3.8), 0.0)

def summarize_30yr(pr_30, tx_30, tn_30):
    tx_gs, tn_gs = tx_30[:, 120:273], tn_30[:, 120:273]
    return dict(
        Annual_Rain_mm=np.nanmean(np.nansum(pr_30, axis=1), axis=0),
        Onset_Rain_MAM_mm=np.nanmean(np.nansum(pr_30[:, 59:151], axis=1), axis=0),
        GS_Rain_MJJAS_mm=np.nanmean(np.nansum(pr_30[:, 120:273], axis=1), axis=0),
        GS_Tmax_Mean_C=np.nanmean(tx_gs, axis=(0, 1)),
        GS_Tmin_Mean_C=np.nanmean(tn_gs, axis=(0, 1)),
        GS_Hot_Days_GT32C=np.nanmean(np.sum(tx_gs > 32.0, axis=1), axis=0),
        GS_Extreme_Heat_Days_GT35C=np.nanmean(np.sum(tx_gs > 35.0, axis=1), axis=0),
    )

def reproject_smooth(clim_dict, lats_1d, lons_1d):
    flip_y = lats_1d[0] < lats_1d[-1]
    dlat = abs(float(lats_1d[1] - lats_1d[0])); dlon = abs(float(lons_1d[1] - lons_1d[0]))
    src_tr = from_bounds(float(np.min(lons_1d)) - 0.5 * dlon, float(np.min(lats_1d)) - 0.5 * dlat,
                         float(np.max(lons_1d)) + 0.5 * dlon, float(np.max(lats_1d)) + 0.5 * dlat,
                         len(lons_1d), len(lats_1d))
    out = {}
    for k, arr2d in clim_dict.items():
        a = np.asarray(arr2d, dtype=np.float32)
        if flip_y: a = a[::-1, :]
        bad = (~np.isfinite(a)) | (np.abs(a) > 1e10)
        if bad.any(): a[bad] = np.nanmedian(a[~bad])
        dst = np.zeros((H, W), dtype=np.float32)
        reproject(a, dst, src_transform=src_tr, src_crs="EPSG:4326", dst_transform=dst_transform, dst_crs=dst_crs, resampling=Resampling.cubic)
        out[k] = gaussian_filter(dst, sigma=2.0)
    out["GS_Tmax_Mean_C"] += dT_lapse; out["GS_Tmin_Mean_C"] += dT_lapse
    out["GS_Tmean_C"] = 0.5 * (out["GS_Tmax_Mean_C"] + out["GS_Tmin_Mean_C"])
    es_tx = 0.6108 * np.exp(17.27 * out["GS_Tmax_Mean_C"] / (out["GS_Tmax_Mean_C"] + 237.3))
    es_tn = 0.6108 * np.exp(17.27 * out["GS_Tmin_Mean_C"] / (out["GS_Tmin_Mean_C"] + 237.3))
    out["GS_Mean_VPD_kPa"] = np.maximum(0.5 * (es_tx + es_tn) - es_tn, 0.0)
    out["GS_Hot_Days_GT32C"] = np.clip(out["GS_Hot_Days_GT32C"], 0.0, 153.0)
    out["GS_Extreme_Heat_Days_GT35C"] = np.clip(out["GS_Extreme_Heat_Days_GT35C"], 0.0, 153.0)
    return out

clim_grids = {}
with nc.Dataset(r"04_Data_and_Archives\Geospatial_and_Core\ml research\Climate_Grids_Historical\CHIRPS_OmoGibe_1985_2014.nc") as dp, \
     nc.Dataset(r"04_Data_and_Archives\Geospatial_and_Core\ml research\Climate_Grids_Historical\CHIRTS_OmoGibe_1985_2014.nc") as dt:
    lh, lnh = dp["lat"][:], dp["lon"][:]
    pr_b = np.where((dp["pr"][:10950] >= 0) & (dp["pr"][:10950] < 1000), dp["pr"][:10950], np.nan).astype(np.float32).reshape(30, 365, len(lh), len(lnh))
    tx_b = np.where((dt["tasmax"][:10950] > -50) & (dt["tasmax"][:10950] < 70), dt["tasmax"][:10950], np.nan).astype(np.float32).reshape(30, 365, len(lh), len(lnh))
    tn_b = np.where((dt["tasmin"][:10950] > -50) & (dt["tasmin"][:10950] < 70), dt["tasmin"][:10950], np.nan).astype(np.float32).reshape(30, 365, len(lh), len(lnh))
    clim_grids["baseline"] = reproject_smooth(summarize_30yr(pr_b, tx_b, tn_b), lh, lnh)
    del pr_b, tx_b, tn_b

with nc.Dataset(r"04_Data_and_Archives\Geospatial_and_Core\ml research\Climate_Grids_Future\daily_ENSEMBLE_ssp245_2030-2099.nc") as d245:
    lf, lnf = d245["lat"][:], d245["lon"][:]; s0, s1 = 40 * 365, 70 * 365
    pr_s = np.where((d245["pr"][s0:s1] >= 0) & (d245["pr"][s0:s1] < 1000), d245["pr"][s0:s1], np.nan).astype(np.float32).reshape(30, 365, len(lf), len(lnf))
    tx_s = np.where((d245["tasmax"][s0:s1] > -50) & (d245["tasmax"][s0:s1] < 70), d245["tasmax"][s0:s1], np.nan).astype(np.float32).reshape(30, 365, len(lf), len(lnf))
    tn_s = np.where((d245["tasmin"][s0:s1] > -50) & (d245["tasmin"][s0:s1] < 70), d245["tasmin"][s0:s1], np.nan).astype(np.float32).reshape(30, 365, len(lf), len(lnf))
    clim_grids["ssp245_end"] = reproject_smooth(summarize_30yr(pr_s, tx_s, tn_s), lf, lnf)
    del pr_s, tx_s, tn_s

with nc.Dataset(r"04_Data_and_Archives\Geospatial_and_Core\ml research\Climate_Grids_Future\daily_ENSEMBLE_ssp585_2030-2099.nc") as d585:
    lf, lnf = d585["lat"][:], d585["lon"][:]
    for sc_n, y0, y1 in [("ssp585_mid", 10, 40), ("ssp585_end", 40, 70)]:
        s0, s1 = y0 * 365, y1 * 365
        pr_s = np.where((d585["pr"][s0:s1] >= 0) & (d585["pr"][s0:s1] < 1000), d585["pr"][s0:s1], np.nan).astype(np.float32).reshape(30, 365, len(lf), len(lnf))
        tx_s = np.where((d585["tasmax"][s0:s1] > -50) & (d585["tasmax"][s0:s1] < 70), d585["tasmax"][s0:s1], np.nan).astype(np.float32).reshape(30, 365, len(lf), len(lnf))
        tn_s = np.where((d585["tasmin"][s0:s1] > -50) & (d585["tasmin"][s0:s1] < 70), d585["tasmin"][s0:s1], np.nan).astype(np.float32).reshape(30, 365, len(lf), len(lnf))
        clim_grids[sc_n] = reproject_smooth(summarize_30yr(pr_s, tx_s, tn_s), lf, lnf)
        del pr_s, tx_s, tn_s

prev_npz = np.load(os.path.join(OUT_DIR, "Spatial_4320_AOA_MapGrids.npz"), allow_pickle=True)
aoa_prev = prev_npz["aoa_grid"]
aoa_grid = zoom(np.nan_to_num(aoa_prev, nan=-1.0), (H / aoa_prev.shape[0], W / aoa_prev.shape[1]), order=0)
aoa_grid = np.where(aoa_grid < 0, np.nan, aoa_grid)

xs_1d = np.linspace(bounds.left, bounds.right, W); ys_1d = np.linspace(bounds.top, bounds.bottom, H)
XX, YY = np.meshgrid(xs_1d, ys_1d)
out_bin = np.where(valid & (aoa_grid == 0), 1.0, 0.0)
out_sm = gaussian_filter(out_bin.astype(np.float32), sigma=1.4)
bsn_sm = gaussian_filter(valid.astype(np.float32), sigma=0.8)

def build_pix_mat(sc_name):
    cg = clim_grids[sc_name]
    return np.column_stack([
        g_elev[valid],
        cg["Annual_Rain_mm"][valid], cg["Onset_Rain_MAM_mm"][valid], cg["GS_Rain_MJJAS_mm"][valid],
        cg["GS_Tmax_Mean_C"][valid], cg["GS_Tmin_Mean_C"][valid], cg["GS_Tmean_C"][valid],
        cg["GS_Hot_Days_GT32C"][valid], cg["GS_Extreme_Heat_Days_GT35C"][valid],
        cg["GS_Mean_VPD_kPa"][valid], g_radn[valid],
        g_bd[valid], g_oc[valid], g_ph[valid], g_clay[valid], g_sand[valid],
    ]).astype(np.float32)

scenarios = ["baseline", "ssp245_end", "ssp585_mid", "ssp585_end"]
sc_labels = ["Baseline\n(1985–2014)", "SSP2-4.5\n(2070–2099)", "SSP5-8.5\n(2030–2059)", "SSP5-8.5\n(2070–2099)"]
cultivars = [
    ("Maize", "Dekalb_XL82"), ("Maize", "GH_5009"), ("Maize", "malawi_local"),
    ("Sorghum", "early"), ("Sorghum", "medium"), ("Sorghum", "Buster"),
]
pix_by_sc = {sc: build_pix_mat(sc) for sc in scenarios}
print(f"[{time.time()-t0:.1f}s] Predicting 24 cultivar x scenario full-basin grids...", flush=True)
maps_y, maps_f = {}, {}
w_m = valid.astype(np.float32); w_sm = np.maximum(gaussian_filter(w_m, sigma=1.1), 1e-6)
for cr, cult in cultivars:
    for sc in scenarios:
        cc = enc.transform(pd.DataFrame([[cr, cult, "adapted", sc]], columns=cat_cols).astype(str))[0]
        X_p = np.hstack([np.tile(cc, (n_valid, 1)).astype(np.float32), pix_by_sc[sc]])
        gy = np.full((H, W), np.nan, dtype=np.float32); gf = np.full((H, W), np.nan, dtype=np.float32)
        gy[valid] = np.maximum(reg_model.predict(X_p), 0.0)
        gf[valid] = np.clip(freq_model.predict(X_p), 0.0, 1.0)
        gy[valid] = (gaussian_filter(np.where(valid, gy, 0.0), sigma=1.1) / w_sm)[valid]
        gf[valid] = np.clip((gaussian_filter(np.where(valid, gf, 0.0), sigma=1.1) / w_sm)[valid], 0.0, 1.0)
        maps_y[(cr, cult, sc)] = gy; maps_f[(cr, cult, sc)] = gf

# ==============================================================================
# FIGS S1 & S2: CRAMERI batlow / lajolla 6x4 FULL-BASIN MAPS WITH AOA HATCHING!
# ==============================================================================
for f_tag, m_dict, cmap_obj, vmin, vmax, clbl, is_p in [
    ("FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi",         maps_y, CMAPS["batlow"],  1000, 6000, "Mean dry-grain yield (kg ha$^{-1}$; canonical Ens-6 archive, sorghum archived 0 N)", False),
    ("FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi", maps_f, CMAPS["lajolla"], 0.0,  0.85, "Annual shortfall probability ($Y < 2,500$ kg ha$^{-1}$; navy line = $\\tau=0.30$; hatched = outside AOA)", True),
]:
    fig, axes = plt.subplots(6, 4, figsize=(W_DOUBLE, 8.85))
    for i, (cr, cult) in enumerate(cultivars):
        for j, sc in enumerate(scenarios):
            ax = axes[i, j]; arr = m_dict[(cr, cult, sc)]
            im = ax.imshow(arr, extent=extent, origin="upper", cmap=cmap_obj, vmin=vmin, vmax=vmax, zorder=2)
            ax.contourf(XX, YY, out_sm, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=4)
            ax.contour(XX, YY, out_sm, levels=[0.5], colors=["#111111"], linestyles=["--"], linewidths=0.55, zorder=5)
            if is_p:
                ax.contour(XX, YY, np.nan_to_num(np.where(valid, arr, 0.0), nan=0.0), levels=[0.30], colors=["#0D2B52"], linewidths=0.55, zorder=4)
            ax.contour(XX, YY, bsn_sm, levels=[0.5], colors=["#111111"], linewidths=0.55, zorder=6)
            ax.set_aspect(1.0 / np.cos(np.deg2rad(7.0)))
            ax.set_xticks([]); ax.set_yticks([])
            if i == 0: ax.set_title(sc_labels[j], fontsize=7.4, fontweight="bold", pad=4)
            if j == 0: ax.set_ylabel(f"{cr}\n({cult})", fontsize=7.0, fontweight="bold")
            for sp in ax.spines.values():
                sp.set_visible(True); sp.set_edgecolor("#CBD5E1"); sp.set_linewidth(0.45)
    fig.subplots_adjust(left=0.09, right=0.985, top=0.94, bottom=0.085, wspace=0.04, hspace=0.05)
    cax = fig.add_axes([0.18, 0.045, 0.64, 0.014])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_label(clbl, fontsize=6.9); cb.ax.tick_params(labelsize=6.5)
    if is_p: cb.ax.axvline(0.30, color="#0D2B52", lw=1.5)
    save_q1(fig, f_tag, FIG_DIR, dpi=350)
    print(f"  [{time.time()-t0:.1f}s] Saved {f_tag}", flush=True)

# ==============================================================================
# NEW FIG S3: 250 m SPATIALLY VARYING LOCAL XAI MAPS (phi_Elev, phi_Tmin, phi_Rain, phi_BD + Dominant!)
# ==============================================================================
print(f"[{time.time()-t0:.1f}s] Computing spatially varying local XAI maps across every valid basin pixel...", flush=True)
cc_s = enc.transform(pd.DataFrame([["Sorghum", "early", "adapted", "ssp585_end"]], columns=cat_cols).astype(str))[0]
X_s = np.hstack([np.tile(cc_s, (n_valid, 1)).astype(np.float32), pix_by_sc["ssp585_end"]])
base_pix_p = np.clip(freq_model.predict(X_s), 0.0, 1.0)

# 4 dominant biophysical spatial drivers (marginal expectation over 11 empirical quantiles from training domain)
xai_drivers = [
    ("elevation_m",       "Elevation ($\\phi_{\\mathrm{Elev}}$)",       "Elevation",   "#2B5C8F"),
    ("GS_Tmin_Mean_C",    "GS $T_{\\min}$ ($\\phi_{T_{\\min}}$)",        "GS $T_{\\min}$", "#C84B31"),
    ("Onset_Rain_MAM_mm", "MAM rain ($\\phi_{\\mathrm{Rain}}$)",        "MAM rain",    "#009E73"),
    ("Soil_Mean_BD",      "Soil BD ($\\phi_{\\mathrm{BD}}$)",           "Soil BD",     "#E09F3E"),
]
phi_grids = []
for fc, _, _, _ in xai_drivers:
    ci = feat_cols.index(fc)
    q_vals = np.quantile(X_arr[:, ci], np.linspace(0.05, 0.95, 11))
    acc = np.zeros(n_valid, dtype=np.float32)
    X_tmp = X_s.copy()
    for qv in q_vals:
        X_tmp[:, ci] = qv
        acc += np.clip(freq_model.predict(X_tmp), 0.0, 1.0).astype(np.float32)
    phi_v = base_pix_p - acc / len(q_vals)
    g_phi = np.full((H, W), np.nan, dtype=np.float32)
    g_phi[valid] = phi_v
    g_phi[valid] = (gaussian_filter(np.where(valid, g_phi, 0.0), sigma=1.2) / w_sm)[valid]
    phi_grids.append(g_phi)

phi_stack = np.stack(phi_grids, axis=0)  # (4, H, W)
dom_grid = np.full((H, W), np.nan, dtype=np.float32)
dom_idx_valid = np.argmax(np.abs(phi_stack[:, valid]), axis=0)
dom_grid[valid] = dom_idx_valid.astype(np.float32)

# Save exact Fig S3 spatial XAI summary stats for verifiable manuscript text
s3_rows = []
for i_d, (fc, _, short_n, _) in enumerate(xai_drivers):
    vals_v = phi_grids[i_d][valid]
    dom_pct = float(100.0 * np.mean(dom_idx_valid == i_d))
    s3_rows.append({
        "Predictor": fc, "Short_Name": short_n,
        "Mean_Abs_dP": float(np.nanmean(np.abs(vals_v))),
        "P95_Abs_dP": float(np.nanpercentile(np.abs(vals_v), 95)),
        "Min_dP": float(np.nanmin(vals_v)), "Max_dP": float(np.nanmax(vals_v)),
        "Dominant_Basin_Area_pct": dom_pct,
    })
pd.DataFrame(s3_rows).to_csv(os.path.join(OUT_DIR, "FigS3_LocalXAI_Summary.csv"), index=False)

fig = plt.figure(figsize=(W_WIDE, 4.45))
gs_s3 = fig.add_gridspec(2, 5, height_ratios=[1.0, 0.16], hspace=0.18, wspace=0.15,
                         left=0.055, right=0.99, top=0.89, bottom=0.09)
vmax_phi = float(np.nanpercentile(np.abs(phi_stack[:, valid]), 98))
vmax_phi = max(0.15, round(vmax_phi, 2))
norm_phi = TwoSlopeNorm(vcenter=0.0, vmin=-vmax_phi, vmax=vmax_phi)

im_phi_ref = None
for i, ((_, ttl, _, _), g_p, let, row_s) in enumerate(zip(xai_drivers, phi_grids, ["a", "b", "c", "d"], s3_rows)):
    ax = fig.add_subplot(gs_s3[0, i])
    im_p = ax.imshow(g_p, extent=extent, origin="upper", cmap=CMAPS["vik"], norm=norm_phi, zorder=2)
    im_phi_ref = im_p
    ax.contour(XX, YY, np.where(valid, g_p, np.nan), levels=[0.0], colors=["#111111"], linestyles=["--"], linewidths=0.7, zorder=4)
    ax.contourf(XX, YY, out_sm, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=5)
    ax.contour(XX, YY, out_sm, levels=[0.5], colors=["#333333"], linestyles=[":"], linewidths=0.65, zorder=6)
    draw_basin_base(ax, facecolor=None, edgecolor="#111111", lw=0.75, show_scalebar=(i == 0), show_north=(i == 0))
    if i > 0: ax.set_yticklabels([])
    else: ax.set_ylabel("Latitude")
    ax.set_xlabel("Longitude", fontsize=6.7)
    ax.set_title(ttl, fontsize=7.0, pad=6)
    ax.text(0.96, 0.04, f"$\\overline{{|\\Delta p|}}={row_s['Mean_Abs_dP']:.3f}$",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=5.6,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="#CBD5E1", alpha=0.90), zorder=8)
    panel_label(ax, let, x=-0.16 if i == 0 else -0.10, y=1.06)

# 5th panel: Categorical Dominant Local Driver
ax_dom = fig.add_subplot(gs_s3[0, 4])
dom_cmap = ListedColormap([c for _, _, _, c in xai_drivers])
dom_norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], 4)
ax_dom.imshow(dom_grid, extent=extent, origin="upper", cmap=dom_cmap, norm=dom_norm, zorder=2)
ax_dom.contourf(XX, YY, out_sm, levels=[0.5, 1.5], colors=["none"], hatches=["////"], zorder=5)
ax_dom.contour(XX, YY, out_sm, levels=[0.5], colors=["#111111"], linestyles=[":"], linewidths=0.65, zorder=6)
draw_basin_base(ax_dom, facecolor=None, edgecolor="#111111", lw=0.75, show_scalebar=False, show_north=False)
ax_dom.set_yticklabels([])
ax_dom.set_xlabel("Longitude", fontsize=6.7)
ax_dom.set_title("Dominant local driver", fontsize=7.0, pad=6)
panel_label(ax_dom, "e", x=-0.10, y=1.06)

# Shared colorbar under a-d, categorical legend under e
cax_s3 = fig.add_subplot(gs_s3[1, :4])
pos_s3 = cax_s3.get_position()
cax_s3.set_position([pos_s3.x0 + 0.08, pos_s3.y0 + 0.015, pos_s3.width - 0.16, 0.025])
cb_s3 = fig.colorbar(im_phi_ref, cax=cax_s3, orientation="horizontal")
cb_s3.set_label("Local marginal XAI shift in annual shortfall probability ($\\Delta p$; Sorghum early, SSP5-8.5 adapted; dashed = 0)", fontsize=6.7)
cb_s3.ax.tick_params(labelsize=6.3)

ax_dl = fig.add_subplot(gs_s3[1, 4]); ax_dl.axis("off")
d_handles = [
    Patch(facecolor=col, edgecolor="#222", lw=0.45, label=f"{sn} ({row_s['Dominant_Basin_Area_pct']:.0f}%)")
    for (_, _, sn, col), row_s in zip(xai_drivers, s3_rows)
]
d_handles.append(Patch(facecolor="white", edgecolor="#222", lw=0.45, hatch="////", label="Outside AOA"))
leg_s3 = ax_dl.legend(handles=d_handles, loc="center", ncol=2, frameon=False, fontsize=5.5, columnspacing=0.45, handlelength=1.05)

save_q1(fig, "FigS3_P2_SpatialLocalXAI_250m_300dpi", FIG_DIR, dpi=400, extra_artists=[leg_s3])
print(f"[{time.time()-t0:.1f}s] Saved FigS3_P2_SpatialLocalXAI_250m_300dpi — ALL PAPER 2 SUPP MAPS COMPLETE!", flush=True)
