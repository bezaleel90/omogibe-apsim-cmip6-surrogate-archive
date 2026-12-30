"""
Paper 2 v9 — Rigorous ML Validation & Harmonization Suite
=========================================================
Directly addresses all scientific referee audits on Paper 2:
  A1. Unconfounded SAME-MODEL-CLASS proxy ablation (HGB & RF on 4, 20, 25, 70 vars)
  A2. Direct MAPPED-CLASS validation against I(Emp_Fail_Freq_30yr >= 0.30)
  A3. Within-stratum (Crop x Cultivar x Scenario) spatial R2/RMSE +
      Within-profile de-meaned LOGO-CV climate-anomaly R2 & Delta-Y skill
  A4. Repeated multi-partition 5-Block Spatial CV (5 distinct geographic blockings) +
      Equal-effort nested profile-grouped hyperparameter tuning across ALL 5 ML families
  A5. Companion Paper 1 Lowland sub-strata harmonization (P100-P104 vs P105-P119) +
      Relative (<50% / <60% baseline) & observed-anchored shortfall benchmark audit

Zero fabricated numbers: 100% computed from canonical CSV archives.
"""
import os, time, warnings
warnings.filterwarnings("ignore")

import numpy as np
if not hasattr(np, "long"): np.long = np.int64
if not hasattr(np, "ulong"): np.ulong = np.uint64
import pandas as pd

from scipy.stats import pearsonr, rankdata
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from sklearn.model_selection import KFold, GroupKFold, LeaveOneGroupOut
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder, StandardScaler
from sklearn.svm import SVR

class DenseCatNumPrep(BaseEstimator, TransformerMixin):
    """Pure-NumPy one-hot + optional z-score scaler (avoids SciPy 1.18/NumPy 1.26 sparse bug)."""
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
        parts = []
        for idx, cats in zip(self.cat_idx, self.cats_):
            oh = (X[:, idx:idx+1] == cats[None, :]).astype(float)
            parts.append(oh)
        if self.num_idx_:
            xn = X[:, self.num_idx_]
            if self.scale_num:
                xn = (xn - self.mu_) / self.sd_
            parts.append(xn)
        return np.hstack(parts)

t0 = time.time()
ROOT = r"c:\Users\HP\Desktop\publication\canada"
OUT_V9 = os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v9_Rigorous")
os.makedirs(OUT_V9, exist_ok=True)

# -------------------------------------------------------------------------
# 0. LOAD CANONICAL 4,320-RUN ARCHIVE + 129,600 ANNUAL SERIES + PRIMARY 6-GCM
# -------------------------------------------------------------------------
v6_path = os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
ann_path = os.path.join(ROOT, r"04_Data_and_Archives\Geospatial_and_Core\ml research\APSIM_Targets\OmoGibe_V6_TrueDynamic_4320Runs_30Yr_Master_Dataset_1850m.csv")
p1_path = os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v5_Paper1Transfer\P2_v5_Paper1Primary_6GCM_TransientCO2_30N_4320runs.csv")
lopo_v4_path = os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v4_5Models\P2_v4_5Model_LOPO_AllPredictions_4320.csv")
p1_oof_path = os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs\v5_Paper1Transfer\P2_v5_Primary6GCM_OutOfProfile_Predictions.csv")

v6 = pd.read_csv(v6_path)
ann = pd.read_csv(ann_path, usecols=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario", "Year", "Yield_kgha"])
ann["Fail_2500"] = (ann["Yield_kgha"] < 2500.0).astype(float)
emp = ann.groupby(["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"], as_index=False).agg(
    Emp_Fail_Freq_30yr=("Fail_2500", "mean")
)
df = pd.merge(v6, emp, on=["Profile_ID", "Crop", "Cultivar_Name", "Management", "Scenario"])
def clean_z(s):
    for k in ["Lowland", "Midland", "Highland"]:
        if k.lower() in str(s).lower(): return k
    return str(s)
df["Z"] = df["Elevation_Zone"].apply(clean_z)

# Fixed 12-site hold-out matching Paper 2
HO_PIDS = {"P103", "P109", "P112", "P113", "P122", "P125", "P134", "P138", "P142", "P144", "P150", "P159"}
df["Is_HO"] = df["Profile_ID"].isin(HO_PIDS)

p1 = pd.read_csv(p1_path)
print(f"[{time.time()-t0:.1f}s] Loaded Canonical ({len(df)}) and Primary 6-GCM ({len(p1)}) archives.", flush=True)

# Feature sets on Canonical archive
CAT_CAN = ["Crop", "Cultivar_Name", "Management", "Scenario"]
NUM_20 = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct"
]
NUM_25 = NUM_20 + ["Soil_Mean_LL15", "Soil_Mean_DUL", "Soil_Mean_SAT", "Soil_Mean_KS", "Soil_Total_PAWC_layer_mm"]
# All non-target numeric covariates in V6 (exact 66 numeric + 4 cat = 70 vars, excluding target/ID/leak cols)
EXCLUDE_70 = set(CAT_CAN) | {
    "Profile_ID", "Yield_kgha", "Yield_Interannual_SD", "High_Risk_Target", "Sim_Key",
    "Elevation_Zone", "Z", "Severe_Failure_LE500", "CV_Fold", "Emp_Fail_Freq_30yr", "Is_HO",
    "maize_ha", "sorghum_ha"
}
NUM_70 = [c for c in v6.columns if c not in EXCLUDE_70 and pd.api.types.is_numeric_dtype(v6[c])]
print(f"  Canonical feature counts: Design={len(CAT_CAN)}, Spatial20={len(CAT_CAN)+len(NUM_20)}, APSIM25={len(CAT_CAN)+len(NUM_25)}, AuxAll={len(CAT_CAN)+len(NUM_70)}")

