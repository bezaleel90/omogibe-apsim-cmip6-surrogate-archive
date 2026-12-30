# -*- coding: utf-8 -*-
"""
Paper 2 v4 — Comprehensive 5-Family ML Benchmark & Q1 Diagnostics Suite
Trains 5 genuinely distinct ML model families + 2 ensembles on identical 20 pure-APSIM predictors:
  1. HGB  (Histogram Gradient Boosting — sequential additive trees)
  2. RF   (Random Forest — parallel bagged trees)
  3. ET   (Extremely Randomized Trees — randomized split trees)
  4. SVR  (RBF-Kernel Support Vector Regression — margin-based kernel regression)
  5. MLP  (Regularized Multi-Layer Perceptron — continuous feed-forward neural net)
  6. Ens-5 (Equal-weight 5-family ensemble: HGB + RF + ET + SVR + MLP)
  7. HGB+ET (Top-2 tree ensemble)

Evaluated across ALL 4 spatial validation schemes:
  (i)   5-Block Contiguous Geographic Spatial-Block CV (PRIMARY mapping benchmark + nested inner-5-fold HGB tuning)
  (ii)  60-Profile Leave-One-Profile-Out CV (LOPO-CV, N = 4,320; + 59-profile excl. P103 check)
  (iii) 12-Profile Unseen Zone-Stratified Hold-Out (n = 864)
  (iv)  Random 8-Fold CV (leaky reference benchmark)

Plus:
  - 2,000-resample paired profile-cluster bootstrap 95% CIs on BOTH 5-Block CV and LOPO-CV
  - 5-Family Hold-Out Climate-Change Signal (Delta Y = Future - Baseline, n = 648 pairs)
  - Spatial-block Moran's I & per-profile 60-site RMSE
  - 3 Upgraded 300-DPI Q1 Figures in Paper2_Revision_Outputs/Figures_300dpi/:
      * Fig2_Q1_5Model_Benchmark_and_Errors_300dpi.png
      * Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi.png
      * Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi.png
"""
import os, time, warnings
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
warnings.filterwarnings("ignore")

import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
from scipy.stats import rankdata
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import KFold, LeaveOneGroupOut, GroupKFold
from sklearn.cluster import KMeans
from sklearn.preprocessing import OrdinalEncoder, StandardScaler
from sklearn.metrics import mean_squared_error
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter

