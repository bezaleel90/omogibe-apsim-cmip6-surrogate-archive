# -*- coding: utf-8 -*-
"""
Paper 1 v8 Targeted APSIM Diagnostic & Sensitivity Suites (on unaveraged MRI-ESM2-0 single-GCM forcing):
  A. Non-Additive Daily Closed N-Mass-Balance Re-Execution (72 runs on P108..P154, adapted & fixed):
     {Base 30N, +50% Rain 30N, Base 100N, +50% Rain 100N} logging daily LeachNO3, Drainage, AGN_kgha,
     initial/final mineral N (NO3 + NH4), and initial/final Total Soil N (30-yr net SOM mineralisation).
  B. Suite 5h — Soil Organic Nitrogen (SON) Pool Sensitivity (54 unique runs on P108..P154, adapted):
     50% reduction in profile Organic Carbon (0.50 x OC across 0-2.0 m) across {MRI Hist 369, MRI +50% Rain 369,
     MRI SSP5-8.5 + 936} for Maize 30 N and Sorghum 30 N (with daily N-balance logging).
  C. Suite 5i — Sowing-Rule Onset Threshold Sensitivity (72 unique runs on P108..P154, adapted):
     Permissive trigger (>=15 mm 7-d rain & >=20 mm ESW) and Conservative trigger (>=35 mm 7-d rain & >=45 mm ESW)
     across {MRI Hist 369, MRI SSP5-8.5 + 936} for Maize 30 N and Sorghum 30 N vs Standard (25 mm / 30 mm) & Fixed.
  D. Suite 5j — Single-GCM Warming x Rainfall Interaction N-Flux Check (36 unique runs on P108..P154, Maize 30 N):
     {MRI +4 C Warming Alone, MRI +4 C Warming + 50% Rainfall Combined} across adapted & fixed with daily N-balance!
Total new disjoint unique runs = 54 + 72 + 36 = 162 unique 30-year runs (Suite 5: 792 -> 954; Archive: 15,912 -> 16,074).
"""
import os, json, copy, time, sqlite3, subprocess, shutil
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd

t0 = time.time()
APSIM_EXE = r"C:\Program Files\APSIM2026.11.8146.0\bin\Models.exe"
OUT_DIR   = "P1_Diagnostics_v8"
WORK_DIR  = os.path.abspath("_work_p1_v8_apsim")
MET_DIR   = os.path.join(WORK_DIR, "mets")
shutil.rmtree(WORK_DIR, ignore_errors=True)
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(MET_DIR, exist_ok=True)

SUB9 = ["P108", "P112", "P116", "P125", "P130", "P134", "P142", "P150", "P154"]
ZMAP = {p: ("Lowland" if int(p[1:]) < 120 else ("Midland" if int(p[1:]) < 140 else "Highland")) for p in SUB9}

def find_node(node, name=None, tsub=None):
    res = []
    t = node.get("$type", ""); n = node.get("Name", "")
    if (name is None or n == name) and (tsub is None or tsub in t): res.append(node)
    for ch in (node.get("Children") or []): res.extend(find_node(ch, name, tsub))
    return res

MAIZE_TPL = r"OmoGibe_Manuscript_Repo\02_simulations\maize\Run_P125_baseline_adapted_cultivar2.apsimx"
jm = json.load(open(MAIZE_TPL, encoding="utf-8"))
MAIZE_FERT_NODE = copy.deepcopy(find_node(jm, name="Fertilise at sowing", tsub="Manager")[0])
BASE_CONTAINER  = json.load(open(MAIZE_TPL, encoding="utf-8"))
BASE_CONTAINER["Children"] = [c for c in BASE_CONTAINER["Children"] if "Simulation" not in str(c.get("$type", ""))]

