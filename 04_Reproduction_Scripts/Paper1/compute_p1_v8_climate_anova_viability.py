# -*- coding: utf-8 -*-
"""
Paper 1 v8 Pure-Python Primary-Forcing, Observational & Statistical Diagnostics:
  1. Observed CHIRTS (1985-2014) Tmax >32 C and >35 C exceedance check at all 60 profiles vs 6-GCM Hist & Raw NEX.
  2. Per-GCM x Per-Zone (36 rows) Pre-EQM (raw NEX-GDDP) vs Post-EQM (primary .met) signal comparison table.
  3. Primary 6-GCM Exact-df Nested Variance Decomposition (including GCM [5 df], Zone [2 df], Profile(Zone) [57 df],
     Management [1 df], Scenario, and interactions) for Absolute Yield (N=2,160/crop) and Delta-Y (N=1,440/crop).
  4. Primary 6-GCM Risk Table (Table 12 upgrade: Seasonal failure <=500 kg/ha AND Within-profile CV% across all
     zones, sub-strata, periods, and crops on primary 6-GCM forcing).
  5. Primary 6-GCM Lowland Sub-Strata Table (Table 15 upgrade: All 20 vs 15 Upper-Lowland vs 5 Rift-Floor).
  6. Symmetric Highland Viability Cutoff Sensitivity (2,200 m, 2,400 m, 2,600 m) for BOTH Maize 30N and Sorghum 30N.
  7. Primary 6-GCM Lead TAMASA Validation Table (Table 14 upgrade) + 30-year single-year weather spread bounds.
"""
import os
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import netCDF4 as nc

OUT_DIR = "P1_Diagnostics_v8"
os.makedirs(OUT_DIR, exist_ok=True)

GCMS = ["ACCESS-CM2", "CMCC-ESM2", "EC-Earth3", "MPI-ESM1-2-HR", "MRI-ESM2-0", "UKESM1-0-LL"]
base_ens = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
meta60 = base_ens[["Profile_ID", "lat", "lon", "elevation_m"]].drop_duplicates().sort_values("Profile_ID").reset_index(drop=True)
meta60["Zone"] = np.where(meta60.elevation_m < 1200, "Lowland", np.where(meta60.elevation_m < 1850, "Midland", "Highland"))
ZMAP = dict(zip(meta60.Profile_ID, meta60.Zone))

met_df = pd.read_csv(r"P1_Diagnostics_v7\P1_v7_Primary1440Met_Audit.csv")
h6     = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2   = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
f350   = pd.read_csv(r"P1_T5_Sorghum30N_v3\P1_T5_6GCM_Full30Yr_4320runs_v3.csv")
f350   = f350[f350.Crop_N.isin(["Maize_30N", "Sorghum_30N"])].copy()

# =========================================================================
# 1. OBSERVED CHIRTS (1985-2014) TMAX >32 C AND >35 C EXCEEDANCE CHECK AT ALL 60 PROFILES
# =========================================================================
print("=== 1. OBSERVED CHIRTS v1.0 (1985-2014) TMAX >32 C & >35 C EXCEEDANCE AT 60 PROFILES ===", flush=True)
ds_ct = nc.Dataset("CHIRTS_OmoGibe_1985_2014.nc")
lats_ct = ds_ct.variables["lat"][:]
lons_ct = ds_ct.variables["lon"][:]
tx_arr  = ds_ct.variables["tasmax"][:]  # (10950, 100, 64) = 30 x 365
ct_rows = []
doys_365 = np.tile(np.arange(1, 366), 30)
m_mjjas   = (doys_365 >= 121) & (doys_365 <= 273)
m_mamjjas = (doys_365 >= 60)  & (doys_365 <= 273)
for _, r in meta60.iterrows():
    ilat = int(np.argmin(np.abs(lats_ct - r.lat)))
    ilon = int(np.argmin(np.abs(lons_ct - r.lon)))
    ts = np.asarray(tx_arr[:, ilat, ilon], dtype=float)
    valid = np.isfinite(ts) & (ts > -40) & (ts < 70)
    n_yrs = np.sum(valid) / 365.0
    ct_rows.append(dict(
        Profile_ID=r.Profile_ID, Zone=r.Zone,
        CHIRTS_Tmax_Ann_C=float(np.mean(ts[valid])),
        CHIRTS_Ann_GT32_yr=float(np.sum(ts[valid] > 32.0) / n_yrs),
        CHIRTS_Ann_GT35_yr=float(np.sum(ts[valid] > 35.0) / n_yrs),
        CHIRTS_MAMJJAS_GT32_d=float(np.sum(ts[valid & m_mamjjas] > 32.0) / n_yrs),
        CHIRTS_MAMJJAS_GT35_d=float(np.sum(ts[valid & m_mamjjas] > 35.0) / n_yrs),
        CHIRTS_MJJAS_GT32_d=float(np.sum(ts[valid & m_mjjas] > 32.0) / n_yrs),
        CHIRTS_MJJAS_GT35_d=float(np.sum(ts[valid & m_mjjas] > 35.0) / n_yrs),
    ))
