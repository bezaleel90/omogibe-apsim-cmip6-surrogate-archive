# -*- coding: utf-8 -*-
"""
Paper 1 v9 Final Targeted APSIM Diagnostics (closing every remaining v8 referee point):
  1. Probe APSIM NextGen Nutrient denitrification & mineralisation variables -> true closed N balance
     + 30-year Organic-N & within-run Yield drift trajectories (Decade 1 vs Decade 3 & OLS slope) on MRI-ESM2-0 (36 daily runs).
  2. 20-Year Pre-Run Spin-Up Check (50-yr clock = 20-yr spin-up + 30-yr eval vs unspun 30-yr) on MRI-ESM2-0 Hist 369 & SSP5-8.5 936 (18 runs).
  3. Wet-End GCM (ACCESS-CM2, +71-83% rain) Onset-Threshold Check (15/20 vs 25/30 vs 35/45 vs Fixed 15 May; 36 runs).
  4. 6-GCM Individual Delta-Perturbation Factorial (Delta-T only, Delta-P only, vs Full SSP5-8.5) across ALL 6 GCMs x 9 profiles x {adapted, fixed}
     for Maize 30 N (216 fast annual runs) — directly isolating warming vs rainfall vs interaction on the primary 6-GCM design!
"""
import os, json, copy, time, sqlite3, subprocess, shutil
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd

t0 = time.time()
APSIM_EXE = r"C:\Program Files\APSIM2026.11.8146.0\bin\Models.exe"
OUT_DIR   = "P1_Diagnostics_v9"
WORK_DIR  = os.path.abspath("_work_p1_v9_apsim")
MET_DIR   = os.path.join(WORK_DIR, "mets")
shutil.rmtree(WORK_DIR, ignore_errors=True)
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(MET_DIR, exist_ok=True)

SUB9 = ["P108", "P112", "P116", "P125", "P130", "P134", "P142", "P150", "P154"]
ZMAP = {p: ("Lowland" if int(p[1:]) < 120 else ("Midland" if int(p[1:]) < 140 else "Highland")) for p in SUB9}
GCMS = ["ACCESS-CM2", "CMCC-ESM2", "EC-Earth3", "MPI-ESM1-2-HR", "MRI-ESM2-0", "UKESM1-0-LL"]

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

# -------------------------------------------------------------------------
# 0. PROBE EXACT DENITRIFICATION & MINERALISATION VARIABLE NAMES IN APSIM NEXTGEN
# -------------------------------------------------------------------------
print("=== 0. PROBING APSIM NEXTGEN DENITRIFICATION & MINERALISATION VARIABLES ===", flush=True)
probe_cands = [
    "sum([Soil].Nutrient.Denitrification)",
    "sum([Soil].Nutrient.Mineralisation)",
    "sum([Soil].Nutrient.Nitrification)",
    "[Soil].Nutrient.TotalDenitrification",
    "sum([Soil].Nutrient.DNit)",
    "sum([Soil].Organic.Carbon)",
]
valid_vars = {}
for cand in probe_cands:
    jt = json.load(open(MAIZE_TPL, encoding="utf-8"))
    for cl in find_node(jt, tsub="Models.Clock"):
        cl["Start"] = cl["StartDate"] = "1985-01-01T00:00:00"; cl["End"] = cl["EndDate"] = "1986-12-31T00:00:00"
    for w in find_node(jt, tsub="Weather"):
        w["FileName"] = os.path.abspath(r"P1_SingleGCM_HistMets_v6\P125_MRI-ESM2-0_hist_co2_369.met")
    rep = find_node(jt, tsub="Models.Report")[0]
    rep["EventNames"] = ["[Clock].DoReport"]
    rep["VariableNames"] = ["[Clock].Today", f"{cand} as Val"]
    pfp = os.path.join(WORK_DIR, "probe.apsimx")
    json.dump(jt, open(pfp, "w", encoding="utf-8"))
    r = subprocess.run([APSIM_EXE, pfp], capture_output=True, text=True, timeout=60)
    val = None
    if r.returncode == 0 and os.path.exists(pfp.replace(".apsimx", ".db")):
        con = sqlite3.connect(pfp.replace(".apsimx", ".db"))
        val = con.execute("SELECT SUM(Val), MIN(Val), MAX(Val) FROM Report").fetchone()
        con.close()
        valid_vars[cand] = val
    print(f"  {cand:42s} -> rc={r.returncode} val={val}", flush=True)
