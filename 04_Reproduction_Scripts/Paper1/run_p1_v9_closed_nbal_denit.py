# -*- coding: utf-8 -*-
"""
True Closed 30-Year N Mass Balance on MRI-ESM2-0 (9 profiles, adapted maize) INCLUDING
exact APSIM NextGen DenitrifiedN (`sum([Soil].Nutrient.DenitrifiedN)`), Grain N export
(`[Maize].Grain.N * 10`), LeachNO3, MineralisedN, and Soil Total/Mineral/Organic N pools!
"""
import os, json, copy, time, sqlite3, subprocess, shutil
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd

t0 = time.time()
APSIM_EXE = r"C:\Program Files\APSIM2026.11.8146.0\bin\Models.exe"
OUT_DIR = "P1_Diagnostics_v9"
WORK_DIR = os.path.abspath("_work_denit_closed")
MET_DIR = os.path.join(WORK_DIR, "mets")
shutil.rmtree(WORK_DIR, ignore_errors=True)
os.makedirs(OUT_DIR, exist_ok=True); os.makedirs(MET_DIR, exist_ok=True)

SUB9 = ["P108", "P112", "P116", "P125", "P130", "P134", "P142", "P150", "P154"]
ZMAP = {p: ("Lowland" if int(p[1:]) < 120 else ("Midland" if int(p[1:]) < 140 else "Highland")) for p in SUB9}

def find_node(node, name=None, tsub=None):
    res = []
    if (name is None or node.get("Name","") == name) and (tsub is None or tsub in node.get("$type","")): res.append(node)
    for ch in (node.get("Children") or []): res.extend(find_node(ch, name, tsub))
    return res

MAIZE_TPL = r"OmoGibe_Manuscript_Repo\02_simulations\maize\Run_P125_baseline_adapted_cultivar2.apsimx"
jm = json.load(open(MAIZE_TPL, encoding="utf-8"))
MAIZE_FERT_NODE = copy.deepcopy(find_node(jm, name="Fertilise at sowing", tsub="Manager")[0])
BASE_CONTAINER  = json.load(open(MAIZE_TPL, encoding="utf-8"))
BASE_CONTAINER["Children"] = [c for c in BASE_CONTAINER["Children"] if "Simulation" not in str(c.get("$type", ""))]

def make_fert(n_tot):
    h = float(n_tot)/2.0; nd = copy.deepcopy(MAIZE_FERT_NODE)
    nd["Parameters"] = [{"Key":"Crop","Value":"Maize"},{"Key":"BasalType","Value":"UreaN"},{"Key":"BasalAmount","Value":f"{h:.1f}"},
                        {"Key":"TopDressType","Value":"UreaN"},{"Key":"TopDressAmount","Value":f"{h:.1f}"},{"Key":"TopDressDAS","Value":"30"}]
    return nd

def make_met(src, dst, rmult=1.0, co2=350.0):
    lines = open(src, encoding="utf-8").readlines()
    hi = next(i for i, l in enumerate(lines) if l.strip().lower().startswith("year"))
    cols = lines[hi].strip().split(); c_pr = cols.index("rain")
    hdr = []; ins = False
    for ln in lines[:hi+2]:
        if ln.strip().lower().startswith("co2"): continue
        hdr.append(ln)
        if not ins and ln.strip().lower().startswith("tamp"):
            hdr.append(f"co2 = {co2:.1f} (ppm)\n"); ins = True
    out = list(hdr)
    for ln in lines[hi+2:]:
        p = ln.split()
        if not p: continue
        if rmult != 1.0: p[c_pr] = f"{float(p[c_pr])*rmult:.2f}"
        out.append(" ".join(p)+"\n")
    open(dst, "w", encoding="utf-8").writelines(out); return dst

nodes, meta = [], []
for pid in SUB9:
    h350 = os.path.abspath(rf"P1_SingleGCM_HistMets_v6\{pid}_MRI-ESM2-0_hist_co2_350.met")
    f585 = os.path.abspath(rf"P1_SingleGCM_Mets_v3\{pid}_MRI-ESM2-0_ssp585_end.met")
    mb = make_met(h350, os.path.join(MET_DIR, f"{pid}_b.met"), 1.0, 350.0)
    mr = make_met(h350, os.path.join(MET_DIR, f"{pid}_r.met"), 1.5, 350.0)
    mf = make_met(f585, os.path.join(MET_DIR, f"{pid}_f.met"), 1.0, 936.0)
    for trt, mfp, nt, y0, y1 in [
        ("Base_30N", mb, 30, 1985, 2014), ("Rain150_30N", mr, 30, 1985, 2014),
        ("Base_100N", mb, 100, 1985, 2014), ("Rain150_100N", mr, 100, 1985, 2014),
        ("SSP585_936_30N", mf, 30, 2070, 2099),
    ]:
        sc_tpl = "baseline" if y0 == 1985 else "ssp585_end"
        jt = json.load(open(rf"OmoGibe_Manuscript_Repo\02_simulations\maize\Run_{pid}_{sc_tpl}_adapted_cultivar2.apsimx", encoding="utf-8"))
        for w in find_node(jt, tsub="Weather"): w["FileName"] = mfp
        for cl in find_node(jt, tsub="Models.Clock"):
            cl["Start"] = cl["StartDate"] = f"{y0}-01-01T00:00:00"; cl["End"] = cl["EndDate"] = f"{y1}-12-31T00:00:00"
        z = find_node(jt, tsub="Models.Core.Zone")[0]
        z["Children"] = [c for c in z["Children"] if c.get("Name") != "Fertilise at sowing"]
        z["Children"].append(make_fert(nt))
        rep = find_node(jt, tsub="Models.Report")[0]
        rep["EventNames"] = ["[Clock].DoReport"]
        rep["VariableNames"] = [
            "[Clock].Today",
            "[Maize].Grain.Total.Wt * 10 as Yield",
            "[Maize].Grain.N * 10 as GrainN",
            "[Maize].AboveGround.N * 10 as AGN",
            "[Soil].SoilWater.Drainage as Drain",
            "[Soil].SoilWater.LeachNO3 as LeachNO3",
            "sum([Soil].Nutrient.DenitrifiedN) as DenitN",
            "sum([Soil].Nutrient.MineralisedN) as MinN_gross",
            "sum([Soil].Nutrient.NO3.kgha) as NO3",
            "sum([Soil].Nutrient.NH4.kgha) as NH4",
            "sum([Soil].Nutrient.TotalN) as TotalN",
            "[SurfaceOrganicMatter].N as SurfOM_N",
        ]
        sim = [c for c in jt["Children"] if "Simulation" in str(c.get("$type",""))][0]
        sn = f"CL_{trt}_{pid}"; sim["Name"] = sn
        nodes.append(sim); meta.append((sn, trt, nt, pid, ZMAP[pid], y0, y1))