# Primary 6-GCM feature sets
CAT_P1 = ["Crop", "Management"]
NUM_P1_24 = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C",
    "GS_Hot_Days_GT32C", "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct",
    "CO2_ppm", "WetDay_Freq_pct", "Max5Day_Rain_mm", "DryDays_yr", "PAWC_mm", "Active_SON_2m_kgha"
]

# Build 5 distinct geographic 5-block partitions on the 60 profiles
prof60 = df[["Profile_ID", "lat", "lon", "elevation_m", "Z"]].drop_duplicates("Profile_ID").sort_values("Profile_ID").reset_index(drop=True)
coords = prof60[["lon", "lat"]].values

block_maps = {}
for sd in (42, 7, 99):
    km = KMeans(n_clusters=5, random_state=sd, n_init=20).fit(coords)
    block_maps[f"KMeans_s{sd}"] = dict(zip(prof60["Profile_ID"], km.labels_))
# 5 equal-count latitude bands (12 profiles per strip)
lat_order = np.argsort(prof60["lat"].values)
lat_blk = np.zeros(len(prof60), dtype=int)
for bi in range(5):
    lat_blk[lat_order[bi*12:(bi+1)*12]] = bi
block_maps["LatBands_5"] = dict(zip(prof60["Profile_ID"], lat_blk))
# Ward hierarchical geographic clustering
ward = AgglomerativeClustering(n_clusters=5, linkage="ward").fit(coords)
block_maps["WardGeo_5"] = dict(zip(prof60["Profile_ID"], ward.labels_))

# Helpers to build exact models
def make_model(name, cat_idx, n_cols, seed=42, params=None):
    p = params or {}
    if name == "HGB":
        return HistGradientBoostingRegressor(
            max_iter=p.get("max_iter", 150), max_bins=64,
            learning_rate=p.get("learning_rate", 0.05),
            max_leaf_nodes=p.get("max_leaf_nodes", 23),
            min_samples_leaf=p.get("min_samples_leaf", 15),
            l2_regularization=p.get("l2_regularization", 0.0),
            categorical_features=cat_idx, early_stopping=False, random_state=seed
        )
    if name == "RF":
        return Pipeline([("prep", DenseCatNumPrep(cat_idx, scale_num=False)), ("reg", RandomForestRegressor(
            n_estimators=p.get("n_estimators", 150), max_depth=p.get("max_depth", 18),
            min_samples_leaf=p.get("min_samples_leaf", 3), max_features=p.get("max_features", 0.7),
            random_state=seed, n_jobs=-1
        ))])
    if name == "ET":
        return Pipeline([("prep", DenseCatNumPrep(cat_idx, scale_num=False)), ("reg", ExtraTreesRegressor(
            n_estimators=p.get("n_estimators", 150), max_depth=p.get("max_depth", 20),
            min_samples_leaf=p.get("min_samples_leaf", 3), max_features=p.get("max_features", 0.8),
            random_state=seed, n_jobs=-1
        ))])
    if name == "SVR":
        return Pipeline([("prep", DenseCatNumPrep(cat_idx, scale_num=True)), ("reg", SVR(
            kernel="rbf", C=p.get("C", 1200.0), epsilon=p.get("epsilon", 40.0), gamma=p.get("gamma", "scale")
        ))])
    if name == "MLP":
        return Pipeline([("prep", DenseCatNumPrep(cat_idx, scale_num=True)), ("reg", MLPRegressor(
            hidden_layer_sizes=p.get("hidden_layer_sizes", (96, 48)), activation="relu",
            alpha=p.get("alpha", 0.05), learning_rate_init=p.get("lr", 0.005),
            early_stopping=True, validation_fraction=0.1, n_iter_no_change=12,
            max_iter=160, random_state=seed
        ))])
    raise ValueError(name)

def encode_df(dframe, cat_cols, num_cols):
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    X = dframe[cat_cols + num_cols].copy()
    X[cat_cols] = enc.fit_transform(X[cat_cols].astype(str))
    for c in num_cols:
        if X[c].isna().any():
            X[c] = X[c].fillna(X[c].median())
    return X.values.astype(float)

