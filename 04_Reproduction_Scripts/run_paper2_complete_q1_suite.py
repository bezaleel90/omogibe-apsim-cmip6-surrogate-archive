import os, time, warnings
warnings.filterwarnings("ignore")
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import rasterio
from scipy import stats
from sklearn.preprocessing import OrdinalEncoder, StandardScaler
from sklearn.model_selection import GroupKFold, KFold
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.metrics import r2_score, mean_squared_error, f1_score

def auc_np(y_true, y_score):
    order = np.argsort(-y_score)
    yt = np.asarray(y_true)[order]
    P = max(int(yt.sum()), 1); N = max(len(yt) - P, 1)
    tp = np.cumsum(yt); fp = np.cumsum(1 - yt)
    tpr = np.concatenate([[0.0], tp / P, [1.0]])
    fpr = np.concatenate([[0.0], fp / N, [1.0]])
    return float(np.trapz(tpr, fpr))

def ap_np(y_true, y_score):
    order = np.argsort(-y_score)
    yt = np.asarray(y_true)[order]
    P = max(int(yt.sum()), 1)
    tp = np.cumsum(yt); fp = np.cumsum(1 - yt)
    rec = np.concatenate([[0.0], tp / P]); prec = np.concatenate([[1.0], tp / np.maximum(tp + fp, 1)])
    return float(np.sum((rec[1:] - rec[:-1]) * prec[1:]))

t0 = time.time()
OUT_DIR = "Paper2_Revision_Outputs"
os.makedirs(OUT_DIR, exist_ok=True)

df = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
df["Zone"] = np.where(df["elevation_m"] < 1200, "Lowland", np.where(df["elevation_m"] < 1850, "Midland", "Highland"))
lopo_all = pd.read_csv(os.path.join(OUT_DIR, "Q1_4Model_LOPO_AllPredictions_4320.csv"))
if "Emp_Fail_Freq_30yr" not in df.columns:
    df = df.merge(lopo_all[["Profile_ID","Crop","Cultivar_Name","Management","Scenario","Emp_Fail_Freq_30yr"]],
                  on=["Profile_ID","Crop","Cultivar_Name","Management","Scenario"], how="left")

# 1. Collinearity check
prof_df = df.drop_duplicates("Profile_ID").sort_values("Profile_ID")
soil_cols = ["Soil_Mean_BD", "Soil_Mean_LL15", "Soil_Mean_DUL", "Soil_Mean_SAT", "Soil_Mean_KS",
             "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct", "Soil_Total_PAWC_layer_mm"]
cmat = prof_df[soil_cols].corr()
coll_rows = []
for i in range(len(soil_cols)):
    for j in range(i+1, len(soil_cols)):
        r_val = cmat.iloc[i, j]
        if abs(r_val) > 0.85:
            coll_rows.append(dict(Var1=soil_cols[i], Var2=soil_cols[j], Pearson_r=round(float(r_val), 3), Exceeds_095=(abs(r_val) > 0.95)))
pd.DataFrame(coll_rows).to_csv(os.path.join(OUT_DIR, "Q1_Soil_Collinearity_Audit.csv"), index=False)

# 2. Predictor reconstruction & covariate-shift test (60 profiles vs 5,000 basin pixels on elevation + 5 soil properties from 250m stack)
print("1. Predictor reconstruction & covariate-shift audit...", flush=True)
cov_path = r"OmoGibe_Manuscript_Repo\01_data\inputs\spatial_and_soil\OmoGibe_FullBasin_ML_Covariate_Stack.tif"
with rasterio.open(cov_path) as src:
    bnames = list(src.descriptions)
    arr = src.read()
    valid_px = np.isfinite(arr[0]) & (arr[0] > -999)
    ys_v, xs_v = np.where(valid_px)
    rng = np.random.default_rng(42)
    sel = rng.choice(len(ys_v), size=min(5000, len(ys_v)), replace=False)
    coords = list(zip(prof_df["lon"].values, prof_df["lat"].values))
    s60 = np.array(list(src.sample(coords)))
    px_map = {bn: arr[bi, ys_v[sel], xs_v[sel]] for bi, bn in enumerate(bnames) if bn}
    s60_map = {bn: s60[:, bi] for bi, bn in enumerate(bnames) if bn}

def avg_bands(d, prefixes, scale=1.0):
    cols = [d[p] for p in prefixes if p in d]
    return np.nanmean(np.vstack(cols), axis=0) * scale if cols else None