def make_fert_node(crop, n_tot):
    half = float(n_tot) / 2.0
    node = copy.deepcopy(MAIZE_FERT_NODE)
    node["Parameters"] = [
        {"Key": "Crop", "Value": crop},
        {"Key": "BasalType", "Value": "UreaN"}, {"Key": "BasalAmount", "Value": f"{half:.1f}"},
        {"Key": "TopDressType", "Value": "UreaN"}, {"Key": "TopDressAmount", "Value": f"{half:.1f}"},
        {"Key": "TopDressDAS", "Value": "30"},
    ]
    return node

def make_perturbed_met(src_fp, dst_fp, rain_mult=1.0, dT=0.0, co2_ppm=None):
    lines = open(src_fp, "r", encoding="utf-8").readlines()
    h_idx = next(i for i, l in enumerate(lines) if l.strip().lower().startswith("year"))
    cols = lines[h_idx].strip().split()
    c_tx, c_tn, c_pr = cols.index("maxt"), cols.index("mint"), cols.index("rain")
    hdr = []
    ins_co2 = False
    for ln in lines[:h_idx + 2]:
        if ln.strip().lower().startswith("co2"):
            continue
        if ln.strip().lower().startswith("tav") and dT != 0.0:
            old_tav = float(ln.split("=")[1].split("(")[0].strip())
            hdr.append(f"tav = {old_tav + dT:.2f} (oC)\n")
        else:
            hdr.append(ln)
        if not ins_co2 and co2_ppm is not None and ln.strip().lower().startswith("tamp"):
            hdr.append(f"co2 = {co2_ppm:.1f} (ppm)\n")
            ins_co2 = True
    out = list(hdr)
    for ln in lines[h_idx + 2:]:
        pts = ln.split()
        if not pts: continue
        if dT != 0.0:
            pts[c_tx] = f"{float(pts[c_tx]) + dT:.2f}"
            pts[c_tn] = f"{float(pts[c_tn]) + dT:.2f}"
        if rain_mult != 1.0:
            pts[c_pr] = f"{float(pts[c_pr]) * rain_mult:.2f}"
        out.append(" ".join(pts) + "\n")
    open(dst_fp, "w", encoding="utf-8").writelines(out)
    return dst_fp

# Build required MRI-ESM2-0 .met files for the 9 profiles
for pid in SUB9:
    h350 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_MRI-ESM2-0_hist_co2_350.met")
    h369 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_MRI-ESM2-0_hist_co2_369.met")
    f585 = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_MRI-ESM2-0_ssp585_end.met")
    make_perturbed_met(h350, os.path.join(MET_DIR, f"{pid}_MRI_h350_base.met"), 1.0, 0.0, 350.0)
    make_perturbed_met(h350, os.path.join(MET_DIR, f"{pid}_MRI_h350_r150.met"), 1.5, 0.0, 350.0)
    make_perturbed_met(h350, os.path.join(MET_DIR, f"{pid}_MRI_h350_t4.met"),   1.0, 4.0, 350.0)
    make_perturbed_met(h350, os.path.join(MET_DIR, f"{pid}_MRI_h350_t4r150.met"), 1.5, 4.0, 350.0)
    make_perturbed_met(h369, os.path.join(MET_DIR, f"{pid}_MRI_h369_base.met"), 1.0, 0.0, 369.0)
    make_perturbed_met(h369, os.path.join(MET_DIR, f"{pid}_MRI_h369_r150.met"), 1.5, 0.0, 369.0)
    make_perturbed_met(f585, os.path.join(MET_DIR, f"{pid}_MRI_f936_ssp585.met"), 1.0, 0.0, 936.0)