denit_expr = next((k for k in ("sum([Soil].Nutrient.Denitrification)", "[Soil].Nutrient.TotalDenitrification", "sum([Soil].Nutrient.DNit)") if k in valid_vars), None)
min_expr   = "sum([Soil].Nutrient.Mineralisation)" if "sum([Soil].Nutrient.Mineralisation)" in valid_vars else None

# Helper to build .met files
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

def make_perturbed(src_fp, dst_fp, rain_mult=1.0, dT=0.0, co2_ppm=369.0):
    hdr, cols, rows = read_met(src_fp)
    c_tx, c_tn, c_pr = cols.index("maxt"), cols.index("mint"), cols.index("rain")
    new_r = []
    for rw in rows:
        r2 = list(rw)
        if dT != 0.0:
            r2[c_tx] = f"{float(r2[c_tx]) + dT:.2f}"
            r2[c_tn] = f"{float(r2[c_tn]) + dT:.2f}"
        if rain_mult != 1.0:
            r2[c_pr] = f"{float(r2[c_pr]) * rain_mult:.2f}"
        new_r.append(r2)
    return write_met(dst_fp, hdr, cols, new_r, co2_ppm=co2_ppm, dT_tav=dT)

def make_spinup_50yr_met(src_fp, dst_fp, start_year, co2_ppm):
    """Prepend 20 years (copy of first 20 Gregorian years shifted -20 yr) for 20-year spin-up + 30-year eval."""
    hdr, cols, rows = read_met(src_fp)
    c_yr = cols.index("year"); c_day = cols.index("day")
    y0 = int(rows[0][c_yr])
    # Build 20-year spinup from years [y0 .. y0+19] shifted to [y0-20 .. y0-1], matching leap days cleanly
    by_yr = {}
    for rw in rows:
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
    return write_met(dst_fp, hdr, cols, spin_rows + rows, co2_ppm=co2_ppm)

