# -*- coding: utf-8 -*-
"""
Paper 1 v9: Leave-One-GCM-Out (LOGO) & Drop-Hot-Models (excluding UKESM1-0-LL & ACCESS-CM2)
GCM-level uncertainty sensitivity on ALL headline 6-GCM transient-CO2 results (60 profiles).
"""
import os
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd

os.makedirs("P1_Diagnostics_v9", exist_ok=True)
h6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
meta = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")[["Profile_ID","elevation_m"]].drop_duplicates()

m = h6[h6.CO2_ppm==369].merge(fco2[["GCM","Scenario","Profile_ID","Crop_N","Management","Mean_Yield"]],
                              on=["GCM","Profile_ID","Crop_N","Management"]).merge(meta, on="Profile_ID")

GCMS = sorted(m.GCM.unique())
subsets = [("All 6 GCMs", GCMS)]
for g in GCMS:
    subsets.append((f"Drop {g}", [x for x in GCMS if x != g]))
subsets.append(("Moderate 4 (excl. UKESM & ACCESS)", [x for x in GCMS if x not in ("UKESM1-0-LL", "ACCESS-CM2")]))

# MapSPAM weights (Maize: Low 5.0%, Mid 46.8%, High 48.2%)
W_MZ = {"Lowland": 0.050, "Midland": 0.468, "Highland": 0.482}
rows = []
for sname, glist in subsets:
    sub = m[m.GCM.isin(glist)]
    def rom(cn, sc, mg, zcond=None):
        s = sub[(sub.Crop_N==cn)&(sub.Scenario==sc)&(sub.Management==mg)]
        if zcond is not None: s = s[zcond(s)]
        gg = s.groupby("GCM")[["Hist_Yield","Mean_Yield"]].mean()
        return float((100.0*(gg.Mean_Yield - gg.Hist_Yield)/gg.Hist_Yield).mean())
    def direct_ad_vs_fx(cn, sc, zcond):
        sa = sub[(sub.Crop_N==cn)&(sub.Scenario==sc)&(sub.Management=="adapted")&zcond(sub)]
        sf = sub[(sub.Crop_N==cn)&(sub.Scenario==sc)&(sub.Management=="fixed")&zcond(sub)]
        ga = sa.groupby("GCM")[["Hist_Yield","Mean_Yield"]].mean()
        gf = sf.groupby("GCM")[["Hist_Yield","Mean_Yield"]].mean()
        dir_pct = float((100.0*(ga.Mean_Yield - gf.Mean_Yield)/gf.Mean_Yield).mean())
        dir_kg  = float((ga.Mean_Yield - gf.Mean_Yield).mean())
        did_pp  = float(((100.0*(ga.Mean_Yield-ga.Hist_Yield)/ga.Hist_Yield) - (100.0*(gf.Mean_Yield-gf.Hist_Yield)/gf.Hist_Yield)).mean())
        return dir_pct, dir_kg, did_pp
    mid_dir_p, mid_dir_kg, mid_did = direct_ad_vs_fx("Maize_30N", "ssp585_end", lambda d: d.Zone=="Midland")
    up_dir_p, _, _ = direct_ad_vs_fx("Maize_30N", "ssp585_end", lambda d: d.Profile_ID.isin([f"P{i}" for i in range(105,120)]))
    hi_dir_p, _, _ = direct_ad_vs_fx("Maize_30N", "ssp585_end", lambda d: d.Zone=="Highland")
    # SPAM weighted fixed maize SSP5-8.5
    spam_fx = sum(W_MZ[z] * rom("Maize_30N","ssp585_end","fixed", lambda d, z=z: d.Zone==z) for z in W_MZ)
    rows.append(dict(
        GCM_Subset=sname, n_GCMs=len(glist),
        Mz_Fx_SSP245_Basin=round(rom("Maize_30N","ssp245_end","fixed"), 1),
        Mz_Fx_SSP585_Basin=round(rom("Maize_30N","ssp585_end","fixed"), 1),
        Mz_Fx_SSP585_SPAM=round(spam_fx, 1),
        Mid_Mz_AdVsFx_pct=round(mid_dir_p, 1),
        Mid_Mz_AdVsFx_kgha=round(mid_dir_kg, 0),
        Mid_Mz_DiD_pp=round(mid_did, 1),
        UpLow15_Mz_AdVsFx_pct=round(up_dir_p, 1),
        High_Mz_AdVsFx_pct=round(hi_dir_p, 1),
        High_Sg_SSP245_All20=round(rom("Sorghum_30N","ssp245_end","adapted", lambda d: d.Zone=="Highland"), 1),
        High_Sg_SSP585_All20=round(rom("Sorghum_30N","ssp585_end","adapted", lambda d: d.Zone=="Highland"), 1),
        High_Sg_SSP585_le2400=round(rom("Sorghum_30N","ssp585_end","adapted", lambda d: (d.Zone=="Highland")&(d.elevation_m<=2400)), 1),
    ))
df_logo = pd.DataFrame(rows)
df_logo.to_csv(r"P1_Diagnostics_v9\P1_v9_LOGO_and_Moderate4_GCM_Sensitivity.csv", index=False)
print(df_logo.to_string(index=False))