def build_sim(crop, pid, mg, met_fp, y0, y1, n_tot, sn, oc_mult=1.0, min_rain=None, min_esw=None, daily_nbal=True):
    ctag = "cultivar2" if crop == "Maize" else "cultivar1"
    sc_tpl = "baseline" if y0 == 1985 else "ssp585_end"
    src_p = rf"OmoGibe_Manuscript_Repo\02_simulations\{crop.lower()}\Run_{pid}_{sc_tpl}_{mg}_{ctag}.apsimx"
    jt = json.load(open(src_p, encoding="utf-8"))
    for w in find_node(jt, tsub="Weather"): w["FileName"] = met_fp
    for cl in find_node(jt, tsub="Models.Clock"):
        cl["Start"] = cl["StartDate"] = f"{y0}-01-01T00:00:00"
        cl["End"]   = cl["EndDate"]   = f"{y1}-12-31T00:00:00"
    zone = find_node(jt, tsub="Models.Core.Zone")[0]
    zone["Children"] = [c for c in zone["Children"] if c.get("Name") != "Fertilise at sowing"]
    zone["Children"].append(make_fert_node(crop, n_tot))
    if oc_mult != 1.0:
        for org in find_node(zone, tsub="Organic"):
            if org.get("Carbon"):
                org["Carbon"] = [round(float(c) * oc_mult, 4) for c in org["Carbon"]]
    if min_rain is not None or min_esw is not None:
        for mgr in find_node(zone, tsub="Manager"):
            if "Sow" in mgr.get("Name", ""):
                for p in (mgr.get("Parameters") or []):
                    if min_rain is not None and p.get("Key") == "MinRain": p["Value"] = f"{min_rain:.1f}"
                    if min_esw  is not None and p.get("Key") == "MinESW":  p["Value"] = f"{int(min_esw)}"
    rep = find_node(jt, tsub="Models.Report")[0]
    if daily_nbal:
        rep["EventNames"] = ["[Clock].DoReport"]
        rep["VariableNames"] = [
            "[Clock].Today",
            f"[{crop}].Grain.Total.Wt * 10 as Yield",
            f"[{crop}].AboveGround.N * 10 as AGN_kgha",
            "[Soil].SoilWater.Drainage as Drainage",
            "[Soil].SoilWater.LeachNO3 as LeachNO3",
            "sum([Soil].Nutrient.NO3.kgha) as NO3_kgha",
            "sum([Soil].Nutrient.NH4.kgha) as NH4_kgha",
            "sum([Soil].Nutrient.TotalN) as TotalN_kgha",
        ]
    else:
        rep["EventNames"] = [f"[{crop}].Harvesting", "[Clock].EndOfYear"]
        rep["VariableNames"] = [
            "[Clock].Today",
            "[Clock].Today.DayOfYear as DOY",
            f"[{crop}].Grain.Total.Wt * 10 as Yield",
            f"[{crop}].AboveGround.N * 10 as AGN_kgha",
        ]
    sim = [c for c in jt["Children"] if "Simulation" in str(c.get("$type", ""))][0]
    sim["Name"] = sn
    return sim