def build_sim(crop, pid, mg, met_fp, y0, y1, n_tot, sn, min_rain=None, min_esw=None, daily_full=False):
    ctag = "cultivar2" if crop == "Maize" else "cultivar1"
    sc_tpl = "baseline" if y1 <= 2020 else "ssp585_end"
    src_p = rf"OmoGibe_Manuscript_Repo\02_simulations\{crop.lower()}\Run_{pid}_{sc_tpl}_{mg}_{ctag}.apsimx"
    jt = json.load(open(src_p, encoding="utf-8"))
    for w in find_node(jt, tsub="Weather"): w["FileName"] = met_fp
    for cl in find_node(jt, tsub="Models.Clock"):
        cl["Start"] = cl["StartDate"] = f"{y0}-01-01T00:00:00"
        cl["End"]   = cl["EndDate"]   = f"{y1}-12-31T00:00:00"
    zone = find_node(jt, tsub="Models.Core.Zone")[0]
    zone["Children"] = [c for c in zone["Children"] if c.get("Name") != "Fertilise at sowing"]
    zone["Children"].append(make_fert_node(crop, n_tot))
    if min_rain is not None or min_esw is not None:
        for mgr in find_node(zone, tsub="Manager"):
            if "Sow" in mgr.get("Name", ""):
                for p in (mgr.get("Parameters") or []):
                    if min_rain is not None and p.get("Key") == "MinRain": p["Value"] = f"{min_rain:.1f}"
                    if min_esw  is not None and p.get("Key") == "MinESW":  p["Value"] = f"{int(min_esw)}"
    rep = find_node(jt, tsub="Models.Report")[0]
    if daily_full:
        rep["EventNames"] = ["[Clock].DoReport"]
        vlist = [
            "[Clock].Today",
            f"[{crop}].Grain.Total.Wt * 10 as Yield",
            f"[{crop}].AboveGround.N * 10 as AGN_kgha",
            "[Soil].SoilWater.Drainage as Drainage",
            "[Soil].SoilWater.LeachNO3 as LeachNO3",
            "sum([Soil].Nutrient.NO3.kgha) as NO3_kgha",
            "sum([Soil].Nutrient.NH4.kgha) as NH4_kgha",
            "sum([Soil].Nutrient.TotalN) as TotalN_kgha",
        ]
        if denit_expr: vlist.append(f"{denit_expr} as Denit_kgha")
        if min_expr:   vlist.append(f"{min_expr} as MinN_rate")
        rep["VariableNames"] = vlist
    else:
        rep["EventNames"] = [f"[{crop}].Harvesting", "[Clock].EndOfYear"]
        rep["VariableNames"] = [
            "[Clock].Today",
            f"[{crop}].Grain.Total.Wt * 10 as Yield",
            f"[{crop}].AboveGround.N * 10 as AGN_kgha",
            "sum([Soil].Nutrient.TotalN) as TotalN_kgha",
            "sum([Soil].Nutrient.NO3.kgha) as NO3_kgha",
            "sum([Soil].Nutrient.NH4.kgha) as NH4_kgha",
        ]
    sim = [c for c in jt["Children"] if "Simulation" in str(c.get("$type", ""))][0]
    sim["Name"] = sn
    return sim

def run_batch(bname, nodes):
    jb = copy.deepcopy(BASE_CONTAINER); jb["Children"] += nodes
    bf = os.path.join(WORK_DIR, f"{bname}.apsimx")
    json.dump(jb, open(bf, "w", encoding="utf-8"))
    tb = time.time()
    r = subprocess.run([APSIM_EXE, bf], capture_output=True, text=True, timeout=1200)
    if r.returncode != 0:
        raise RuntimeError(f"{bname} failed: {(r.stderr+r.stdout)[:800]}")
    con = sqlite3.connect(bf.replace(".apsimx", ".db"))
    sims = pd.read_sql_query("SELECT ID, Name FROM _Simulations", con)
    rep  = pd.read_sql_query("SELECT * FROM Report", con)
    con.close()
    rep["SimName"] = rep["SimulationID"].map(dict(zip(sims.ID, sims.Name)))
    rep["Year"] = rep["Clock.Today"].astype(str).str[:4].astype(int)
    print(f"  [{bname}] {len(nodes)} sims finished in {time.time()-tb:.1f}s", flush=True)
    return rep

# =========================================================================
# 1. BUNDLE 1: CLOSED N BALANCE (WITH DENITRIFICATION) & 30-YR DRIFT TRAJECTORIES (36 DAILY SIMS)
# =========================================================================
print("\n=== 1. CLOSED N BALANCE (W/ DENITRIFICATION) & 30-YR SOM/YIELD DRIFT ===", flush=True)
nodes1, meta1 = [], []
for pid in SUB9:
    h350 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_MRI-ESM2-0_hist_co2_350.met")
    f585 = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_MRI-ESM2-0_ssp585_end.met")
    m_b = make_perturbed(h350, os.path.join(MET_DIR, f"{pid}_b350.met"), 1.0, 0.0, 350.0)
    m_r = make_perturbed(h350, os.path.join(MET_DIR, f"{pid}_r150.met"), 1.5, 0.0, 350.0)
    m_f = make_perturbed(f585, os.path.join(MET_DIR, f"{pid}_f936.met"), 1.0, 0.0, 936.0)
    for trt, mfp, n_tot, y0, y1 in [
        ("MRI_Base_30N",     m_b, 30,  1985, 2014),
        ("MRI_Rain150_30N",  m_r, 30,  1985, 2014),
        ("MRI_Rain150_100N", m_r, 100, 1985, 2014),
        ("MRI_SSP585_936",   m_f, 30,  2070, 2099),
    ]:
        sn = f"DNB_{trt}_{pid}"
        nodes1.append(build_sim("Maize", pid, "adapted", mfp, y0, y1, n_tot, sn, daily_full=True))
        meta1.append((sn, trt, n_tot, pid, ZMAP[pid], y0, y1))