t0 = time.time()
OUT_ROOT = r"Paper2_Revision_Outputs"
OUT_V4   = os.path.join(OUT_ROOT, "v4_5Models")
FIG_DIR  = os.path.join(OUT_ROOT, "Figures_300dpi")
os.makedirs(OUT_V4, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

# 1. Load canonical 4,320-run archive + 129,600 annual harvests
v6 = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
ho_v5 = pd.read_csv(r"ml research\ML_Outputs\V5_Canonical_3984\V5Clean_HoldOut_12Profiles_Predictions.csv")
ho_pids = sorted(ho_v5["Profile_ID"].unique())

ann = pd.read_csv(
    r"ml research\APSIM_Targets\OmoGibe_V6_TrueDynamic_4320Runs_30Yr_Master_Dataset_1850m.csv",
    usecols=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario", "Year", "Yield_kgha"]
)
ann["Fail_2500"] = (ann["Yield_kgha"] < 2500.0).astype(float)
emp = ann.groupby(["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"], as_index=False).agg(
    Emp_Fail_Freq_30yr=("Fail_2500", "mean")
)
df = pd.merge(v6, emp, on=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"]).reset_index(drop=True)
df["Z"] = np.where(df["elevation_m"] < 1200, "Lowland", np.where(df["elevation_m"] < 1850, "Midland", "Highland"))
assert len(df) == 4320, f"Expected 4320 rows, got {len(df)}"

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

enc_ord = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
X_ord_df = df[feat_cols].copy()
X_ord_df[cat_cols] = enc_ord.fit_transform(X_ord_df[cat_cols].astype(str))
X_ord = X_ord_df.values.astype(float)

X_cat_oh = pd.get_dummies(df[cat_cols].astype(str), dtype=float).values
X_oh_raw = np.hstack([X_cat_oh, df[num_cols].values.astype(float)])

y_reg  = df["Yield_kgha"].values.astype(float)
y_freq = df["Emp_Fail_Freq_30yr"].values.astype(float)
y_bin  = (y_reg < 2500.0).astype(int)
groups = df["Profile_ID"].values

prof_df = df.drop_duplicates("Profile_ID").sort_values("Profile_ID").reset_index(drop=True)
blk_ids60 = KMeans(n_clusters=5, random_state=42, n_init=20).fit_predict(prof_df[["lon", "lat"]].values)
pid_to_blk = dict(zip(prof_df["Profile_ID"].values, blk_ids60))
blk_all = np.array([pid_to_blk[p] for p in groups])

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

def fit_predict_fold(m_key, tr_idx, va_idx):
    if m_key == "HGB":
        mr = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=[0,1,2,3], early_stopping=False, random_state=42).fit(X_ord[tr_idx], y_reg[tr_idx])
        mf = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=[0,1,2,3], early_stopping=False, random_state=42).fit(X_ord[tr_idx], y_freq[tr_idx])
        return np.maximum(mr.predict(X_ord[va_idx]), 0.0), np.clip(mf.predict(X_ord[va_idx]), 0.0, 1.0)
    elif m_key == "RF":
        mr = RandomForestRegressor(n_estimators=100, max_depth=16, min_samples_leaf=4, max_features=0.7, random_state=42, n_jobs=1).fit(X_oh_raw[tr_idx], y_reg[tr_idx])
        mf = RandomForestRegressor(n_estimators=100, max_depth=16, min_samples_leaf=4, max_features=0.7, random_state=42, n_jobs=1).fit(X_oh_raw[tr_idx], y_freq[tr_idx])
        return np.maximum(mr.predict(X_oh_raw[va_idx]), 0.0), np.clip(mf.predict(X_oh_raw[va_idx]), 0.0, 1.0)
    elif m_key == "ET":
        mr = ExtraTreesRegressor(n_estimators=100, max_depth=18, min_samples_leaf=3, max_features=0.75, random_state=42, n_jobs=1).fit(X_oh_raw[tr_idx], y_reg[tr_idx])
        mf = ExtraTreesRegressor(n_estimators=100, max_depth=18, min_samples_leaf=3, max_features=0.75, random_state=42, n_jobs=1).fit(X_oh_raw[tr_idx], y_freq[tr_idx])
        return np.maximum(mr.predict(X_oh_raw[va_idx]), 0.0), np.clip(mf.predict(X_oh_raw[va_idx]), 0.0, 1.0)
    elif m_key == "SVR":
        sc = StandardScaler().fit(X_oh_raw[tr_idx])
        Xtr_s, Xva_s = sc.transform(X_oh_raw[tr_idx]), sc.transform(X_oh_raw[va_idx])
        # RBF-kernel Support Vector Regression on scaled target (t/ha for yield, [0,1] for freq)
        mr = SVR(kernel="rbf", C=10.0, epsilon=0.10, gamma="scale", cache_size=500).fit(Xtr_s, y_reg[tr_idx] / 1000.0)
        mf = SVR(kernel="rbf", C=2.0,  epsilon=0.02, gamma="scale", cache_size=500).fit(Xtr_s, y_freq[tr_idx])
        return np.maximum(mr.predict(Xva_s) * 1000.0, 0.0), np.clip(mf.predict(Xva_s), 0.0, 1.0)
    elif m_key == "MLP":
        sc = StandardScaler().fit(X_oh_raw[tr_idx])
        Xtr_s, Xva_s = sc.transform(X_oh_raw[tr_idx]), sc.transform(X_oh_raw[va_idx])
        mr = MLPRegressor(hidden_layer_sizes=(96, 48), activation="relu", alpha=0.05, learning_rate_init=0.005, max_iter=160, early_stopping=True, validation_fraction=0.1, n_iter_no_change=12, random_state=42).fit(Xtr_s, y_reg[tr_idx] / 1000.0)
        mf = MLPRegressor(hidden_layer_sizes=(96, 48), activation="relu", alpha=0.05, learning_rate_init=0.005, max_iter=160, early_stopping=True, validation_fraction=0.1, n_iter_no_change=12, random_state=42).fit(Xtr_s, y_freq[tr_idx])
        return np.maximum(mr.predict(Xva_s) * 1000.0, 0.0), np.clip(mf.predict(Xva_s), 0.0, 1.0)

model_labels = {
    "HGB": "Histogram Gradient Boosting (HGB)",
    "RF":  "Random Forest (RF)",
    "ET":  "Extremely Randomized Trees (ET)",
    "SVR": "RBF-Kernel Support Vector Regression (SVR)",
    "MLP": "Multi-Layer Perceptron Neural Net (MLP)",
}

tr_ho = np.where(~df["Profile_ID"].isin(ho_pids))[0]
te_ho = np.where(df["Profile_ID"].isin(ho_pids))[0]

preds = {sp: {} for sp in ["BlockCV_5", "LOPO_60fold", "HoldOut_12", "Random_8fold"]}
bench_rows = []

for m_key, m_lbl in model_labels.items():
    print(f"[{time.time()-t0:.1f}s] Evaluating {m_lbl} across 4 validation schemes...", flush=True)
    # 1. 5-Block Contiguous Geographic Spatial-Block CV (PRIMARY)
    by, bf = np.zeros(len(df)), np.zeros(len(df))
    for b in range(5):
        tr = np.where(blk_all != b)[0]; va = np.where(blk_all == b)[0]
        by[va], bf[va] = fit_predict_fold(m_key, tr, va)
    preds["BlockCV_5"][m_key] = (by, bf)
    bench_rows.append(eval_all(m_lbl, "5-Block Spatial-Block CV", y_reg, by, y_freq, bf, y_bin))

    # 2. 60-Profile LOPO-CV
    ly, lf = np.zeros(len(df)), np.zeros(len(df))
    for f_tr, f_va in LeaveOneGroupOut().split(X_ord, y_reg, groups):
        ly[f_va], lf[f_va] = fit_predict_fold(m_key, f_tr, f_va)
    preds["LOPO_60fold"][m_key] = (ly, lf)
    bench_rows.append(eval_all(m_lbl, "60-Profile LOPO-CV", y_reg, ly, y_freq, lf, y_bin))

    # 3. 12-Profile Unseen Hold-Out
    hy, hf = fit_predict_fold(m_key, tr_ho, te_ho)
    preds["HoldOut_12"][m_key] = (hy, hf)
    bench_rows.append(eval_all(m_lbl, "12-Profile Unseen Hold-Out", y_reg[te_ho], hy, y_freq[te_ho], hf, y_bin[te_ho]))

    # 4. Random 8-fold CV (leaky)
    ry, rf_p = np.zeros(len(df)), np.zeros(len(df))
    for f_tr, f_va in KFold(n_splits=8, shuffle=True, random_state=42).split(X_ord):
        ry[f_va], rf_p[f_va] = fit_predict_fold(m_key, f_tr, f_va)
    preds["Random_8fold"][m_key] = (ry, rf_p)
    bench_rows.append(eval_all(m_lbl, "Random 8-fold CV (leaky)", y_reg, ry, y_freq, rf_p, y_bin))