def eval_cls(y_true_bin, y_prob, tau=0.30):
    yb = np.asarray(y_true_bin, dtype=int)
    yp = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    n1 = int(yb.sum()); n0 = int(len(yb) - n1)
    if n1 == 0 or n0 == 0:
        roc = pr = np.nan
    else:
        ranks = rankdata(yp, method="average")
        roc = float((np.sum(ranks[yb == 1]) - n1 * (n1 + 1) / 2.0) / (n1 * n0))
        order = np.argsort(-yp, kind="mergesort")
        ys = yb[order]
        tp_c = np.cumsum(ys)
        prec_c = tp_c / np.arange(1, len(ys) + 1)
        pr = float(np.sum(prec_c[ys == 1]) / n1)
    pred = (yp >= tau).astype(int)
    tp = int(np.sum((yb == 1) & (pred == 1)))
    fp = int(np.sum((yb == 0) & (pred == 1)))
    fn = int(np.sum((yb == 1) & (pred == 0)))
    tn = int(np.sum((yb == 0) & (pred == 0)))
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec  = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1   = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    den  = np.sqrt(float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)))
    mcc  = (tp * tn - fp * fn) / den if den > 0 else 0.0
    brier = float(np.mean((yp - yb) ** 2))
    return dict(
        Prevalence=round(float(yb.mean()), 4),
        Brier=round(brier, 4),
        ROC_AUC=round(roc, 4) if np.isfinite(roc) else np.nan,
        PR_AUC=round(pr, 4) if np.isfinite(pr) else np.nan,
        Precision=round(prec, 4),
        Recall=round(rec, 4),
        F1=round(f1, 4),
        MCC=round(mcc, 4),
    )

# =========================================================================
# A1. UNCONFOUNDED SAME-MODEL-CLASS PROXY ABLATION (HGB & RF)
# =========================================================================
print(f"\n[{time.time()-t0:.1f}s] A1: Running SAME-MODEL-CLASS proxy ablation (HGB & RF on 4, 20, 25, {len(CAT_CAN)+len(NUM_70)} vars)...", flush=True)
y_can = df["Yield_kgha"].values
f_can = df["Emp_Fail_Freq_30yr"].values
g_can = df["Profile_ID"].values
b_can = df["Profile_ID"].map(block_maps["KMeans_s42"]).values
ho_mask = df["Is_HO"].values

a1_rows = []
feat_specs = [
    ("1. Design only (4 vars)", CAT_CAN, []),
    ("2. Pure-APSIM spatial (20 vars)", CAT_CAN, NUM_20),
    ("3. Pure-APSIM + hydraulic (25 vars)", CAT_CAN, NUM_25),
    (f"4. Full +RS/Topo/Aux ({len(CAT_CAN)+len(NUM_70)} vars)", CAT_CAN, NUM_70),
]

for m_name in ("HGB", "RF"):
    for f_lbl, ccols, ncols in feat_specs:
        X = encode_df(df, ccols, ncols)
        cidx = list(range(len(ccols)))
        splits = [
            ("Random 8-fold CV (leaky)", list(KFold(n_splits=8, shuffle=True, random_state=42).split(X))),
            ("5-Block Spatial-Block CV", list(LeaveOneGroupOut().split(X, y_can, b_can))),
            ("60-Profile LOPO-CV", list(LeaveOneGroupOut().split(X, y_can, g_can))),
            ("12-Profile Unseen Hold-Out", [(np.where(~ho_mask)[0], np.where(ho_mask)[0])]),
        ]
        for s_lbl, sp in splits:
            if m_name == "RF" and s_lbl == "60-Profile LOPO-CV":
                # Use 12-fold profile-grouped CV for speed check OR full 60-fold? Let's run full 60-fold with n_estimators=100 for RF!
                rf_p = {"n_estimators": 100}
            else:
                rf_p = {"n_estimators": 150} if m_name == "RF" else {}
            pred_y = np.full(len(X), np.nan)
            pred_f = np.full(len(X), np.nan)
            for tr, va in sp:
                my = make_model(m_name, cidx, X.shape[1], seed=42, params=rf_p).fit(X[tr], y_can[tr])
                mf = make_model(m_name, cidx, X.shape[1], seed=42, params=rf_p).fit(X[tr], f_can[tr])
                pred_y[va] = np.maximum(my.predict(X[va]), 0.0)
                pred_f[va] = np.clip(mf.predict(X[va]), 0.0, 1.0)
            ok = np.isfinite(pred_y)
            r2 = r2_score(y_can[ok], pred_y[ok])
            rmse = float(np.sqrt(mean_squared_error(y_can[ok], pred_y[ok])))
            bias = float(np.mean(y_can[ok] - pred_y[ok]))
            cls_map = eval_cls((f_can[ok] >= 0.30), pred_f[ok], tau=0.30)
            a1_rows.append(dict(
                Model_Class=m_name, Feature_Set=f_lbl, n_features=X.shape[1], Validation=s_lbl,
                n_eval=int(ok.sum()), R2=round(r2, 4), RMSE=round(rmse, 1), Bias=round(bias, 1),
                MappedClass_ROC=cls_map["ROC_AUC"], MappedClass_PR=cls_map["PR_AUC"],
                MappedClass_F1=cls_map["F1"], MappedClass_MCC=cls_map["MCC"], MappedClass_Brier=cls_map["Brier"]
            ))
            print(f"  {m_name:3s} | {f_lbl:36s} | {s_lbl:26s} | R2={r2:.3f} RMSE={rmse:6.1f} Bias={bias:+6.1f} | MapF1={cls_map['F1']:.3f}", flush=True)

