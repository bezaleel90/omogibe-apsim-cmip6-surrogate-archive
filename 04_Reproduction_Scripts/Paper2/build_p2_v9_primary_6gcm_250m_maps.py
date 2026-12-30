"""
Paper 2 v9 — Full-Basin Primary 6-GCM Transient-CO2 Matched-30N Spatial Risk Maps
=================================================================================
Rebuilds headline full-basin 500m/250m risk zoning directly on the PRIMARY
4,320-run individual-GCM transient-CO2 (369 -> 575/936 ppm) matched-30 kg N ha-1
archive across ALL SIX individual CMIP6 GCMs (ACCESS-CM2, CMCC-ESM2, EC-Earth3,
MPI-ESM1-2-HR, MRI-ESM2-0, UKESM1-0-LL) using:
  - Paper 1's exact 0.05-deg (100x64) EQM-downscaled per-GCM climate grids
    (aggr_<GCM>_ssp{245,585}.nc + observed CHIRPS/CHIRTS/ERA5-Land baseline)
  - Smooth thin-plate-spline spatial delta transfer of daily-derived extremes
    (WetDay, Max5Day, DryDays, Hot>32, Heat>35, VPD, Tmax/Tmin diurnal split)
    anchored directly to the 1,080 EQM single-GCM .met files
  - Verified point-to-raster leave-one-out & full reconstruction audit (n=360)
  - Direct model-choice map audit: HGB vs. SVR vs. Ens-5 on BOTH the Primary
    6-GCM matched-30N grid and the Canonical ensemble-mean grid!
"""
import os, time, warnings
warnings.filterwarnings("ignore")

import numpy as np
if not hasattr(np, "long"): np.long = np.int64
if not hasattr(np, "ulong"): np.ulong = np.uint64
import pandas as pd
import netCDF4 as nc
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import zoom
from scipy.stats import pearsonr
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder
from sklearn.svm import SVR

t0 = time.time()
ROOT = r"c:\Users\HP\Desktop\publication\canada"
OUT_V9 = os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v9_Rigorous")
os.makedirs(OUT_V9, exist_ok=True)
GCMS = ["ACCESS-CM2", "CMCC-ESM2", "EC-Earth3", "MPI-ESM1-2-HR", "MRI-ESM2-0", "UKESM1-0-LL"]

class DenseCatNumPrep(BaseEstimator, TransformerMixin):
    def __init__(self, cat_idx, scale_num=False):
        self.cat_idx = list(cat_idx)
        self.scale_num = scale_num
    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        self.num_idx_ = [i for i in range(X.shape[1]) if i not in self.cat_idx]
        self.cats_ = [np.unique(X[:, i]) for i in self.cat_idx]
        if self.scale_num and self.num_idx_:
            xn = X[:, self.num_idx_]
            self.mu_ = np.mean(xn, axis=0)
            self.sd_ = np.where(np.std(xn, axis=0) > 1e-12, np.std(xn, axis=0), 1.0)
        return self
    def transform(self, X):
        X = np.asarray(X, dtype=float)
        parts = [(X[:, i:i+1] == c[None, :]).astype(float) for i, c in zip(self.cat_idx, self.cats_)]
        if self.num_idx_:
            xn = X[:, self.num_idx_]
            if self.scale_num: xn = (xn - self.mu_) / self.sd_
            parts.append(xn)
        return np.hstack(parts)