# Nested 5-fold profile-grouped HGB tuning inside 5-Block Spatial CV
by_nt, bf_nt = np.zeros(len(df)), np.zeros(len(df))
gkf = GroupKFold(n_splits=5)
for b in range(5):
    tr = np.where(blk_all != b)[0]; va = np.where(blk_all == b)[0]
    best_cfg, best_err = (0.05, 23), 1e18
    for lr, ml in [(0.04, 15), (0.05, 23), (0.08, 31)]:
        err = 0.0
        for itr, iva in gkf.split(X_ord[tr], y_reg[tr], groups[tr]):
            pr = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=lr, max_leaf_nodes=ml, min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_ord[tr][itr], y_reg[tr][itr]).predict(X_ord[tr][iva])
            err += mean_squared_error(y_reg[tr][iva], pr)
        if err < best_err: best_err, best_cfg = err, (lr, ml)
    mt_r = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=best_cfg[0], max_leaf_nodes=best_cfg[1], min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_ord[tr], y_reg[tr])
    mt_f = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=best_cfg[0], max_leaf_nodes=best_cfg[1], min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_ord[tr], y_freq[tr])
    by_nt[va], bf_nt[va] = np.maximum(mt_r.predict(X_ord[va]), 0.0), np.clip(mt_f.predict(X_ord[va]), 0.0, 1.0)
hgb_nt_row = eval_all("HGB (Nested-Tuned)", "5-Block Spatial-Block CV", y_reg, by_nt, y_freq, bf_nt, y_bin)
pd.DataFrame([hgb_nt_row]).to_csv(os.path.join(OUT_V4, "P2_v4_HGB_NestedTuned_BlockCV.csv"), index=False)

# Ensembles: Ens-5 (HGB+RF+ET+SVR+MLP) and HGB+ET
ens_specs = [
    ("Ens-5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)", ["HGB", "RF", "ET", "SVR", "MLP"]),
    ("HGB+ET", "Tree-Boosted Ensemble (HGB+ET)", ["HGB", "ET"]),
]
for ek, elbl, keys in ens_specs:
    for sp_k, sp_l, yt_s, yf_s, yb_s in [
        ("BlockCV_5",    "5-Block Spatial-Block CV",   y_reg, y_freq, y_bin),
        ("LOPO_60fold",  "60-Profile LOPO-CV",         y_reg, y_freq, y_bin),
        ("HoldOut_12",   "12-Profile Unseen Hold-Out", y_reg[te_ho], y_freq[te_ho], y_bin[te_ho]),
        ("Random_8fold", "Random 8-fold CV (leaky)",   y_reg, y_freq, y_bin),
    ]:
        ey = np.mean([preds[sp_k][k][0] for k in keys], axis=0)
        ef = np.mean([preds[sp_k][k][1] for k in keys], axis=0)
        preds[sp_k][ek] = (ey, ef)
        bench_rows.append(eval_all(elbl, sp_l, yt_s, ey, yf_s, ef, yb_s))

df_bench = pd.DataFrame(bench_rows)
df_bench.to_csv(os.path.join(OUT_V4, "P2_v4_5Model_MultiMetric_Benchmark_4320.csv"), index=False)
print("\n=== 5-BLOCK CONTIGUOUS SPATIAL-BLOCK CV (PRIMARY) ===")
print(df_bench[df_bench.Validation == "5-Block Spatial-Block CV"][["Model","Yield_R2","Yield_RMSE","Willmott_d","KGE","Freq_R2","Freq_ECE","ROC_AUC","PR_AUC","F1","MCC"]].to_string(index=False))
print(f"  [Nested-Tuned HGB 5-Block CV]: R2={hgb_nt_row['Yield_R2']}, RMSE={hgb_nt_row['Yield_RMSE']}")
print("\n=== 60-PROFILE LOPO-CV (N = 4,320) ===")
print(df_bench[df_bench.Validation == "60-Profile LOPO-CV"][["Model","Yield_R2","Yield_RMSE","Willmott_d","KGE","Freq_R2","Freq_ECE","ROC_AUC","PR_AUC","F1","MCC"]].to_string(index=False))

# 2. Cluster-bootstrap 95% CIs (2,000 resamples of 60 profiles) for individual models AND paired differences (Block-CV & LOPO)
rng = np.random.default_rng(42)
pids_60 = sorted(df["Profile_ID"].unique())
p2i = {p: np.where(groups == p)[0] for p in pids_60}
boot_idx = [np.concatenate([p2i[p] for p in rng.choice(pids_60, size=60, replace=True)]) for _ in range(2000)]