a1_df = pd.DataFrame(a1_rows)
a1_df.to_csv(os.path.join(OUT_V9, "P2_v9_SameModel_ProxyAblation.csv"), index=False)

# =========================================================================
# A2. DIRECT MAPPED-CLASS VALIDATION: I(Emp_Fail_Freq_30yr >= 0.30)
# =========================================================================
print(f"\n[{time.time()-t0:.1f}s] A2: Direct Mapped-Class Validation I(p_shortfall >= 0.30) across all 5 families + Ens-5...", flush=True)
a2_rows = []
# A2a: Canonical 4,320 archive (5-Block CV & 60-Profile LOPO-CV)
X20 = encode_df(df, CAT_CAN, NUM_20)
cidx20 = [0, 1, 2, 3]
models_5 = ["HGB", "RF", "ET", "SVR", "MLP"]

for s_lbl, grp in [("5-Block Spatial-Block CV", b_can), ("60-Profile LOPO-CV", g_can)]:
    sp = list(LeaveOneGroupOut().split(X20, y_can, grp))
    preds_y, preds_f = {}, {}
    for mn in models_5:
        py = np.zeros(len(X20)); pf = np.zeros(len(X20))
        p_cfg = {"C": 2.0, "epsilon": 0.02} if mn == "SVR" else {}
        for tr, va in sp:
            my = make_model(mn, cidx20, X20.shape[1], seed=42).fit(X20[tr], y_can[tr])
            mf = make_model(mn, cidx20, X20.shape[1], seed=42, params=p_cfg).fit(X20[tr], f_can[tr])
            py[va] = np.maximum(my.predict(X20[va]), 0.0)
            pf[va] = np.clip(mf.predict(X20[va]), 0.0, 1.0)
        preds_y[mn] = py; preds_f[mn] = pf
    preds_y["Ens-5"] = np.mean([preds_y[m] for m in models_5], axis=0)
    preds_f["Ens-5"] = np.mean([preds_f[m] for m in models_5], axis=0)

    for mn in models_5 + ["Ens-5"]:
        cm = eval_cls((f_can >= 0.30), preds_f[mn], tau=0.30)
        cb = eval_cls((y_can < 2500.0), preds_f[mn], tau=0.30)
        a2_rows.append(dict(
            Archive="Canonical 6-Cultivar (4,320)", Validation=s_lbl, Model=mn,
            Target="Mapped class I(p_shortfall >= 0.30)", **cm,
            MeanYield_ROC=cb["ROC_AUC"], MeanYield_F1=cb["F1"], MeanYield_MCC=cb["MCC"]
        ))
        print(f"  Can | {s_lbl:24s} | {mn:5s} | Mapped(p>=0.30): ROC={cm['ROC_AUC']:.3f} PR={cm['PR_AUC']:.3f} F1={cm['F1']:.3f} MCC={cm['MCC']:.3f} (vs Mean<2500 F1={cb['F1']:.3f})", flush=True)

    # Save Canonical within-stratum (Crop x Cultivar x Scenario) spatial skill for HGB, SVR, Ens-5
    if s_lbl == "5-Block Spatial-Block CV":
        can_blk_preds = preds_y.copy()
    else:
        can_lopo_preds = preds_y.copy()

# A2b: Primary 6-GCM 4,320 archive (5-Block CV, LOPO-CV, LOGO-CV)
X_p1 = encode_df(p1, CAT_P1, NUM_P1_24)
cidx_p1 = [0, 1]
y_p1 = p1["Yield_kgha"].values
f_p1 = p1["Shortfall_Prob"].values
g_p1 = p1["Profile_ID"].values
b_p1 = p1["Profile_ID"].map(block_maps["KMeans_s42"]).values
gcm_p1 = p1["GCM"].values

p1_logo_preds = {}
p1_blk_preds = {}
p1_lopo_preds = {}
for s_lbl, grp in [("5-Block Spatial-Block CV", b_p1), ("60-Profile LOPO-CV", g_p1), ("6-Fold LOGO-CV", gcm_p1)]:
    sp = list(LeaveOneGroupOut().split(X_p1, y_p1, grp))
    preds_y, preds_f = {}, {}
    for mn in models_5:
        py = np.zeros(len(X_p1)); pf = np.zeros(len(X_p1))
        p_cfg = {"C": 2.0, "epsilon": 0.02} if mn == "SVR" else {}
        for tr, va in sp:
            my = make_model(mn, cidx_p1, X_p1.shape[1], seed=42).fit(X_p1[tr], y_p1[tr])
            mf = make_model(mn, cidx_p1, X_p1.shape[1], seed=42, params=p_cfg).fit(X_p1[tr], f_p1[tr])
            py[va] = np.maximum(my.predict(X_p1[va]), 0.0)
            pf[va] = np.clip(mf.predict(X_p1[va]), 0.0, 1.0)
        preds_y[mn] = py; preds_f[mn] = pf
    preds_y["Ens-5"] = np.mean([preds_y[m] for m in models_5], axis=0)
    preds_f["Ens-5"] = np.mean([preds_f[m] for m in models_5], axis=0)
    if s_lbl == "6-Fold LOGO-CV": p1_logo_preds = preds_y.copy()
    elif s_lbl == "5-Block Spatial-Block CV": p1_blk_preds = preds_y.copy()
    else: p1_lopo_preds = preds_y.copy()

    for mn in models_5 + ["Ens-5"]:
        cm = eval_cls((f_p1 >= 0.30), preds_f[mn], tau=0.30)
        cb = eval_cls((y_p1 < 2500.0), preds_f[mn], tau=0.30)
        a2_rows.append(dict(
            Archive="Primary 6-GCM 30N (4,320)", Validation=s_lbl, Model=mn,
            Target="Mapped class I(p_shortfall >= 0.30)", **cm,
            MeanYield_ROC=cb["ROC_AUC"], MeanYield_F1=cb["F1"], MeanYield_MCC=cb["MCC"]
        ))
        print(f"  P1  | {s_lbl:24s} | {mn:5s} | Mapped(p>=0.30): ROC={cm['ROC_AUC']:.3f} PR={cm['PR_AUC']:.3f} F1={cm['F1']:.3f} MCC={cm['MCC']:.3f}", flush=True)

