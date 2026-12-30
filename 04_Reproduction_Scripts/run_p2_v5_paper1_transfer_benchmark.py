# -*- coding: utf-8 -*-
"""
Paper 2 v5 — Transfer of Paper 1 v10 Primary Individual-GCM Transient-CO2 Matched-30N Data & Key Physical Features
into Five-Family ML Surrogate Retraining & Generalization Benchmarks.

Produces:
  1. Exact 1,080-series per-GCM pure-APSIM weather feature table (from all 1,080 individual-GCM .met files:
     60 profiles x 6 GCMs x {Hist 369, SSP2-4.5 575, SSP5-8.5 936}), transferring Paper 1's key physical features:
     CO2_ppm, WetDay_Freq_pct, Max5Day_Rain_mm, DryDays_yr, PAWC_mm, Active_SON_2m_kgha.
  2. Primary Paper 1 v10 4,320-Run Individual-GCM Transient-CO2 Matched-30N Benchmark (Maize 30N + Sorghum 30N,
     Fixed + Adapted, Hist 369 + SSP2-4.5 575 + SSP5-8.5 936) across 5 ML families (HGB, RF, ET, SVR, MLP) +
     2 ensembles (Ens-5, HGB+ET) and 5 validation schemes:
       (i)   5-Block Contiguous Geographic Spatial-Block CV
       (ii)  60-Profile Leave-One-Profile-Out CV (LOPO-CV)
       (iii) 6-Fold Leave-One-GCM-Out CV (LOGO-CV — unseen CMIP6 model generalization!)
       (iv)  12-Profile Unseen Hold-Out + Pairwise 6-GCM Climate-Change Delta (Delta Y, n = 576 pairs!)
       (v)   Random 8-Fold CV (leaky reference)
  3. Per-GCM LOGO-CV generalization breakdown (holding out each of the 6 GCMs individually).
  4. Feature-Transfer Ablation: Base 16 continuous features vs. Base + Paper 1 v10 Transferred Features
     (CO2_ppm, WetDay_Freq_pct, Max5Day_Rain_mm, DryDays_yr, PAWC_mm, Active_SON_2m_kgha).
  5. Direct Reconciliation of Out-of-Profile LOPO & LOGO Surrogates against Paper 1 v10 Headline Results
     (Fixed Maize losses, Midland sowing-date gain + DiD, Highland matched-30N sorghum & >2,400 m vs <=2,400 m split,
     Lowland 15-upper vs 5-rift-floor split).
  6. Canonical 6-Cultivar 4,320-Run Feature-Transfer Check (adding Paper 1's PAWC_mm & Active_SON_2m_kgha).
"""
import os, time, warnings
warnings.filterwarnings("ignore")

import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import rankdata
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import KFold, LeaveOneGroupOut
from sklearn.cluster import KMeans
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

t0 = time.time()
OUT_V5 = r"Paper2_Revision_Outputs\v5_Paper1Transfer"
os.makedirs(OUT_V5, exist_ok=True)

GCMS = ["ACCESS-CM2", "CMCC-ESM2", "EC-Earth3", "MPI-ESM1-2-HR", "MRI-ESM2-0", "UKESM1-0-LL"]

# Exact pure-NumPy metrics
def r2_np(yt, yp):
    st = np.sum((yt - np.mean(yt))**2)
    return float(1.0 - np.sum((yt - yp)**2) / st) if st > 0 else 0.0
def rmse_np(yt, yp): return float(np.sqrt(np.mean((yt - yp)**2)))
def mae_np(yt, yp): return float(np.mean(np.abs(yt - yp)))
def bias_np(yt, yp): return float(np.mean(yt - yp))
def willmott_d(yt, yp):
    den = np.sum((np.abs(yp - np.mean(yt)) + np.abs(yt - np.mean(yt)))**2)
    return float(1.0 - np.sum((yp - yt)**2) / den) if den > 0 else 0.0
def kge_np(yt, yp):
    r = np.corrcoef(yt, yp)[0, 1] if np.std(yp) > 0 and np.std(yt) > 0 else 0.0
    a = np.std(yp) / max(np.std(yt), 1e-8)
    b = np.mean(yp) / max(np.mean(yt), 1e-8)
    return float(1.0 - np.sqrt((r - 1.0)**2 + (a - 1.0)**2 + (b - 1.0)**2))
def roc_auc_np(yc, pr):
    yc = (yc > 0).astype(int)
    n1, n0 = int(yc.sum()), int((1 - yc).sum())
    if n1 == 0 or n0 == 0: return np.nan
    rk = rankdata(pr, method="average")
    return float((np.sum(rk[yc == 1]) - n1 * (n1 + 1) / 2.0) / (n1 * n0))
def pr_auc_np(yc, pr):
    yc = (yc > 0).astype(int); n1 = float(yc.sum())
    if n1 == 0: return np.nan
    od = np.argsort(-pr, kind="mergesort")
    ps, ys = pr[od], yc[od]
    ix = np.r_[np.where(np.diff(ps))[0], ys.size - 1]
    tp = np.cumsum(ys)[ix].astype(float)
    prec = tp / np.maximum(1 + ix, 1.0); rec = tp / n1
    return float(np.sum((rec - np.r_[0.0, rec[:-1]]) * prec))