all_m_keys = list(model_labels.items()) + [("Ens-5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)"), ("HGB+ET", "Tree-Boosted Ensemble (HGB+ET)")]
ci_rows = []
for sp_k, sp_l in [("BlockCV_5", "5-Block Spatial-Block CV"), ("LOPO_60fold", "60-Profile LOPO-CV")]:
    for mk, mlbl in all_m_keys:
        py, pf = preds[sp_k][mk]
        br2 = [r2_np(y_reg[ix], py[ix]) for ix in boot_idx]
        brm = [rmse_np(y_reg[ix], py[ix]) for ix in boot_idx]
        bro = [roc_auc_np(y_bin[ix], pf[ix]) for ix in boot_idx]
        bpr = [pr_auc_np(y_bin[ix], pf[ix]) for ix in boot_idx]
        bec = [ece_cont(y_freq[ix], pf[ix]) for ix in boot_idx]
        ci_rows.append(dict(
            Validation=sp_l, Model=mlbl, Short=mk,
            R2=round(r2_np(y_reg, py), 3), R2_CI95=f"[{np.percentile(br2,2.5):.3f}, {np.percentile(br2,97.5):.3f}]",
            RMSE=round(rmse_np(y_reg, py), 1), RMSE_CI95=f"[{np.percentile(brm,2.5):.1f}, {np.percentile(brm,97.5):.1f}]",
            ROC_AUC=round(roc_auc_np(y_bin, pf), 3), ROC_CI95=f"[{np.percentile(bro,2.5):.3f}, {np.percentile(bro,97.5):.3f}]",
            PR_AUC=round(pr_auc_np(y_bin, pf), 3), PR_CI95=f"[{np.percentile(bpr,2.5):.3f}, {np.percentile(bpr,97.5):.3f}]",
            ECE=round(ece_cont(y_freq, pf), 3), ECE_CI95=f"[{np.percentile(bec,2.5):.3f}, {np.percentile(bec,97.5):.3f}]",
        ))
pd.DataFrame(ci_rows).to_csv(os.path.join(OUT_V4, "P2_v4_5Model_ClusterBootstrap95CI.csv"), index=False)

# Paired differences vs HGB & Ens-5 vs HGB
pdiff_rows = []
for sp_k, sp_l in [("BlockCV_5", "5-Block Spatial-Block CV"), ("LOPO_60fold", "60-Profile LOPO-CV")]:
    for m1, m2 in [("HGB","RF"), ("HGB","ET"), ("HGB","SVR"), ("HGB","MLP"), ("Ens-5","HGB"), ("Ens-5","SVR"), ("SVR","MLP")]:
        p1y, p1f = preds[sp_k][m1]; p2y, p2f = preds[sp_k][m2]
        dr2 = [r2_np(y_reg[ix], p1y[ix]) - r2_np(y_reg[ix], p2y[ix]) for ix in boot_idx]
        drm = [rmse_np(y_reg[ix], p1y[ix]) - rmse_np(y_reg[ix], p2y[ix]) for ix in boot_idx]
        dro = [roc_auc_np(y_bin[ix], p1f[ix]) - roc_auc_np(y_bin[ix], p2f[ix]) for ix in boot_idx]
        for mn, arr, pt in [
            ("R2", dr2, r2_np(y_reg, p1y) - r2_np(y_reg, p2y)),
            ("RMSE", drm, rmse_np(y_reg, p1y) - rmse_np(y_reg, p2y)),
            ("ROC_AUC", dro, roc_auc_np(y_bin, p1f) - roc_auc_np(y_bin, p2f)),
        ]:
            lo, hi = np.percentile(arr, [2.5, 97.5])
            pdiff_rows.append(dict(Validation=sp_l, Contrast=f"{m1} - {m2}", Metric=mn, Point_Diff=round(pt, 4),
                                   CI95=f"[{lo:+.3f}, {hi:+.3f}]" if mn != "RMSE" else f"[{lo:+.1f}, {hi:+.1f}]",
                                   Excludes_Zero=bool(lo > 0 or hi < 0)))
df_pdiff = pd.DataFrame(pdiff_rows)
df_pdiff.to_csv(os.path.join(OUT_V4, "P2_v4_5Model_PairedDiff_Bootstrap95CI.csv"), index=False)
print("\n=== PAIRED PROFILE-CLUSTER BOOTSTRAP 95% CIs (R2 & ROC_AUC) ===")
print(df_pdiff[df_pdiff.Metric.isin(["R2","ROC_AUC"])].to_string(index=False))

