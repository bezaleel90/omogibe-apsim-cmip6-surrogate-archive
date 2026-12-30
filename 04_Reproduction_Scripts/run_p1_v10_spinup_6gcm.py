# -*- coding: utf-8 -*-
"""
Paper 1 v10 Targeted APSIM Verification Suites:
  1. Exact 5-7% N Mass-Balance Residual Diagnostic (probes soil FOM/Org/Min N, SurfOM N, Grain+Stover+Root N on P125).
  2. Complete 6-GCM x 9-Profile x {Fixed, Adapted} 20-Year SOM Spin-Up Benchmark (Hist 369 & SSP5-8.5 936):
     216 fifty-year runs total (18 existing MRI-adapted verified + 198 NEW unique runs).
     Tests whether Midland Fixed-vs-Adapted sowing advantage & DiD survive 20-year spun-up soils across ALL 6 GCMs.
  3. Complete 6-GCM x 9-Profile x {Fixed, Adapted} 20-Year Spun-Up Delta-T vs Delta-P Factorial (350 ppm):
     432 fifty-year runs (6 GCMs x 9 profiles x 2 mgmt x {Hist_350, dT_only, dP_only, Full_SSP585_350}).
     Tests whether the warming x wetting interaction (+7.4 to +7.8 pp unspun) and Midland dT-only (+4.1% unspun)
     persist or attenuate under 20-year spun-up SOM!
"""
import os, json, copy, time, sqlite3, subprocess, shutil
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd

t0 = time.time()
APSIM_EXE = r"C:\Program Files\APSIM2026.11.8146.0\bin\Models.exe"
OUT_DIR   = "P1_Diagnostics_v10"
WORK_DIR  = os.path.abspath("_work_p1_v10_spinup")
MET_DIR   = os.path.join(WORK_DIR, "mets")
shutil.rmtree(WORK_DIR, ignore_errors=True)
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(MET_DIR, exist_ok=True)

SUB9 = ["P108", "P112", "P116", "P125", "P130", "P134", "P142", "P150", "P154"]
ZMAP = {p: ("Lowland" if int(p[1:]) < 120 else ("Midland" if int(p[1:]) < 140 else "Highland")) for p in SUB9}
GCMS = ["ACCESS-CM2", "CMCC-ESM2", "EC-Earth3", "MPI-ESM1-2-HR", "MRI-ESM2-0", "UKESM1-0-LL"]

def find_node(node, name=None, tsub=None):
    res = []
    if (name is None or node.get("Name", "") == name) and (tsub is None or tsub in node.get("$type", "")):
        res.append(node)
    for ch in (node.get("Children") or []):
        res.extend(find_node(ch, name, tsub))
    return res

MAIZE_TPL = r"OmoGibe_Manuscript_Repo\02_simulations\maize\Run_P125_baseline_adapted_cultivar2.apsimx"
jm = json.load(open(MAIZE_TPL, encoding="utf-8"))
MAIZE_FERT_NODE = copy.deepcopy(find_node(jm, name="Fertilise at sowing", tsub="Manager")[0])
BASE_CONTAINER  = json.load(open(MAIZE_TPL, encoding="utf-8"))
BASE_CONTAINER["Children"] = [c for c in BASE_CONTAINER["Children"] if "Simulation" not in str(c.get("$type", ""))]

def make_fert_node(n_tot):
    half = float(n_tot) / 2.0
    node = copy.deepcopy(MAIZE_FERT_NODE)
    node["Parameters"] = [
        {"Key": "Crop", "Value": "Maize"},
        {"Key": "BasalType", "Value": "UreaN"}, {"Key": "BasalAmount", "Value": f"{half:.1f}"},
        {"Key": "TopDressType", "Value": "UreaN"}, {"Key": "TopDressAmount", "Value": f"{half:.1f}"},
        {"Key": "TopDressDAS", "Value": "30"},
    ]
    return node

def read_met(fp):
    lines = open(fp, "r", encoding="utf-8").readlines()
    hi = next(i for i, l in enumerate(lines) if l.strip().lower().startswith("year"))
    cols = lines[hi].strip().split()
    rows = [ln.split() for ln in lines[hi+2:] if ln.strip()]
    return lines[:hi+2], cols, rows