def ece_cont(yf_true, yf_pred):
    edges = [0.0, 0.1, 0.2, 0.35, 0.5, 0.7, 1.0001]; e = 0.0
    for i in range(len(edges) - 1):
        m = (yf_pred >= edges[i]) & (yf_pred < edges[i + 1])
        if m.sum() > 0: e += (m.sum() / len(yf_true)) * abs(yf_true[m].mean() - yf_pred[m].mean())
    return float(e)
def cls_metrics(yc, pr, tau=0.30):
    yc = (yc > 0).astype(int); pb = (pr >= tau).astype(int)
    tp = float(((yc == 1) & (pb == 1)).sum()); fp = float(((yc == 0) & (pb == 1)).sum())
    fn = float(((yc == 1) & (pb == 0)).sum()); tn = float(((yc == 0) & (pb == 0)).sum())
    prec = tp / max(tp + fp, 1.0) if (tp + fp) > 0 else 0.0
    rec  = tp / max(tp + fn, 1.0) if (tp + fn) > 0 else 0.0
    f1   = 2 * prec * rec / max(prec + rec, 1e-12) if (prec + rec) > 0 else 0.0
    den  = np.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc  = (tp * tn - fp * fn) / den if den > 0 else 0.0
    return prec, rec, f1, mcc
def eval_all(model_name, split_name, yt, yp, yf, pf, yb, tau=0.30):
    prec, rec, f1, mcc = cls_metrics(yb, pf, tau=tau)
    return dict(
        Model=model_name, Validation=split_name, n=len(yt),
        Yield_R2=round(r2_np(yt, yp), 3), Yield_RMSE=round(rmse_np(yt, yp), 1),
        Yield_MAE=round(mae_np(yt, yp), 1), Yield_Bias=round(bias_np(yt, yp), 1),
        Willmott_d=round(willmott_d(yt, yp), 3), KGE=round(kge_np(yt, yp), 3),
        Freq_R2=round(r2_np(yf, pf), 3), Freq_RMSE=round(rmse_np(yf, pf), 3),
        Freq_MAE=round(mae_np(yf, pf), 3), Freq_ECE=round(ece_cont(yf, pf), 3),
        Brier_vs_Bin=round(float(np.mean((yb - pf)**2)), 3),
        ROC_AUC=round(roc_auc_np(yb, pf), 3), PR_AUC=round(pr_auc_np(yb, pf), 3),
        Precision=round(prec, 3), Recall=round(rec, 3), F1=round(f1, 3), MCC=round(mcc, 3),
    )

# ------------------------------------------------------------------ 1. LOAD OR EXTRACT 1,080 PER-GCM WEATHER FEATURE TABLE
p1_cache = os.path.join(OUT_V5, "P2_v5_Paper1Primary_6GCM_TransientCO2_30N_4320runs.csv")
soil_p1 = pd.read_csv(r"P1_Diagnostics_v7\P1_v7_Soil_Parameter_Audit_60Profiles.csv")[["Profile_ID", "PAWC_mm", "Active_SON_2m_kgha"]]
v6_base = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
prof_meta = v6_base.drop_duplicates("Profile_ID")[[
    "Profile_ID", "lat", "lon", "elevation_m",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct"
]].merge(soil_p1, on="Profile_ID")

if os.path.exists(p1_cache):
    p1_df = pd.read_csv(p1_cache)
    print(f"=== 1. LOADED CACHED PAPER 1 v10 PRIMARY 4,320-RUN TABLE ({len(p1_df)} rows) ===", flush=True)