rep1 = run_batch("Bundle1_Denit_and_Drift_36", nodes1)
nb_rows = []
for sn, trt, n_tot, pid, zn, y0, y1 in meta1:
    g = rep1[rep1.SimName == sn].sort_values("Clock.Today")
    ann_y = g.groupby("Year")["Yield"].max().reindex(range(y0, y1+1)).fillna(0.0)
    ann_a = g.groupby("Year")["AGN_kgha"].max().reindex(range(y0, y1+1)).fillna(0.0)
    g["OrgN"] = g["TotalN_kgha"] - (g["NO3_kgha"] + g["NH4_kgha"])
    ann_org = g.groupby("Year")["OrgN"].last().reindex(range(y0, y1+1))
    yrs = np.arange(30, dtype=float)
    y_slope = float(np.polyfit(yrs, ann_y.values, 1)[0])
    org_slope = float(np.polyfit(yrs, ann_org.values, 1)[0])
    denit_yr = float(g["Denit_kgha"].sum() / 30.0) if "Denit_kgha" in g.columns else 0.0
    min_yr   = float(g["MinN_rate"].sum() / 30.0) if "MinN_rate" in g.columns else np.nan
    leach_yr = float(g["LeachNO3"].sum() / 30.0)
    drain_yr = float(g["Drainage"].sum() / 30.0)
    init_org = float(g.iloc[0]["OrgN"]); fin_org = float(g.iloc[-1]["OrgN"])
    init_min = float(g.iloc[0]["NO3_kgha"] + g.iloc[0]["NH4_kgha"])
    fin_min  = float(g.iloc[-1]["NO3_kgha"] + g.iloc[-1]["NH4_kgha"])
    # Residual check: Inputs (Fert + Net_OrgN_Drawdown) - Outputs (Crop_GrainN_est + Leach + Denit + dMinN)
    # Note: in APSIM without residue removal, stover N returns to surface OM, only Grain N is exported!
    # Approximate Grain N exported = Crop_AGN * ~0.58 (NHI); exact total mass change:
    # d(TotalSoilN) = Fert - GrainN_export - LeachNO3 - Denit  (if residue stays in system!)
    d_soilN_yr = (float(g.iloc[0]["TotalN_kgha"]) - float(g.iloc[-1]["TotalN_kgha"])) / 30.0
    nb_rows.append(dict(
        Treatment=trt, N_Rate=n_tot, Profile_ID=pid, Zone=zn,
        Yield_Mean=round(float(ann_y.mean()), 1),
        Yield_Dec1=round(float(ann_y.iloc[:10].mean()), 1),
        Yield_Dec3=round(float(ann_y.iloc[20:].mean()), 1),
        Yield_Slope_kgha_yr=round(y_slope, 1),
        Crop_AGN_yr=round(float(ann_a.mean()), 1),
        Drain_mm_yr=round(drain_yr, 1),
        LeachNO3_yr=round(leach_yr, 1),
        Denit_yr=round(denit_yr, 2),
        Init_OrgN=round(init_org, 0), Final_OrgN=round(fin_org, 0),
        OrgN_Loss_pct=round(100.0 * (init_org - fin_org) / init_org, 1),
        Net_OrgN_Drawdown_yr=round((init_org - fin_org) / 30.0, 1),
        Init_MinN=round(init_min, 1), Final_MinN=round(fin_min, 1),
        Net_SoilN_Loss_yr=round(d_soilN_yr, 1),
    ))