def run_and_summarize_daily_nbal(bname, nodes, meta_list):
    jb = copy.deepcopy(BASE_CONTAINER); jb["Children"] += nodes
    bf = os.path.join(WORK_DIR, f"{bname}.apsimx")
    json.dump(jb, open(bf, "w", encoding="utf-8"))
    tb = time.time()
    r = subprocess.run([APSIM_EXE, bf], capture_output=True, text=True, timeout=1200)
    if r.returncode != 0:
        raise RuntimeError(f"{bname} failed: {(r.stderr+r.stdout)[:800]}")
    con = sqlite3.connect(bf.replace(".apsimx", ".db"))
    sims = pd.read_sql_query("SELECT ID, Name FROM _Simulations", con)
    df_r = pd.read_sql_query("SELECT * FROM Report", con)
    con.close()
    print(f"  [{bname}] {len(nodes)} daily-logged 30-yr sims done in {time.time()-tb:.1f}s", flush=True)
    df_r["SimName"] = df_r["SimulationID"].map(dict(zip(sims.ID, sims.Name)))
    df_r["Year"] = df_r["Clock.Today"].astype(str).str[:4].astype(int)
    out_rows = []
    mmap = {m[0]: m for m in meta_list}
    for sn, grp in df_r.groupby("SimName"):
        _, suite, trt, crop, n_tot, mg, pid, zn, y0, y1 = mmap[sn]
        grp = grp.sort_values("Clock.Today")
        n_yrs = float(y1 - y0 + 1)
        ann = grp.groupby("Year").agg(Yield=("Yield","max"), AGN=("AGN_kgha","max")).reindex(range(y0, y1+1)).fillna(0.0)
        init_minN = float(grp.iloc[0]["NO3_kgha"] + grp.iloc[0]["NH4_kgha"])
        fin_minN  = float(grp.iloc[-1]["NO3_kgha"] + grp.iloc[-1]["NH4_kgha"])
        init_totN = float(grp.iloc[0]["TotalN_kgha"])
        fin_totN  = float(grp.iloc[-1]["TotalN_kgha"])
        # TotalN in APSIM includes organic + mineral N; net SOM N drawdown = -(fin_totN - fin_minN - (init_totN - init_minN)) / n_yrs
        init_orgN = init_totN - init_minN
        fin_orgN  = fin_totN  - fin_minN
        net_som_min_yr = (init_orgN - fin_orgN) / n_yrs
        out_rows.append(dict(
            Suite=suite, Treatment=trt, Crop=crop, N_Rate=n_tot, Management=mg, Profile_ID=pid, Zone=zn,
            Mean_Yield_kgha=round(float(ann.Yield.mean()), 1),
            Crop_AGN_kgha_yr=round(float(ann.AGN.mean()), 1),
            Ann_Drainage_mm_yr=round(float(grp.Drainage.sum() / n_yrs), 1),
            Ann_LeachNO3_kgha_yr=round(float(grp.LeachNO3.sum() / n_yrs), 1),
            Init_MinN_kgha=round(init_minN, 1),
            Final_MinN_kgha=round(fin_minN, 1),
            Init_OrgN_kgha=round(init_orgN, 0),
            Final_OrgN_kgha=round(fin_orgN, 0),
            Net_SOM_Drawdown_kgha_yr=round(net_som_min_yr, 1),
        ))
    return pd.DataFrame(out_rows)

# -------------------------------------------------------------------------
# BUNDLE 1: 72 non-additive Rain x N daily N-balance + 36 unique Warm x Rain daily N-balance = 108 sims
# -------------------------------------------------------------------------
nodes1, meta1 = [], []
for pid in SUB9:
    for mg in ["adapted", "fixed"]:
        for trt, mfn, nrate in [
            ("MRI_Base_30N",     f"{pid}_MRI_h350_base.met",  30),
            ("MRI_Rain150_30N",  f"{pid}_MRI_h350_r150.met",  30),
            ("MRI_Base_100N",    f"{pid}_MRI_h350_base.met", 100),
            ("MRI_Rain150_100N", f"{pid}_MRI_h350_r150.met", 100),
        ]:
            sn = f"NB_{trt}_{pid}_{mg}"
            nodes1.append(build_sim("Maize", pid, mg, os.path.join(MET_DIR, mfn), 1985, 2014, nrate, sn, daily_nbal=True))
            meta1.append((sn, "NBalance_NonAdd72", trt, "Maize", nrate, mg, pid, ZMAP[pid], 1985, 2014))
        for trt, mfn in [
            ("MRI_Warm4C_30N",        f"{pid}_MRI_h350_t4.met"),
            ("MRI_Warm4C_Rain150_30N",f"{pid}_MRI_h350_t4r150.met"),
        ]:
            sn = f"WR_{trt}_{pid}_{mg}"
            nodes1.append(build_sim("Maize", pid, mg, os.path.join(MET_DIR, mfn), 1985, 2014, 30, sn, daily_nbal=True))
            meta1.append((sn, "Suite5j_WarmRain36", trt, "Maize", 30, mg, pid, ZMAP[pid], 1985, 2014))

df_b1 = run_and_summarize_daily_nbal("Bundle1_NBal_WarmRain_108", nodes1, meta1)