else:
    print("=== 1. EXTRACTING PURE-APSIM WEATHER FEATURES FROM ALL 1,080 SINGLE-GCM .MET FILES ===", flush=True)
    def parse_met_features(fp):
        with open(fp, "r", encoding="utf-8") as f:
            lines = f.readlines()
        hi = next(i for i, l in enumerate(lines) if l.strip().lower().startswith("year"))
        arr = np.loadtxt(lines[hi+2:])
        yr, doy, radn, tx, tn, pr, vp = arr[:,0].astype(int), arr[:,1].astype(int), arr[:,2], arr[:,3], arr[:,4], arr[:,5], arr[:,6]
        n_yrs = len(np.unique(yr))
        ann_rain = float(pr.sum() / n_yrs)
        wet_pct  = float(100.0 * (pr >= 1.0).mean())
        dry_yr   = float((pr < 1.0).sum() / n_yrs)
        max5_list = [float(np.convolve(pr[yr == y_u], np.ones(5), mode="valid").max()) for y_u in np.unique(yr) if (yr == y_u).sum() >= 5]
        max5_rain = float(np.mean(max5_list))
        m_mam = (doy >= 60) & (doy <= 151)
        m_gs  = (doy >= 121) & (doy <= 273)
        gs_tx, gs_tn = float(tx[m_gs].mean()), float(tn[m_gs].mean())
        es_tx = 0.6108 * np.exp(17.27 * tx[m_gs] / (tx[m_gs] + 237.3))
        es_tn = 0.6108 * np.exp(17.27 * tn[m_gs] / (tn[m_gs] + 237.3))
        gs_vpd = float(np.maximum(0.5 * (es_tx + es_tn) - vp[m_gs] / 10.0, 0.0).mean())
        return dict(
            Annual_Rain_mm=round(ann_rain, 2), Onset_Rain_MAM_mm=round(float(pr[m_mam].sum()/n_yrs), 2),
            GS_Rain_MJJAS_mm=round(float(pr[m_gs].sum()/n_yrs), 2), WetDay_Freq_pct=round(wet_pct, 2),
            Max5Day_Rain_mm=round(max5_rain, 2), DryDays_yr=round(dry_yr, 2),
            GS_Tmax_Mean_C=round(gs_tx, 3), GS_Tmin_Mean_C=round(gs_tn, 3),
            GS_Tmean_C=round(0.5*(gs_tx+gs_tn), 3), GS_Hot_Days_GT32C=round(float((tx[m_gs]>32.0).sum()/n_yrs), 2),
            GS_Extreme_Heat_Days_GT35C=round(float((tx[m_gs]>35.0).sum()/n_yrs), 2), GS_Mean_VPD_kPa=round(gs_vpd, 4),
            GS_Radn_Mean_MJ=round(float(radn[m_gs].mean()), 3),
        )
    pids = [f"P{i}" for i in range(100, 160)]
    met_rows = []
    for pid in pids:
        for gcm in GCMS:
            for sc, fp, co2 in [
                ("historical", rf"P1_SingleGCM_HistMets_v6\{pid}_{gcm}_hist_co2_369.met", 369.0),
                ("ssp245_end", rf"P1_SingleGCM_Mets_v3\{pid}_{gcm}_ssp245_end.met", 575.0),
                ("ssp585_end", rf"P1_SingleGCM_Mets_v3\{pid}_{gcm}_ssp585_end.met", 936.0),
            ]:
                d = parse_met_features(fp)
                d.update(Profile_ID=pid, GCM=gcm, Scenario=sc, CO2_ppm=co2)
                met_rows.append(d)
    df_met = pd.DataFrame(met_rows)
    df_met.to_csv(os.path.join(OUT_V5, "P2_v5_SingleGCM_1080Met_WeatherFeatures.csv"), index=False)
    h6 = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
    f6 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
    h6_369 = h6[h6.CO2_ppm == 369].copy(); h6_369["Scenario"] = "historical"
    h6_369 = h6_369.rename(columns={"Hist_Yield": "Yield_kgha", "Hist_Shortfall2500_frac": "Shortfall_Prob", "Hist_Fail500_pct": "Fail500_pct"})
    h6_369 = h6_369[["GCM", "Profile_ID", "Zone", "Scenario", "CO2_ppm", "Crop", "Management", "Yield_kgha", "Shortfall_Prob", "Fail500_pct"]]
    f6_sub = f6.rename(columns={"Mean_Yield": "Yield_kgha", "Shortfall2500_frac": "Shortfall_Prob"})
    f6_sub = f6_sub[["GCM", "Profile_ID", "Zone", "Scenario", "CO2_ppm", "Crop", "Management", "Yield_kgha", "Shortfall_Prob", "Fail500_pct"]]
    p1_df = pd.concat([h6_369, f6_sub], ignore_index=True).merge(df_met, on=["Profile_ID", "GCM", "Scenario", "CO2_ppm"]).merge(prof_meta, on="Profile_ID")
    assert len(p1_df) == 4320 and p1_df.isna().sum().sum() == 0
    p1_df.to_csv(p1_cache, index=False)

# Spatial blocks (identical 5-block KMeans on 60 profiles as Paper 2 v4) & 12 hold-out profiles
ho_v5 = pd.read_csv(r"ml research\ML_Outputs\V5_Canonical_3984\V5Clean_HoldOut_12Profiles_Predictions.csv")
ho_pids = sorted(ho_v5["Profile_ID"].unique())
prof_s = prof_meta.sort_values("Profile_ID").reset_index(drop=True)
blk_60 = KMeans(n_clusters=5, random_state=42, n_init=20).fit_predict(prof_s[["lon", "lat"]].values)
pid2blk = dict(zip(prof_s["Profile_ID"].values, blk_60))

cat_p1 = ["Crop", "Management"]
num_base16 = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C",
    "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH",
    "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct",
]
num_p1_transfer = num_base16 + ["CO2_ppm", "WetDay_Freq_pct", "Max5Day_Rain_mm", "DryDays_yr", "PAWC_mm", "Active_SON_2m_kgha"]

def prep_X(df_in, cats, nums):
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    xo = df_in[cats + nums].copy()
    xo[cats] = enc.fit_transform(xo[cats].astype(str))
    X_ord = xo.values.astype(float)
    X_oh = np.hstack([pd.get_dummies(df_in[cats].astype(str), dtype=float).values, df_in[nums].values.astype(float)])
    return X_ord, X_oh, list(range(len(cats)))