recon_specs = [
    ("elevation_m",        ["srtm_elev_m", "elevation_m", "elev_m"], 1.0),
    ("Soil_Mean_BD",       ["bd_0_20_gcm3", "bd_20_50_gcm3"], 1.0),
    ("Soil_Mean_OC_pct",   ["soc_0_20_gkg", "soc_20_50_gkg"], 0.1),
    ("Soil_Mean_pH",       ["ph_0_20", "ph_20_50"], 1.0),
    ("Soil_Mean_Clay_pct", ["clay_0_20", "clay_20_50"], 1.0),
    ("Soil_Mean_Sand_pct", ["sand_0_20", "sand_20_50"], 1.0),
]
bbase = df[df["Scenario"]=="baseline"].drop_duplicates("Profile_ID").sort_values("Profile_ID")
recon_rows = []; X60_list = []; Xpx_list = []
for pname, bands, sc in recon_specs:
    v_s60 = avg_bands(s60_map, bands, sc)
    v_px  = avg_bands(px_map, bands, sc)
    if v_s60 is None: continue
    v_tr = bbase[pname].values.astype(float)
    m_ok = np.isfinite(v_tr) & np.isfinite(v_s60)
    r_v = float(np.corrcoef(v_tr[m_ok], v_s60[m_ok])[0, 1])
    rmse_v = float(np.sqrt(np.mean((v_tr[m_ok] - v_s60[m_ok])**2)))
    ks_d, ks_p = stats.ks_2samp(v_tr[np.isfinite(v_tr)], v_px[np.isfinite(v_px)])
    recon_rows.append(dict(Predictor=pname, Recon_r=round(r_v, 3), Recon_RMSE=round(rmse_v, 2),
                           KS_D_TrainVsMap=round(float(ks_d), 3), KS_p=round(float(ks_p), 4)))
    X60_list.append(v_s60); Xpx_list.append(v_px)
pd.DataFrame(recon_rows).to_csv(os.path.join(OUT_DIR, "Q1_CovariateShift_and_Reconstruction.csv"), index=False)
X_adv = np.vstack([np.column_stack(X60_list), np.column_stack(Xpx_list)])
y_adv = np.array([1]*60 + [0]*len(Xpx_list[0]))
m_fin = np.all(np.isfinite(X_adv), axis=1)
X_adv, y_adv = X_adv[m_fin], y_adv[m_fin]
oof_adv = np.zeros(len(y_adv))
for tr, va in KFold(n_splits=5, shuffle=True, random_state=42).split(X_adv):
    oof_adv[va] = np.clip(HistGradientBoostingRegressor(max_iter=60, max_depth=3, random_state=42).fit(X_adv[tr], y_adv[tr]).predict(X_adv[va]), 0, 1)
adv_auc = auc_np(y_adv, oof_adv)
print(f"  Adversarial AUC = {adv_auc:.3f}; Reconstruction r = {[r['Recon_r'] for r in recon_rows]}")
with open(os.path.join(OUT_DIR, "Q1_Adversarial_AUC.txt"), "w") as f: f.write(f"{adv_auc:.4f}\n")

# 3. 5-Block Spatial CV: Fixed a priori vs Nested Profile-Grouped Tuning + Nested Tau
print("2. 5-Block Spatial CV (Fixed vs Nested Tuned + Nested tau)...", flush=True)
cat_cols = ["Crop", "Cultivar_Name", "Management", "Scenario"]
cont_16 = [
    "elevation_m", "Annual_Rain_mm", "Onset_Rain_MAM_mm", "GS_Rain_MJJAS_mm",
    "GS_Tmax_Mean_C", "GS_Tmin_Mean_C", "GS_Tmean_C", "GS_Hot_Days_GT32C",
    "GS_Extreme_Heat_Days_GT35C", "GS_Mean_VPD_kPa", "GS_Radn_Mean_MJ",
    "Soil_Mean_BD", "Soil_Mean_OC_pct", "Soil_Mean_pH", "Soil_Mean_Clay_pct", "Soil_Mean_Sand_pct"
]
feat_cols = cat_cols + cont_16
enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
X_df = df[feat_cols].copy()
X_df[cat_cols] = enc.fit_transform(X_df[cat_cols].astype(str))
X_all = X_df.values.astype(float)
y_all = df["Yield_kgha"].values.astype(float)
f_all = df["Emp_Fail_Freq_30yr"].values.astype(float)
yb_all = (y_all < 2500.0).astype(int)
pids_all = df["Profile_ID"].values