ds_ct.close()
ct_df = pd.DataFrame(ct_rows)
ct_df.to_csv(os.path.join(OUT_DIR, "P1_v8_CHIRTS_HeatExceedance_60Profiles.csv"), index=False)
for zn in ["Lowland", "Midland", "Highland", "Basin"]:
    sc = ct_df if zn=="Basin" else ct_df[ct_df.Zone==zn]
    sm = met_df[met_df.Period=="hist"] if zn=="Basin" else met_df[(met_df.Period=="hist")&(met_df.Zone==zn)]
    print(f"  {zn:8s}: CHIRTS Ann >35C = {sc.CHIRTS_Ann_GT35_yr.mean():.2f} d/yr (>32C = {sc.CHIRTS_Ann_GT32_yr.mean():.2f}), "
          f"MAMJJAS >35C = {sc.CHIRTS_MAMJJAS_GT35_d.mean():.2f} d | "
          f"6-GCM Hist Ann >35C = {sm.Ann_GT35_yr.mean():.2f} d/yr (>32C = {sm.Ann_GT32_yr.mean():.2f}), "
          f"MAMJJAS >35C = {sm.MAMJJAS_GT35_d.mean():.2f} d")

# =========================================================================
# 2. PER-GCM x PER-ZONE (36 ROWS) PRE-EQM (RAW NEX-GDDP) VS POST-EQM (.MET) COMPARISON
# =========================================================================
print("\n=== 2. PER-GCM x PER-ZONE PRE-EQM VS POST-EQM SIGNAL TABLE ===", flush=True)
raw_cs = pd.read_csv(r"OmoGibe_Manuscript_Repo\01_data\inputs\climate_signals\climate_signals_all.csv")
print("climate_signals_all sources & scenarios:", raw_cs["source"].unique(), raw_cs["scenario"].unique())
# Compute pre-EQM (raw NEX-GDDP) per GCM x Zone changes
raw_cs["Zone"] = raw_cs["profile"].map(ZMAP)
raw_gcm = raw_cs[raw_cs["gcm"].isin(GCMS)].copy()
# Check if multiple sources exist
for src_v in raw_gcm["source"].unique():
    print("  source:", src_v, "scenarios:", raw_gcm[raw_gcm.source==src_v]["scenario"].unique())
# Pick raw source (pre-EQM, where Lowland hist hot_days_gt35 ~ 49)
for src_v in raw_gcm["source"].unique():
    sub_test = raw_gcm[(raw_gcm.source==src_v)&(raw_gcm.Zone=="Lowland")]
    print("  Lowland hot_days_gt35 by scenario for", src_v, ":", sub_test.groupby("scenario")["hot_days_gt35_per_yr"].mean().round(1).to_dict())