def fit_pred(m_key, X_ord, X_oh, cat_idx, y_r, y_f, tr, va):
    if m_key == "HGB":
        mr = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=cat_idx, early_stopping=False, random_state=42).fit(X_ord[tr], y_r[tr])
        mf = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=cat_idx, early_stopping=False, random_state=42).fit(X_ord[tr], y_f[tr])
        return np.maximum(mr.predict(X_ord[va]), 0.0), np.clip(mf.predict(X_ord[va]), 0.0, 1.0)
    elif m_key == "RF":
        mr = RandomForestRegressor(n_estimators=100, max_depth=16, min_samples_leaf=4, max_features=0.7, random_state=42, n_jobs=-1).fit(X_oh[tr], y_r[tr])
        mf = RandomForestRegressor(n_estimators=100, max_depth=16, min_samples_leaf=4, max_features=0.7, random_state=42, n_jobs=-1).fit(X_oh[tr], y_f[tr])
        return np.maximum(mr.predict(X_oh[va]), 0.0), np.clip(mf.predict(X_oh[va]), 0.0, 1.0)
    elif m_key == "ET":
        mr = ExtraTreesRegressor(n_estimators=100, max_depth=18, min_samples_leaf=3, max_features=0.75, random_state=42, n_jobs=-1).fit(X_oh[tr], y_r[tr])
        mf = ExtraTreesRegressor(n_estimators=100, max_depth=18, min_samples_leaf=3, max_features=0.75, random_state=42, n_jobs=-1).fit(X_oh[tr], y_f[tr])
        return np.maximum(mr.predict(X_oh[va]), 0.0), np.clip(mf.predict(X_oh[va]), 0.0, 1.0)
    elif m_key == "SVR":
        sc = StandardScaler().fit(X_oh[tr])
        Xtr_s, Xva_s = sc.transform(X_oh[tr]), sc.transform(X_oh[va])
        mr = SVR(kernel="rbf", C=10.0, epsilon=0.10, gamma="scale", cache_size=500).fit(Xtr_s, y_r[tr] / 1000.0)
        mf = SVR(kernel="rbf", C=2.0,  epsilon=0.02, gamma="scale", cache_size=500).fit(Xtr_s, y_f[tr])
        return np.maximum(mr.predict(Xva_s) * 1000.0, 0.0), np.clip(mf.predict(Xva_s), 0.0, 1.0)
    elif m_key == "MLP":
        sc = StandardScaler().fit(X_oh[tr])
        Xtr_s, Xva_s = sc.transform(X_oh[tr]), sc.transform(X_oh[va])
        mr = MLPRegressor(hidden_layer_sizes=(96, 48), activation="relu", alpha=0.05, learning_rate_init=0.005, max_iter=160, early_stopping=True, validation_fraction=0.1, n_iter_no_change=12, random_state=42).fit(Xtr_s, y_r[tr] / 1000.0)
        mf = MLPRegressor(hidden_layer_sizes=(96, 48), activation="relu", alpha=0.05, learning_rate_init=0.005, max_iter=160, early_stopping=True, validation_fraction=0.1, n_iter_no_change=12, random_state=42).fit(Xtr_s, y_f[tr])
        return np.maximum(mr.predict(Xva_s) * 1000.0, 0.0), np.clip(mf.predict(Xva_s), 0.0, 1.0)

# ------------------------------------------------------------------ 3. FULL 5-MODEL x 5-SCHEME BENCHMARK ON PAPER 1 v10 PRIMARY 4,320-RUN ARCHIVE
print("\n=== 2. RETRAINING ALL 5 ML FAMILIES ON PAPER 1 v10 PRIMARY 6-GCM TRANSIENT-CO2 MATCHED-30N (N=4,320) ===", flush=True)
X_ord, X_oh, cat_idx = prep_X(p1_df, cat_p1, num_p1_transfer)
y_reg  = p1_df["Yield_kgha"].values.astype(float)
y_freq = p1_df["Shortfall_Prob"].values.astype(float)
y_bin  = (y_reg < 2500.0).astype(int)
grp_p  = p1_df["Profile_ID"].values
grp_g  = p1_df["GCM"].values
blk_p1 = np.array([pid2blk[p] for p in grp_p])
tr_ho  = np.where(~p1_df["Profile_ID"].isin(ho_pids))[0]
te_ho  = np.where(p1_df["Profile_ID"].isin(ho_pids))[0]

m_lbls = {
    "HGB": "Histogram Gradient Boosting (HGB)",
    "RF":  "Random Forest (RF)",
    "ET":  "Extremely Randomized Trees (ET)",
    "SVR": "RBF-Kernel Support Vector Regression (SVR)",
    "MLP": "Multi-Layer Perceptron Neural Net (MLP)",
}