coords60 = prof_df[["lon", "lat"]].values
blk_ids60 = KMeans(n_clusters=5, random_state=42, n_init=20).fit_predict(coords60)
pid_to_blk = dict(zip(prof_df["Profile_ID"].values, blk_ids60))
blk_all = np.array([pid_to_blk[p] for p in pids_all])

blk_py_fix = {m: np.zeros(len(y_all)) for m in ["HGB","RF","ET","MLP","Ens4"]}
blk_pf_fix = {m: np.zeros(len(y_all)) for m in ["HGB","RF","ET","MLP","Ens4"]}
blk_py_tun = {m: np.zeros(len(y_all)) for m in ["HGB","RF","ET","MLP","Ens4"]}
blk_pf_tun = {m: np.zeros(len(y_all)) for m in ["HGB","RF","ET","MLP","Ens4"]}
nested_taus = []

for b in range(5):
    tr = blk_all != b; va = blk_all == b
    # Fixed a priori
    m_hy = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_all[tr], y_all[tr])
    m_hf = HistGradientBoostingRegressor(max_iter=150, max_bins=64, learning_rate=0.05, max_leaf_nodes=23, min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_all[tr], f_all[tr])
    m_ry = RandomForestRegressor(n_estimators=80, max_depth=16, min_samples_leaf=4, max_features=0.7, n_jobs=4, random_state=42).fit(X_all[tr], y_all[tr])
    m_rf = RandomForestRegressor(n_estimators=80, max_depth=16, min_samples_leaf=4, max_features=0.7, n_jobs=4, random_state=42).fit(X_all[tr], f_all[tr])
    m_ey = ExtraTreesRegressor(n_estimators=80, max_depth=18, min_samples_leaf=3, max_features=0.75, n_jobs=4, random_state=42).fit(X_all[tr], y_all[tr])
    m_ef = ExtraTreesRegressor(n_estimators=80, max_depth=18, min_samples_leaf=3, max_features=0.75, n_jobs=4, random_state=42).fit(X_all[tr], f_all[tr])
    m_my = make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(96,48), alpha=0.05, learning_rate_init=0.005, max_iter=140, early_stopping=True, n_iter_no_change=10, random_state=42)).fit(X_all[tr], y_all[tr])
    m_mf = make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(96,48), alpha=0.05, learning_rate_init=0.005, max_iter=140, early_stopping=True, n_iter_no_change=10, random_state=42)).fit(X_all[tr], f_all[tr])
    for m, my, mf in [("HGB",m_hy,m_hf),("RF",m_ry,m_rf),("ET",m_ey,m_ef),("MLP",m_my,m_mf)]:
        blk_py_fix[m][va] = my.predict(X_all[va]); blk_pf_fix[m][va] = np.clip(mf.predict(X_all[va]),0,1)
    blk_py_fix["Ens4"][va] = 0.25*(blk_py_fix["HGB"][va]+blk_py_fix["RF"][va]+blk_py_fix["ET"][va]+blk_py_fix["MLP"][va])
    blk_pf_fix["Ens4"][va] = 0.25*(blk_pf_fix["HGB"][va]+blk_pf_fix["RF"][va]+blk_pf_fix["ET"][va]+blk_pf_fix["MLP"][va])

    # Nested 5-fold profile-grouped tuning for HGB
    gkf = GroupKFold(n_splits=5)
    best_cfg = (0.05, 23); best_err = 1e18
    for lr, ml in [(0.04, 15), (0.05, 23), (0.08, 31)]:
        err = 0.0
        for itr, iva in gkf.split(X_all[tr], y_all[tr], pids_all[tr]):
            pr = HistGradientBoostingRegressor(max_iter=150, learning_rate=lr, max_leaf_nodes=ml, min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_all[tr][itr], y_all[tr][itr]).predict(X_all[tr][iva])
            err += mean_squared_error(y_all[tr][iva], pr)
        if err < best_err: best_err = err; best_cfg = (lr, ml)
    mt_hy = HistGradientBoostingRegressor(max_iter=150, learning_rate=best_cfg[0], max_leaf_nodes=best_cfg[1], min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_all[tr], y_all[tr])
    mt_hf = HistGradientBoostingRegressor(max_iter=150, learning_rate=best_cfg[0], max_leaf_nodes=best_cfg[1], min_samples_leaf=15, categorical_features=[0,1,2,3], random_state=42).fit(X_all[tr], f_all[tr])
    blk_py_tun["HGB"][va] = mt_hy.predict(X_all[va]); blk_pf_tun["HGB"][va] = np.clip(mt_hf.predict(X_all[va]),0,1)
    for m in ["RF","ET","MLP"]:
        blk_py_tun[m][va] = blk_py_fix[m][va]; blk_pf_tun[m][va] = blk_pf_fix[m][va]
    blk_py_tun["Ens4"][va] = 0.25*(blk_py_tun["HGB"][va]+blk_py_tun["RF"][va]+blk_py_tun["ET"][va]+blk_py_tun["MLP"][va])
    blk_pf_tun["Ens4"][va] = 0.25*(blk_pf_tun["HGB"][va]+blk_pf_tun["RF"][va]+blk_pf_tun["ET"][va]+blk_pf_tun["MLP"][va])

    # Nested tau selection
    best_t, best_f1 = 0.30, -1.0
    for tc in np.linspace(0.20, 0.45, 26):
        fc = f1_score(yb_all[tr], (f_all[tr] >= tc).astype(int), zero_division=0)
        if fc > best_f1: best_f1, best_t = fc, tc
    nested_taus.append(round(float(best_t), 2))