def write_met(dst_fp, hdr, cols, rows, co2_ppm=None, dT_tav=0.0):
    out_h = []
    ins_co2 = False
    for ln in hdr:
        if ln.strip().lower().startswith("co2"): continue
        if ln.strip().lower().startswith("tav") and dT_tav != 0.0:
            old_tav = float(ln.split("=")[1].split("(")[0].strip())
            out_h.append(f"tav = {old_tav + dT_tav:.2f} (oC)\n")
        else:
            out_h.append(ln)
        if not ins_co2 and co2_ppm is not None and ln.strip().lower().startswith("tamp"):
            out_h.append(f"co2 = {co2_ppm:.1f} (ppm)\n")
            ins_co2 = True
    with open(dst_fp, "w", encoding="utf-8") as f:
        f.writelines(out_h)
        for rw in rows:
            f.write(" ".join(rw) + "\n")
    return dst_fp

def make_spinup_50yr_met(src_fp, dst_fp, co2_ppm, rain_mult=1.0, dT=0.0):
    """Prepend 20 years (copy of first 20 Gregorian years shifted -20 yr) with optional dT / rain_mult."""
    hdr, cols, rows = read_met(src_fp)
    c_yr, c_day = cols.index("year"), cols.index("day")
    c_tx, c_tn, c_pr = cols.index("maxt"), cols.index("mint"), cols.index("rain")
    # First apply perturbation if any to base 30-yr rows
    pert_rows = []
    for rw in rows:
        r2 = list(rw)
        if dT != 0.0:
            r2[c_tx] = f"{float(r2[c_tx]) + dT:.2f}"
            r2[c_tn] = f"{float(r2[c_tn]) + dT:.2f}"
        if rain_mult != 1.0:
            r2[c_pr] = f"{float(r2[c_pr]) * rain_mult:.2f}"
        pert_rows.append(r2)
    y0 = int(pert_rows[0][c_yr])
    by_yr = {}
    for rw in pert_rows:
        by_yr.setdefault(int(rw[c_yr]), []).append(rw)
    spin_rows = []
    for k in range(20):
        tgt_y = y0 - 20 + k
        src_y = y0 + k
        is_leap_t = (tgt_y % 4 == 0 and (tgt_y % 100 != 0 or tgt_y % 400 == 0))
        s_rows = by_yr[src_y]
        need_days = 366 if is_leap_t else 365
        for di in range(need_days):
            r2 = list(s_rows[min(di, len(s_rows)-1)])
            r2[c_yr] = str(tgt_y); r2[c_day] = str(di + 1)
            spin_rows.append(r2)
    return write_met(dst_fp, hdr, cols, spin_rows + pert_rows, co2_ppm=co2_ppm, dT_tav=dT)

def build_sim(pid, mg, met_fp, y0, y1, sn, n_tot=30):
    sc_tpl = "baseline" if y1 <= 2020 else "ssp585_end"
    src_p = rf"OmoGibe_Manuscript_Repo\02_simulations\maize\Run_{pid}_{sc_tpl}_{mg}_cultivar2.apsimx"
    jt = json.load(open(src_p, encoding="utf-8"))
    for w in find_node(jt, tsub="Weather"): w["FileName"] = met_fp
    for cl in find_node(jt, tsub="Models.Clock"):
        cl["Start"] = cl["StartDate"] = f"{y0}-01-01T00:00:00"
        cl["End"]   = cl["EndDate"]   = f"{y1}-12-31T00:00:00"
    zone = find_node(jt, tsub="Models.Core.Zone")[0]
    zone["Children"] = [c for c in zone["Children"] if c.get("Name") != "Fertilise at sowing"]
    zone["Children"].append(make_fert_node(n_tot))
    rep = find_node(jt, tsub="Models.Report")[0]
    rep["EventNames"] = ["[Maize].Harvesting", "[Clock].EndOfYear"]
    rep["VariableNames"] = [
        "[Clock].Today",
        "[Maize].Grain.Total.Wt * 10 as Yield",
        "sum([Soil].Nutrient.TotalN) as TotalN_kgha",
    ]
    sim = [c for c in jt["Children"] if "Simulation" in str(c.get("$type", ""))][0]
    sim["Name"] = sn
    return sim