raw_src = [s for s in raw_gcm["source"].unique() if raw_gcm[(raw_gcm.source==s)&(raw_gcm.Zone=="Lowland")]["hot_days_gt35_per_yr"].mean() > 35]
raw_use = raw_gcm[raw_gcm.source == raw_src[0]] if raw_src else raw_gcm
eqm_rows = []
for sc_met, sc_raw_candidates in [("ssp245_end", ["ssp245_end", "ssp245", "SSP2-4.5"]), ("ssp585_end", ["ssp585_end", "ssp585", "SSP5-8.5"])]:
    sc_r = [c for c in sc_raw_candidates if c in raw_use["scenario"].unique()][0]
    h_r  = [c for c in ["historical", "hist", "baseline"] if c in raw_use["scenario"].unique()][0]
    for zn in ["Lowland", "Midland", "Highland"]:
        for gcm in GCMS:
            rh = raw_use[(raw_use.scenario==h_r)&(raw_use.Zone==zn)&(raw_use.gcm==gcm)]
            rf = raw_use[(raw_use.scenario==sc_r)&(raw_use.Zone==zn)&(raw_use.gcm==gcm)]
            mh = met_df[(met_df.Period=="hist")&(met_df.Zone==zn)&(met_df.GCM==gcm)]
            mf = met_df[(met_df.Period==sc_met)&(met_df.Zone==zn)&(met_df.GCM==gcm)]
            pre_dt = float(rf.tmean_C.mean() - rh.tmean_C.mean())
            pst_dt = float(((mf.MJJAS_Tmax_C.mean()+mf.MJJAS_Tmin_C.mean())/2.0) - ((mh.MJJAS_Tmax_C.mean()+mh.MJJAS_Tmin_C.mean())/2.0))
            # Also full-year Tmean from met_df? Approximate or report MJJAS vs raw annual
            pre_dpr = float(100.0 * (rf.rain_mm_per_yr.mean() - rh.rain_mm_per_yr.mean()) / rh.rain_mm_per_yr.mean())
            pst_dpr = float(100.0 * (mf.Ann_Rain_mm.mean() - mh.Ann_Rain_mm.mean()) / mh.Ann_Rain_mm.mean())
            pre_h35 = f"{rh.hot_days_gt35_per_yr.mean():.1f}->{rf.hot_days_gt35_per_yr.mean():.1f} ({rf.hot_days_gt35_per_yr.mean()-rh.hot_days_gt35_per_yr.mean():+.1f})"
            pst_h35 = f"{mh.Ann_GT35_yr.mean():.1f}->{mf.Ann_GT35_yr.mean():.1f} ({mf.Ann_GT35_yr.mean()-mh.Ann_GT35_yr.mean():+.1f})"
            eqm_rows.append(dict(
                Scenario=sc_met, Zone=zn, GCM=gcm,
                PreEQM_dT_C=round(pre_dt, 2), PostEQM_dT_MJJAS_C=round(pst_dt, 2), Diff_dT_C=round(pst_dt - pre_dt, 2),
                PreEQM_dRain_pct=round(pre_dpr, 1), PostEQM_dRain_pct=round(pst_dpr, 1), Diff_dRain_pp=round(pst_dpr - pre_dpr, 1),
                PreEQM_GT35_yr=pre_h35, PostEQM_GT35_yr=pst_h35,
            ))
eqm_df = pd.DataFrame(eqm_rows)
eqm_df.to_csv(os.path.join(OUT_DIR, "P1_v8_PerGCM_Pre_vs_Post_EQM_36rows.csv"), index=False)
print("Max |Post - Pre| dRain_pp across all 36 GCM x Zone cells:", eqm_df.Diff_dRain_pp.abs().max(),
      "| Mean |Diff_dRain_pp|:", round(eqm_df.Diff_dRain_pp.abs().mean(), 2))
print(eqm_df.head(12).to_string(index=False))

# =========================================================================
# 3. PRIMARY 6-GCM EXACT-DF NESTED VARIANCE DECOMPOSITION (TABLE 16 & FIG 12 UPGRADE!)
# =========================================================================
print("\n=== 3. PRIMARY 6-GCM EXACT-DF NESTED VARIANCE DECOMPOSITION (WITH GCM 5 DF!) ===", flush=True)
# Balanced factorial: 60 profiles (3 Zones x 20 Profiles) x 6 GCMs x 2 Managements x 3 Periods (hist 369, ssp245 575, ssp585 936) = 2,160 runs/crop!
# And Delta_Y: 60 profiles x 6 GCMs x 2 Managements x 2 Scenarios (ssp245, ssp585) = 1,440 deltas/crop!
h369 = h6[h6.CO2_ppm==369][["GCM","Profile_ID","Zone","Crop_N","Management","Hist_Yield"]].copy()
h369["Scenario"] = "hist_369"; h369 = h369.rename(columns={"Hist_Yield":"Yield"})
fc_a = fco2[["GCM","Profile_ID","Zone","Crop_N","Management","Scenario","Mean_Yield"]].rename(columns={"Mean_Yield":"Yield"})
abs_all = pd.concat([h369, fc_a], ignore_index=True)