print("  Nested CV tau per block:", nested_taus, "mean =", round(float(np.mean(nested_taus)), 3))
blk_rows = []
for tag, pyd, pfd in [("Fixed_a_priori", blk_py_fix, blk_pf_fix), ("Nested_Tuned", blk_py_tun, blk_pf_tun)]:
    for m in ["HGB","RF","ET","MLP","Ens4"]:
        blk_rows.append(dict(Setting=tag, Model=m,
                             BlockCV_R2=round(r2_score(y_all, pyd[m]),3),
                             BlockCV_RMSE=round(np.sqrt(mean_squared_error(y_all, pyd[m])),1),
                             BlockCV_ROC=round(auc_np(yb_all, pfd[m]),3),
                             BlockCV_PR=round(ap_np(yb_all, pfd[m]),3)))
pd.DataFrame(blk_rows).to_csv(os.path.join(OUT_DIR, "Q1_SpatialBlockCV_Fixed_vs_NestedTuned.csv"), index=False)

# 4. Fast Paired 2,000-resample cluster bootstrap CIs on model DIFFERENCES
print("3. Paired 2,000-resample cluster bootstrap CIs on model differences...", flush=True)
rng = np.random.default_rng(42)
p_unique = sorted(df["Profile_ID"].unique())
p_idx_map = {p: np.where(lopo_all["Profile_ID"].values == p)[0] for p in p_unique}
y_l = lopo_all["Yield_kgha"].values
yb_l = (y_l < 2500.0).astype(int)
diff_rows = []
for m1, m2 in [("HGB","RF"), ("HGB","ET"), ("HGB","MLP"), ("Ens4","HGB")]:
    p1y, p2y = lopo_all[f"PredY_{m1}"].values, lopo_all[f"PredY_{m2}"].values
    p1f, p2f = lopo_all[f"PredF_{m1}"].values, lopo_all[f"PredF_{m2}"].values
    d_r2, d_rmse, d_roc = [], [], []
    for _ in range(2000):
        samp = rng.choice(p_unique, size=60, replace=True)
        idx = np.concatenate([p_idx_map[p] for p in samp])
        yt = y_l[idx]; ybt = yb_l[idx]
        ss_tot = np.sum((yt - yt.mean())**2)
        r2_1 = 1.0 - np.sum((yt - p1y[idx])**2)/ss_tot
        r2_2 = 1.0 - np.sum((yt - p2y[idx])**2)/ss_tot
        rm_1 = np.sqrt(np.mean((yt - p1y[idx])**2))
        rm_2 = np.sqrt(np.mean((yt - p2y[idx])**2))
        d_r2.append(r2_1 - r2_2); d_rmse.append(rm_1 - rm_2)
        d_roc.append(auc_np(ybt, p1f[idx]) - auc_np(ybt, p2f[idx]))
    for mn, arr in [("R2", d_r2), ("RMSE", d_rmse), ("ROC_AUC", d_roc)]:
        pt = float(np.mean(arr)); lo, hi = np.percentile(arr, [2.5, 97.5])
        diff_rows.append(dict(Contrast=f"{m1} - {m2}", Metric=mn, Mean_Diff=round(pt,4),
                              CI95=f"[{lo:+.4f}, {hi:+.4f}]", Excludes_Zero=bool(lo > 0 or hi < 0)))