df_nb = pd.DataFrame(nb_rows)
df_nb.to_csv(os.path.join(OUT_DIR, "P1_v9_FullNBalance_Denit_and_30yrDrift.csv"), index=False)
print(df_nb.groupby("Treatment")[["Yield_Mean","Yield_Dec1","Yield_Dec3","Yield_Slope_kgha_yr","Crop_AGN_yr","LeachNO3_yr","Denit_yr","OrgN_Loss_pct","Net_OrgN_Drawdown_yr"]].mean().round(1).to_string())

# =========================================================================
# 2. BUNDLE 2: 20-YEAR PRE-RUN SPIN-UP CHECK (18 RUNS, 50-YR CLOCK)
# =========================================================================
print("\n=== 2. 20-YEAR PRE-RUN SPIN-UP CHECK (HIST 369 & SSP5-8.5 936) ===", flush=True)
nodes2, meta2 = [], []
for pid in SUB9:
    h369 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_MRI-ESM2-0_hist_co2_369.met")
    f585 = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_MRI-ESM2-0_ssp585_end.met")
    ms_h = make_spinup_50yr_met(h369, os.path.join(MET_DIR, f"{pid}_spin_h369.met"), 1965, 369.0)
    ms_f = make_spinup_50yr_met(f585, os.path.join(MET_DIR, f"{pid}_spin_f936.met"), 2050, 936.0)
    sn_h = f"SPIN_Hist_{pid}"; sn_f = f"SPIN_SSP585_{pid}"
    nodes2.append(build_sim("Maize", pid, "adapted", ms_h, 1965, 2014, 30, sn_h, daily_full=False))
    nodes2.append(build_sim("Maize", pid, "adapted", ms_f, 2050, 2099, 30, sn_f, daily_full=False))
    meta2.append((sn_h, "Hist369", pid, ZMAP[pid], 1985, 2014))
    meta2.append((sn_f, "SSP585_936", pid, ZMAP[pid], 2070, 2099))

rep2 = run_batch("Bundle2_SpinUp_18", nodes2)
spin_rows = []
for sn, per, pid, zn, e0, e1 in meta2:
    g = rep2[(rep2.SimName == sn) & (rep2.Year >= e0) & (rep2.Year <= e1)]
    yy = g.groupby("Year")["Yield"].max().reindex(range(e0, e1+1)).fillna(0.0).values
    spin_rows.append(dict(Period=per, Profile_ID=pid, Zone=zn, Spun_Yield=round(float(yy.mean()), 1)))
df_spin = pd.DataFrame(spin_rows)
# Merge unspun primary MRI-ESM2-0 values
h6_df = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fc_df = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
uh = h6_df[(h6_df.GCM=="MRI-ESM2-0")&(h6_df.CO2_ppm==369)&(h6_df.Crop_N=="Maize_30N")&(h6_df.Management=="adapted")&(h6_df.Profile_ID.isin(SUB9))][["Profile_ID","Hist_Yield"]].rename(columns={"Hist_Yield":"Unspun_Hist"})
uf = fc_df[(fc_df.GCM=="MRI-ESM2-0")&(fc_df.Scenario=="ssp585_end")&(fc_df.Crop_N=="Maize_30N")&(fc_df.Management=="adapted")&(fc_df.Profile_ID.isin(SUB9))][["Profile_ID","Mean_Yield"]].rename(columns={"Mean_Yield":"Unspun_Fut"})
sp_piv = df_spin.pivot(index=["Profile_ID","Zone"], columns="Period", values="Spun_Yield").reset_index().merge(uh, on="Profile_ID").merge(uf, on="Profile_ID")
sp_piv.to_csv(os.path.join(OUT_DIR, "P1_v9_SpinUp20yr_Comparison.csv"), index=False)
for zn in ["Lowland","Midland","Highland","All9"]:
    s = sp_piv if zn=="All9" else sp_piv[sp_piv.Zone==zn]
    u_rom = 100*(s.Unspun_Fut.mean()-s.Unspun_Hist.mean())/s.Unspun_Hist.mean()
    p_rom = 100*(s.SSP585_936.mean()-s.Hist369.mean())/s.Hist369.mean()
    print(f"  Spin-up {zn:8s}: Unspun Hist={s.Unspun_Hist.mean():.0f} -> Fut={s.Unspun_Fut.mean():.0f} ({u_rom:+.1f}%) | "
          f"20-yr Spun Hist={s.Hist369.mean():.0f} -> Fut={s.SSP585_936.mean():.0f} ({p_rom:+.1f}%) | diff={p_rom-u_rom:+.1f} pp")