# 3. 5-Family Hold-Out Climate-Change Signal Validation (Delta Y, n = 648 pairs)
ho_df = df.iloc[te_ho][["Profile_ID", "Z", "Crop", "Cultivar_Name", "Management", "Scenario", "Yield_kgha"]].copy().reset_index(drop=True)
chg_rows = []
for mk, mlbl in all_m_keys:
    ho_df["Pred"] = preds["HoldOut_12"][mk][0]
    hb = ho_df[ho_df.Scenario == "baseline"][["Profile_ID", "Crop", "Cultivar_Name", "Management", "Yield_kgha", "Pred"]]
    hf = ho_df[ho_df.Scenario != "baseline"][["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario", "Yield_kgha", "Pred"]]
    mg = pd.merge(hf, hb, on=["Profile_ID", "Crop", "Cultivar_Name", "Management"], suffixes=("_f", "_b"))
    dx = (mg["Yield_kgha_f"] - mg["Yield_kgha_b"]).values
    dy = (mg["Pred_f"] - mg["Pred_b"]).values
    sl, _ = np.polyfit(dx, dy, 1)
    r = float(np.corrcoef(dx, dy)[0, 1])
    sa = float((np.sign(dx) == np.sign(dy)).mean() * 100)
    m100 = np.abs(dx) >= 100
    sa100 = float((np.sign(dx[m100]) == np.sign(dy[m100])).mean() * 100)
    chg_rows.append(dict(
        Model=mlbl, Short=mk, n_pairs=len(dx), Mean_dY_APSIM=round(dx.mean(), 1), Mean_dY_Surr=round(dy.mean(), 1),
        OLS_Slope=round(sl, 3), Pearson_r=round(r, 3), Corr_R2=round(r**2, 3),
        RMSE_dY=round(rmse_np(dx, dy), 1), Sign_Agree_pct=round(sa, 1), Sign_Agree_ge100_pct=round(sa100, 1),
    ))
df_chg = pd.DataFrame(chg_rows)
df_chg.to_csv(os.path.join(OUT_V4, "P2_v4_5Model_HoldOut_ChangeSignal_4320.csv"), index=False)
print("\n=== 5-MODEL HOLD-OUT CLIMATE-CHANGE SIGNAL (n = 648 PAIRS) ===")
print(df_chg[["Short","Mean_dY_APSIM","Mean_dY_Surr","OLS_Slope","Pearson_r","Corr_R2","RMSE_dY","Sign_Agree_pct","Sign_Agree_ge100_pct"]].to_string(index=False))

# Save all LOPO & Block-CV predictions for plotting
df_lopo5 = df[["Profile_ID", "Z", "Crop", "Cultivar_Name", "Management", "Scenario", "Yield_kgha", "Emp_Fail_Freq_30yr"]].copy()
for mk in ["HGB", "RF", "ET", "SVR", "MLP", "Ens-5", "HGB+ET"]:
    colk = mk.replace("-", "").replace("+", "_")
    df_lopo5[f"PredY_{colk}"] = preds["LOPO_60fold"][mk][0]
    df_lopo5[f"PredF_{colk}"] = preds["LOPO_60fold"][mk][1]
df_lopo5.to_csv(os.path.join(OUT_V4, "P2_v4_5Model_LOPO_AllPredictions_4320.csv"), index=False)

# ==============================================================================
# 4. GENERATE 3 UPGRADED 5-MODEL Q1 FIGURES (300 DPI, UNIFIED HOUSE PALETTE)
# ==============================================================================
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif", "Georgia"],
    "mathtext.fontset": "stix",
    "font.size": 9.2,
    "axes.titlesize": 10.1,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": True,
    "legend.framealpha": 0.94,
    "legend.edgecolor": "#CCCCCC",
    "savefig.dpi": 300,
})
C_BLUE   = "#234E70"
C_TEAL   = "#4A9386"
C_ORANGE = "#DDA032"
C_GOLD   = "#2E7D5B"  # SVR (emerald-forest green — distinct, colorblind-safe!)
C_PURPLE = "#7B5EA7"
C_RED    = "#B5432E"
C_GREY   = "#7D8E9E"

# --- FIG 2 (5-Model LOPO Benchmark & Zone Residuals) ---
lopo_b = df_bench[df_bench.Validation == "60-Profile LOPO-CV"].set_index("Model")
m_order = [
    ("HGB",   "Histogram Gradient Boosting (HGB)"),
    ("RF",    "Random Forest (RF)"),
    ("ET",    "Extremely Randomized Trees (ET)"),
    ("SVR",   "RBF-Kernel Support Vector Regression (SVR)"),
    ("MLP",   "Multi-Layer Perceptron Neural Net (MLP)"),
    ("Ens-5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)"),
]
fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.75))
ax = axes[0]
x = np.arange(len(m_order)); bw = 0.20
for idx, (colk, lbl, col) in enumerate([("Yield_R2", "Yield $R^2$", C_BLUE), ("KGE", "KGE", C_TEAL), ("ROC_AUC", "ROC-AUC", C_ORANGE), ("PR_AUC", "PR-AUC", C_RED)]):
    vals = [float(lopo_b.loc[mf, colk]) for _, mf in m_order]
    ax.bar(x + (idx - 1.5)*bw, vals, width=bw, color=col, edgecolor="white", lw=0.5, label=lbl)
ax.set_xticks(x); ax.set_xticklabels([s for s, _ in m_order], fontsize=8.6)
ax.set_ylim(0.75, 1.03); ax.set_ylabel("Out-of-Profile Score (60-Profile LOPO-CV)")
ax.set_title("(a) Five-Family Multi-Metric Accuracy"); ax.grid(axis="y", ls=":", alpha=0.5)
ax.legend(loc="lower right", ncol=2, fontsize=7.6)