preds = {sp: {} for sp in ["BlockCV_5", "LOPO_60", "LOGO_6GCM", "HoldOut_12", "Random_8"]}
rows_p1 = []
for mk, ml in m_lbls.items():
    print(f"  [{time.time()-t0:.1f}s] {mk}...", flush=True)
    # 5-Block CV
    by, bf = np.zeros(len(p1_df)), np.zeros(len(p1_df))
    for b in range(5):
        tr, va = np.where(blk_p1 != b)[0], np.where(blk_p1 == b)[0]
        by[va], bf[va] = fit_pred(mk, X_ord, X_oh, cat_idx, y_reg, y_freq, tr, va)
    preds["BlockCV_5"][mk] = (by, bf)
    rows_p1.append(eval_all(ml, "5-Block Spatial-Block CV", y_reg, by, y_freq, bf, y_bin))

    # 60-Profile LOPO-CV (parallelized across cores cleanly on Windows via threads!)
    splits_lopo = list(LeaveOneGroupOut().split(X_ord, y_reg, grp_p))
    if mk in ("RF", "ET"):
        l_res = [fit_pred(mk, X_ord, X_oh, cat_idx, y_reg, y_freq, tr, va) for tr, va in splits_lopo]
    else:
        l_res = Parallel(n_jobs=6, prefer="threads")(delayed(fit_pred)(mk, X_ord, X_oh, cat_idx, y_reg, y_freq, tr, va) for tr, va in splits_lopo)
    ly, lf = np.zeros(len(p1_df)), np.zeros(len(p1_df))
    for (_, va), (py_v, pf_v) in zip(splits_lopo, l_res):
        ly[va], lf[va] = py_v, pf_v
    preds["LOPO_60"][mk] = (ly, lf)
    rows_p1.append(eval_all(ml, "60-Profile LOPO-CV", y_reg, ly, y_freq, lf, y_bin))

    # 6-Fold Leave-One-GCM-Out (LOGO-CV) — Unseen Climate Model Transferability!
    gy, gf = np.zeros(len(p1_df)), np.zeros(len(p1_df))
    for tr, va in LeaveOneGroupOut().split(X_ord, y_reg, grp_g):
        gy[va], gf[va] = fit_pred(mk, X_ord, X_oh, cat_idx, y_reg, y_freq, tr, va)
    preds["LOGO_6GCM"][mk] = (gy, gf)
    rows_p1.append(eval_all(ml, "6-GCM Leave-One-GCM-Out (LOGO)", y_reg, gy, y_freq, gf, y_bin))

    # 12-Profile Unseen Hold-Out
    hy, hf = fit_pred(mk, X_ord, X_oh, cat_idx, y_reg, y_freq, tr_ho, te_ho)
    preds["HoldOut_12"][mk] = (hy, hf)
    rows_p1.append(eval_all(ml, "12-Profile Unseen Hold-Out", y_reg[te_ho], hy, y_freq[te_ho], hf, y_bin[te_ho]))

    # Random 8-fold (leaky)
    ry, rf_p = np.zeros(len(p1_df)), np.zeros(len(p1_df))
    for tr, va in KFold(n_splits=8, shuffle=True, random_state=42).split(X_ord):
        ry[va], rf_p[va] = fit_pred(mk, X_ord, X_oh, cat_idx, y_reg, y_freq, tr, va)
    preds["Random_8"][mk] = (ry, rf_p)
    rows_p1.append(eval_all(ml, "Random 8-fold CV (leaky)", y_reg, ry, y_freq, rf_p, y_bin))

# Ensembles
for ek, el, keys in [
    ("Ens-5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)", ["HGB","RF","ET","SVR","MLP"]),
    ("HGB+ET", "Tree-Boosted Ensemble (HGB+ET)", ["HGB","ET"]),
]:
    for sp_k, sp_l, yt_s, yf_s, yb_s in [
        ("BlockCV_5", "5-Block Spatial-Block CV", y_reg, y_freq, y_bin),
        ("LOPO_60",   "60-Profile LOPO-CV", y_reg, y_freq, y_bin),
        ("LOGO_6GCM", "6-GCM Leave-One-GCM-Out (LOGO)", y_reg, y_freq, y_bin),
        ("HoldOut_12","12-Profile Unseen Hold-Out", y_reg[te_ho], y_freq[te_ho], y_bin[te_ho]),
        ("Random_8",  "Random 8-fold CV (leaky)", y_reg, y_freq, y_bin),
    ]:
        ey = np.mean([preds[sp_k][k][0] for k in keys], axis=0)
        ef = np.mean([preds[sp_k][k][1] for k in keys], axis=0)
        preds[sp_k][ek] = (ey, ef)
        rows_p1.append(eval_all(el, sp_l, yt_s, ey, yf_s, ef, yb_s))

df_p1_bench = pd.DataFrame(rows_p1)
df_p1_bench.to_csv(os.path.join(OUT_V5, "P2_v5_Primary6GCM_5Model_Benchmark_4320.csv"), index=False)
for sp_l in ["5-Block Spatial-Block CV", "60-Profile LOPO-CV", "6-GCM Leave-One-GCM-Out (LOGO)"]:
    print(f"\n--- PAPER 1 PRIMARY 6-GCM TRANSIENT-CO2 30N: {sp_l} ---")
    print(df_p1_bench[df_p1_bench.Validation == sp_l][["Model","Yield_R2","Yield_RMSE","KGE","Freq_R2","Freq_ECE","ROC_AUC","PR_AUC","F1"]].to_string(index=False))