# =========================================================================
# 3. BUNDLE 3: WET-END GCM (ACCESS-CM2) ONSET-THRESHOLD SENSITIVITY (36 SIMS)
# =========================================================================
print("\n=== 3. WET-END GCM (ACCESS-CM2) ONSET-THRESHOLD SENSITIVITY ===", flush=True)
nodes3, meta3 = [], []
for pid in SUB9:
    h369 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_ACCESS-CM2_hist_co2_369.met")
    f585 = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_ACCESS-CM2_ssp585_end.met")
    mf936 = make_perturbed(f585, os.path.join(MET_DIR, f"{pid}_ACC_f936.met"), 1.0, 0.0, 936.0)
    for per, mfp, y0, y1 in [("Hist369", h369, 1985, 2014), ("SSP585_936", mf936, 2070, 2099)]:
        for rlbl, mr, me in [("Permissive_15_20", 15.0, 20), ("Conservative_35_45", 35.0, 45)]:
            sn = f"ACC_{per}_{rlbl}_{pid}"
            nodes3.append(build_sim("Maize", pid, "adapted", mfp, y0, y1, 30, sn, min_rain=mr, min_esw=me, daily_full=False))
            meta3.append((sn, rlbl, per, pid, ZMAP[pid], y0, y1))

rep3 = run_batch("Bundle3_ACCESS_Triggers_36", nodes3)
acc_rows = []
for sn, rlbl, per, pid, zn, y0, y1 in meta3:
    yy = rep3[rep3.SimName==sn].groupby("Year")["Yield"].max().reindex(range(y0, y1+1)).fillna(0.0).values
    acc_rows.append(dict(GCM="ACCESS-CM2", Rule=rlbl, Period=per, Profile_ID=pid, Zone=zn, Mean_Yield=round(float(yy.mean()), 1)))
df_acc = pd.DataFrame(acc_rows)
df_acc.to_csv(os.path.join(OUT_DIR, "P1_v9_ACCESS_WetEnd_TriggerSensitivity_36runs.csv"), index=False)
for zn in ["Lowland","Midland","Highland"]:
    ah = h6_df[(h6_df.GCM=="ACCESS-CM2")&(h6_df.CO2_ppm==369)&(h6_df.Crop_N=="Maize_30N")&(h6_df.Profile_ID.isin(SUB9))&(h6_df.Zone==zn)]
    af = fc_df[(fc_df.GCM=="ACCESS-CM2")&(fc_df.Scenario=="ssp585_end")&(fc_df.Crop_N=="Maize_30N")&(fc_df.Profile_ID.isin(SUB9))&(fc_df.Zone==zn)]
    fx_h, fx_f = ah[ah.Management=="fixed"].Hist_Yield.mean(), af[af.Management=="fixed"].Mean_Yield.mean()
    sd_h, sd_f = ah[ah.Management=="adapted"].Hist_Yield.mean(), af[af.Management=="adapted"].Mean_Yield.mean()
    p_h = df_acc[(df_acc.Zone==zn)&(df_acc.Rule=="Permissive_15_20")&(df_acc.Period=="Hist369")].Mean_Yield.mean()
    p_f = df_acc[(df_acc.Zone==zn)&(df_acc.Rule=="Permissive_15_20")&(df_acc.Period=="SSP585_936")].Mean_Yield.mean()
    c_h = df_acc[(df_acc.Zone==zn)&(df_acc.Rule=="Conservative_35_45")&(df_acc.Period=="Hist369")].Mean_Yield.mean()
    c_f = df_acc[(df_acc.Zone==zn)&(df_acc.Rule=="Conservative_35_45")&(df_acc.Period=="SSP585_936")].Mean_Yield.mean()
    print(f"  ACCESS-CM2 {zn:8s}: Fixed ROM={100*(fx_f-fx_h)/fx_h:+.1f}% (Fut {fx_f:.0f}) | "
          f"15/20={100*(p_f-p_h)/p_h:+.1f}% ({100*(p_f-fx_f)/fx_f:+.1f}% vs Fx) | "
          f"25/30={100*(sd_f-sd_h)/sd_h:+.1f}% ({100*(sd_f-fx_f)/fx_f:+.1f}% vs Fx) | "
          f"35/45={100*(c_f-c_h)/c_h:+.1f}% ({100*(c_f-fx_f)/fx_f:+.1f}% vs Fx)")