# -------------------------------------------------------------------------
# BUNDLE 2: Suite 5h — 54 unique SOM Pool (0.50 x OC) sensitivity sims (daily N-balance logged!)
# -------------------------------------------------------------------------
nodes2, meta2 = [], []
for pid in SUB9:
    for crop in ["Maize", "Sorghum"]:
        for trt, mfn, y0, y1 in [
            ("HalfOC_Hist369",    f"{pid}_MRI_h369_base.met",   1985, 2014),
            ("HalfOC_Rain150",    f"{pid}_MRI_h369_r150.met",   1985, 2014),
            ("HalfOC_SSP585_936", f"{pid}_MRI_f936_ssp585.met", 2070, 2099),
        ]:
            sn = f"SOM_{crop}_{trt}_{pid}"
            nodes2.append(build_sim(crop, pid, "adapted", os.path.join(MET_DIR, mfn), y0, y1, 30, sn, oc_mult=0.50, daily_nbal=True))
            meta2.append((sn, "Suite5h_HalfSOM54", trt, crop, 30, "adapted", pid, ZMAP[pid], y0, y1))

df_b2 = run_and_summarize_daily_nbal("Bundle2_HalfSOM_54", nodes2, meta2)
df_nbal_all = pd.concat([df_b1, df_b2], ignore_index=True)
df_nbal_all.to_csv(os.path.join(OUT_DIR, "P1_v8_ClosedNBalance_and_SOMPool_162runs.csv"), index=False)

# -------------------------------------------------------------------------
# BUNDLE 3: Suite 5i — 72 unique Sowing-Rule Threshold Sensitivity sims (15mm/20mm vs 35mm/45mm)
# -------------------------------------------------------------------------
nodes3, meta3 = [], []
for pid in SUB9:
    for crop in ["Maize", "Sorghum"]:
        for per, mfn, y0, y1 in [
            ("Hist369",    f"{pid}_MRI_h369_base.met",   1985, 2014),
            ("SSP585_936", f"{pid}_MRI_f936_ssp585.met", 2070, 2099),
        ]:
            for rlbl, mr, me in [("Permissive_15mm_20ESW", 15.0, 20), ("Conservative_35mm_45ESW", 35.0, 45)]:
                sn = f"THR_{crop}_{per}_{rlbl}_{pid}"
                nodes3.append(build_sim(crop, pid, "adapted", os.path.join(MET_DIR, mfn), y0, y1, 30, sn, min_rain=mr, min_esw=me, daily_nbal=False))
                meta3.append((sn, rlbl, crop, per, pid, ZMAP[pid], y0, y1))

jb3 = copy.deepcopy(BASE_CONTAINER); jb3["Children"] += nodes3
bf3 = os.path.join(WORK_DIR, "Bundle3_SowThresholds_72.apsimx")
json.dump(jb3, open(bf3, "w", encoding="utf-8"))
tb = time.time()
r3 = subprocess.run([APSIM_EXE, bf3], capture_output=True, text=True, timeout=600)
if r3.returncode != 0:
    raise RuntimeError(f"Bundle3 failed: {(r3.stderr+r3.stdout)[:800]}")
con = sqlite3.connect(bf3.replace(".apsimx", ".db"))
sims3 = pd.read_sql_query("SELECT ID, Name FROM _Simulations", con)
rep3  = pd.read_sql_query("SELECT * FROM Report", con)
con.close()
print(f"  [Bundle3_SowThresholds_72] 72 sims done in {time.time()-tb:.1f}s", flush=True)
rep3["SimName"] = rep3["SimulationID"].map(dict(zip(sims3.ID, sims3.Name)))
rep3["Year"] = rep3["Clock.Today"].astype(str).str[:4].astype(int)
thr_rows = []
for sn, rlbl, crop, per, pid, zn, y0, y1 in meta3:
    sub = rep3[rep3.SimName == sn]
    yy = sub.groupby("Year")["Yield"].max().reindex(range(y0, y1+1)).fillna(0.0).values
    thr_rows.append(dict(Rule=rlbl, Crop=crop, Period=per, Profile_ID=pid, Zone=zn,
                         Mean_Yield=round(float(yy.mean()), 1), Fail500_pct=round(float(100.0*(yy<=500).mean()), 1)))