dy_all = fco2.merge(h6[h6.CO2_ppm==369][["GCM","Profile_ID","Crop_N","Management","Hist_Yield"]],
                    on=["GCM","Profile_ID","Crop_N","Management"])
dy_all["DeltaY"] = dy_all["Mean_Yield"] - dy_all["Hist_Yield"]

def balanced_nested_ss(df_in, val_col):
    """Exact balanced nested factorial ANOVA SS where Profile is nested within Zone!"""
    gm = df_in[val_col].mean()
    N  = len(df_in)
    tss = float(np.sum((df_in[val_col] - gm) ** 2))
    # Main & nested means
    def ss_effect(cols):
        g = df_in.groupby(cols)[val_col].agg(["mean", "count"])
        return float(np.sum(g["count"] * (g["mean"] - gm) ** 2))

    ss_Z   = ss_effect(["Zone"])
    ss_PZ  = ss_effect(["Zone", "Profile_ID"]) - ss_Z  # Profile nested within Zone (57 df)
    ss_G   = ss_effect(["GCM"])
    ss_M   = ss_effect(["Management"])
    ss_S   = ss_effect(["Scenario"])

    ss_ZM  = ss_effect(["Zone", "Management"]) - ss_Z - ss_M
    ss_ZG  = ss_effect(["Zone", "GCM"]) - ss_Z - ss_G
    ss_ZS  = ss_effect(["Zone", "Scenario"]) - ss_Z - ss_S
    ss_MG  = ss_effect(["Management", "GCM"]) - ss_M - ss_G
    ss_MS  = ss_effect(["Management", "Scenario"]) - ss_M - ss_S
    ss_GS  = ss_effect(["GCM", "Scenario"]) - ss_G - ss_S

    explained = ss_Z + ss_PZ + ss_G + ss_M + ss_S + ss_ZM + ss_ZG + ss_ZS + ss_MG + ss_MS + ss_GS
    ss_res = max(tss - explained, 0.0)
    nS = df_in["Scenario"].nunique()
    dfs = {
        "Zone (elevation band)": 2,
        "Profile within Zone": 57,
        "GCM (climate model)": 5,
        "Management (sowing)": 1,
        "Climate horizon / SSP": nS - 1,
        "Zone × GCM": 2 * 5,
        "Zone × Management": 2 * 1,
        "Zone × Climate": 2 * (nS - 1),
        "GCM × Climate": 5 * (nS - 1),
        "Management × GCM": 1 * 5,
        "Management × Climate": 1 * (nS - 1),
    }
    dfs["Residual (higher-order profile × GCM × mgmt)"] = (N - 1) - sum(dfs.values())
    vals = {
        "Zone (elevation band)": ss_Z,
        "Profile within Zone": ss_PZ,
        "GCM (climate model)": ss_G,
        "Management (sowing)": ss_M,
        "Climate horizon / SSP": ss_S,
        "Zone × GCM": ss_ZG,
        "Zone × Management": ss_ZM,
        "Zone × Climate": ss_ZS,
        "GCM × Climate": ss_GS,
        "Management × GCM": ss_MG,
        "Management × Climate": ss_MS,
        "Residual (higher-order profile × GCM × mgmt)": ss_res,
    }
    return [(k, dfs[k], 100.0 * vals[k] / tss) for k in vals]