jb = copy.deepcopy(BASE_CONTAINER); jb["Children"] += nodes
bf = os.path.join(WORK_DIR, "closed_nbal_45.apsimx")
json.dump(jb, open(bf, "w", encoding="utf-8"))
r = subprocess.run([APSIM_EXE, bf], capture_output=True, text=True, timeout=600)
if r.returncode != 0:
    raise RuntimeError((r.stderr+r.stdout)[:1000])
con = sqlite3.connect(bf.replace(".apsimx", ".db"))
sims = pd.read_sql_query("SELECT ID, Name FROM _Simulations", con)
rep  = pd.read_sql_query("SELECT * FROM Report", con)
con.close()
rep["SimName"] = rep["SimulationID"].map(dict(zip(sims.ID, sims.Name)))
rep["Year"] = rep["Clock.Today"].astype(str).str[:4].astype(int)

rows = []
for sn, trt, nt, pid, zn, y0, y1 in meta:
    g = rep[rep.SimName == sn].sort_values("Clock.Today")
    ann_y = g.groupby("Year")["Yield"].max().reindex(range(y0, y1+1)).fillna(0.0)
    ann_gn = g.groupby("Year")["GrainN"].max().reindex(range(y0, y1+1)).fillna(0.0)
    ann_ag = g.groupby("Year")["AGN"].max().reindex(range(y0, y1+1)).fillna(0.0)
    # System N = Soil TotalN (Org + Min) + SurfaceOrganicMatter.N
    sys_init = float(g.iloc[0]["TotalN"] + g.iloc[0]["SurfOM_N"])
    sys_fin  = float(g.iloc[-1]["TotalN"] + g.iloc[-1]["SurfOM_N"])
    d_sys_yr = (sys_fin - sys_init) / 30.0  # negative = net soil+SOM drawdown
    org_init = float(g.iloc[0]["TotalN"] - g.iloc[0]["NO3"] - g.iloc[0]["NH4"])
    org_fin  = float(g.iloc[-1]["TotalN"] - g.iloc[-1]["NO3"] - g.iloc[-1]["NH4"])
    leach_yr = float(g["LeachNO3"].sum() / 30.0)
    denit_yr = float(g["DenitN"].sum() / 30.0)
    drain_yr = float(g["Drain"].sum() / 30.0)
    grain_yr = float(ann_gn.mean())
    # Exact mass-balance residual: Inputs (Fert) - Outputs (GrainN + Leach + Denit) - d(SystemN)
    # Note: in APSIM harvest removes GrainN only; stover returns to SurfaceOM!
    bal_resid = float(nt) - (grain_yr + leach_yr + denit_yr) - d_sys_yr
    rows.append(dict(
        Treatment=trt, N_Fert=nt, Profile_ID=pid, Zone=zn,
        Yield=round(float(ann_y.mean()), 1),
        Crop_AGN=round(float(ann_ag.mean()), 1),
        GrainN_Export=round(grain_yr, 1),
        Drain_mm=round(drain_yr, 1),
        LeachNO3=round(leach_yr, 1),
        DenitN=round(denit_yr, 1),
        Net_OrgN_Drawdown=round((org_init - org_fin)/30.0, 1),
        dSystemN_yr=round(d_sys_yr, 1),
        MassBal_Resid=round(bal_resid, 1),
    ))
df_cl = pd.DataFrame(rows)
df_cl.to_csv(os.path.join(OUT_DIR, "P1_v9_TrueClosedNBalance_WithDenit_45runs.csv"), index=False)
print("=== TRUE CLOSED 30-YEAR N MASS BALANCE (INCLUDING DENITRIFICATION & GRAIN N EXPORT; MRI-ESM2-0, 9 PROFILES) ===")
print(df_cl.groupby("Treatment")[["Yield","N_Fert","Crop_AGN","GrainN_Export","LeachNO3","DenitN","Net_OrgN_Drawdown","dSystemN_yr","MassBal_Resid"]].mean().round(1).to_string())
print(f"\nDONE in {time.time()-t0:.1f}s!")
shutil.rmtree(WORK_DIR, ignore_errors=True)