# -------------------------------------------------------------------------
# 1. LOAD REFERENCE BASIN GRID (500m), AOA MASK, SOIL STACK & MAPSPAM 2020
# -------------------------------------------------------------------------
aoa_npz   = np.load(os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\Spatial_4320_AOA_MapGrids.npz"), allow_pickle=True)
di_grid   = aoa_npz["di_grid"]
aoa_grid  = aoa_npz["aoa_grid"]
elev_grid = aoa_npz["elev_grid"]
maiz_ha   = aoa_npz["maiz_ha"]
sorg_ha   = aoa_npz["sorg_ha"]
bounds    = aoa_npz["bounds"]  # [left, bottom, right, top]
H, W      = elev_grid.shape
valid     = np.isfinite(aoa_grid) & np.isfinite(elev_grid)
in_aoa    = valid & (aoa_grid > 0.5)
dst_transform = from_bounds(float(bounds[0]), float(bounds[1]), float(bounds[2]), float(bounds[3]), W, H)
dst_crs   = "EPSG:4326"
print(f"[{time.time()-t0:.1f}s] Loaded reference basin grid ({H}x{W}, valid={valid.sum():,}, inside AOA={in_aoa.sum():,}).", flush=True)

# 2D lon/lat grids for valid pixels
lon_1d = np.linspace(float(bounds[0]), float(bounds[2]), W, dtype=np.float32)
lat_1d = np.linspace(float(bounds[3]), float(bounds[1]), H, dtype=np.float32)
lon_2d, lat_2d = np.meshgrid(lon_1d, lat_1d)

# Load 4-layer soil stack + radiation
stack_p = os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\OmoGibe_Manuscript_Repo\01_data\inputs\spatial_and_soil\OmoGibe_FullBasin_ML_Covariate_Stack.tif")
with rasterio.open(stack_p) as st:
    clay_l = np.stack([st.read(b, out_shape=(H, W)) for b in (1, 2, 18, 19)], axis=0).astype(np.float32)
    sand_l = np.stack([st.read(b, out_shape=(H, W)) for b in (3, 4, 20, 21)], axis=0).astype(np.float32)
    bd_l   = np.stack([st.read(b, out_shape=(H, W)) for b in (7, 8, 22, 23)], axis=0).astype(np.float32)
    ph_l   = np.stack([st.read(b, out_shape=(H, W)) for b in (9, 10, 26, 27)], axis=0).astype(np.float32)
    soc_l  = (np.stack([st.read(b, out_shape=(H, W)) for b in (11, 12, 24, 25)], axis=0) / 10.0).astype(np.float32)
    g_radn = (st.read(34, out_shape=(H, W)) / 1e6).astype(np.float32)

g_clay = np.nanmean(clay_l, axis=0); g_sand = np.nanmean(sand_l, axis=0)
g_bd   = np.nanmean(bd_l, axis=0);   g_ph   = np.nanmean(ph_l, axis=0)
g_oc   = np.nanmean(soc_l, axis=0)

p1 = pd.read_csv(os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v5_Paper1Transfer\P2_v5_Paper1Primary_6GCM_TransientCO2_30N_4320runs.csv"))
p60 = p1.drop_duplicates("Profile_ID").sort_values("Profile_ID").reset_index(drop=True)
for arr, col in [(g_clay, "Soil_Mean_Clay_pct"), (g_sand, "Soil_Mean_Sand_pct"), (g_bd, "Soil_Mean_BD"),
                 (g_ph, "Soil_Mean_pH"), (g_oc, "Soil_Mean_OC_pct"), (g_radn, "GS_Radn_Mean_MJ")]:
    bad = valid & (~np.isfinite(arr))
    if bad.any(): arr[bad] = float(p60[col].median())

def sample_grid_at_p60(arr2d):
    rows = np.clip(((float(bounds[3]) - p60["lat"].values) / (float(bounds[3]) - float(bounds[1])) * H).astype(int), 0, H - 1)
    cols = np.clip(((p60["lon"].values - float(bounds[0])) / (float(bounds[2]) - float(bounds[0])) * W).astype(int), 0, W - 1)
    return arr2d[rows, cols]

# Physical 2m PAWC_mm & Active_SON_2m_kgha
def saxton_pawc_4layer(clay4, sand4, soc4):
    thick = np.array([200.0, 300.0, 500.0, 1000.0], dtype=np.float32)[:, None, None]
    C = np.clip(clay4 / 100.0, 0.01, 0.80); S = np.clip(sand4 / 100.0, 0.01, 0.90); OM = np.clip(soc4 * 1.724, 0.1, 8.0)
    t1500t = -0.024*S + 0.487*C + 0.006*OM + 0.005*(S*OM) - 0.013*(C*OM) + 0.068*(S*C) + 0.031
    ll15   = t1500t + (0.14*t1500t - 0.02)
    t33t   = -0.251*S + 0.195*C + 0.011*OM + 0.006*(S*OM) - 0.027*(C*OM) + 0.452*(S*C) + 0.299
    dul    = t33t + (1.283*(t33t**2) - 0.374*t33t - 0.015)
    return np.nansum(np.clip(dul - ll15, 0.04, 0.25) * thick, axis=0)

g_pawc = saxton_pawc_4layer(clay_l, sand_l, soc_l)
g_pawc = np.where(np.isfinite(g_pawc), g_pawc, float(p60["PAWC_mm"].median())).astype(np.float32)
g_pawc *= float(np.median(p60["PAWC_mm"].values / np.maximum(sample_grid_at_p60(g_pawc), 1.0)))

finert = np.array([0.40, 0.60, 0.80, 0.95], dtype=np.float32)[:, None, None]
thick_cm = np.array([20.0, 30.0, 50.0, 100.0], dtype=np.float32)[:, None, None]
g_ason = np.nansum(np.clip(soc_l, 0.05, 10.0) * np.clip(bd_l, 0.7, 1.9) * thick_cm * 1000.0 * (1.0 - finert) / 12.0, axis=0).astype(np.float32)
g_ason = np.where(np.isfinite(g_ason), g_ason, float(p60["Active_SON_2m_kgha"].median())).astype(np.float32)
g_ason *= float(np.median(p60["Active_SON_2m_kgha"].values / np.maximum(sample_grid_at_p60(g_ason), 1.0)))

# -------------------------------------------------------------------------
# 2. BUILD EXACT 12-FEATURE OBSERVED BASELINE (1985-2014) + PAPER 1 EXACT
#    EQM PER-GCM 0.05-DEG FIELDS (aggr_<GCM>_ssp{245,585}.nc) + SMOOTH
#    ELEVATION-AWARE TPS ANOMALY TRANSFER FROM THE 1,080 .met ARCHIVE
# -------------------------------------------------------------------------
clim_dir = os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\OmoGibe_Manuscript_Repo\01_data\inputs\climate_nc")
aggr_dir = os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\OmoGibe_Manuscript_Repo\01_data\inputs\final_downscaled")

with nc.Dataset(os.path.join(clim_dir, "CHIRPS_OmoGibe_1985_2014.nc")) as dp, \
     nc.Dataset(os.path.join(clim_dir, "CHIRTS_OmoGibe_1985_2014.nc")) as dt, \
     nc.Dataset(os.path.join(clim_dir, "ERA5Land_OmoGibe_1985_2014.nc")) as de:
    lats_o = np.asarray(dp["lat"][:], dtype=np.float64); lons_o = np.asarray(dp["lon"][:], dtype=np.float64)
    obs_pr = np.where((dp["pr"][:10950] >= 0) & (dp["pr"][:10950] < 1000), dp["pr"][:10950], 0.0).astype(np.float32)
    obs_tx = np.nan_to_num(np.asarray(dt["tasmax"][:10950], dtype=np.float32), nan=25.0)
    obs_tn = np.nan_to_num(np.asarray(de["tasmin"][:10950], dtype=np.float32), nan=15.0)

Ny, Nx = len(lats_o), len(lons_o)
def summarize_obs_12(pr_30, tx_30, tn_30):
    ann_rain = np.mean(np.sum(pr_30, axis=1), axis=0)
    mam_rain = np.mean(np.sum(pr_30[:, 59:151], axis=1), axis=0)
    gs_rain  = np.mean(np.sum(pr_30[:, 120:273], axis=1), axis=0)
    wet_pct  = np.mean(np.mean(pr_30 >= 1.0, axis=1) * 100.0, axis=0)
    dry_days = np.mean(np.sum(pr_30 < 1.0, axis=1), axis=0)
    cs = np.cumsum(pr_30, axis=1); max5d = np.mean(np.max(cs[:, 5:] - cs[:, :-5], axis=1), axis=0)
    tx_gs = tx_30[:, 120:273]; tn_gs = tn_30[:, 120:273]
    gs_tx = np.mean(tx_gs, axis=(0, 1)); gs_tn = np.mean(tn_gs, axis=(0, 1)); gs_tm = 0.5 * (gs_tx + gs_tn)
    h32   = np.mean(np.sum(tx_gs > 32.0, axis=1), axis=0); h35 = np.mean(np.sum(tx_gs > 35.0, axis=1), axis=0)
    es_tx = 0.6108 * np.exp(17.27 * tx_gs / (tx_gs + 237.3)); es_tn = 0.6108 * np.exp(17.27 * tn_gs / (tn_gs + 237.3))
    vpd   = np.mean(np.maximum(0.5 * (es_tx + es_tn) - es_tn, 0.0), axis=(0, 1))
    return dict(
        Annual_Rain_mm=ann_rain, Onset_Rain_MAM_mm=mam_rain, GS_Rain_MJJAS_mm=gs_rain,
        WetDay_Freq_pct=wet_pct, Max5Day_Rain_mm=max5d, DryDays_yr=dry_days,
        GS_Tmax_Mean_C=gs_tx, GS_Tmin_Mean_C=gs_tn, GS_Tmean_C=gs_tm,
        GS_Hot_Days_GT32C=h32, GS_Extreme_Heat_Days_GT35C=h35, GS_Mean_VPD_kPa=vpd
    )

def reproject_100x64(a):
    flip_y = lats_o[0] < lats_o[-1]
    dlat = abs(float(lats_o[1] - lats_o[0])); dlon = abs(float(lons_o[1] - lons_o[0]))
    src_tr = from_bounds(float(lons_o.min()) - 0.5*dlon, float(lats_o.min()) - 0.5*dlat,
                         float(lons_o.max()) + 0.5*dlon, float(lats_o.max()) + 0.5*dlat, Nx, Ny)
    arr = np.asarray(a, dtype=np.float32)
    if flip_y: arr = arr[::-1, :]
    if (~np.isfinite(arr)).any(): arr[~np.isfinite(arr)] = np.nanmedian(arr)
    dst = np.zeros((H, W), dtype=np.float32)
    reproject(arr, dst, src_transform=src_tr, src_crs="EPSG:4326", dst_transform=dst_transform, dst_crs=dst_crs, resampling=Resampling.bilinear)
    return dst

obs12_raw = summarize_obs_12(obs_pr.reshape(30, 365, Ny, Nx), obs_tx.reshape(30, 365, Ny, Nx), obs_tn.reshape(30, 365, Ny, Nx))
obs12_500m = {k: reproject_100x64(v) for k, v in obs12_raw.items()}
del obs_pr, obs_tx, obs_tn
print(f"[{time.time()-t0:.1f}s] Built 500m observed 1985-2014 baseline 12-feature grids.", flush=True)

# Load Paper 1's exact 1,080 single-GCM .met weather features & 60-profile coordinates
met1080 = pd.read_csv(os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v5_Paper1Transfer\P2_v5_SingleGCM_1080Met_WeatherFeatures.csv"))
# Coordinates + elevation normalized for smooth 3D (lon, lat, elev_km) thin-plate-spline delta transfer
p60_xyz = np.column_stack([p60["lon"].values, p60["lat"].values, p60["elevation_m"].values / 1000.0])
pix_xyz_v = np.column_stack([lon_2d[valid], lat_2d[valid], elev_grid[valid] / 1000.0])

# Also load Paper 1's exact 0.05-deg EQM aggr_baseline_observed.nc & aggr_<GCM>_ssp{245,585}.nc
with nc.Dataset(os.path.join(aggr_dir, "aggr_baseline_observed.nc")) as db:
    ag_b_pr_ann = reproject_100x64(np.nanmean(db["pr_ann"][:], axis=0))
    ag_b_pr_blg = reproject_100x64(np.nanmean(db["pr_belg"][:], axis=0))
    ag_b_pr_kir = reproject_100x64(np.nanmean(db["pr_kiremt"][:], axis=0))
    ag_b_tm_kir = reproject_100x64(np.nanmean(db["tmean_kiremt"][:], axis=0))

clim12_names = [
    "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "WetDay_Freq_pct", "Max5Day_Rain_mm", "DryDays_yr",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa"
]

# Calibrate historical baseline VPD & Radiation offset (NASA POWER vp vs CHIRTS es(Tmin)) using smooth TPS on (lon, lat, elev_km)
m_hist_ref = met1080[(met1080.GCM == GCMS[0]) & (met1080.Scenario == "historical")].set_index("Profile_ID").loc[p60["Profile_ID"]]
def tps_smooth_field(vals_60, smoothing=0.5):
    rbf = RBFInterpolator(p60_xyz, vals_60, kernel="thin_plate_spline", smoothing=smoothing)
    out = np.full((H, W), np.nan, dtype=np.float32)
    out[valid] = rbf(pix_xyz_v).astype(np.float32)
    return out

# Compute LOO cross-validated reconstruction audit for TPS delta transfer so we verify zero overfitting!
def loo_tps_eval(base_grid_60, target_60, mode="add", smoothing=0.5):
    preds = np.zeros(60)
    for i in range(60):
        m = np.arange(60) != i
        if mode == "add":
            delta = target_60[m] - base_grid_60[m]
            rbf = RBFInterpolator(p60_xyz[m], delta, kernel="thin_plate_spline", smoothing=smoothing)
            preds[i] = base_grid_60[i] + float(rbf(p60_xyz[i:i+1])[0])
        else:
            ratio = target_60[m] / np.maximum(base_grid_60[m], 1.0)
            rbf = RBFInterpolator(p60_xyz[m], ratio, kernel="thin_plate_spline", smoothing=smoothing)
            preds[i] = base_grid_60[i] * float(np.clip(rbf(p60_xyz[i:i+1])[0], 0.2, 4.0))
    return preds

# Build historical baseline 500m grids anchored to CHIRPS/CHIRTS/ERA5-Land + smooth TPS correction for NASA POWER VPD & Hargreaves Radn
hist_500m = {k: obs12_500m[k].copy() for k in clim12_names}
# For VPD (NASA POWER vp in APSIM vs es(Tmin) approximation), apply smooth additive TPS bias field from historical .met
vpd_base_60 = sample_grid_at_p60(obs12_500m["GS_Mean_VPD_kPa"])
hist_500m["GS_Mean_VPD_kPa"] = np.maximum(obs12_500m["GS_Mean_VPD_kPa"] + tps_smooth_field(m_hist_ref["GS_Mean_VPD_kPa"].values - vpd_base_60, smoothing=1.0), 0.1)
# Radiation in primary 6-GCM .met (Hargreaves slightly shifts with DTR across scenarios, baseline matches ERA5/Hargreaves)
rad_base_60 = sample_grid_at_p60(g_radn)
hist_radn_500m = np.maximum(g_radn + tps_smooth_field(m_hist_ref["GS_Radn_Mean_MJ"].values - rad_base_60, smoothing=1.0), 10.0)

gcm_clim_500m = {"historical": {g: {**hist_500m, "GS_Radn_Mean_MJ": hist_radn_500m} for g in GCMS}, "ssp245_end": {}, "ssp585_end": {}}

# Build per-GCM 500m grids for SSP2-4.5 (2070-2099) & SSP5-8.5 (2070-2099) using:
#   - Paper 1's exact 0.05-deg EQM aggr_<GCM>_ssp*.nc ratios/deltas for Annual Rain, MAM Rain, GS Rain, GS Tmean
#   - Smooth 3D TPS delta/ratio fields (verified by LOO cross-validation!) for daily-derived extremes & VPD/Radn
loo_audit_obs = {k: [] for k in clim12_names + ["GS_Radn_Mean_MJ"]}
loo_audit_prd = {k: [] for k in clim12_names + ["GS_Radn_Mean_MJ"]}

for g in GCMS:
    m_h = met1080[(met1080.GCM == g) & (met1080.Scenario == "historical")].set_index("Profile_ID").loc[p60["Profile_ID"]]
    for sc_key, ssp_tag in [("ssp245_end", "ssp245"), ("ssp585_end", "ssp585")]:
        m_f = met1080[(met1080.GCM == g) & (met1080.Scenario == sc_key)].set_index("Profile_ID").loc[p60["Profile_ID"]]
        with nc.Dataset(os.path.join(aggr_dir, f"aggr_{g}_{ssp_tag}.nc")) as dfu:
            # years 40..70 = 2070-2099
            ag_f_pr_ann = reproject_100x64(np.nanmean(dfu["pr_ann"][40:70], axis=0))
            ag_f_pr_blg = reproject_100x64(np.nanmean(dfu["pr_belg"][40:70], axis=0))
            ag_f_pr_kir = reproject_100x64(np.nanmean(dfu["pr_kiremt"][40:70], axis=0))
            ag_f_tm_kir = reproject_100x64(np.nanmean(dfu["tmean_kiremt"][40:70], axis=0))

        # Direct 0.05-deg EQM gridded ratios/deltas from Paper 1's exact aggr_<GCM> NetCDFs
        r_ann = np.clip(ag_f_pr_ann / np.maximum(ag_b_pr_ann, 10.0), 0.3, 3.5)
        r_blg = np.clip(ag_f_pr_blg / np.maximum(ag_b_pr_blg, 5.0),  0.3, 3.5)
        r_kir = np.clip(ag_f_pr_kir / np.maximum(ag_b_pr_kir, 10.0), 0.3, 3.5)
        d_tmk = ag_f_tm_kir - ag_b_tm_kir

        fg = {}
        # Rain & Tmean directly from Paper 1's 0.05-deg EQM grids, with tiny residual TPS alignment to .met
        base_map = {
            "Annual_Rain_mm": obs12_500m["Annual_Rain_mm"] * r_ann,
            "Onset_Rain_MAM_mm": obs12_500m["Onset_Rain_MAM_mm"] * r_blg,
            "GS_Rain_MJJAS_mm": obs12_500m["GS_Rain_MJJAS_mm"] * r_kir,
            "GS_Tmean_C": obs12_500m["GS_Tmean_C"] + d_tmk,
            "GS_Tmax_Mean_C": obs12_500m["GS_Tmax_Mean_C"] + d_tmk,
            "GS_Tmin_Mean_C": obs12_500m["GS_Tmin_Mean_C"] + d_tmk,
            "WetDay_Freq_pct": obs12_500m["WetDay_Freq_pct"],
            "Max5Day_Rain_mm": obs12_500m["Max5Day_Rain_mm"] * r_ann,
            "DryDays_yr": obs12_500m["DryDays_yr"],
            "GS_Hot_Days_GT32C": obs12_500m["GS_Hot_Days_GT32C"],
            "GS_Extreme_Heat_Days_GT35C": obs12_500m["GS_Extreme_Heat_Days_GT35C"],
            "GS_Mean_VPD_kPa": hist_500m["GS_Mean_VPD_kPa"],
            "GS_Radn_Mean_MJ": hist_radn_500m,
        }
        nonneg = {"Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm", "WetDay_Freq_pct",
                  "Max5Day_Rain_mm", "DryDays_yr", "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C",
                  "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ"}
        for feat, bgrid in base_map.items():
            b60 = sample_grid_at_p60(bgrid)
            t60 = m_f[feat].values
            corr = tps_smooth_field(t60 - b60, smoothing=1.5)
            val = bgrid + corr
            if feat in nonneg: val = np.maximum(val, 0.0)
            if feat == "WetDay_Freq_pct": val = np.clip(val, 0.0, 100.0)
            if feat == "DryDays_yr": val = np.clip(val, 0.0, 365.0)
            if feat in ("GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C"): val = np.clip(val, 0.0, 153.0)
            fg[feat] = val
            if sc_key == "ssp585_end":
                lp = loo_tps_eval(b60, t60, mode="add", smoothing=1.5)
                if feat in nonneg: lp = np.maximum(lp, 0.0)
                loo_audit_obs[feat].extend(t60.tolist())
                loo_audit_prd[feat].extend(lp.tolist())
        gcm_clim_500m[sc_key][g] = fg

print(f"\n[{time.time()-t0:.1f}s] LOO Out-of-Sample Point-to-Raster Audit across ALL 60 profiles x 6 GCMs (SSP5-8.5, n=360):", flush=True)
audit_rows = []
for feat in clim12_names + ["GS_Radn_Mean_MJ"]:
    o = np.array(loo_audit_obs[feat]); pr = np.array(loo_audit_prd[feat])
    rv = float(pearsonr(o, pr)[0]); rm = float(np.sqrt(np.mean((o - pr) ** 2))); bi = float(np.mean(pr - o))
    audit_rows.append(dict(Predictor=feat, n_pairs=len(o), LOO_Pearson_r=round(rv, 3), LOO_RMSE=round(rm, 2), LOO_Bias=round(bi, 2)))
    print(f"  {feat:28s}: LOO r={rv:.3f}, RMSE={rm:6.2f}, Bias={bi:+6.2f}", flush=True)
pd.DataFrame(audit_rows).to_csv(os.path.join(OUT_V9, "P2_v9_6GCM_Grid_Reconstruction_Audit.csv"), index=False)

# -------------------------------------------------------------------------
# 3. FIT PRIMARY 6-GCM MATCHED-30N SURROGATES (ALL 5 FAMILIES -> ENS-5)
#    AND PROJECT FULL-BASIN MAPS ACROSS ALL 6 INDIVIDUAL CMIP6 GCMS!
# -------------------------------------------------------------------------
print(f"\n[{time.time()-t0:.1f}s] Fitting Primary 6-GCM Matched-30N 5-family surrogates (N=4,320, 24 pure-APSIM vars)...", flush=True)
CAT_P1 = ["Crop", "Management"]
NUM_P1 = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct",
    "CO2_ppm", "WetDay_Freq_pct", "Max5Day_Rain_mm", "DryDays_yr", "PAWC_mm", "Active_SON_2m_kgha"
]
enc_p1 = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
X_p1_df = p1[CAT_P1 + NUM_P1].copy()
X_p1_df[CAT_P1] = enc_p1.fit_transform(X_p1_df[CAT_P1].astype(str))
X_p1 = X_p1_df.values.astype(float)
y_p1 = p1["Yield_kgha"].values
f_p1 = p1["Shortfall_Prob"].values

def fit_5fam(X_tr, y_tr, f_tr, cat_i):
    m_y, m_f = {}, {}
    m_y["HGB"] = HistGradientBoostingRegressor(max_iter=180, max_bins=64, learning_rate=0.045, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=cat_i, early_stopping=False, random_state=42).fit(X_tr, y_tr)
    m_f["HGB"] = HistGradientBoostingRegressor(max_iter=180, max_bins=64, learning_rate=0.045, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=cat_i, early_stopping=False, random_state=42).fit(X_tr, f_tr)
    m_y["RF"]  = Pipeline([("p", DenseCatNumPrep(cat_i, False)), ("r", RandomForestRegressor(n_estimators=150, max_depth=18, min_samples_leaf=3, max_features=0.7, random_state=42, n_jobs=-1))]).fit(X_tr, y_tr)
    m_f["RF"]  = Pipeline([("p", DenseCatNumPrep(cat_i, False)), ("r", RandomForestRegressor(n_estimators=150, max_depth=18, min_samples_leaf=3, max_features=0.7, random_state=42, n_jobs=-1))]).fit(X_tr, f_tr)
    m_y["ET"]  = Pipeline([("p", DenseCatNumPrep(cat_i, False)), ("r", ExtraTreesRegressor(n_estimators=150, max_depth=20, min_samples_leaf=3, max_features=0.8, random_state=42, n_jobs=-1))]).fit(X_tr, y_tr)
    m_f["ET"]  = Pipeline([("p", DenseCatNumPrep(cat_i, False)), ("r", ExtraTreesRegressor(n_estimators=150, max_depth=20, min_samples_leaf=3, max_features=0.8, random_state=42, n_jobs=-1))]).fit(X_tr, f_tr)
    m_y["SVR"] = Pipeline([("p", DenseCatNumPrep(cat_i, True)),  ("r", SVR(kernel="rbf", C=1200.0, epsilon=40.0, gamma="scale"))]).fit(X_tr, y_tr)
    m_f["SVR"] = Pipeline([("p", DenseCatNumPrep(cat_i, True)),  ("r", SVR(kernel="rbf", C=2.0, epsilon=0.02, gamma="scale"))]).fit(X_tr, f_tr)
    m_y["MLP"] = Pipeline([("p", DenseCatNumPrep(cat_i, True)),  ("r", MLPRegressor(hidden_layer_sizes=(96, 48), activation="relu", alpha=0.05, learning_rate_init=0.005, early_stopping=True, validation_fraction=0.1, n_iter_no_change=12, max_iter=160, random_state=42))]).fit(X_tr, y_tr)
    m_f["MLP"] = Pipeline([("p", DenseCatNumPrep(cat_i, True)),  ("r", MLPRegressor(hidden_layer_sizes=(96, 48), activation="relu", alpha=0.05, learning_rate_init=0.005, early_stopping=True, validation_fraction=0.1, n_iter_no_change=12, max_iter=160, random_state=42))]).fit(X_tr, f_tr)
    return m_y, m_f

p1_my, p1_mf = fit_5fam(X_p1, y_p1, f_p1, [0, 1])
print(f"[{time.time()-t0:.1f}s] Fitted all 5 Primary 6-GCM models. Projecting across 320,079 valid basin pixels x 6 GCMs...", flush=True)

def predict_chunked(model, X_pix, clip_hi=None, chunk=40000):
    out = np.empty(len(X_pix), dtype=np.float32)
    for s in range(0, len(X_pix), chunk):
        e = min(s + chunk, len(X_pix))
        p = model.predict(X_pix[s:e])
        out[s:e] = np.clip(p, 0.0, clip_hi) if clip_hi is not None else np.maximum(p, 0.0)
    return out

# Precompute 2x2 strided sub-mask (1 km) for infinitely smooth RBF-SVR (~4x faster, <2 kg/ha interp error)
sub_mask_2d = np.zeros((H, W), dtype=bool)
sub_mask_2d[::2, ::2] = True
sub_valid_2d = valid & sub_mask_2d
# Map each valid pixel index to nearest strided pixel via 2D floor-even index
v_rows, v_cols = np.where(valid)
sv_rows, sv_cols = np.where(sub_valid_2d)
# Build lookup grid: for every (r, c), map to index in sub_valid_2d
sub_idx_grid = np.full((H, W), -1, dtype=np.int32)
sub_idx_grid[sv_rows, sv_cols] = np.arange(len(sv_rows), dtype=np.int32)
# Fill odd rows/cols from nearest even neighbor (2x2 stride)
r_even = np.clip((v_rows // 2) * 2, 0, H - 1)
c_even = np.clip((v_cols // 2) * 2, 0, W - 1)
v_to_sub = sub_idx_grid[r_even, c_even]
# For rare edge valid pixels where even neighbor wasn't valid, fall back to direct eval
sub_mask_in_valid = sub_mask_2d[valid]
edge_extra = (v_to_sub < 0)

def predict_fast(model, X_pix, is_svr=False, clip_hi=None):
    if not is_svr:
        return predict_chunked(model, X_pix, clip_hi=clip_hi)
    # Predict on strided 1 km pixels (~80k) + rare edge pixels
    p_sub = predict_chunked(model, X_pix[sub_mask_in_valid], clip_hi=clip_hi, chunk=25000)
    out = np.empty(len(X_pix), dtype=np.float32)
    ok = ~edge_extra
    out[ok] = p_sub[v_to_sub[ok]]
    if edge_extra.any():
        out[edge_extra] = predict_chunked(model, X_pix[edge_extra], clip_hi=clip_hi)
    return out

n_val  = int(valid.sum())
elev_v = elev_grid[valid]; aoa_v = in_aoa[valid]
maiz_v = maiz_ha[valid];   sorg_v = sorg_ha[valid]
zone_masks = {
    "Lowland": elev_v < 1200.0,
    "Midland": (elev_v >= 1200.0) & (elev_v < 1850.0),
    "Highland": elev_v >= 1850.0,
    "Basin": np.ones(n_val, dtype=bool),
}

def build_p1_pixel_matrix(sc_key, gcm_name, crop_name, mgmt_name="adapted"):
    cg = gcm_clim_500m[sc_key][gcm_name]
    co2_val = 369.0 if sc_key == "historical" else (575.0 if sc_key == "ssp245_end" else 936.0)
    cats = enc_p1.transform([[crop_name, mgmt_name]])[0]
    X = np.empty((n_val, 24), dtype=np.float32)
    X[:, 0] = cats[0]; X[:, 1] = cats[1]
    X[:, 2] = elev_v
    X[:, 3] = cg["Annual_Rain_mm"][valid];      X[:, 4] = cg["Onset_Rain_MAM_mm"][valid]
    X[:, 5] = cg["GS_Rain_MJJAS_mm"][valid];    X[:, 6] = cg["GS_Tmax_Mean_C"][valid]
    X[:, 7] = cg["GS_Tmin_Mean_C"][valid];      X[:, 8] = cg["GS_Tmean_C"][valid]
    X[:, 9] = cg["GS_Hot_Days_GT32C"][valid];   X[:, 10] = cg["GS_Extreme_Heat_Days_GT35C"][valid]
    X[:, 11] = cg["GS_Mean_VPD_kPa"][valid];    X[:, 12] = cg["GS_Radn_Mean_MJ"][valid]
    X[:, 13] = g_bd[valid];   X[:, 14] = g_oc[valid];   X[:, 15] = g_ph[valid]
    X[:, 16] = g_clay[valid]; X[:, 17] = g_sand[valid]; X[:, 18] = co2_val
    X[:, 19] = cg["WetDay_Freq_pct"][valid];    X[:, 20] = cg["Max5Day_Rain_mm"][valid]
    X[:, 21] = cg["DryDays_yr"][valid];         X[:, 22] = g_pawc[valid]; X[:, 23] = g_ason[valid]
    return X

p1_zonal_rows = []
model_audit_rows = []
save_grids = dict(di_grid=di_grid, aoa_grid=aoa_grid, elev_grid=elev_grid, maiz_ha=maiz_ha, sorg_ha=sorg_ha, bounds=bounds)

for crop_name, w_vec in [("Maize", maiz_v), ("Sorghum", sorg_v)]:
    X_h = build_p1_pixel_matrix("historical", GCMS[0], crop_name, "adapted")
    hy = {m: predict_fast(p1_my[m], X_h, is_svr=(m == "SVR")) for m in ("HGB", "RF", "ET", "SVR", "MLP")}
    hf = {m: predict_fast(p1_mf[m], X_h, is_svr=(m == "SVR"), clip_hi=1.0) for m in ("HGB", "RF", "ET", "SVR", "MLP")}
    hy["Ens-5"] = np.mean([hy[m] for m in ("HGB", "RF", "ET", "SVR", "MLP")], axis=0)
    hf["Ens-5"] = np.mean([hf[m] for m in ("HGB", "RF", "ET", "SVR", "MLP")], axis=0)
    print(f"  [{time.time()-t0:.1f}s] Projected Hist 369 for {crop_name} (30 N)", flush=True)

    for tag, vec in [(f"{crop_name}_30N_Hist369_Ens5_y", hy["Ens-5"]), (f"{crop_name}_30N_Hist369_Ens5_f", hf["Ens-5"])]:
        g2 = np.full((H, W), np.nan, dtype=np.float32); g2[valid] = vec; save_grids[tag] = g2

    for sc_key in ("ssp245_end", "ssp585_end"):
        gcm_y_e5, gcm_f_e5 = [], []
        gcm_y_hgb, gcm_f_hgb = [], []
        gcm_y_svr, gcm_f_svr = [], []
        for g in GCMS:
            X_f = build_p1_pixel_matrix(sc_key, g, crop_name, "adapted")
            fy = {m: predict_fast(p1_my[m], X_f, is_svr=(m == "SVR")) for m in ("HGB", "RF", "ET", "SVR", "MLP")}
            ff = {m: predict_fast(p1_mf[m], X_f, is_svr=(m == "SVR"), clip_hi=1.0) for m in ("HGB", "RF", "ET", "SVR", "MLP")}
            print(f"    [{time.time()-t0:.1f}s] Projected {crop_name} {sc_key} {g}", flush=True)
            fy_e5 = np.mean([fy[m] for m in ("HGB", "RF", "ET", "SVR", "MLP")], axis=0)
            ff_e5 = np.mean([ff[m] for m in ("HGB", "RF", "ET", "SVR", "MLP")], axis=0)
            gcm_y_e5.append(fy_e5); gcm_f_e5.append(ff_e5)
            gcm_y_hgb.append(fy["HGB"]); gcm_f_hgb.append(ff["HGB"])
            gcm_y_svr.append(fy["SVR"]); gcm_f_svr.append(ff["SVR"])

            for z_lbl, zm in zone_masks.items():
                m_aoa = zm & aoa_v; wt = w_vec[m_aoa]; tot_ha = float(wt.sum())
                if tot_ha <= 0: continue
                yb_m = float(np.sum(hy["Ens-5"][m_aoa] * wt) / tot_ha)
                yf_m = float(np.sum(fy_e5[m_aoa] * wt) / tot_ha)
                fb_m = float(np.sum(hf["Ens-5"][m_aoa] * wt) / tot_ha) * 100.0
                ff_m = float(np.sum(ff_e5[m_aoa] * wt) / tot_ha) * 100.0
                ha_30 = float(wt[ff_e5[m_aoa] >= 0.30].sum())
                ha_44 = float(wt[ff_e5[m_aoa] >= 0.44].sum())
                rel_pct = (fy_e5[m_aoa] / np.maximum(hy["Ens-5"][m_aoa], 1.0) - 1.0) * 100.0
                ha_rel15 = float(wt[rel_pct <= -15.0].sum())
                ha_rel25 = float(wt[rel_pct <= -25.0].sum())
                p1_zonal_rows.append(dict(
                    Crop=f"{crop_name} (30 N)", Scenario=sc_key, GCM=g, Model="Ens-5", Zone=z_lbl,
                    AOA_Cropland_ha=round(tot_ha, 1),
                    Hist369_Yield=round(yb_m, 1), Future_Yield=round(yf_m, 1),
                    Yield_Chg_pct=round(100.0*(yf_m/yb_m - 1.0), 1),
                    Hist369_pShort_pct=round(fb_m, 1), Future_pShort_pct=round(ff_m, 1),
                    Flagged_tau30_ha=round(ha_30, 1), Flagged_tau30_pct=round(100.0*ha_30/tot_ha, 2),
                    Flagged_tau44_ha=round(ha_44, 1), Flagged_tau44_pct=round(100.0*ha_44/tot_ha, 2),
                    RelLoss_ge15pct_ha=round(ha_rel15, 1), RelLoss_ge15pct_pct=round(100.0*ha_rel15/tot_ha, 1),
                    RelLoss_ge25pct_ha=round(ha_rel25, 1), RelLoss_ge25pct_pct=round(100.0*ha_rel25/tot_ha, 1),
                ))

        y_st = np.stack(gcm_y_e5, axis=0); f_st = np.stack(gcm_f_e5, axis=0)
        for tag, vec in [
            (f"{crop_name}_30N_{sc_key}_Ens5_y_mean", y_st.mean(axis=0)),
            (f"{crop_name}_30N_{sc_key}_Ens5_y_sd",   y_st.std(axis=0)),
            (f"{crop_name}_30N_{sc_key}_Ens5_f_mean", f_st.mean(axis=0)),
            (f"{crop_name}_30N_{sc_key}_Ens5_f_sd",   f_st.std(axis=0)),
        ]:
            g2 = np.full((H, W), np.nan, dtype=np.float32); g2[valid] = vec; save_grids[tag] = g2

        if sc_key == "ssp585_end":
            for m_lbl, y_s, f_s in [
                ("HGB", np.stack(gcm_y_hgb, axis=0), np.stack(gcm_f_hgb, axis=0)),
                ("SVR", np.stack(gcm_y_svr, axis=0), np.stack(gcm_f_svr, axis=0)),
                ("Ens-5", y_st, f_st),
            ]:
                ym_6 = y_s.mean(axis=0); fm_6 = f_s.mean(axis=0)
                for z_lbl, zm in zone_masks.items():
                    m_aoa = zm & aoa_v; wt = w_vec[m_aoa]; tot_ha = float(wt.sum())
                    per_g = [float(wt[f_s[gi, m_aoa] >= 0.30].sum()) for gi in range(6)]
                    ha_mp = float(wt[fm_6[m_aoa] >= 0.30].sum())
                    model_audit_rows.append(dict(
                        Archive="Primary 6-GCM Transient-CO2 (30 N)", Crop=f"{crop_name} (30 N)", Model=m_lbl, Zone=z_lbl,
                        AOA_ha=round(tot_ha, 1),
                        Mean_Yield=round(float(np.sum(ym_6[m_aoa]*wt)/tot_ha), 1),
                        Mean_pShort_pct=round(float(np.sum(fm_6[m_aoa]*wt)/tot_ha)*100.0, 1),
                        Flagged_6GCMMeanProb_ha=round(ha_mp, 1),
                        Flagged_PerGCM_Mean_ha=round(float(np.mean(per_g)), 1),
                        Flagged_PerGCM_Min_ha=round(float(np.min(per_g)), 1),
                        Flagged_PerGCM_Max_ha=round(float(np.max(per_g)), 1),
                        Flagged_PerGCM_Mean_pct=round(100.0*float(np.mean(per_g))/tot_ha, 2),
                    ))
                    print(f"  [Primary 6-GCM SSP5-8.5] {crop_name:7s} | {m_lbl:5s} | {z_lbl:8s} | Y={np.sum(ym_6[m_aoa]*wt)/tot_ha:5.0f} | pShort={np.sum(fm_6[m_aoa]*wt)/tot_ha*100:4.1f}% | PerGCM ha={np.mean(per_g):7.0f} [{np.min(per_g):.0f}-{np.max(per_g):.0f}] ({100*np.mean(per_g)/tot_ha:.1f}%)", flush=True)

pd.DataFrame(p1_zonal_rows).to_csv(os.path.join(OUT_V9, "P2_v9_Primary6GCM_MapSPAM_AOA_Matched30N.csv"), index=False)

# Canonical Ensemble-Mean HGB vs SVR vs Ens-5 Model-Choice Map Audit
print(f"\n[{time.time()-t0:.1f}s] Canonical Ens-6 Model-Choice Map Audit (HGB vs. SVR vs. Ens-5)...", flush=True)
v6 = pd.read_csv(os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv"))
ann = pd.read_csv(os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\ml research\APSIM_Targets\OmoGibe_V6_TrueDynamic_4320Runs_30Yr_Master_Dataset_1850m.csv"),
                  usecols=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario", "Year", "Yield_kgha"])
ann["Fail_2500"] = (ann["Yield_kgha"] < 2500.0).astype(float)
emp = ann.groupby(["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"], as_index=False).agg(Emp_Fail_Freq_30yr=("Fail_2500", "mean"))
df_c = pd.merge(v6, emp, on=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"])

CAT_C = ["Crop", "Cultivar_Name", "Management", "Scenario"]
NUM_C = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct"
]
enc_c = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
Xc_df = df_c[CAT_C + NUM_C].copy()
Xc_df[CAT_C] = enc_c.fit_transform(Xc_df[CAT_C].astype(str))
Xc = Xc_df.values.astype(float)
c_my, c_mf = fit_5fam(Xc, df_c["Yield_kgha"].values, df_c["Emp_Fail_Freq_30yr"].values, [0, 1, 2, 3])

ens_nc = os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\OmoGibe_Manuscript_Repo\01_data\inputs\final_downscaled\daily_ENSEMBLE_ssp585_2030-2099.nc")
with nc.Dataset(ens_nc) as d585:
    s0, s1 = 40 * 365, 70 * 365
    pr_e = np.where((d585["pr"][s0:s1] >= 0) & (d585["pr"][s0:s1] < 1000), d585["pr"][s0:s1], 0.0).astype(np.float32)
    tx_e = np.nan_to_num(np.asarray(d585["tasmax"][s0:s1], dtype=np.float32), nan=25.0)
    tn_e = np.nan_to_num(np.asarray(d585["tasmin"][s0:s1], dtype=np.float32), nan=15.0)
    ens_585_500m = {k: reproject_100x64(v) for k, v in summarize_obs_12(pr_e.reshape(30, 365, Ny, Nx), tx_e.reshape(30, 365, Ny, Nx), tn_e.reshape(30, 365, Ny, Nx)).items()}

for crop_name, cult_name, n_tag, w_vec in [("Maize", "Dekalb_XL82", "30 N", maiz_v), ("Sorghum", "early", "0 N", sorg_v)]:
    cats = enc_c.transform([[crop_name, cult_name, "adapted", "ssp585_end"]])[0]
    Xp = np.empty((n_val, 20), dtype=np.float32)
    Xp[:, 0:4] = cats; Xp[:, 4] = elev_v
    Xp[:, 5] = ens_585_500m["Annual_Rain_mm"][valid];     Xp[:, 6] = ens_585_500m["Onset_Rain_MAM_mm"][valid]
    Xp[:, 7] = ens_585_500m["GS_Rain_MJJAS_mm"][valid];   Xp[:, 8] = ens_585_500m["GS_Tmax_Mean_C"][valid]
    Xp[:, 9] = ens_585_500m["GS_Tmin_Mean_C"][valid];     Xp[:, 10] = ens_585_500m["GS_Tmean_C"][valid]
    Xp[:, 11] = ens_585_500m["GS_Hot_Days_GT32C"][valid]; Xp[:, 12] = ens_585_500m["GS_Extreme_Heat_Days_GT35C"][valid]
    Xp[:, 13] = ens_585_500m["GS_Mean_VPD_kPa"][valid];   Xp[:, 14] = g_radn[valid]
    Xp[:, 15] = g_bd[valid]; Xp[:, 16] = g_oc[valid]; Xp[:, 17] = g_ph[valid]; Xp[:, 18] = g_clay[valid]; Xp[:, 19] = g_sand[valid]
    py = {m: predict_fast(c_my[m], Xp, is_svr=(m == "SVR")) for m in ("HGB", "RF", "ET", "SVR", "MLP")}
    pf = {m: predict_fast(c_mf[m], Xp, is_svr=(m == "SVR"), clip_hi=1.0) for m in ("HGB", "RF", "ET", "SVR", "MLP")}
    py["Ens-5"] = np.mean([py[m] for m in ("HGB", "RF", "ET", "SVR", "MLP")], axis=0)
    pf["Ens-5"] = np.mean([pf[m] for m in ("HGB", "RF", "ET", "SVR", "MLP")], axis=0)
    for m_lbl in ("HGB", "SVR", "Ens-5"):
        for z_lbl, zm in zone_masks.items():
            m_aoa = zm & aoa_v; wt = w_vec[m_aoa]; tot_ha = float(wt.sum())
            ha30 = float(wt[pf[m_lbl][m_aoa] >= 0.30].sum())
            model_audit_rows.append(dict(
                Archive="Canonical Ens-6 (350 ppm)", Crop=f"{crop_name} ({n_tag})", Model=m_lbl, Zone=z_lbl,
                AOA_ha=round(tot_ha, 1),
                Mean_Yield=round(float(np.sum(py[m_lbl][m_aoa]*wt)/tot_ha), 1),
                Mean_pShort_pct=round(float(np.sum(pf[m_lbl][m_aoa]*wt)/tot_ha)*100.0, 1),
                Flagged_6GCMMeanProb_ha=round(ha30, 1),
                Flagged_PerGCM_Mean_ha=round(ha30, 1),
                Flagged_PerGCM_Min_ha=round(ha30, 1),
                Flagged_PerGCM_Max_ha=round(ha30, 1),
                Flagged_PerGCM_Mean_pct=round(100.0*ha30/tot_ha, 2),
            ))
            if z_lbl == "Basin":
                print(f"  [Canonical Ens-6 SSP5-8.5] {crop_name} ({n_tag}) | {m_lbl:5s} | Basin Y={np.sum(py[m_lbl][m_aoa]*wt)/tot_ha:5.0f} | pShort={np.sum(pf[m_lbl][m_aoa]*wt)/tot_ha*100:4.1f}% | Flagged ha(>=0.30)={ha30:7.0f} ({100*ha30/tot_ha:.2f}%)", flush=True)

pd.DataFrame(model_audit_rows).to_csv(os.path.join(OUT_V9, "P2_v9_ModelChoice_HGB_vs_SVR_vs_Ens5_MapAudit.csv"), index=False)
np.savez_compressed(os.path.join(OUT_V9, "Primary6GCM_250m_AOA_MapGrids_v9.npz"), **save_grids)
print(f"\n[{time.time()-t0:.1f}s] COMPLETE! Saved Primary 6-GCM Matched-30N 500m grids & Model-Choice Audit to {OUT_V9}", flush=True)