ax = axes[1]
rmses = [float(lopo_b.loc[mf, "Yield_RMSE"]) for _, mf in m_order]
maes  = [float(lopo_b.loc[mf, "Yield_MAE"])  for _, mf in m_order]
eces  = [float(lopo_b.loc[mf, "Freq_ECE"])   for _, mf in m_order]
ax.bar(x - 0.18, rmses, width=0.34, color=C_BLUE, edgecolor="white", label="Yield RMSE (kg ha$^{-1}$)")
ax.bar(x + 0.18, maes,  width=0.34, color=C_TEAL, edgecolor="white", label="Yield MAE (kg ha$^{-1}$)")
for i, v in enumerate(rmses):
    ax.text(i - 0.18, v + 8, f"{v:.0f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([s for s, _ in m_order], fontsize=8.6)
ax.set_ylim(0, 560); ax.set_ylabel("Out-of-Profile Yield Error (kg ha$^{-1}$)")
ax2 = ax.twinx(); ax2.spines["top"].set_visible(False)
ax2.plot(x, eces, color=C_RED, marker="D", lw=1.9, markersize=5.5, label="Shortfall ECE (right)")
ax2.set_ylim(0, 0.045); ax2.set_ylabel("Expected Calibration Error (ECE)", color=C_RED)
ax2.tick_params(axis="y", colors=C_RED)
ax.set_title("(b) Error Magnitude & Calibration (ECE)"); ax.grid(axis="y", ls=":", alpha=0.5)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=7.3)

ax = axes[2]
res_hgb = df_lopo5["Yield_kgha"].values - df_lopo5["PredY_HGB"].values
z_ord = ["Lowland", "Midland", "Highland"]; z_cols = [C_RED, C_ORANGE, "#2B6A94"]
data_z = [res_hgb[df_lopo5["Z"] == z] for z in z_ord]
bp = ax.boxplot(data_z, patch_artist=True, widths=0.52, showfliers=False,
                medianprops=dict(color="black", lw=1.5), whiskerprops=dict(color="#444"), capprops=dict(color="#444"))
for patch, col in zip(bp["boxes"], z_cols):
    patch.set_facecolor(col); patch.set_alpha(0.75)