df_thr = pd.DataFrame(thr_rows)
df_thr.to_csv(os.path.join(OUT_DIR, "P1_v8_SowingRule_ThresholdSensitivity_72runs.csv"), index=False)

# Print crisp diagnostic summaries!
print("\n=== A. CLOSED 30-YR N MASS BALANCE ON MRI-ESM2-0 SINGLE-GCM (MAIZE, ADAPTED & FIXED) ===")
print(df_b1.groupby(["Management", "Zone", "Treatment"], as_index=False)[
    ["Mean_Yield_kgha","Crop_AGN_kgha_yr","Ann_Drainage_mm_yr","Ann_LeachNO3_kgha_yr","Init_MinN_kgha","Final_MinN_kgha","Net_SOM_Drawdown_kgha_yr"]
].mean().round(1).to_string(index=False))

print("\n=== B. SUITE 5h: HALF-SOM (0.50 x OC) SENSITIVITY ON MRI-ESM2-0 (ADAPTED, 30 N) ===")
print(df_b2.groupby(["Crop", "Zone", "Treatment"], as_index=False)[
    ["Mean_Yield_kgha","Crop_AGN_kgha_yr","Ann_LeachNO3_kgha_yr","Init_OrgN_kgha","Net_SOM_Drawdown_kgha_yr"]
].mean().round(1).to_string(index=False))

print("\n=== C. SUITE 5i: SOWING-RULE ONSET THRESHOLD SENSITIVITY (15/20 vs 25/30 vs 35/45 vs FIXED 15 MAY) ===")
h6 = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
for crop, cn in [("Maize","Maize_30N"), ("Sorghum","Sorghum_30N")]:
    for zn in ["Lowland", "Midland", "Highland"]:
        std_f = fco2[(fco2.GCM=="MRI-ESM2-0")&(fco2.Scenario=="ssp585_end")&(fco2.Crop_N==cn)&(fco2.Management=="adapted")&(fco2.Profile_ID.isin(SUB9))&(fco2.Zone==zn)].Mean_Yield.mean()
        fix_f = fco2[(fco2.GCM=="MRI-ESM2-0")&(fco2.Scenario=="ssp585_end")&(fco2.Crop_N==cn)&(fco2.Management=="fixed")&(fco2.Profile_ID.isin(SUB9))&(fco2.Zone==zn)].Mean_Yield.mean()
        prm_f = df_thr[(df_thr.Crop==crop)&(df_thr.Period=="SSP585_936")&(df_thr.Rule=="Permissive_15mm_20ESW")&(df_thr.Zone==zn)].Mean_Yield.mean()
        cns_f = df_thr[(df_thr.Crop==crop)&(df_thr.Period=="SSP585_936")&(df_thr.Rule=="Conservative_35mm_45ESW")&(df_thr.Zone==zn)].Mean_Yield.mean()
        print(f"  {crop:7s} | {zn:8s} SSP5-8.5+936: Fixed={fix_f:.0f} | 15mm/20={prm_f:.0f} ({100*(prm_f-fix_f)/fix_f:+.1f}%) | "
              f"25mm/30(Std)={std_f:.0f} ({100*(std_f-fix_f)/fix_f:+.1f}%) | 35mm/45={cns_f:.0f} ({100*(cns_f-fix_f)/fix_f:+.1f}%)")

shutil.rmtree(WORK_DIR, ignore_errors=True)
print(f"\nALL v8 APSIM SUITES COMPLETED & CLEANED UP IN {time.time()-t0:.1f}s!")