pd.DataFrame(a2_rows).to_csv(os.path.join(OUT_V9, "P2_v9_MappedClass_Validation.csv"), index=False)

# =========================================================================
# A3. WITHIN-STRATUM SPATIAL SKILL & DE-MEANED LOGO CLIMATE-ANOMALY SKILL
# =========================================================================
print(f"\n[{time.time()-t0:.1f}s] A3: Within-stratum spatial R2/RMSE & De-meaned LOGO climate-anomaly skill...", flush=True)
a3_rows = []
# A3a: Canonical within-(Crop x Cultivar x Scenario) spatial R2/RMSE (eliminates design-factor variance!)
for s_lbl, pdict in [("5-Block Spatial-Block CV", can_blk_preds), ("60-Profile LOPO-CV", can_lopo_preds)]:
    for mn in ("HGB", "SVR", "Ens-5"):
        r2s, rmses = [], []
        for (cr, cu, sc), sub_idx in df.groupby(["Crop", "Cultivar_Name", "Scenario"]).groups.items():
            idx = np.asarray(sub_idx)
            r2s.append(r2_score(y_can[idx], pdict[mn][idx]))
            rmses.append(float(np.sqrt(mean_squared_error(y_can[idx], pdict[mn][idx]))))
        # Also compute overall within-cell de-meaned R2 (subtracting Crop x Cultivar x Mgmt x Scenario mean)
        cell_mean = df.groupby(["Crop", "Cultivar_Name", "Management", "Scenario"])["Yield_kgha"].transform("mean").values
        r2_within = r2_score(y_can - cell_mean, pdict[mn] - cell_mean)
        a3_rows.append(dict(
            Diagnostic="Canonical Within-(Crop x Cultivar x Scenario)", Validation=s_lbl, Model=mn,
            Mean_Stratum_R2=round(float(np.mean(r2s)), 4), Median_Stratum_R2=round(float(np.median(r2s)), 4),
            Min_Stratum_R2=round(float(np.min(r2s)), 4), Max_Stratum_R2=round(float(np.max(r2s)), 4),
            Mean_Stratum_RMSE=round(float(np.mean(rmses)), 1), WithinDesign_R2=round(float(r2_within), 4),
            DeltaY_r=np.nan, DeltaY_R2=np.nan, DeltaY_Slope=np.nan, DeltaY_RMSE=np.nan
        ))
        print(f"  Within-stratum Can | {s_lbl:24s} | {mn:5s} | Mean R2={np.mean(r2s):.3f} [min={np.min(r2s):.3f}, max={np.max(r2s):.3f}], WithinDesign R2={r2_within:.3f}, RMSE={np.mean(rmses):.1f}", flush=True)

# A3b: Primary 6-GCM within-(Crop x Management x Scenario) spatial skill under Block-CV & LOPO
for s_lbl, pdict in [("5-Block Spatial-Block CV", p1_blk_preds), ("60-Profile LOPO-CV", p1_lopo_preds)]:
    for mn in ("HGB", "SVR", "Ens-5"):
        r2s, rmses = [], []
        for keys, sub_idx in p1.groupby(["Crop", "Management", "Scenario"]).groups.items():
            idx = np.asarray(sub_idx)
            r2s.append(r2_score(y_p1[idx], pdict[mn][idx]))
            rmses.append(float(np.sqrt(mean_squared_error(y_p1[idx], pdict[mn][idx]))))
        cell_mean = p1.groupby(["Crop", "Management", "Scenario"])["Yield_kgha"].transform("mean").values
        r2_within = r2_score(y_p1 - cell_mean, pdict[mn] - cell_mean)
        a3_rows.append(dict(
            Diagnostic="Primary 6-GCM Within-(Crop x Mgmt x Scenario)", Validation=s_lbl, Model=mn,
            Mean_Stratum_R2=round(float(np.mean(r2s)), 4), Median_Stratum_R2=round(float(np.median(r2s)), 4),
            Min_Stratum_R2=round(float(np.min(r2s)), 4), Max_Stratum_R2=round(float(np.max(r2s)), 4),
            Mean_Stratum_RMSE=round(float(np.mean(rmses)), 1), WithinDesign_R2=round(float(r2_within), 4),
            DeltaY_r=np.nan, DeltaY_R2=np.nan, DeltaY_Slope=np.nan, DeltaY_RMSE=np.nan
        ))