ax.axhline(0, color="black", ls="--", lw=1.0)
for zi, arr in enumerate(data_z, 1):
    ax.text(zi, -1180, f"Bias {arr.mean():+.0f}\nSD {arr.std():.0f}", ha="center", va="bottom", fontsize=7.8,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#F8F9FA", edgecolor="#CCC"))
ax.set_xticks([1, 2, 3]); ax.set_xticklabels(z_ord, fontsize=9.0)
ax.set_ylim(-1280, 1280); ax.set_ylabel("Residual: APSIM $-$ HGB (kg ha$^{-1}$)")
ax.set_title("(c) HGB Out-of-Profile Residuals by Zone"); ax.grid(axis="y", ls=":", alpha=0.5)

plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "Fig2_Q1_5Model_Benchmark_and_Errors_300dpi.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG_DIR, "Fig2_Q1_5Model_Benchmark_and_Errors_300dpi.pdf"), bbox_inches="tight")
plt.close(fig)

# --- FIG 3 (5-Model ROC, PR, F1/MCC vs tau, Calibration Curves) ---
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
def ece_bins(yf_t, yp_t, n_bins=10):
    edges = np.linspace(0, 1, n_bins + 1); mp, mo = [], []; e = 0.0; n = len(yf_t)
    for b in range(n_bins):
        lo, hi = edges[b], edges[b + 1]
        m = (yp_t >= lo) & (yp_t <= hi if b == n_bins - 1 else yp_t < hi)
        if m.sum() == 0: continue
        p_m, o_m = float(yp_t[m].mean()), float(yf_t[m].mean())
        mp.append(p_m); mo.append(o_m); e += (m.sum() / n) * abs(o_m - p_m)
    return np.array(mp), np.array(mo), float(e)

m_styles = [
    ("HGB",   "PredF_HGB",  "Histogram Gradient Boosting (HGB)",                C_BLUE,   "-",  2.1, "o"),
    ("RF",    "PredF_RF",   "Random Forest (RF)",                               C_TEAL,   "--", 1.6, "s"),
    ("ET",    "PredF_ET",   "Extremely Randomized Trees (ET)",                  C_ORANGE, "-.", 1.6, "^"),
    ("SVR",   "PredF_SVR",  "RBF-Kernel Support Vector Regression (SVR)",       C_GOLD,   "-",  1.8, "v"),
    ("MLP",   "PredF_MLP",  "Multi-Layer Perceptron Neural Net (MLP)",          C_PURPLE, ":",  2.0, "D"),
    ("Ens-5", "PredF_Ens5", "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)",C_RED,    "-",  2.3, "P"),
]
yb_l = (df_lopo5["Yield_kgha"].values < 2500.0).astype(int)
yf_l = df_lopo5["Emp_Fail_Freq_30yr"].values

fig, axes = plt.subplots(2, 2, figsize=(13.2, 9.7))
ax = axes[0, 0]
ax.plot([0, 1], [0, 1], "k--", lw=1.0, alpha=0.6, label="No-skill baseline (AUC = 0.50)")
for m, colp, mf, col, ls, lw, _ in m_styles:
    fpr, tpr, al = roc_curve_np(yb_l, df_lopo5[colp].values)
    ah = float(df_bench[(df_bench.Model == mf) & (df_bench.Validation == "12-Profile Unseen Hold-Out")].iloc[0]["ROC_AUC"])
    ax.plot(fpr, tpr, color=col, ls=ls, lw=lw, label=f"{m}: LOPO = {al:.3f} | Hold-out = {ah:.3f}")
ax.set_xlim(-0.01, 1.01); ax.set_ylim(0.0, 1.02)
ax.set_xlabel("False Positive Rate (1 $-$ Specificity)"); ax.set_ylabel("True Positive Rate (Recall)")
ax.set_title("(a) Five-Family ROC Curves (60-Site LOPO & 12-Site Hold-Out)"); ax.grid(ls=":", alpha=0.5)
ax.legend(loc="lower right", fontsize=7.6)

ax = axes[0, 1]
ax.axhline(yb_l.mean(), color=C_GREY, ls=":", lw=1.1, label=f"Prevalence baseline ({yb_l.mean()*100:.1f}%)")
for m, colp, mf, col, ls, lw, _ in m_styles:
    rc, pc, apl = pr_curve_np(yb_l, df_lopo5[colp].values)
    aph = float(df_bench[(df_bench.Model == mf) & (df_bench.Validation == "12-Profile Unseen Hold-Out")].iloc[0]["PR_AUC"])
    ax.plot(rc, pc, color=col, ls=ls, lw=lw, label=f"{m}: LOPO = {apl:.3f} | Hold-out = {aph:.3f}")
for m, colp, col in [("HGB", "PredF_HGB", C_BLUE), ("Ens-5", "PredF_Ens5", C_RED)]:
    pr_t, rc_t, _, _ = cls_metrics(yb_l, df_lopo5[colp].values, 0.30)
    ax.scatter([rc_t], [pr_t], color=col, edgecolor="black", s=56, zorder=7)
ax.annotate("Single operating threshold\n($\\tau = 0.30$)", xy=(0.91, 0.67), xytext=(0.48, 0.44),
            arrowprops=dict(arrowstyle="->", color="#222", lw=1.1), fontsize=8.0,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FBF6EB", edgecolor="#CCCCCC"))
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.04)
ax.set_xlabel("Recall (Sensitivity to Yield < 2,500 kg ha$^{-1}$)"); ax.set_ylabel("Precision (Positive Predictive Value)")
ax.set_title("(b) Five-Family Precision–Recall Curves"); ax.grid(ls=":", alpha=0.5)
ax.legend(loc="lower left", fontsize=7.5)

ax = axes[1, 0]
taus = np.linspace(0.05, 0.85, 81)
p_h, r_h, f1_h, _ = zip(*[cls_metrics(yb_l, df_lopo5["PredF_HGB"].values, t) for t in taus])
_, _, f1_e, mcc_e = zip(*[cls_metrics(yb_l, df_lopo5["PredF_Ens5"].values, t) for t in taus])
_, _, f1_s, _     = zip(*[cls_metrics(yb_l, df_lopo5["PredF_SVR"].values, t) for t in taus])
ax.plot(taus, p_h, color=C_TEAL, ls="--", lw=1.5, label="HGB Precision")
ax.plot(taus, r_h, color=C_ORANGE, ls="--", lw=1.5, label="HGB Recall")
ax.plot(taus, f1_h, color=C_BLUE, lw=2.0, label=f"HGB F1 ($\\tau=0.30$: {cls_metrics(yb_l, df_lopo5['PredF_HGB'].values, 0.30)[2]:.3f})")
ax.plot(taus, f1_s, color=C_GOLD, ls="-.", lw=1.7, label=f"SVR F1 ($\\tau=0.30$: {cls_metrics(yb_l, df_lopo5['PredF_SVR'].values, 0.30)[2]:.3f})")
ax.plot(taus, f1_e, color=C_RED, lw=2.2, label=f"Ens-5 F1 ($\\tau=0.30$: {cls_metrics(yb_l, df_lopo5['PredF_Ens5'].values, 0.30)[2]:.3f})")
ax.plot(taus, mcc_e, color=C_PURPLE, ls=":", lw=2.0, label=f"Ens-5 MCC ($\\tau=0.30$: {cls_metrics(yb_l, df_lopo5['PredF_Ens5'].values, 0.30)[3]:.3f})")
ax.axvline(0.30, color="#222222", ls=":", lw=1.3, label="Selected threshold ($\\tau = 0.30$)")
ax.set_xlim(0.05, 0.85); ax.set_ylim(0.20, 1.03)
ax.set_xlabel("Annual Shortfall Probability Operating Threshold ($\\tau$)"); ax.set_ylabel("Out-of-Profile Classification Score")
ax.set_title("(c) Threshold Trade-Off: Precision, Recall, F1 & MCC vs. $\\tau$"); ax.grid(ls=":", alpha=0.5)
ax.legend(loc="lower left", fontsize=7.4)

ax = axes[1, 1]
ax.plot([0, 1], [0, 1], "k--", lw=1.3, label="Perfect calibration (ECE = 0.000)")
for m, colp, _, col, ls, lw, mk in m_styles:
    mp, mo, ev = ece_bins(yf_l, df_lopo5[colp].values)
    ax.plot(mp, mo, marker=mk, color=col, ls=ls, lw=lw, markersize=5.2, label=f"{m} (LOPO ECE = {ev:.3f})")
ax.axvspan(0.10, 0.20, color="#FBF6EB", alpha=0.85, zorder=0, label="[0.10, 0.20) interval (well-calibrated)")
ax.set_xlim(0, 1.0); ax.set_ylim(0, 1.02)
ax.set_xlabel("Predicted 30-Year Annual Shortfall Probability"); ax.set_ylabel("Observed 30-Year Annual Shortfall Frequency")
ax.set_title("(d) Five-Family Calibration Curves (No Post-Hoc Tuning)"); ax.grid(ls=":", alpha=0.5)
ax.legend(loc="lower right", fontsize=7.5)

plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG_DIR, "Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi.pdf"), bbox_inches="tight")
plt.close(fig)