# ------------------------------------------------------------------ 4. PER-GCM LOGO-CV BREAKDOWN (HOLDING OUT EACH GCM)
logo_rows = []
for gcm in GCMS:
    m = (grp_g == gcm)
    for mk in ["HGB", "SVR", "Ens-5"]:
        py, pf = preds["LOGO_6GCM"][mk]
        logo_rows.append(dict(
            HeldOut_GCM=gcm, Model=mk, n=int(m.sum()),
            Yield_R2=round(r2_np(y_reg[m], py[m]), 3), Yield_RMSE=round(rmse_np(y_reg[m], py[m]), 1),
            Yield_Bias=round(bias_np(y_reg[m], py[m]), 1),
            Freq_R2=round(r2_np(y_freq[m], pf[m]), 3), Freq_ECE=round(ece_cont(y_freq[m], pf[m]), 3),
            ROC_AUC=round(roc_auc_np(y_bin[m], pf[m]), 3),
        ))
df_logo_gcm = pd.DataFrame(logo_rows)
df_logo_gcm.to_csv(os.path.join(OUT_V5, "P2_v5_Primary6GCM_PerGCM_LOGO_Generalization.csv"), index=False)
print("\n--- PER-GCM LEAVE-ONE-GCM-OUT (Ens-5) ---")
print(df_logo_gcm[df_logo_gcm.Model == "Ens-5"].to_string(index=False))

# ------------------------------------------------------------------ 5. HOLD-OUT 6-GCM CLIMATE-CHANGE SIGNAL (Delta Y = Future - Hist_369, n = 576 pairs!)
ho_p1 = p1_df.iloc[te_ho][["GCM","Profile_ID","Zone","Crop","Management","Scenario","Yield_kgha"]].copy().reset_index(drop=True)
chg_p1 = []
for mk in ["HGB","RF","ET","SVR","MLP","Ens-5","HGB+ET"]:
    ho_p1["Pred"] = preds["HoldOut_12"][mk][0]
    hb = ho_p1[ho_p1.Scenario == "historical"][["GCM","Profile_ID","Crop","Management","Yield_kgha","Pred"]]
    hf = ho_p1[ho_p1.Scenario != "historical"][["GCM","Profile_ID","Crop","Management","Scenario","Yield_kgha","Pred"]]
    mg = pd.merge(hf, hb, on=["GCM","Profile_ID","Crop","Management"], suffixes=("_f","_b"))
    dx = (mg["Yield_kgha_f"] - mg["Yield_kgha_b"]).values
    dy = (mg["Pred_f"] - mg["Pred_b"]).values
    sl, _ = np.polyfit(dx, dy, 1); r = float(np.corrcoef(dx, dy)[0,1])
    sa = float((np.sign(dx) == np.sign(dy)).mean()*100)
    m100 = np.abs(dx) >= 100
    sa100 = float((np.sign(dx[m100]) == np.sign(dy[m100])).mean()*100)
    chg_p1.append(dict(Model=mk, n_pairs=len(dx), Mean_dY_APSIM=round(dx.mean(),1), Mean_dY_Surr=round(dy.mean(),1),
                       OLS_Slope=round(sl,3), Pearson_r=round(r,3), Corr_R2=round(r**2,3),
                       RMSE_dY=round(rmse_np(dx, dy),1), Sign_Agree_pct=round(sa,1), Sign_Agree_ge100_pct=round(sa100,1)))
df_chg_p1 = pd.DataFrame(chg_p1)
df_chg_p1.to_csv(os.path.join(OUT_V5, "P2_v5_Primary6GCM_HoldOut_ChangeSignal_576pairs.csv"), index=False)
print("\n--- PRIMARY 6-GCM TRANSIENT-CO2 HOLD-OUT DELTA-Y (n = 576 pairs) ---")
print(df_chg_p1.to_string(index=False))

# ------------------------------------------------------------------ 6. DIRECT RECONCILIATION vs PAPER 1 v10 HEADLINE FINDINGS (LOPO & LOGO Ens-5)
p1_rec = p1_df[["GCM","Profile_ID","Zone","elevation_m","Crop","Management","Scenario","Yield_kgha","Shortfall_Prob"]].copy()
p1_rec["Pred_LOPO_Ens5"]  = preds["LOPO_60"]["Ens-5"][0]
p1_rec["Pred_LOPO_HGB"]   = preds["LOPO_60"]["HGB"][0]
p1_rec["Pred_LOGO_Ens5"]  = preds["LOGO_6GCM"]["Ens-5"][0]
p1_rec["pShort_LOPO_Ens5"]= preds["LOPO_60"]["Ens-5"][1]
p1_rec.to_csv(os.path.join(OUT_V5, "P2_v5_Primary6GCM_OutOfProfile_Predictions.csv"), index=False)

def rom_6gcm(sub, col_y, sc_fut="ssp585_end"):
    b = sub[sub.Scenario == "historical"].groupby("GCM")[col_y].mean()
    f = sub[sub.Scenario == sc_fut].groupby("GCM")[col_y].mean()
    return float((100.0 * (f - b) / b).mean())