anova_rows = []
for cn, clbl in [("Maize_30N", "Maize"), ("Sorghum_30N", "Sorghum")]:
    res_abs = balanced_nested_ss(abs_all[abs_all.Crop_N==cn], "Yield")
    res_dy  = balanced_nested_ss(dy_all[dy_all.Crop_N==cn], "DeltaY")
    for (src, dfa, pa), (_, dfd, pd_) in zip(res_abs, res_dy):
        anova_rows.append(dict(Crop=clbl, Source=src, df_Abs=dfa, df_DeltaY=dfd,
                               Abs_Share_pct=round(pa, 1), DeltaY_Share_pct=round(pd_, 1)))
anova_df = pd.DataFrame(anova_rows)
anova_df.to_csv(os.path.join(OUT_DIR, "P1_v8_Primary6GCM_VarianceDecomp_Table16.csv"), index=False)
print(anova_df.to_string(index=False))

# =========================================================================
# 4. PRIMARY 6-GCM RISK TABLE (TABLE 12 UPGRADE: FAILURE <=500% AND INTERANNUAL CV%)
# =========================================================================
print("\n=== 4. PRIMARY 6-GCM RISK TABLE (FAILURE <=500% & WITHIN-PROFILE CV%) ===", flush=True)
h6["CV_pct"]   = np.where(h6.Hist_Yield > 0, 100.0 * h6.Hist_SD / h6.Hist_Yield, np.nan)
fco2["CV_pct"] = np.where(fco2.Mean_Yield > 0, 100.0 * fco2.SD_Yield / fco2.Mean_Yield, np.nan)
f350["CV_pct"] = np.where(f350.Mean_Yield > 0, 100.0 * f350.SD_Yield / f350.Mean_Yield, np.nan)

def risk_slice(d, zn):
    if zn == "UpperLowland_15": return d[d.Profile_ID.isin([f"P{i}" for i in range(105, 120)])]
    if zn == "RiftFloor_5":     return d[d.Profile_ID.isin([f"P{i}" for i in range(100, 105)])]
    if zn == "Basin":           return d
    return d[d.Zone == zn]

risk_rows = []
for cn in ["Maize_30N", "Sorghum_30N"]:
    for zn in ["Lowland", "UpperLowland_15", "RiftFloor_5", "Midland", "Highland", "Basin"]:
        for mg in ["adapted", "fixed"]:
            hb = risk_slice(h6[(h6.CO2_ppm==369)&(h6.Crop_N==cn)&(h6.Management==mg)], zn)
            f2 = risk_slice(fco2[(fco2.Scenario=="ssp245_end")&(fco2.Crop_N==cn)&(fco2.Management==mg)], zn)
            f5 = risk_slice(fco2[(fco2.Scenario=="ssp585_end")&(fco2.Crop_N==cn)&(fco2.Management==mg)], zn)
            f5_350 = risk_slice(f350[(f350.Scenario=="ssp585_end")&(f350.Crop_N==cn)&(f350.Management==mg)], zn)
            risk_rows.append(dict(
                Crop_N=cn, Stratum=zn, Management=mg,
                Hist_CV=round(hb.CV_pct.mean(), 1), Hist_Fail=round(hb.Hist_Fail500_pct.mean(), 1),
                SSP245_CO2_CV=round(f2.CV_pct.mean(), 1), SSP245_CO2_Fail=round(f2.Fail500_pct.mean(), 1),
                SSP585_CO2_CV=round(f5.CV_pct.mean(), 1), SSP585_CO2_Fail=round(f5.Fail500_pct.mean(), 1),
                SSP585_350_CV=round(f5_350.CV_pct.mean(), 1), SSP585_350_Fail=round(f5_350.Fail500_pct.mean(), 1),
            ))
risk_df = pd.DataFrame(risk_rows)
risk_df.to_csv(os.path.join(OUT_DIR, "P1_v8_Primary6GCM_Risk_CV_and_Failure_Table12.csv"), index=False)
print(risk_df.to_string(index=False))