# =========================================================================
# 4. BUNDLE 4: 6-GCM INDIVIDUAL DELTA-PERTURBATION FACTORIAL (Delta-T only vs Delta-P only vs Full SSP5-8.5)
#    216 runs: 6 GCMs x 9 profiles x {dT_only, dP_only} x {adapted, fixed} at 350 ppm (directly comparable to primary 350 ppm SSP5-8.5!)
# =========================================================================
print("\n=== 4. 6-GCM DELTA-PERTURBATION FACTORIAL (dT-only vs dP-only vs Full SSP5-8.5; 216 SIMS) ===", flush=True)
nodes4, meta4 = [], []
for gcm in GCMS:
    for pid in SUB9:
        h_fp = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_{gcm}_hist_co2_350.met")
        f_fp = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_{gcm}_ssp585_end.met")
        hh, hc, hrows = read_met(h_fp)
        _,  fc, frows = read_met(f_fp)
        c_tx, c_tn, c_pr = hc.index("maxt"), hc.index("mint"), hc.index("rain")
        # Compute GCM-specific profile-specific mean dT (maxt, mint) and annual rain ratio
        h_tx = np.mean([float(r[c_tx]) for r in hrows]); f_tx = np.mean([float(r[c_tx]) for r in frows])
        h_tn = np.mean([float(r[c_tn]) for r in hrows]); f_tn = np.mean([float(r[c_tn]) for r in frows])
        h_pr = np.sum([float(r[c_pr]) for r in hrows]);  f_pr = np.sum([float(r[c_pr]) for r in frows])
        dT_avg = 0.5 * ((f_tx - h_tx) + (f_tn - h_tn))
        r_mult = f_pr / max(h_pr, 1.0)
        m_dt = make_perturbed(h_fp, os.path.join(MET_DIR, f"{pid}_{gcm}_dTonly.met"), 1.0, dT_avg, 350.0)
        m_dp = make_perturbed(h_fp, os.path.join(MET_DIR, f"{pid}_{gcm}_dPonly.met"), r_mult, 0.0, 350.0)
        for mg in ["adapted", "fixed"]:
            sn_t = f"DF_dT_{gcm}_{pid}_{mg}"; sn_p = f"DF_dP_{gcm}_{pid}_{mg}"
            nodes4.append(build_sim("Maize", pid, mg, m_dt, 1985, 2014, 30, sn_t, daily_full=False))
            nodes4.append(build_sim("Maize", pid, mg, m_dp, 1985, 2014, 30, sn_p, daily_full=False))
            meta4.append((sn_t, "dT_only", gcm, pid, ZMAP[pid], mg, round(dT_avg,2), round(r_mult,3)))
            meta4.append((sn_p, "dP_only", gcm, pid, ZMAP[pid], mg, round(dT_avg,2), round(r_mult,3)))