rec_rows = []
for lbl, m_cond, sc in [
    ("Fixed Maize Basin SSP2-4.5",     (p1_rec.Crop=="Maize")&(p1_rec.Management=="fixed"), "ssp245_end"),
    ("Fixed Maize Basin SSP5-8.5",     (p1_rec.Crop=="Maize")&(p1_rec.Management=="fixed"), "ssp585_end"),
    ("Adapted Maize Lowland SSP5-8.5", (p1_rec.Crop=="Maize")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Lowland"), "ssp585_end"),
    ("Adapted Maize Midland SSP5-8.5", (p1_rec.Crop=="Maize")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Midland"), "ssp585_end"),
    ("Adapted Maize Highland SSP5-8.5",(p1_rec.Crop=="Maize")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Highland"), "ssp585_end"),
    ("Adapted Sorghum Lowland SSP5-8.5",(p1_rec.Crop=="Sorghum")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Lowland"), "ssp585_end"),
    ("Adapted Sorghum Midland SSP5-8.5",(p1_rec.Crop=="Sorghum")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Midland"), "ssp585_end"),
    ("Adapted Sorghum Highland SSP2-4.5",(p1_rec.Crop=="Sorghum")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Highland"), "ssp245_end"),
    ("Adapted Sorghum Highland SSP5-8.5",(p1_rec.Crop=="Sorghum")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Highland"), "ssp585_end"),
    ("Highland Sorghum <=2400m SSP5-8.5",(p1_rec.Crop=="Sorghum")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Highland")&(p1_rec.elevation_m<=2400), "ssp585_end"),
    ("Highland Sorghum >2400m SSP5-8.5", (p1_rec.Crop=="Sorghum")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Highland")&(p1_rec.elevation_m>2400), "ssp585_end"),
    ("Upper-Lowland (15) Maize Ad SSP5", (p1_rec.Crop=="Maize")&(p1_rec.Management=="adapted")&(p1_rec.Zone=="Lowland")&(p1_rec.Profile_ID>="P105"), "ssp585_end"),
]:
    s = p1_rec[m_cond]
    rec_rows.append(dict(
        Benchmark_Stratum=lbl,
        APSIM_Primary_ROM=round(rom_6gcm(s, "Yield_kgha", sc), 1),
        LOPO_Ens5_ROM=round(rom_6gcm(s, "Pred_LOPO_Ens5", sc), 1),
        LOGO_Ens5_ROM=round(rom_6gcm(s, "Pred_LOGO_Ens5", sc), 1),
        APSIM_pShort_pct=round(100*s[s.Scenario==sc]["Shortfall_Prob"].mean(), 1),
        LOPO_Ens5_pShort_pct=round(100*s[s.Scenario==sc]["pShort_LOPO_Ens5"].mean(), 1),
    ))
# Also Midland Direct Adapted-vs-Fixed Advantage under SSP5-8.5!
sm = p1_rec[(p1_rec.Crop=="Maize")&(p1_rec.Zone=="Midland")&(p1_rec.Scenario=="ssp585_end")]
for nm, col in [("APSIM_Primary", "Yield_kgha"), ("LOPO_Ens5", "Pred_LOPO_Ens5"), ("LOGO_Ens5", "Pred_LOGO_Ens5")]:
    ad = sm[sm.Management=="adapted"].groupby("GCM")[col].mean()
    fx = sm[sm.Management=="fixed"].groupby("GCM")[col].mean()
    print(f"  Midland SSP5-8.5 Direct Ad vs Fx ({nm}): {100*((ad-fx)/fx).mean():+.1f}% ({(ad-fx).mean():+.0f} kg/ha)")
df_rec = pd.DataFrame(rec_rows)
df_rec.to_csv(os.path.join(OUT_V5, "P2_v5_Paper1v10_PrimaryReconciliation.csv"), index=False)
print("\n--- DIRECT RECONCILIATION: PAPER 1 v10 PRIMARY 6-GCM vs OUT-OF-PROFILE SURROGATE ---")
print(df_rec.to_string(index=False))

# ------------------------------------------------------------------ 7. FEATURE-TRANSFER ABLATION (BASE 16 vs +PAPER 1 v10 TRANSFERRED FEATURES)
print("\n=== 3. FEATURE-TRANSFER ABLATION (BASE 16 vs +PAPER 1 v10 FEATURES ON PRIMARY 6-GCM & CANONICAL 6-CULTIVAR) ===", flush=True)
Xb_ord, Xb_oh, cb = prep_X(p1_df, cat_p1, num_base16)
abl_rows = []
for fset_lbl, xo, xh, ci in [
    ("Base 18 pure-APSIM (2 cat + 16 cont)", Xb_ord, Xb_oh, cb),
    ("+Paper 1 v10 Transfer (24 vars: +CO2, WetDay, Max5d, DryDays, PAWC, ActiveSON)", X_ord, X_oh, cat_idx),
]:
    for mk in ["HGB", "SVR"]:
        # 5-Block CV
        by, bf = np.zeros(len(p1_df)), np.zeros(len(p1_df))
        for b in range(5):
            tr, va = np.where(blk_p1 != b)[0], np.where(blk_p1 == b)[0]
            by[va], bf[va] = fit_pred(mk, xo, xh, ci, y_reg, y_freq, tr, va)
        # LOPO (threaded)
        sp_l = list(LeaveOneGroupOut().split(xo, y_reg, grp_p))
        l_r = Parallel(n_jobs=6, prefer="threads")(delayed(fit_pred)(mk, xo, xh, ci, y_reg, y_freq, tr, va) for tr, va in sp_l)
        ly, lf = np.zeros(len(p1_df)), np.zeros(len(p1_df))
        for (_, va), (py_v, pf_v) in zip(sp_l, l_r):
            ly[va], lf[va] = py_v, pf_v
        # LOGO
        gy, gf = np.zeros(len(p1_df)), np.zeros(len(p1_df))
        for tr, va in LeaveOneGroupOut().split(xo, y_reg, grp_g):
            gy[va], gf[va] = fit_pred(mk, xo, xh, ci, y_reg, y_freq, tr, va)
        abl_rows.append(dict(
            Archive="Primary 6-GCM (4,320)", Feature_Set=fset_lbl, Model=mk,
            BlockCV_R2=round(r2_np(y_reg, by), 3), BlockCV_RMSE=round(rmse_np(y_reg, by), 1),
            LOPO_R2=round(r2_np(y_reg, ly), 3), LOPO_RMSE=round(rmse_np(y_reg, ly), 1),
            LOGO_R2=round(r2_np(y_reg, gy), 3), LOGO_RMSE=round(rmse_np(y_reg, gy), 1),
            LOGO_ROC=round(roc_auc_np(y_bin, gf), 3),
        ))

# Also test PAWC_mm + Active_SON_2m_kgha transfer on Canonical 6-Cultivar 4,320-Run Archive!
ann = pd.read_csv(r"ml research\APSIM_Targets\OmoGibe_V6_TrueDynamic_4320Runs_30Yr_Master_Dataset_1850m.csv",
                  usecols=["Profile_ID","Crop","Cultivar_Name","Management","Scenario","Year","Yield_kgha"])
ann["Fail_2500"] = (ann["Yield_kgha"] < 2500.0).astype(float)
emp = ann.groupby(["Profile_ID","Crop","Cultivar_Name","Management","Scenario"], as_index=False).agg(Emp_Fail=("Fail_2500","mean"))
c_df = v6_base.merge(emp, on=["Profile_ID","Crop","Cultivar_Name","Management","Scenario"]).merge(soil_p1, on="Profile_ID")
yc_r = c_df["Yield_kgha"].values.astype(float); yc_f = c_df["Emp_Fail"].values.astype(float); yc_b = (yc_r < 2500.0).astype(int)
gc_p = c_df["Profile_ID"].values; blkc = np.array([pid2blk[p] for p in gc_p])
cat_c = ["Crop","Cultivar_Name","Management","Scenario"]
for fset_lbl, ncols in [
    ("Canonical 20 pure-APSIM (4 cat + 16 cont)", num_base16),
    ("+Paper 1 Soil Transfer (22 vars: +PAWC_mm, Active_SON_2m_kgha)", num_base16 + ["PAWC_mm", "Active_SON_2m_kgha"]),
]:
    xo, xh, ci = prep_X(c_df, cat_c, ncols)
    for mk in ["HGB", "SVR"]:
        by, bf = np.zeros(len(c_df)), np.zeros(len(c_df))
        for b in range(5):
            tr, va = np.where(blkc != b)[0], np.where(blkc == b)[0]
            by[va], bf[va] = fit_pred(mk, xo, xh, ci, yc_r, yc_f, tr, va)
        sp_c = list(LeaveOneGroupOut().split(xo, yc_r, gc_p))
        l_rc = Parallel(n_jobs=6, prefer="threads")(delayed(fit_pred)(mk, xo, xh, ci, yc_r, yc_f, tr, va) for tr, va in sp_c)
        ly, lf = np.zeros(len(c_df)), np.zeros(len(c_df))
        for (_, va), (py_v, pf_v) in zip(sp_c, l_rc):
            ly[va], lf[va] = py_v, pf_v
        abl_rows.append(dict(
            Archive="Canonical 6-Cultivar (4,320)", Feature_Set=fset_lbl, Model=mk,
            BlockCV_R2=round(r2_np(yc_r, by), 3), BlockCV_RMSE=round(rmse_np(yc_r, by), 1),
            LOPO_R2=round(r2_np(yc_r, ly), 3), LOPO_RMSE=round(rmse_np(yc_r, ly), 1),
            LOGO_R2=np.nan, LOGO_RMSE=np.nan, LOGO_ROC=round(roc_auc_np(yc_b, lf), 3),
        ))

df_abl = pd.DataFrame(abl_rows)
df_abl.to_csv(os.path.join(OUT_V5, "P2_v5_Paper1_FeatureTransfer_Ablation.csv"), index=False)
print(df_abl.to_string(index=False))
print(f"\nALL PAPER 2 v5 RETRAINING & PAPER 1 TRANSFER BENCHMARKS COMPLETE IN {time.time()-t0:.1f}s!")