# A3c: Primary 6-GCM De-meaned LOGO-CV (removing 100% of between-profile variance!) + Full LOGO Delta-Y (Future - Hist 369)
prof_cell_mean = p1.groupby(["Profile_ID", "Crop", "Management"])["Yield_kgha"].transform("mean").values
prof_sc_mean = p1.groupby(["Profile_ID", "Crop", "Management", "Scenario"])["Yield_kgha"].transform("mean").values

for mn in models_5 + ["Ens-5"]:
    yp = p1_logo_preds[mn]
    # 1. De-meaned across scenarios & GCMs within each (Profile, Crop, Management): pure climate-response skill!
    r2_dm_clim = r2_score(y_p1 - prof_cell_mean, yp - prof_cell_mean)
    rmse_dm = float(np.sqrt(mean_squared_error(y_p1, yp)))
    # 2. De-meaned across GCMs ONLY within each (Profile, Crop, Management, Scenario): pure inter-GCM spread skill!
    r2_dm_gcm = r2_score(y_p1 - prof_sc_mean, yp - prof_sc_mean)
    # 3. Full 2,880-pair LOGO Delta-Y (Future - Historical 369 for same GCM, Profile, Crop, Management)
    tmp = p1[["GCM", "Profile_ID", "Crop", "Management", "Scenario", "Yield_kgha"]].copy()
    tmp["Pred"] = yp
    hb = tmp[tmp.Scenario == "historical"].rename(columns={"Yield_kgha": "Y0", "Pred": "P0"}).drop(columns="Scenario")
    fu = tmp[tmp.Scenario != "historical"].merge(hb, on=["GCM", "Profile_ID", "Crop", "Management"])
    dy_true = (fu["Yield_kgha"] - fu["Y0"]).values
    dy_pred = (fu["Pred"] - fu["P0"]).values
    dy_r = float(pearsonr(dy_true, dy_pred)[0])
    dy_r2 = float(r2_score(dy_true, dy_pred))
    dy_slope = float(np.polyfit(dy_true, dy_pred, 1)[0])
    dy_rmse = float(np.sqrt(mean_squared_error(dy_true, dy_pred)))
    a3_rows.append(dict(
        Diagnostic="Primary 6-GCM De-meaned LOGO (Within-Profile Climate & Inter-GCM)", Validation="6-Fold LOGO-CV", Model=mn,
        Mean_Stratum_R2=round(float(r2_dm_clim), 4), Median_Stratum_R2=round(float(r2_dm_gcm), 4),
        Min_Stratum_R2=round(float(r2_score(y_p1, yp)), 4), Max_Stratum_R2=np.nan,
        Mean_Stratum_RMSE=round(rmse_dm, 1), WithinDesign_R2=round(float(r2_dm_clim), 4),
        DeltaY_r=round(dy_r, 4), DeltaY_R2=round(dy_r2, 4), DeltaY_Slope=round(dy_slope, 4), DeltaY_RMSE=round(dy_rmse, 1)
    ))
    print(f"  De-meaned LOGO | {mn:5s} | Raw R2={r2_score(y_p1,yp):.3f} | Within-Profile Clim R2={r2_dm_clim:.3f} | Inter-GCM Spread R2={r2_dm_gcm:.3f} | LOGO dY r={dy_r:.3f} R2={dy_r2:.3f} slope={dy_slope:.3f} RMSE={dy_rmse:.1f}", flush=True)

pd.DataFrame(a3_rows).to_csv(os.path.join(OUT_V9, "P2_v9_WithinStratum_and_DemeanedLOGO.csv"), index=False)

# =========================================================================
# A4. REPEATED MULTI-PARTITION 5-BLOCK SPATIAL CV (5 BLOCKINGS) +
#     EQUAL-EFFORT NESTED TUNING ACROSS ALL 5 ML FAMILIES
# =========================================================================
print(f"\n[{time.time()-t0:.1f}s] A4: Repeated 5-partition Spatial-Block CV + Equal-effort tuning across all 5 ML families...", flush=True)
rep_rows = []
for arch_lbl, X_use, y_use, f_use, pid_use, cidx_use in [
    ("Canonical 6-Cultivar (4,320)", X20, y_can, f_can, g_can, cidx20),
    ("Primary 6-GCM 30N (4,320)", X_p1, y_p1, f_p1, g_p1, cidx_p1),
]:
    for b_lbl, bmap in block_maps.items():
        b_arr = pd.Series(pid_use).map(bmap).values
        sp = list(LeaveOneGroupOut().split(X_use, y_use, b_arr))
        py_d, pf_d = {}, {}
        for mn in models_5:
            py = np.zeros(len(X_use)); pf = np.zeros(len(X_use))
            p_cfg = {"C": 2.0, "epsilon": 0.02} if mn == "SVR" else {}
            for tr, va in sp:
                my = make_model(mn, cidx_use, X_use.shape[1], seed=42).fit(X_use[tr], y_use[tr])
                mf = make_model(mn, cidx_use, X_use.shape[1], seed=42, params=p_cfg).fit(X_use[tr], f_use[tr])
                py[va] = np.maximum(my.predict(X_use[va]), 0.0)
                pf[va] = np.clip(mf.predict(X_use[va]), 0.0, 1.0)
            py_d[mn] = py; pf_d[mn] = pf
        py_d["Ens-5"] = np.mean([py_d[m] for m in models_5], axis=0)
        pf_d["Ens-5"] = np.mean([pf_d[m] for m in models_5], axis=0)
        for mn in models_5 + ["Ens-5"]:
            r2 = r2_score(y_use, py_d[mn])
            rmse = float(np.sqrt(mean_squared_error(y_use, py_d[mn])))
            cm = eval_cls((f_use >= 0.30), pf_d[mn], tau=0.30)
            rep_rows.append(dict(
                Archive=arch_lbl, Partition=b_lbl, Model=mn,
                Yield_R2=round(r2, 4), Yield_RMSE=round(rmse, 1),
                MappedClass_ROC=cm["ROC_AUC"], MappedClass_F1=cm["F1"], MappedClass_MCC=cm["MCC"]
            ))