pd.DataFrame(diff_rows).to_csv(os.path.join(OUT_DIR, "Q1_Paired_Model_Diff_Bootstrap95CI.csv"), index=False)

# 5. Empirical variogram
p60 = pd.read_csv(os.path.join(OUT_DIR, "Q1_Round2_PerProfile_60Site_SpatialError.csv"))
p60_y = lopo_all.groupby("Profile_ID")["Yield_kgha"].mean().reindex(p60["Profile_ID"]).values
lat_r = np.deg2rad(p60["lat"].values); lon_r = np.deg2rad(p60["lon"].values)
dlat = lat_r[:,None] - lat_r[None,:]; dlon = lon_r[:,None] - lon_r[None,:]
a = np.sin(dlat/2)**2 + np.cos(lat_r[:,None])*np.cos(lat_r[None,:])*np.sin(dlon/2)**2
dist_km = 2 * 6371.0 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
iu = np.triu_indices(60, k=1); d_vec = dist_km[iu]
var_rows = []
for lo_k, hi_k in [(0,50),(50,100),(100,150),(150,200),(200,250),(250,350)]:
    m = (d_vec >= lo_k) & (d_vec < hi_k)
    if m.sum() == 0: continue
    var_rows.append(dict(Dist_Bin_km=f"{lo_k}-{hi_k}", n_pairs=int(m.sum()),
                         Semivar_RawYield=round(0.5*np.mean((p60_y[iu[0][m]]-p60_y[iu[1][m]])**2),0),
                         Semivar_HGB_Resid=round(0.5*np.mean((p60["Bias_HGB"].values[iu[0][m]]-p60["Bias_HGB"].values[iu[1][m]])**2),0),
                         Semivar_Ens4_Resid=round(0.5*np.mean((p60["Bias_Ens4"].values[iu[0][m]]-p60["Bias_Ens4"].values[iu[1][m]])**2),0)))
pd.DataFrame(var_rows).to_csv(os.path.join(OUT_DIR, "Q1_Empirical_Variogram_60Sites.csv"), index=False)

# 6. Direct APSIM mechanism correlations with CIs
dm = pd.read_csv(os.path.join(OUT_DIR, "Direct_APSIM_Adapted_vs_Fixed_Mechanism.csv"))
gcol = [c for c in dm.columns if "Gain" in c or "Diff" in c][0]
mech_rows = []
for sc in ["baseline", "ssp585_end"]:
    for cr in ["Maize", "Sorghum"]:
        sub = dm[(dm.Scenario==sc)&(dm.Crop==cr)]
        rp, pp = stats.pearsonr(sub["Onset_Rain_MAM_mm"], sub[gcol])
        rs, ps = stats.spearmanr(sub["Onset_Rain_MAM_mm"], sub[gcol])
        mech_rows.append(dict(Crop=cr, Scenario=sc, Pearson_r=round(float(rp),3), p_pearson=round(float(pp),4),
                              Spearman_rho=round(float(rs),3), p_spearman=round(float(ps),4)))
pd.DataFrame(mech_rows).to_csv(os.path.join(OUT_DIR, "Q1_Direct_APSIM_Mechanism_Corrs.csv"), index=False)

# 7. Threshold sensitivity in HECTARES (2,000/2,500/3,000 kg/ha x tau 0.20/0.30/0.40) from 250m/500m AOA predictions?
# Use profile-level annual harvest probabilities weighted by MapSPAM 2020 inside-AOA zone areas (consistent with Table 9/10)
# Wait: we have MapSPAM2020_Zonal_Summary_4320_AOA_AllCultivars.csv exact AOA areas!
t9 = pd.read_csv(os.path.join(OUT_DIR, "MapSPAM2020_Zonal_Summary_4320_AOA_AllCultivars.csv"))
t9_sub = t9[(t9["Domain"]=="Inside AOA") & (t9["Cultivar"].isin(["Dekalb_XL82","early"])) & (~t9["Zone"].str.contains("Lowland:"))].copy()
print("\n=== INSIDE-AOA CROPLAND AREA (HA) & FLAG SHARES (TABLE 9) ===")
print(t9_sub[["Crop","Zone","AOA_Area_ha","CropWt_RiskArea_ge30_Base_pct","CropWt_RiskArea_ge30_SSP585_pct"]].to_string(index=False))

print(f"\nDONE in {time.time()-t0:.1f}s!")