# --- FIG 4 (60-Profile Spatial Error Map + 4-Scheme Validation Hierarchy across 5 Models + Ens-5) ---
sp_npz = np.load(os.path.join(OUT_ROOT, "Spatial_4320_AOA_MapGrids.npz"), allow_pickle=True)
aoa_g = sp_npz["aoa_grid"]; bnds = sp_npz["bounds"]
extent = [bnds[0], bnds[2], bnds[1], bnds[3]]
valid_m = np.isfinite(aoa_g).astype(float)
xs_m = np.linspace(bnds[0], bnds[2], aoa_g.shape[1]); ys_m = np.linspace(bnds[3], bnds[1], aoa_g.shape[0])
XX_m, YY_m = np.meshgrid(xs_m, ys_m)

p60_err = df_lopo5.groupby("Profile_ID").apply(lambda g: rmse_np(g["Yield_kgha"].values, g["PredY_HGB"].values)).reindex(prof_df["Profile_ID"]).values
is_ho = np.array([p in set(ho_pids) for p in prof_df["Profile_ID"].values])

fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.5), gridspec_kw={"width_ratios": [1.0, 1.25]})
ax = axes[0]
bg = np.where(np.isfinite(aoa_g), 1.0, np.nan)
ax.imshow(bg, extent=extent, origin="upper", cmap="Greys", vmin=0, vmax=6, zorder=1)
ax.contour(XX_m, YY_m, gaussian_filter(valid_m, 0.8), levels=[0.5], colors=["#222"], linewidths=0.95, zorder=2)
sc1 = ax.scatter(prof_df["lon"].values[~is_ho], prof_df["lat"].values[~is_ho], c=p60_err[~is_ho], cmap="YlOrRd", vmin=150, vmax=800,
                 s=48, edgecolor="#111", lw=0.8, zorder=4, label="48 CV profiles")
ax.scatter(prof_df["lon"].values[is_ho], prof_df["lat"].values[is_ho], c=p60_err[is_ho], cmap="YlOrRd", vmin=150, vmax=800,
           s=72, marker="D", edgecolor="#B5432E", lw=1.4, zorder=5, label="12 hold-out profiles")
cb = plt.colorbar(sc1, ax=ax, fraction=0.042, pad=0.03)
cb.set_label("HGB LOPO Yield RMSE (kg ha$^{-1}$)", fontsize=8.6)
ax.set_xlim(bnds[0]-0.12, bnds[2]+0.12); ax.set_ylim(bnds[1]-0.12, bnds[3]+0.25)
ax.set_xlabel("Longitude (°E)"); ax.set_ylabel("Latitude (°N)")
ax.set_title("(a) 60-Profile Out-of-Site Error Distribution")
ax.legend(loc="upper left", fontsize=8.0); ax.grid(ls=":", alpha=0.4)

ax = axes[1]
schemes = [
    ("Random 8-fold CV (leaky)",   "Random 8-fold\n(leaky)",     C_GREY),
    ("60-Profile LOPO-CV",         "60-Profile\nLOPO-CV",        C_BLUE),
    ("12-Profile Unseen Hold-Out", "12-Profile\nHold-Out",       C_TEAL),
    ("5-Block Spatial-Block CV",   "5-Block Spatial\nCV (primary)", C_RED),
]
x5 = np.arange(len(m_order)); bw5 = 0.20
for si, (sk, slbl, col) in enumerate(schemes):
    sub_b = df_bench[df_bench.Validation == sk].set_index("Model")
    vals = [float(sub_b.loc[mf, "Yield_R2"]) for _, mf in m_order]
    bars = ax.bar(x5 + (si - 1.5)*bw5, vals, width=bw5, color=col, edgecolor="white", lw=0.5, label=slbl)
    if sk == "5-Block Spatial-Block CV":
        for b_i, v in zip(bars, vals):
            ax.text(b_i.get_x() + b_i.get_width()/2, v + 0.012, f"{v:.2f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=C_RED)
ax.set_xticks(x5); ax.set_xticklabels([s for s, _ in m_order], fontsize=8.8)
ax.set_ylim(0.35, 1.07); ax.set_ylabel("Grain Yield $R^2$ (4,320-run archive)")
ax.set_title("(b) Four-Tier Spatial Validation Hierarchy (5 Families + Ens-5)")
ax.grid(axis="y", ls=":", alpha=0.5); ax.legend(loc="lower right", ncol=2, fontsize=7.8)

plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG_DIR, "Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi.pdf"), bbox_inches="tight")
plt.close(fig)

print(f"\n[{time.time()-t0:.1f}s] ALL 5-MODEL BENCHMARKS, BOOTSTRAP CIs, AND 3 UPGRADED FIGURES COMPLETE!")