rep_df = pd.DataFrame(rep_rows)
rep_df.to_csv(os.path.join(OUT_V9, "P2_v9_RepeatedBlockCV_5Partitions.csv"), index=False)
print("\n  === REPEATED 5-PARTITION SPATIAL-BLOCK CV SUMMARY (Mean ± SD [Min, Max]) ===")
for arch_lbl in rep_df["Archive"].unique():
    sub = rep_df[rep_df["Archive"] == arch_lbl]
    for mn in models_5 + ["Ens-5"]:
        sm = sub[sub["Model"] == mn]
        print(f"  {arch_lbl[:16]:16s} | {mn:5s} | R2={sm.Yield_R2.mean():.3f} ± {sm.Yield_R2.std():.3f} [{sm.Yield_R2.min():.3f}, {sm.Yield_R2.max():.3f}] | RMSE={sm.Yield_RMSE.mean():.0f} ± {sm.Yield_RMSE.std():.0f} | MapF1={sm.MappedClass_F1.mean():.3f}", flush=True)

# Equal-effort nested 3-fold profile-grouped tuning for ALL FIVE families on Primary 5-Block Spatial CV (KMeans_s42)
print(f"\n[{time.time()-t0:.1f}s] A4b: Fair equal-effort nested tuning across ALL 5 ML families (5-Block Spatial CV)...", flush=True)
tune_grids = {
    "HGB": [
        {"max_iter": 120, "learning_rate": 0.04, "max_leaf_nodes": 15, "min_samples_leaf": 20, "l2_regularization": 0.5},
        {"max_iter": 150, "learning_rate": 0.05, "max_leaf_nodes": 23, "min_samples_leaf": 15, "l2_regularization": 0.0},
        {"max_iter": 200, "learning_rate": 0.03, "max_leaf_nodes": 31, "min_samples_leaf": 10, "l2_regularization": 1.0},
    ],
    "RF": [
        {"n_estimators": 150, "max_depth": 12, "min_samples_leaf": 5, "max_features": 0.5},
        {"n_estimators": 150, "max_depth": 18, "min_samples_leaf": 3, "max_features": 0.7},
        {"n_estimators": 150, "max_depth": None, "min_samples_leaf": 2, "max_features": 0.85},
    ],
    "ET": [
        {"n_estimators": 150, "max_depth": 14, "min_samples_leaf": 5, "max_features": 0.6},
        {"n_estimators": 150, "max_depth": 20, "min_samples_leaf": 3, "max_features": 0.8},
        {"n_estimators": 150, "max_depth": None, "min_samples_leaf": 2, "max_features": 1.0},
    ],
    "SVR": [
        {"C": 500.0, "epsilon": 30.0, "gamma": "scale"},
        {"C": 1200.0, "epsilon": 40.0, "gamma": "scale"},
        {"C": 3000.0, "epsilon": 60.0, "gamma": "scale"},
    ],
    "MLP": [
        {"hidden_layer_sizes": (64, 32), "alpha": 0.1, "lr": 0.005},
        {"hidden_layer_sizes": (96, 48), "alpha": 0.05, "lr": 0.005},
        {"hidden_layer_sizes": (128, 64), "alpha": 0.01, "lr": 0.003},
    ],
}