def run_batch(bname, nodes):
    jb = copy.deepcopy(BASE_CONTAINER); jb["Children"] += nodes
    bf = os.path.join(WORK_DIR, f"{bname}.apsimx")
    json.dump(jb, open(bf, "w", encoding="utf-8"))
    tb = time.time()
    r = subprocess.run([APSIM_EXE, bf], capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        raise RuntimeError(f"{bname} failed: {(r.stderr+r.stdout)[:1000]}")
    con = sqlite3.connect(bf.replace(".apsimx", ".db"))
    sims = pd.read_sql_query("SELECT ID, Name FROM _Simulations", con)
    rep  = pd.read_sql_query("SELECT * FROM Report", con)
    con.close()
    rep["SimName"] = rep["SimulationID"].map(dict(zip(sims.ID, sims.Name)))
    rep["Year"] = rep["Clock.Today"].astype(str).str[:4].astype(int)
    print(f"  [{bname}] {len(nodes)} sims finished in {time.time()-tb:.1f}s", flush=True)
    return rep

# =========================================================================
# 0. EXACT N-RESIDUAL DIAGNOSTIC ON P125 (diagnose exact source of the 5-7% residual!)
# =========================================================================
print("=== 0. N MASS-BALANCE RESIDUAL DIAGNOSTIC (P125, MRI-ESM2-0 Base_30N) ===", flush=True)
jt_p = json.load(open(MAIZE_TPL, encoding="utf-8"))
for w in find_node(jt_p, tsub="Weather"):
    w["FileName"] = os.path.abspath(r"P1_SingleGCM_HistMets_v6\P125_MRI-ESM2-0_hist_co2_350.met")
for cl in find_node(jt_p, tsub="Models.Clock"):
    cl["Start"] = cl["StartDate"] = "1985-01-01T00:00:00"
    cl["End"]   = cl["EndDate"]   = "2014-12-31T00:00:00"
rep_p = find_node(jt_p, tsub="Models.Report")[0]
rep_p["EventNames"] = ["[Clock].DoReport"]
rep_p["VariableNames"] = [
    "[Clock].Today",
    "[Maize].Grain.N * 10 as GrainN",
    "[Maize].AboveGround.N * 10 as AGN",
    "[Maize].Root.N * 10 as RootN",
    "[Soil].SoilWater.LeachNO3 as LeachNO3",
    "sum([Soil].Nutrient.DenitrifiedN) as DenitN",
    "sum([Soil].Nutrient.NO3.kgha) as NO3",
    "sum([Soil].Nutrient.NH4.kgha) as NH4",
    "sum([Soil].Nutrient.Urea.kgha) as UreaN",
    "sum([Soil].Nutrient.TotalN) as TotalN",
    "sum([Soil].Organic.N) as OrgN_prop",
    "sum([Soil].Organic.FOM.N) as FOM_N",
    "[SurfaceOrganicMatter].N as SurfOM_N",
]
pfp = os.path.join(WORK_DIR, "probe_nbal_p125.apsimx")
json.dump(jt_p, open(pfp, "w", encoding="utf-8"))
rp = subprocess.run([APSIM_EXE, pfp], capture_output=True, text=True, timeout=180)
if rp.returncode == 0:
    con = sqlite3.connect(pfp.replace(".apsimx", ".db"))
    dfp = pd.read_sql_query("SELECT * FROM Report", con)
    con.close()
    dfp["Year"] = dfp["Clock.Today"].astype(str).str[:4].astype(int)
    # Check relationship between TotalN and (NO3+NH4+Urea+OrgN_prop+FOM_N)
    r0, r1 = dfp.iloc[0], dfp.iloc[-1]
    print(f"  Day 1:   TotalN={r0.TotalN:.2f} | OrgN_prop={r0.OrgN_prop:.2f} | FOM_N={r0.FOM_N:.2f} | MinN={r0.NO3+r0.NH4+r0.UreaN:.2f} | SurfOM_N={r0.SurfOM_N:.2f}")
    print(f"  Day End: TotalN={r1.TotalN:.2f} | OrgN_prop={r1.OrgN_prop:.2f} | FOM_N={r1.FOM_N:.2f} | MinN={r1.NO3+r1.NH4+r1.UreaN:.2f} | SurfOM_N={r1.SurfOM_N:.2f}")
    # Also check Fert applied events & harvest removal (in APSIM Maize, does Harvest remove GrainN only, or Rachis/Cob/Stover?)
    # Check jump in SurfOM_N and AGN on harvest day vs next day
    gn_yr = dfp.groupby("Year")["GrainN"].max().mean()
    agn_yr = dfp.groupby("Year")["AGN"].max().mean()
    leach_yr = dfp["LeachNO3"].sum() / 30.0
    denit_yr = dfp["DenitN"].sum() / 30.0
    # Compute jump in SurfOM_N around each harvest (max AGN day to next day)
    stover_returns = []
    for yr, grp in dfp.groupby("Year"):
        grp = grp.reset_index(drop=True)
        imax = grp["AGN"].idxmax()
        if imax + 2 < len(grp):
            d_surf = grp.loc[imax+2, "SurfOM_N"] - grp.loc[imax, "SurfOM_N"]
            stover_returns.append(d_surf)
    mean_ret = np.mean(stover_returns)
    d_sys_tot = (r1.TotalN + r1.SurfOM_N - r0.TotalN - r0.SurfOM_N) / 30.0
    d_sys_plus_fom = (r1.TotalN + r1.FOM_N + r1.SurfOM_N - r0.TotalN - r0.FOM_N - r0.SurfOM_N) / 30.0
    # Check Fertiliser actual applied: check if every year got 30 kg N (maybe missed top-dress if failed?)
    sow_yrs = (dfp.groupby("Year")["AGN"].max() > 0).sum()
    print(f"  Sown yrs={sow_yrs}/30 | GrainN={gn_yr:.2f} | AGN={agn_yr:.2f} | Stover_N_est(AGN-GrainN)={agn_yr-gn_yr:.2f} | SurfOM_jump_at_harvest={mean_ret:.2f}")
    print(f"  Leach={leach_yr:.2f} | Denit={denit_yr:.2f} | d(TotalN+SurfOM)/yr={d_sys_tot:.2f} | d(TotalN+FOM+SurfOM)/yr={d_sys_plus_fom:.2f}")
    print(f"  Resid using GrainN only:      30 - ({gn_yr:.2f}+{leach_yr:.2f}+{denit_yr:.2f}) - ({d_sys_tot:.2f}) = {30 - (gn_yr+leach_yr+denit_yr) - d_sys_tot:.2f}")
    print(f"  Resid using AGN-SurfOM_jump:  30 - ({agn_yr-mean_ret:.2f}+{leach_yr:.2f}+{denit_yr:.2f}) - ({d_sys_tot:.2f}) = {30 - (agn_yr-mean_ret+leach_yr+denit_yr) - d_sys_tot:.2f}")
    # Also inspect harvest manager script in MAIZE_TPL!
    for mgr in find_node(jt_p, tsub="Manager"):
        if "Harvest" in mgr.get("Name", "") or "Sow" in mgr.get("Name", "") or "Residue" in mgr.get("Name", ""):
            print(f"  Manager: {mgr.get('Name')} | Params={mgr.get('Parameters')}")
else:
    print("  Probe failed:", (rp.stderr + rp.stdout)[:500])

# =========================================================================
# 1. SUITE 14 (COMPLETING 216-RUN 6-GCM x 9-PROFILE x {FIXED, ADAPTED} 20-YR SPIN-UP BENCHMARK)
# =========================================================================
print("\n=== 1. 6-GCM 20-YR SPIN-UP FIXED vs ADAPTED BENCHMARK (216 FIFTY-YR RUNS: 18 EXISTING + 198 NEW) ===", flush=True)
nodes_s1, meta_s1 = [], []
for gcm in GCMS:
    for pid in SUB9:
        h369 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_{gcm}_hist_co2_369.met")
        f585 = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_{gcm}_ssp585_end.met")
        ms_h = make_spinup_50yr_met(h369, os.path.join(MET_DIR, f"{pid}_{gcm}_sp_h369.met"), co2_ppm=369.0)
        ms_f = make_spinup_50yr_met(f585, os.path.join(MET_DIR, f"{pid}_{gcm}_sp_f936.met"), co2_ppm=936.0)
        for mg in ["fixed", "adapted"]:
            sn_h = f"SP6_H_{gcm}_{pid}_{mg}"
            sn_f = f"SP6_F_{gcm}_{pid}_{mg}"
            nodes_s1.append(build_sim(pid, mg, ms_h, 1965, 2014, sn_h, n_tot=30))
            nodes_s1.append(build_sim(pid, mg, ms_f, 2050, 2099, sn_f, n_tot=30))
            meta_s1.append((sn_h, "Hist369", gcm, pid, ZMAP[pid], mg, 1985, 2014))
            meta_s1.append((sn_f, "SSP585_936", gcm, pid, ZMAP[pid], mg, 2070, 2099))

rep_s1 = run_batch("Suite14_6GCM_SpinUp_FixAd_216", nodes_s1)
rows_s1 = []
for sn, per, gcm, pid, zn, mg, e0, e1 in meta_s1:
    g = rep_s1[(rep_s1.SimName == sn) & (rep_s1.Year >= e0) & (rep_s1.Year <= e1)]
    yy = g.groupby("Year")["Yield"].max().reindex(range(e0, e1+1)).fillna(0.0).values
    rows_s1.append(dict(Period=per, GCM=gcm, Profile_ID=pid, Zone=zn, Management=mg, Spun_Yield=round(float(yy.mean()), 1)))
df_s1 = pd.DataFrame(rows_s1)

# Merge exact unspun primary 6-GCM transient-CO2 values
h6_df = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fc_df = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
uh = h6_df[(h6_df.CO2_ppm==369)&(h6_df.Crop_N=="Maize_30N")&(h6_df.Profile_ID.isin(SUB9))][["GCM","Profile_ID","Management","Hist_Yield"]].rename(columns={"Hist_Yield":"Unspun_Hist"})
uf = fc_df[(fc_df.Scenario=="ssp585_end")&(fc_df.Crop_N=="Maize_30N")&(fc_df.Profile_ID.isin(SUB9))][["GCM","Profile_ID","Management","Mean_Yield"]].rename(columns={"Mean_Yield":"Unspun_Fut"})

piv_s1 = df_s1.pivot(index=["GCM","Profile_ID","Zone","Management"], columns="Period", values="Spun_Yield").reset_index()
piv_s1 = piv_s1.merge(uh, on=["GCM","Profile_ID","Management"]).merge(uf, on=["GCM","Profile_ID","Management"])
piv_s1.to_csv(os.path.join(OUT_DIR, "P1_v10_6GCM_SpinUp20yr_FixAd_216runs.csv"), index=False)

sum_s1 = []
for mg in ["fixed", "adapted"]:
    for zn in ["Lowland", "Midland", "Highland", "All9"]:
        s = piv_s1[piv_s1.Management==mg] if zn=="All9" else piv_s1[(piv_s1.Management==mg)&(piv_s1.Zone==zn)]
        g = s.groupby("GCM")[["Unspun_Hist","Unspun_Fut","Hist369","SSP585_936"]].mean()
        u_rom = 100*(g.Unspun_Fut - g.Unspun_Hist)/g.Unspun_Hist
        p_rom = 100*(g.SSP585_936 - g.Hist369)/g.Hist369
        diff = p_rom - u_rom
        sum_s1.append(dict(
            Management=mg, Zone=zn,
            Unspun_Hist=round(g.Unspun_Hist.mean(),0), Unspun_Fut=round(g.Unspun_Fut.mean(),0),
            Unspun_ROM_pct=round(u_rom.mean(),1), Unspun_Range=f"[{u_rom.min():+.1f}, {u_rom.max():+.1f}]",
            Spun_Hist=round(g.Hist369.mean(),0), Spun_Fut=round(g.SSP585_936.mean(),0),
            Spun_ROM_pct=round(p_rom.mean(),1), Spun_Range=f"[{p_rom.min():+.1f}, {p_rom.max():+.1f}]",
            Shift_pp=round(diff.mean(),1), Shift_Range=f"[{diff.min():+.1f}, {diff.max():+.1f}]",
        ))
df_sum_s1 = pd.DataFrame(sum_s1)
df_sum_s1.to_csv(os.path.join(OUT_DIR, "P1_v10_6GCM_SpinUp20yr_FixAd_Summary.csv"), index=False)
print("\n--- 6-GCM 20-YR SPIN-UP SUMMARY (Hist 369 -> SSP5-8.5 936, 9 profiles) ---")
print(df_sum_s1.to_string(index=False))

# Compute Direct Adapted-vs-Fixed Advantage & Climate-Specific DiD under Unspun vs Spun-Up!
print("\n--- ADAPTED vs FIXED ADVANTAGE & DiD UNDER UNSPUN vs 20-YR SPUN-UP (6-GCM MEAN) ---")
ad_rows = []
for zn in ["Lowland", "Midland", "Highland", "All9"]:
    sf = piv_s1[piv_s1.Management=="fixed"]   if zn=="All9" else piv_s1[(piv_s1.Management=="fixed")&(piv_s1.Zone==zn)]
    sa = piv_s1[piv_s1.Management=="adapted"] if zn=="All9" else piv_s1[(piv_s1.Management=="adapted")&(piv_s1.Zone==zn)]
    gf = sf.groupby("GCM")[["Unspun_Hist","Unspun_Fut","Hist369","SSP585_936"]].mean()
    ga = sa.groupby("GCM")[["Unspun_Hist","Unspun_Fut","Hist369","SSP585_936"]].mean()
    u_dir_h = 100*(ga.Unspun_Hist - gf.Unspun_Hist)/gf.Unspun_Hist
    u_dir_f = 100*(ga.Unspun_Fut  - gf.Unspun_Fut)/gf.Unspun_Fut
    u_did   = (100*(ga.Unspun_Fut - ga.Unspun_Hist)/ga.Unspun_Hist) - (100*(gf.Unspun_Fut - gf.Unspun_Hist)/gf.Unspun_Hist)
    p_dir_h = 100*(ga.Hist369    - gf.Hist369)/gf.Hist369
    p_dir_f = 100*(ga.SSP585_936 - gf.SSP585_936)/gf.SSP585_936
    p_did   = (100*(ga.SSP585_936 - ga.Hist369)/ga.Hist369) - (100*(gf.SSP585_936 - gf.Hist369)/gf.Hist369)
    ad_rows.append(dict(
        Zone=zn,
        Unspun_Fut_AdVsFx_pct=round(u_dir_f.mean(),1), Unspun_Fut_Range=f"[{u_dir_f.min():+.1f}, {u_dir_f.max():+.1f}]",
        Unspun_DiD_pp=round(u_did.mean(),1),
        Spun_Hist_AdVsFx_pct=round(p_dir_h.mean(),1),
        Spun_Fut_AdVsFx_pct=round(p_dir_f.mean(),1), Spun_Fut_Range=f"[{p_dir_f.min():+.1f}, {p_dir_f.max():+.1f}]",
        Spun_Fut_kgha=round((ga.SSP585_936 - gf.SSP585_936).mean(), 0),
        Spun_DiD_pp=round(p_did.mean(),1), Spun_DiD_Range=f"[{p_did.min():+.1f}, {p_did.max():+.1f}]",
    ))
df_ad = pd.DataFrame(ad_rows)
df_ad.to_csv(os.path.join(OUT_DIR, "P1_v10_6GCM_SpinUp20yr_AdaptationContrast.csv"), index=False)
print(df_ad.to_string(index=False))

# =========================================================================
# 2. SUITE 15: 6-GCM SPUN-UP DELTA-T vs DELTA-P FACTORIAL (432 FIFTY-YR RUNS, 350 PPM)
# =========================================================================
print("\n=== 2. 6-GCM SPUN-UP DELTA-T vs DELTA-P FACTORIAL (432 FIFTY-YR RUNS, 350 PPM) ===", flush=True)
nodes_s2, meta_s2 = [], []
for gcm in GCMS:
    for pid in SUB9:
        h_fp = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_{gcm}_hist_co2_350.met")
        f_fp = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_{gcm}_ssp585_end.met")
        _, hc, hrows = read_met(h_fp)
        _, _,  frows = read_met(f_fp)
        c_tx, c_tn, c_pr = hc.index("maxt"), hc.index("mint"), hc.index("rain")
        h_tx = np.mean([float(r[c_tx]) for r in hrows]); f_tx = np.mean([float(r[c_tx]) for r in frows])
        h_tn = np.mean([float(r[c_tn]) for r in hrows]); f_tn = np.mean([float(r[c_tn]) for r in frows])
        h_pr = np.sum([float(r[c_pr]) for r in hrows]);  f_pr = np.sum([float(r[c_pr]) for r in frows])
        dT_avg = 0.5 * ((f_tx - h_tx) + (f_tn - h_tn))
        r_mult = f_pr / max(h_pr, 1.0)
        m_hb = make_spinup_50yr_met(h_fp, os.path.join(MET_DIR, f"{pid}_{gcm}_sp350_hist.met"), co2_ppm=350.0)
        m_dt = make_spinup_50yr_met(h_fp, os.path.join(MET_DIR, f"{pid}_{gcm}_sp350_dT.met"),   co2_ppm=350.0, dT=dT_avg)
        m_dp = make_spinup_50yr_met(h_fp, os.path.join(MET_DIR, f"{pid}_{gcm}_sp350_dP.met"),   co2_ppm=350.0, rain_mult=r_mult)
        m_fl = make_spinup_50yr_met(f_fp, os.path.join(MET_DIR, f"{pid}_{gcm}_sp350_full.met"), co2_ppm=350.0)
        for mg in ["fixed", "adapted"]:
            for fac, mfp, y0, y1, e0, e1 in [
                ("Hist350", m_hb, 1965, 2014, 1985, 2014),
                ("dT_only", m_dt, 1965, 2014, 1985, 2014),
                ("dP_only", m_dp, 1965, 2014, 1985, 2014),
                ("Full350", m_fl, 2050, 2099, 2070, 2099),
            ]:
                sn = f"SPDF_{fac}_{gcm}_{pid}_{mg}"
                nodes_s2.append(build_sim(pid, mg, mfp, y0, y1, sn, n_tot=30))
                meta_s2.append((sn, fac, gcm, pid, ZMAP[pid], mg, e0, e1))

# Run in 2 batches of 216 for safety and clean memory footprint
rep_s2a = run_batch("Suite15a_SpunDeltaFact_216", nodes_s2[:216])
rep_s2b = run_batch("Suite15b_SpunDeltaFact_216", nodes_s2[216:])
rep_s2  = pd.concat([rep_s2a, rep_s2b], ignore_index=True)

rows_s2 = []
for sn, fac, gcm, pid, zn, mg, e0, e1 in meta_s2:
    g = rep_s2[(rep_s2.SimName == sn) & (rep_s2.Year >= e0) & (rep_s2.Year <= e1)]
    yy = g.groupby("Year")["Yield"].max().reindex(range(e0, e1+1)).fillna(0.0).values
    rows_s2.append(dict(Factor=fac, GCM=gcm, Profile_ID=pid, Zone=zn, Management=mg, Spun_Yield=round(float(yy.mean()), 1)))
df_s2 = pd.DataFrame(rows_s2)
piv_s2 = df_s2.pivot(index=["GCM","Profile_ID","Zone","Management"], columns="Factor", values="Spun_Yield").reset_index()
piv_s2.to_csv(os.path.join(OUT_DIR, "P1_v10_6GCM_SpunUp_DeltaFactorial_432runs.csv"), index=False)

sum_s2 = []
for mg in ["fixed", "adapted"]:
    for zn in ["Lowland", "Midland", "Highland", "All9"]:
        s = piv_s2[piv_s2.Management==mg] if zn=="All9" else piv_s2[(piv_s2.Management==mg)&(piv_s2.Zone==zn)]
        g = s.groupby("GCM")[["Hist350","dT_only","dP_only","Full350"]].mean()
        r_dt = 100*(g.dT_only - g.Hist350)/g.Hist350
        r_dp = 100*(g.dP_only - g.Hist350)/g.Hist350
        r_fl = 100*(g.Full350 - g.Hist350)/g.Hist350
        r_in = r_fl - (r_dt + r_dp)
        sum_s2.append(dict(
            Management=mg, Zone=zn,
            Spun_dT_pct=round(r_dt.mean(),1), Spun_dT_Range=f"[{r_dt.min():+.1f}, {r_dt.max():+.1f}]",
            Spun_dP_pct=round(r_dp.mean(),1), Spun_dP_Range=f"[{r_dp.min():+.1f}, {r_dp.max():+.1f}]",
            Spun_Full_pct=round(r_fl.mean(),1), Spun_Inter_pp=round(r_in.mean(),1),
            Spun_Inter_Range=f"[{r_in.min():+.1f}, {r_in.max():+.1f}]",
        ))
df_sum_s2 = pd.DataFrame(sum_s2)
df_sum_s2.to_csv(os.path.join(OUT_DIR, "P1_v10_6GCM_SpunUp_DeltaFactorial_Summary.csv"), index=False)
print("\n--- 6-GCM SPUN-UP DELTA-T vs DELTA-P FACTORIAL (350 PPM, 9 PROFILES) ---")
print(df_sum_s2.to_string(index=False))

shutil.rmtree(WORK_DIR, ignore_errors=True)
print(f"\nALL v10 APSIM VERIFICATION SUITES COMPLETE IN {time.time()-t0:.1f}s!")