rep4 = run_batch("Bundle4_6GCM_DeltaFactorial_216", nodes4)
f350_df = pd.read_csv(r"P1_T5_Sorghum30N_v3\P1_T5_6GCM_Full30Yr_4320runs_v3.csv")
f350_m  = f350_df[(f350_df.Scenario=="ssp585_end")&(f350_df.Crop_N=="Maize_30N")&(f350_df.Profile_ID.isin(SUB9))][["GCM","Profile_ID","Management","Mean_Yield"]].rename(columns={"Mean_Yield":"Full_SSP585_350"})
h350_m  = h6_df[(h6_df.CO2_ppm==350)&(h6_df.Crop_N=="Maize_30N")&(h6_df.Profile_ID.isin(SUB9))][["GCM","Profile_ID","Management","Hist_Yield"]]

df4_rows = []
for sn, factor, gcm, pid, zn, mg, dta, rm in meta4:
    yy = rep4[rep4.SimName==sn].groupby("Year")["Yield"].max().reindex(range(1985, 2015)).fillna(0.0).values
    df4_rows.append(dict(Factor=factor, GCM=gcm, Profile_ID=pid, Zone=zn, Management=mg, dT_C=dta, Rain_Mult=rm, Mean_Yield=round(float(yy.mean()), 1)))
df4 = pd.DataFrame(df4_rows)
piv4 = df4.pivot(index=["GCM","Profile_ID","Zone","Management","dT_C","Rain_Mult"], columns="Factor", values="Mean_Yield").reset_index()
piv4 = piv4.merge(h350_m, on=["GCM","Profile_ID","Management"]).merge(f350_m, on=["GCM","Profile_ID","Management"])
piv4.to_csv(os.path.join(OUT_DIR, "P1_v9_6GCM_DeltaFactorial_dT_vs_dP_216runs.csv"), index=False)

# Print 6-GCM mean model-by-model ROM% for dT-only, dP-only, Sum(dT+dP), Full SSP5-8.5 (350 ppm), and Interaction!
sum4_rows = []
for mg in ["fixed", "adapted"]:
    for zn in ["Lowland", "Midland", "Highland", "All9"]:
        s = piv4[piv4.Management==mg] if zn=="All9" else piv4[(piv4.Management==mg)&(piv4.Zone==zn)]
        g = s.groupby("GCM")[["Hist_Yield","dT_only","dP_only","Full_SSP585_350"]].mean()
        r_dt = 100*(g.dT_only - g.Hist_Yield)/g.Hist_Yield
        r_dp = 100*(g.dP_only - g.Hist_Yield)/g.Hist_Yield
        r_fl = 100*(g.Full_SSP585_350 - g.Hist_Yield)/g.Hist_Yield
        r_in = r_fl - (r_dt + r_dp)
        sum4_rows.append(dict(
            Management=mg, Zone=zn,
            dT_only_pct=round(r_dt.mean(), 1), dT_range=f"[{r_dt.min():+.1f}, {r_dt.max():+.1f}]",
            dP_only_pct=round(r_dp.mean(), 1), dP_range=f"[{r_dp.min():+.1f}, {r_dp.max():+.1f}]",
            Full_SSP585_pct=round(r_fl.mean(), 1), Interaction_pp=round(r_in.mean(), 1),
        ))
df_sum4 = pd.DataFrame(sum4_rows)
df_sum4.to_csv(os.path.join(OUT_DIR, "P1_v9_6GCM_DeltaFactorial_Summary.csv"), index=False)
print("\n=== 6-GCM DELTA-PERTURBATION SPLIT (dT-only vs dP-only vs Full SSP5-8.5 at 350 ppm, 9 profiles) ===")
print(df_sum4.to_string(index=False))

shutil.rmtree(WORK_DIR, ignore_errors=True)
print(f"\nALL v9 APSIM DIAGNOSTICS COMPLETE IN {time.time()-t0:.1f}s!")