# =========================================================================
# 5. SYMMETRIC ELEVATION VIABILITY CUTOFF SENSITIVITY (2,200 / 2,400 / 2,600 m) FOR BOTH CROPS
# =========================================================================
print("\n=== 5. SYMMETRIC HIGHLAND CUTOFF SENSITIVITY (2,200 / 2,400 / 2,600 m) FOR MAIZE & SORGHUM ===", flush=True)
mco2_full = fco2.merge(h6[h6.CO2_ppm==369][["GCM","Profile_ID","Crop_N","Management","Hist_Yield"]],
                       on=["GCM","Profile_ID","Crop_N","Management"]).merge(meta60[["Profile_ID","elevation_m"]], on="Profile_ID")
cut_rows = []
for cut_m in [2200, 2400, 2600]:
    for side, cond in [(f"<= {cut_m} m", lambda d, c=cut_m: (d.Zone=="Highland")&(d.elevation_m <= c)),
                       (f"> {cut_m} m",  lambda d, c=cut_m: (d.Zone=="Highland")&(d.elevation_m > c))]:
        for sc in ["ssp245_end", "ssp585_end"]:
            sub = mco2_full[(mco2_full.Scenario==sc)&(mco2_full.Management=="adapted")&cond(mco2_full)]
            n_p = sub.Profile_ID.nunique()
            emin, emax = sub.elevation_m.min(), sub.elevation_m.max()
            for cn in ["Maize_30N", "Sorghum_30N"]:
                scn = sub[sub.Crop_N==cn]
                g_roms = [100.0*(gg.Mean_Yield.mean()-gg.Hist_Yield.mean())/gg.Hist_Yield.mean() for _, gg in scn.groupby("GCM")]
                cut_rows.append(dict(
                    Cutoff_m=cut_m, Band=f"{side} ({emin:.0f}-{emax:.0f}m)", n_profiles=n_p, Scenario=sc, Crop_N=cn,
                    Hist_kgha=round(scn.Hist_Yield.mean(), 0), Fut_kgha=round(scn.Mean_Yield.mean(), 0),
                    GCM_Mean_pct=round(float(np.mean(g_roms)), 1),
                    GCM_Range=f"[{np.min(g_roms):+.1f}, {np.max(g_roms):+.1f}]",
                    Pos_GCMs=f"{sum(v>0 for v in g_roms)}/6",
                ))
cut_df = pd.DataFrame(cut_rows)
cut_df.to_csv(os.path.join(OUT_DIR, "P1_v8_Highland_Cutoff_Sensitivity_2200_2400_2600.csv"), index=False)
print(cut_df.to_string(index=False))

# =========================================================================
# 6. OBSERVED HISTORICAL 30-YEAR SINGLE-YEAR WEATHER SPREAD (1985-2014) FOR TAMASA 2016 CONTEXT
# =========================================================================
print("\n=== 6. SINGLE-YEAR WEATHER VARIABILITY BOUNDS (1985-2014, 12.5% MOISTURE) FOR TAMASA 2016 ===", flush=True)
ann_ens = pd.read_csv(
    r"ml research\APSIM_Targets\OmoGibe_V6_TrueDynamic_4320Runs_30Yr_Master_Dataset_1850m.csv",
    usecols=["Profile_ID", "Elevation_Zone", "Crop", "Cultivar_Name", "Management", "Scenario", "Year", "Yield_kgha"]
)
ann_b = ann_ens[(ann_ens.Scenario=="baseline")&(ann_ens.Crop=="Maize")&(ann_ens.Management=="adapted")].copy()
ann_b["Zone"] = ann_b["Profile_ID"].map(ZMAP)
yr_zone = ann_b.groupby(["Zone", "Cultivar_Name", "Year"])["Yield_kgha"].mean().reset_index()
yr_zone["Yield_125"] = yr_zone["Yield_kgha"] / 0.875
for zn in ["Midland", "Highland"]:
    for cv in ["Dekalb_XL82", "GH_5009", "malawi_local"]:
        s = yr_zone[(yr_zone.Zone==zn)&(yr_zone.Cultivar_Name==cv)]["Yield_125"]
        print(f"  {zn:8s} | {cv:12s}: 30-yr mean={s.mean():.1f}, annual SD={s.std():.1f}, P10-P90=[{np.percentile(s,10):.0f}, {np.percentile(s,90):.0f}], min-max=[{s.min():.0f}, {s.max():.0f}]")