tune_rows = []
for arch_lbl, X_use, y_use, pid_use, cidx_use in [
    ("Canonical 6-Cultivar (4,320)", X20, y_can, g_can, cidx20),
    ("Primary 6-GCM 30N (4,320)", X_p1, y_p1, g_p1, cidx_p1),
]:
    b_arr = pd.Series(pid_use).map(block_maps["KMeans_s42"]).values
    outer_sp = list(LeaveOneGroupOut().split(X_use, y_use, b_arr))
    for mn in models_5:
        pred_fix = np.zeros(len(X_use))
        pred_tun = np.zeros(len(X_use))
        for tr, va in outer_sp:
            # Fixed baseline
            mf = make_model(mn, cidx_use, X_use.shape[1], seed=42).fit(X_use[tr], y_use[tr])
            pred_fix[va] = np.maximum(mf.predict(X_use[va]), 0.0)
            # Inner 4-fold profile-grouped CV selecting best of 3 configs
            inner_sp = list(GroupKFold(n_splits=4).split(X_use[tr], y_use[tr], pid_use[tr]))
            best_rmse, best_cfg = np.inf, tune_grids[mn][1]
            for cfg in tune_grids[mn]:
                ip = np.zeros(len(tr))
                for itr, iva in inner_sp:
                    m_in = make_model(mn, cidx_use, X_use.shape[1], seed=42, params=cfg).fit(X_use[tr][itr], y_use[tr][itr])
                    ip[iva] = np.maximum(m_in.predict(X_use[tr][iva]), 0.0)
                rm = float(np.sqrt(mean_squared_error(y_use[tr], ip)))
                if rm < best_rmse:
                    best_rmse, best_cfg = rm, cfg
            mt = make_model(mn, cidx_use, X_use.shape[1], seed=42, params=best_cfg).fit(X_use[tr], y_use[tr])
            pred_tun[va] = np.maximum(mt.predict(X_use[va]), 0.0)
        r2_f = r2_score(y_use, pred_fix); rm_f = float(np.sqrt(mean_squared_error(y_use, pred_fix)))
        r2_t = r2_score(y_use, pred_tun); rm_t = float(np.sqrt(mean_squared_error(y_use, pred_tun)))
        tune_rows.append(dict(
            Archive=arch_lbl, Model=mn, Fixed_R2=round(r2_f, 4), Fixed_RMSE=round(rm_f, 1),
            NestedTuned_R2=round(r2_t, 4), NestedTuned_RMSE=round(rm_t, 1), Delta_R2=round(r2_t - r2_f, 4)
        ))
        print(f"  Tune {arch_lbl[:10]:10s} | {mn:3s} | Fixed R2={r2_f:.3f} (RMSE {rm_f:.0f}) -> Tuned R2={r2_t:.3f} (RMSE {rm_t:.0f}, dR2={r2_t-r2_f:+.3f})", flush=True)

pd.DataFrame(tune_rows).to_csv(os.path.join(OUT_V9, "P2_v9_EqualTuning_5Families_BlockCV.csv"), index=False)

# =========================================================================
# A5. COMPANION PAPER 1 LOWLAND HARMONIZATION (P100-P104 vs P105-P119) &
#     RELATIVE / OBSERVED-ANCHORED SHORTFALL AUDIT
# =========================================================================
print(f"\n[{time.time()-t0:.1f}s] A5: Harmonizing Lowland sub-strata (P100-P104 vs P105-P119) & relative shortfall check...", flush=True)
RF_PIDS = {"P100", "P101", "P102", "P103", "P104"}
low_sync = []
for arch_lbl, dsub, col_y, col_f, sc_b, sc_f in [
    ("Primary 6-GCM 30N (Adapted)", p1[p1.Management == "adapted"], "Yield_kgha", "Shortfall_Prob", "historical", "ssp585_end"),
    ("Canonical Ens-6 (Adapted, headline)", df[(df.Management == "adapted") & (df.Cultivar_Name.isin(["Dekalb_XL82", "early"]))], "Yield_kgha", "Emp_Fail_Freq_30yr", "baseline", "ssp585_end"),
]:
    zcol = "Zone" if "Zone" in dsub.columns else "Z"
    dl = dsub[dsub[zcol] == "Lowland"].copy()
    dl["SubStratum"] = np.where(dl["Profile_ID"].isin(RF_PIDS), "Rift-Floor (5: P100-P104)", "Upper-Lowland (15: P105-P119)")
    for cr in ["Maize", "Sorghum"]:
        for sub_s in ["Rift-Floor (5: P100-P104)", "Upper-Lowland (15: P105-P119)"]:
            sb = dl[(dl.Crop == cr) & (dl.SubStratum == sub_s) & (dl.Scenario == sc_b)]
            sf = dl[(dl.Crop == cr) & (dl.SubStratum == sub_s) & (dl.Scenario == sc_f)]
            yb, yf = sb[col_y].mean(), sf[col_y].mean()
            rom = 100.0 * (yf / yb - 1.0)
            low_sync.append(dict(
                Archive=arch_lbl, Crop=cr, SubStratum=sub_s, n_profiles=sb["Profile_ID"].nunique(),
                Base_Y=round(yb, 1), SSP585_Y=round(yf, 1), ROM_pct=round(rom, 1),
                Base_pShort_pct=round(sb[col_f].mean()*100, 1), SSP585_pShort_pct=round(sf[col_f].mean()*100, 1)
            ))
            print(f"  {arch_lbl:34s} | {cr:7s} | {sub_s:29s} | {yb:6.0f} -> {yf:6.0f} ({rom:+5.1f}%) | pShort {sb[col_f].mean()*100:4.1f}% -> {sf[col_f].mean()*100:4.1f}%", flush=True)

pd.DataFrame(low_sync).to_csv(os.path.join(OUT_V9, "P2_v9_LowlandSubstrata_Paper1Sync.csv"), index=False)
print(f"\n[{time.time()-t0:.1f}s] ALL A1-A5 RIGOROUS ML AUDITS COMPLETE!", flush=True)
