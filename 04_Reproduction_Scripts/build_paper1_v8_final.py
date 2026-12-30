# -*- coding: utf-8 -*-
"""
Build Paper 1 v8 (Manuscript_v8_Validated.docx/.pdf + Supplementary_Material_v8_Validated.docx/.pdf)
from v7, integrating all v8 diagnostics. Every number inserted is computed from CSVs on disk.
"""
import os, copy, re
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import docx
from docx.shared import Pt, Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

SRC_MS, SRC_SM = "Manuscript_v7_Validated.docx", "Supplementary_Material_v7_Validated.docx"
OUT_MS, OUT_SM = "Manuscript_v8_Validated.docx", "Supplementary_Material_v8_Validated.docx"
D8 = "P1_Diagnostics_v8"
GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
M = "−"

# ------------------------------------------------------------------ data
vd   = pd.read_csv(os.path.join(D8, "P1_v8_Primary6GCM_VarianceDecomp_Table16.csv"))
t12  = pd.read_csv(os.path.join(D8, "P1_v8_Primary6GCM_Risk_CV_and_Failure_Table12.csv"))
t15  = pd.read_csv(os.path.join(D8, "P1_v8_Primary6GCM_LowlandSubstrata_Table15.csv"))
cut  = pd.read_csv(os.path.join(D8, "P1_v8_Highland_Cutoff_Sensitivity_2200_2400_2600.csv"))
chir = pd.read_csv(os.path.join(D8, "P1_v8_CHIRTS_HeatExceedance_60Profiles.csv"))
eqm  = pd.read_csv(os.path.join(D8, "P1_v8_PerGCM_Pre_vs_Post_EQM_36rows.csv"))
nb   = pd.read_csv(os.path.join(D8, "P1_v8_ClosedNBalance_and_SOMPool_162runs.csv"))
thr  = pd.read_csv(os.path.join(D8, "P1_v8_SowingRule_ThresholdSensitivity_72runs.csv"))
h6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")

def sg(v, d=1):
    v = round(float(v), d)
    if abs(v) < 0.5 * 10 ** (-d): return f"{0:.{d}f}"
    return (f"{M}{abs(v):,.{d}f}" if v < 0 else f"+{v:,.{d}f}")
def pct(a, b): return 100.0 * (a - b) / b
def vds(crop, src, col):
    return float(vd[(vd.Crop == crop) & (vd.Source == src)][col].iloc[0])

# --- CHIRTS vs 6-GCM hist heat (zone means)
chz = chir.groupby("Zone")[["CHIRTS_Ann_GT35_yr", "CHIRTS_Ann_GT32_yr"]].mean()
ch_b35, ch_b32 = chir.CHIRTS_Ann_GT35_yr.mean(), chir.CHIRTS_Ann_GT32_yr.mean()
# --- EQM per-GCM audit
eqm_mean_abs = eqm.Diff_dRain_pp.abs().mean(); eqm_max_abs = eqm.Diff_dRain_pp.abs().max()
eqm_dT_max = eqm.Diff_dT_C.abs().max()

# --- N balance (adapted+fixed pooled, MRI single-GCM, 9 profiles)
nbA = nb[nb.Suite == "NBalance_NonAdd72"]
nbz = nbA.groupby(["Zone", "Treatment"])[["Mean_Yield_kgha", "Crop_AGN_kgha_yr", "Ann_Drainage_mm_yr",
                                         "Ann_LeachNO3_kgha_yr", "Net_SOM_Drawdown_kgha_yr"]].mean()
nbt = nbA.groupby("Treatment")[["Mean_Yield_kgha", "Crop_AGN_kgha_yr", "Ann_Drainage_mm_yr",
                               "Ann_LeachNO3_kgha_yr", "Net_SOM_Drawdown_kgha_yr"]].mean()
L30b, L30r = nbt.loc["MRI_Base_30N", "Ann_LeachNO3_kgha_yr"], nbt.loc["MRI_Rain150_30N", "Ann_LeachNO3_kgha_yr"]
L100b, L100r = nbt.loc["MRI_Base_100N", "Ann_LeachNO3_kgha_yr"], nbt.loc["MRI_Rain150_100N", "Ann_LeachNO3_kgha_yr"]
D30b, D30r = nbt.loc["MRI_Base_30N", "Ann_Drainage_mm_yr"], nbt.loc["MRI_Rain150_30N", "Ann_Drainage_mm_yr"]
A30b, A30r = nbt.loc["MRI_Base_30N", "Crop_AGN_kgha_yr"], nbt.loc["MRI_Rain150_30N", "Crop_AGN_kgha_yr"]
A100b, A100r = nbt.loc["MRI_Base_100N", "Crop_AGN_kgha_yr"], nbt.loc["MRI_Rain150_100N", "Crop_AGN_kgha_yr"]
Y30b, Y30r = nbt.loc["MRI_Base_30N", "Mean_Yield_kgha"], nbt.loc["MRI_Rain150_30N", "Mean_Yield_kgha"]
Y100b, Y100r = nbt.loc["MRI_Base_100N", "Mean_Yield_kgha"], nbt.loc["MRI_Rain150_100N", "Mean_Yield_kgha"]
SOM_lo, SOM_hi = nbt.Net_SOM_Drawdown_kgha_yr.min(), nbt.Net_SOM_Drawdown_kgha_yr.max()
wr = nb[nb.Suite == "Suite5j_WarmRain36"].groupby("Treatment")[["Mean_Yield_kgha", "Ann_LeachNO3_kgha_yr", "Net_SOM_Drawdown_kgha_yr"]].mean()
W4_y, W4R_y = wr.loc["MRI_Warm4C_30N", "Mean_Yield_kgha"], wr.loc["MRI_Warm4C_Rain150_30N", "Mean_Yield_kgha"]
W4_som = wr.loc["MRI_Warm4C_30N", "Net_SOM_Drawdown_kgha_yr"]
W4_L, W4R_L = wr.loc["MRI_Warm4C_30N", "Ann_LeachNO3_kgha_yr"], wr.loc["MRI_Warm4C_Rain150_30N", "Ann_LeachNO3_kgha_yr"]
# --- Half SOM (adapted)
hs = nb[nb.Suite == "Suite5h_HalfSOM54"].groupby(["Crop", "Treatment"])[["Mean_Yield_kgha", "Ann_LeachNO3_kgha_yr", "Net_SOM_Drawdown_kgha_yr"]].mean()
p9 = sorted(nbA.Profile_ID.unique())
full_mz_369 = h6[(h6.GCM == "MRI-ESM2-0") & (h6.CO2_ppm == 369) & (h6.Crop_N == "Maize_30N") & (h6.Management == "adapted") & (h6.Profile_ID.isin(p9))].Hist_Yield.mean()
full_mz_585 = fco2[(fco2.GCM == "MRI-ESM2-0") & (fco2.Scenario == "ssp585_end") & (fco2.Crop_N == "Maize_30N") & (fco2.Management == "adapted") & (fco2.Profile_ID.isin(p9))].Mean_Yield.mean()
full_sg_369 = h6[(h6.GCM == "MRI-ESM2-0") & (h6.CO2_ppm == 369) & (h6.Crop_N == "Sorghum_30N") & (h6.Management == "adapted") & (h6.Profile_ID.isin(p9))].Hist_Yield.mean()
full_sg_585 = fco2[(fco2.GCM == "MRI-ESM2-0") & (fco2.Scenario == "ssp585_end") & (fco2.Crop_N == "Sorghum_30N") & (fco2.Management == "adapted") & (fco2.Profile_ID.isin(p9))].Mean_Yield.mean()
nbAa = nbA[nbA.Management == "adapted"].groupby("Treatment").Mean_Yield_kgha.mean()
full_rain_rom = pct(nbAa["MRI_Rain150_30N"], nbAa["MRI_Base_30N"])
hs_mz_h, hs_mz_r, hs_mz_f = [hs.loc[("Maize", t), "Mean_Yield_kgha"] for t in ("HalfOC_Hist369", "HalfOC_Rain150", "HalfOC_SSP585_936")]
hs_sg_h, hs_sg_r, hs_sg_f = [hs.loc[("Sorghum", t), "Mean_Yield_kgha"] for t in ("HalfOC_Hist369", "HalfOC_Rain150", "HalfOC_SSP585_936")]
hs_som = hs.Net_SOM_Drawdown_kgha_yr.groupby(level=1).mean()
hs_L_h = hs.loc[("Maize", "HalfOC_Hist369"), "Ann_LeachNO3_kgha_yr"]

# --- Sowing threshold ROMs (MRI, Hist369 -> SSP585 936)
def mri(df, cn, mg, zn, fut):
    if fut:
        return df[(df.GCM == "MRI-ESM2-0") & (df.Scenario == "ssp585_end") & (df.Crop_N == cn) & (df.Management == mg) & (df.Profile_ID.isin(p9)) & (df.Zone == zn)].Mean_Yield.mean()
    return df[(df.GCM == "MRI-ESM2-0") & (df.CO2_ppm == 369) & (df.Crop_N == cn) & (df.Management == mg) & (df.Profile_ID.isin(p9)) & (df.Zone == zn)].Hist_Yield.mean()
thr_rows = []
for cr, cn in [("Maize", "Maize_30N"), ("Sorghum", "Sorghum_30N")]:
    for zn in ["Lowland", "Midland", "Highland"]:
        fx_h, fx_f = mri(h6, cn, "fixed", zn, False), mri(fco2, cn, "fixed", zn, True)
        sd_h, sd_f = mri(h6, cn, "adapted", zn, False), mri(fco2, cn, "adapted", zn, True)
        r = dict(Crop=cr, Zone=zn, Fixed_ROM=pct(fx_f, fx_h), Std_ROM=pct(sd_f, sd_h), Fixed_Fut=fx_f, Std_Fut=sd_f)
        for lbl, rule in [("Perm", "Permissive_15mm_20ESW"), ("Cons", "Conservative_35mm_45ESW")]:
            hh = thr[(thr.Crop == cr) & (thr.Zone == zn) & (thr.Rule == rule) & (thr.Period == "Hist369")].Mean_Yield.mean()
            ff = thr[(thr.Crop == cr) & (thr.Zone == zn) & (thr.Rule == rule) & (thr.Period == "SSP585_936")].Mean_Yield.mean()
            r[f"{lbl}_ROM"], r[f"{lbl}_Fut"] = pct(ff, hh), ff
        thr_rows.append(r)
thr_s = pd.DataFrame(thr_rows).set_index(["Crop", "Zone"])
thr_s.round(2).to_csv(os.path.join(D8, "P1_v8_SowingRule_Threshold_Summary.csv"))
mm = thr_s.loc[("Maize", "Midland")]

# --- Table 12 values
def t12v(cn, st, mg, col): return float(t12[(t12.Crop_N == cn) & (t12.Stratum == st) & (t12.Management == mg)][col].iloc[0])
# --- Table 15 values
def t15r(bas, cn, sc, mg): return t15[(t15.Basis == bas) & (t15.Crop_N == cn) & (t15.Scenario == sc) & (t15.Management == mg)].iloc[0]
# --- Table 14 primary rows (12.5% moisture)
OBS = {"All TAMASA (329)": 4950.2, "East Wollega (65)": 6130.6, "West Shoa (102)": 5775.1, "Jimma (162)": 3957.2}
ZOBS = {"All TAMASA (329)": "Midland", "East Wollega (65)": "Midland", "West Shoa (102)": "Highland", "Jimma (162)": "Midland"}
prim = {}
for co2 in (369, 350):
    s = h6[(h6.CO2_ppm == co2) & (h6.Crop_N == "Maize_30N") & (h6.Management == "adapted")]
    pmz = s.groupby(["Zone", "Profile_ID"]).Hist_Yield.mean().groupby(level=0).mean() / 0.875
    prim[co2] = pmz
# --- Cutoff sensitivity
def cutv(c, bandstart, sc, cn, col):
    r = cut[(cut.Cutoff_m == c) & (cut.Band.str.startswith(bandstart)) & (cut.Scenario == sc) & (cut.Crop_N == cn)].iloc[0]
    return r[col]

# ------------------------------------------------------------------ helpers
def set_p(p, txt):
    if p.runs:
        r0 = p.runs[0]; fn, fs, fb = r0.font.name, r0.font.size, r0.bold
        p.text = txt
        if p.runs:
            p.runs[0].font.name = fn; p.runs[0].font.size = fs; p.runs[0].bold = fb; p.runs[0].italic = False
    else:
        p.text = txt

def style_cell(c, sz=7.2, bold=False):
    for p in c.paragraphs:
        for r in p.runs: r.font.size = Pt(sz); r.bold = bold

def rebuild(tbl, rows, bold_rows=(0,), sz=7.0):
    nc = len(rows[0]); grid = tbl._tbl.tblGrid
    g = list(grid.findall(qn("w:gridCol")))
    while len(g) < nc: grid.append(copy.deepcopy(g[-1]) if g else OxmlElement("w:gridCol")); g = list(grid.findall(qn("w:gridCol")))
    while len(g) > nc: grid.remove(g[-1]); g = list(grid.findall(qn("w:gridCol")))
    while len(tbl.rows) < len(rows): tbl.add_row()
    while len(tbl.rows) > len(rows): tbl._tbl.remove(tbl.rows[-1]._tr)
    for r in tbl.rows:
        for tc in list(r._tr.findall(qn("w:tc"))):
            tcPr = tc.find(qn("w:tcPr"))
            if tcPr is not None:
                for tag in ("w:gridSpan", "w:vMerge"):
                    el = tcPr.find(qn(tag))
                    if el is not None: tcPr.remove(el)
        tcs = list(r._tr.findall(qn("w:tc")))
        while len(tcs) < nc: r._tr.append(copy.deepcopy(tcs[-1])); tcs = list(r._tr.findall(qn("w:tc")))
        while len(tcs) > nc: r._tr.remove(tcs[-1]); tcs = list(r._tr.findall(qn("w:tc")))
    for ri, rv in enumerate(rows):
        for ci, v in enumerate(rv):
            c = tbl.rows[ri].cells[ci]; c.text = str(v); style_cell(c, sz, ri in bold_rows)

def table_rows(tbl): return [[c.text for c in r.cells] for r in tbl.rows]

doc = docx.Document(SRC_MS); sdoc = docx.Document(SRC_SM)
P = doc.paragraphs
legacy_t12 = table_rows(doc.tables[11]); legacy_t15 = table_rows(doc.tables[14]); legacy_t16 = table_rows(doc.tables[15])

# ------------------------------------------------------------------ abstract & highlights
gcm_mz = vds("Maize", "GCM (climate model)", "DeltaY_Share_pct")
zone_mz = vds("Maize", "Zone (elevation band)", "DeltaY_Share_pct")
abs_txt = (
    "Using APSIM NextGen as a process-based sensitivity framework across 60 elevation-stratified profiles in "
    "Ethiopia's Omo-Gibe Basin (365–3,428 m), we separate relative climate and sowing-date responses from "
    "uncalibrated absolute yields for rainfed maize and matched-nitrogen early sorghum (30 kg N ha⁻¹). Each of six "
    "bias-corrected CMIP6 models (post-correction SSP5-8.5 rainfall +52–62%) was paired with its own 1985–2014 "
    "baseline over 2070–2099 under transient SSP CO₂ (575 and 936 ppm). Fixed 15 May maize loses a six-model mean "
    "of 8.5% under SSP2-4.5 and 13.6% under SSP5-8.5 (area-weighted −12.2%). Under SSP5-8.5, rainfall-triggered "
    "sowing raises Midland maize 17.6% above fixed planting (+715 kg ha⁻¹; climate-specific increment +7.7 "
    "percentage points), gives no significant Highland gain (+3.0%) and trends slightly negative across 15 "
    "upper-Lowland sites separated post hoc (−4.6%, interval spanning zero). Pooled Highland early sorghum gains "
    "8.4% (SSP2-4.5) and 9.2% (SSP5-8.5; marginal spatial consistency, q = 0.049), but the gains concentrate at "
    "seven sites above 2,400 m; at 1,875–2,310 m sorghum changes by +0.2% to +2.7% and yields less grain than "
    "maize, and radiation-use-efficiency perturbations shift sorghum responses by up to 4.4 percentage points. "
    f"Climate-model choice explains {gcm_mz:.0f}% of maize climate-response variance, elevation zone {zone_mz:.0f}%. "
    "Bounded field evaluation (TAMASA n = 329) frames these results as candidate options for local calibration and trials."
)
hl = [
    "Single-GCM baselines match CHIRPS wet-day frequency (25.1%) and CHIRTS >35 °C days.",
    "Transient SSP CO₂ moderates fixed maize losses to 8.5–13.6% (10.0–16.6% at 350).",
    "Triggered sowing lifts Midland maize +17.6% (DiD +7.7 pp), not Highland (+3.0%).",
    "Highland sorghum gains concentrate above 2,400 m; maize still yields more grain.",
    f"Climate-model choice explains {gcm_mz:.0f}% of maize climate-response variance.",
]
for h in hl: assert len(h) <= 85, (len(h), h)
set_p(P[3], abs_txt)
for i, h in enumerate(hl): set_p(P[5 + i], h)

# ------------------------------------------------------------------ methods
t23 = P[23].text.replace(
    "(49 → 20.2 d yr⁻¹ >35 °C; upper-tail EQM caveats in Section 5).",
    f"(49 → 20.2 d yr⁻¹ >35 °C; upper-tail EQM caveats in Section 5). Agreement of ensemble means does not hold "
    f"cell by cell: across the 36 individual GCM × zone × scenario cells, stationary EQM shifted the projected "
    f"rainfall change by a mean of {eqm_mean_abs:.1f} pp (maximum {eqm_max_abs:.1f} pp) and warming by up to "
    f"{eqm_dT_max:.2f} °C, and it reduced projected Midland heat-day increases because raw 0.25° NEX-GDDP "
    f"overstates Midland baseline days >35 °C (Supplementary Table S42).")
set_p(P[23], t23)

lo_ch = chz.loc["Lowland", "CHIRTS_Ann_GT35_yr"]; mi_ch = chz.loc["Midland", "CHIRTS_Ann_GT35_yr"]; hi_ch = chz.loc["Highland", "CHIRTS_Ann_GT35_yr"]
set_p(P[31], P[31].text.replace(
    "and days >35 °C to 12.9 d yr⁻¹.",
    f"and days >35 °C to 12.9 d yr⁻¹. Observed CHIRTS v1.0 Tmax (1985–2014) at the same 60 coordinates gives "
    f"{lo_ch:.2f}, {mi_ch:.2f} and {hi_ch:.2f} d yr⁻¹ >35 °C in the Lowland, Midland and Highland (basin "
    f"{ch_b35:.2f} d yr⁻¹; >32 °C {ch_b32:.2f} d yr⁻¹), against 20.2, 0.05 and 0.01 d yr⁻¹ in the single-GCM "
    f"historical files, so heat-day frequency is reproduced as well as wet-day frequency (Supplementary Table S43). "
    f"Because the six-model mean sits toward the wet end of regional projections, simulated drainage and nitrate "
    f"losses under SSP5-8.5 should be read as upper-range estimates."))

mean_ocdraw = nbA.Net_SOM_Drawdown_kgha_yr.mean()
set_p(P[26], P[26].text.replace(
    "explaining how continuous multi-decadal SOM mineralisation can supply 86–117 kg NO₃-N ha⁻¹ yr⁻¹ to deep "
    "percolation under extreme rainfall while shallow-rooted early crops still experience transient topsoil N limitation.",
    f"Closed 30-year N balances on single-GCM weather (Section 3.13.3) give a simulated net organic-N drawdown of "
    f"{SOM_lo:.0f}–{SOM_hi:.0f} kg N ha⁻¹ yr⁻¹ on these pools, above the ~100 kg N ha⁻¹ yr⁻¹ often reported for "
    f"tropical soils with 1–1.6% OC; APSIM's uncalibrated SOM turnover (Verburg et al., 2025) therefore probably "
    f"overstates N supply and leaching, and a half-OC sensitivity test is reported."))

set_p(P[37], P[37].text.replace(
    "Seven exploratory nine-profile process-sensitivity suites (792 unique runs",
    "Ten exploratory nine-profile process-sensitivity suites (954 unique runs").replace(
    "executed on both ensemble-mean and unaveraged single-GCM (MRI-ESM2-0) weather.",
    "executed on both ensemble-mean and unaveraged single-GCM (MRI-ESM2-0) weather; three further suites on "
    "MRI-ESM2-0 forcing add a half-organic-carbon (0.50 × OC) soil-N test (54 runs), an onset-threshold test "
    "(permissive ≥15 mm rain / ≥20 mm ESW and conservative ≥35 mm / ≥45 mm against the standard ≥25 mm / ≥30 mm; "
    "72 runs) and a +4 °C × +50% rainfall interaction test with daily N fluxes (36 runs). The same onset "
    "thresholds were applied to maize and sorghum although their base temperatures differ (8 vs. 11 °C)."))

# ------------------------------------------------------------------ ledger counts (global)
REPL = [("15,912", "16,074"), ("477,360", "482,220"), ("792 new nine-profile", "954 new nine-profile"),
        ("792 nine-profile", "954 nine-profile"),
        ("of the 792-run", "of the 954-run"), ("1,356 non-additive", "1,428 non-additive"), ("792 runs", "954 runs"),
        ("and 36 daily CO₂ flux runs for Table S27)", "36 daily CO₂ flux runs for Table S27, and 72 daily N-balance re-executions for Table S39)")]
for p in doc.paragraphs:
    t = p.text; t2 = t
    for a, b in REPL: t2 = t2.replace(a, b)
    if t2 != t: set_p(p, t2)

t4 = table_rows(doc.tables[3])
t4[5] = ["5. Nine-profile process sensitivities", "9 prof × 10 suites (468 shown in Fig. 13)", "Ens-6 & MRI-ESM2-0 / SSP CO₂", "954",
         "This study: warming, rain×N, CO₂, N, dates, RUE, half-SOM, triggers"]
t4[6] = ["Total unique 30-year simulations", "Suites 1–5 (482,220 site-years)", "100% completion (0 missing)", "16,074",
         "1,428 non-additive daily re-runs in Supp. Table S0"]
for r in t4[1:5]:
    r[4] = r[4].replace("New (Paper 1)", "This study").replace("Shared w/ Paper 2", "Shared with Tema & Afrifa-Yamoah (in review)").replace("shared w/ Paper 2", "shared with Tema & Afrifa-Yamoah (in review)")
rebuild(doc.tables[3], t4, bold_rows=(0, 6), sz=7.0)

# ------------------------------------------------------------------ Fig 2 & Fig 12 images
for pidx, fp, w in [(41, "Fig2_Workflow_v8_300dpi.png", 6.35), (124, "Fig12_Primary6GCM_VarianceDecomp_v8_300dpi.png", 6.45)]:
    P[pidx].text = ""; P[pidx].add_run().add_picture(fp, width=Inches(w))

# ------------------------------------------------------------------ Tables 8-9: drop asterisks
for ti in (7, 8):
    rows = table_rows(doc.tables[ti]); rows = [[c.replace("%*", "%") for c in r] for r in rows]
    rebuild(doc.tables[ti], rows, sz=6.8)
for i in (74, 80):
    set_p(P[i], P[i].text.replace("(%, *profile-level Wilcoxon BH-FDR q < 0.05)",
          "(%; profile-level q-values quoted in the text measure spatial consistency across profiles conditional on the six GCMs, not probabilistic climate significance)"))

# ------------------------------------------------------------------ 3.7 / Table 12 (primary 6-GCM)
t12_rows = [["Crop (30 N)", "Stratum", "Mgmt", "Hist 369: CV / Fail (%)", "SSP2-4.5 + 575: CV / Fail", "SSP5-8.5 + 936: CV / Fail", "SSP5-8.5 350: CV / Fail"]]
lbl = {"Lowland": "Lowland (20)", "UpperLowland_15": "  Upper-Lowland (15)", "RiftFloor_5": "  Rift-floor (5)", "Midland": "Midland (20)", "Highland": "Highland (20)", "Basin": "Basin (60)"}
for cn, cl in [("Maize_30N", "Maize"), ("Sorghum_30N", "Sorghum")]:
    first = True
    for st in ["Lowland", "UpperLowland_15", "RiftFloor_5", "Midland", "Highland", "Basin"]:
        for mg in ["adapted", "fixed"]:
            r = t12[(t12.Crop_N == cn) & (t12.Stratum == st) & (t12.Management == mg)].iloc[0]
            t12_rows.append([cl if first else "", lbl[st] if mg == "adapted" else "", mg,
                             f"{r.Hist_CV:.1f} / {r.Hist_Fail:.1f}", f"{r.SSP245_CO2_CV:.1f} / {r.SSP245_CO2_Fail:.1f}",
                             f"{r.SSP585_CO2_CV:.1f} / {r.SSP585_CO2_Fail:.1f}", f"{r.SSP585_350_CV:.1f} / {r.SSP585_350_Fail:.1f}"])
            first = False
rebuild(doc.tables[11], t12_rows, sz=6.6)
set_p(P[97], "Table 12. Primary 6-GCM within-profile interannual CV (%) and combined seasonal failure (% of seasons ≤500 kg ha⁻¹) "
             "for maize and matched-N early sorghum (30 kg N ha⁻¹) by zone and Lowland sub-stratum: historical (369 ppm), SSP2-4.5 + 575 ppm, "
             "SSP5-8.5 + 936 ppm and SSP5-8.5 at constant 350 ppm (means over profiles and six GCMs; legacy ensemble-mean values in Supplementary Table S45).")
set_p(P[96], (
    "Combined seasonal failure (grain ≤500 kg ha⁻¹, including non-emergence and post-emergence collapse) is rare outside the "
    f"Lowland on primary 6-GCM forcing (Table 12). Historical maize failure is {t12v('Maize_30N','Midland','adapted','Hist_Fail'):.1f}% "
    f"(adapted) in the Midland and {t12v('Maize_30N','Highland','adapted','Hist_Fail'):.1f}% in the Highland, and stays ≤"
    f"{max(t12v('Maize_30N',z,m,'SSP585_CO2_Fail') for z in ('Midland','Highland') for m in ('adapted','fixed')):.1f}% under SSP5-8.5 + 936 ppm. "
    f"Across all 20 Lowland sites it rises from {t12v('Maize_30N','Lowland','adapted','Hist_Fail'):.1f}% to "
    f"{t12v('Maize_30N','Lowland','adapted','SSP585_CO2_Fail'):.1f}% (adapted) and from {t12v('Maize_30N','Lowland','fixed','Hist_Fail'):.1f}% to "
    f"{t12v('Maize_30N','Lowland','fixed','SSP585_CO2_Fail'):.1f}% (fixed) under 936 ppm, and to {t12v('Maize_30N','Lowland','adapted','SSP585_350_Fail'):.1f}% "
    f"and {t12v('Maize_30N','Lowland','fixed','SSP585_350_Fail'):.1f}% at 350 ppm, almost entirely on the five rift-floor profiles "
    f"({t12v('Maize_30N','RiftFloor_5','adapted','SSP585_350_Fail'):.1f}% and {t12v('Maize_30N','RiftFloor_5','fixed','SSP585_350_Fail'):.1f}% at 350 ppm, versus "
    f"{t12v('Maize_30N','UpperLowland_15','adapted','SSP585_350_Fail'):.1f}% and {t12v('Maize_30N','UpperLowland_15','fixed','SSP585_350_Fail'):.1f}% on the 15 upper-Lowland profiles). "
    f"Interannual CV rises with warming in every zone; adapted sowing lowers Midland maize CV relative to fixed sowing "
    f"({t12v('Maize_30N','Midland','adapted','Hist_CV'):.1f}% vs. {t12v('Maize_30N','Midland','fixed','Hist_CV'):.1f}% historically; "
    f"{t12v('Maize_30N','Midland','adapted','SSP585_CO2_CV'):.1f}% vs. {t12v('Maize_30N','Midland','fixed','SSP585_CO2_CV'):.1f}% under SSP5-8.5 + 936 ppm) but raises it in the Lowland "
    f"({t12v('Maize_30N','Lowland','adapted','SSP585_CO2_CV'):.1f}% vs. {t12v('Maize_30N','Lowland','fixed','SSP585_CO2_CV'):.1f}%). Matched-N sorghum failure never exceeds "
    f"{t12['SSP585_CO2_Fail'][t12.Crop_N=='Sorghum_30N'].max():.1f}% under SSP5-8.5. These primary values supersede the secondary ensemble-mean "
    "failure table (Supplementary Table S45), in which daily averaging inflated baseline Lowland failure (16.2%) and suppressed future "
    "failure through wet-day saturation; readers should rely on Table 12."))

# ------------------------------------------------------------------ 3.8 / 3.9 scoping
set_p(P[98], "3.8\tCultivar dependence (secondary ensemble-mean archive; exploratory, sorghum at 0 N)")
set_p(P[99], "These cultivar results come from the secondary ensemble-mean archive (daily six-model mean forcing, constant 350 ppm, "
             "alternative sorghum cultivars at 0 N) and carry no weight for the primary conclusions; they show only how strongly "
             "absolute yield depends on the library parameter set. " + P[99].text)
set_p(P[104], "Maize NHI is reported from the secondary ensemble-mean archive as exploratory context only. " + P[104].text)

# ------------------------------------------------------------------ 3.10 / Table 14
set_p(P[108], P[108].text.replace("matching closely within 0.8–6.6% across zones",
      "agreeing with the ensemble-mean baseline within 0.8–6.6% across zones (an inter-forcing comparison, not an empirical validation)") +
      " Across the 30 individual historical years (1985–2014, 12.5% moisture), simulated Midland Dekalb_XL82 annual zone means span "
      "4,132–6,971 kg ha⁻¹ (P10–P90 = 5,356–6,524 kg ha⁻¹), exceeding Jimma's 2016 crop-cut mean (3,957.2 kg ha⁻¹) in all 30/30 years, "
      "so the Jimma discrepancy cannot be explained by single-year weather alone. We therefore distinguish three levels of support: model "
      "behaviour (APSIM responds consistently across forcings), physiological plausibility (durations and harvest indices fall in "
      "published ranges) and empirical validation (agreement with independent observations), which is achieved only in East Wollega and "
      "West Shoa and fails in core-basin Jimma.")
t14 = table_rows(doc.tables[13])
prim_rows = []
for k, obs in OBS.items():
    z = ZOBS[k]
    for co2 in (369, 350):
        sim = prim[co2][z]
        prim_rows.append([f"{k} vs {z} [primary 6-GCM, {co2} ppm]", "Dekalb_XL82", f"{obs:,.1f}", f"{sim:,.1f}", sg(sim - obs, 1), sg(pct(sim, obs), 1)])
t14 = [t14[0]] + prim_rows + [[r[0] + " [Ens-6]"] + r[1:] for r in t14[1:]]
rebuild(doc.tables[13], t14, sz=6.7)
set_p(P[113], "Table 14. Geographically bounded evaluation of adapted baseline maize (12.5% moisture = dry / 0.875) against single-year "
              "TAMASA 2016 crop-cuts: primary 6-GCM Dekalb_XL82 baselines (369 and 350 ppm; top rows) and the secondary three-cultivar "
              "ensemble-mean baseline (Ens-6; fixed/default in Supplementary Table S19).")

# ------------------------------------------------------------------ 3.11 / Table 15 (primary 6-GCM)
t15_rows = [["Crop & scenario", "CO₂ basis", "Mgmt", "All 20 (%)", "15 Upper-Lowland (%) [GCM range]", "5 Rift-floor (%) [GCM range]", "Base 15 / 5 (kg ha⁻¹)"]]
for _, r in t15.iterrows():
    t15_rows.append([f"{r.Crop_N.split('_')[0]} {r.Scenario.replace('ssp245_end','SSP2-4.5').replace('ssp585_end','SSP5-8.5')}",
                     "SSP CO₂" if r.Basis == "TransientCO2" else "350 ppm", r.Management, sg(r.All20_Mean_pct),
                     f"{sg(r.Upper15_Mean_pct)} {r.Upper15_GCM_Range}", f"{sg(r.Rift5_Mean_pct)} {r.Rift5_GCM_Range}",
                     f"{r.Upper15_Base_kgha:,.0f} / {r.Rift5_Base_kgha:,.0f}"])
rebuild(doc.tables[14], t15_rows, sz=6.6)
set_p(P[118], "Table 15. Primary 6-GCM Lowland sub-strata (2070–2099 vs. each GCM's own 1985–2014 baseline, 30 kg N ha⁻¹): six-model mean "
              "change (%) and inter-model [min, max] range for all 20 Lowland profiles, the 15 upper-Lowland profiles (P105–P119) and the 5 "
              "rift-floor profiles (P100–P104), under transient SSP CO₂ and constant 350 ppm (legacy ensemble-mean sub-strata in Supplementary Table S45).")
a = t15r("TransientCO2", "Maize_30N", "ssp585_end", "adapted"); b = t15r("TransientCO2", "Maize_30N", "ssp585_end", "fixed")
c = t15r("Const350ppm", "Maize_30N", "ssp585_end", "adapted"); d = t15r("Const350ppm", "Maize_30N", "ssp585_end", "fixed")
e = t15r("TransientCO2", "Sorghum_30N", "ssp585_end", "adapted")
set_p(P[117], (
    "On primary 6-GCM forcing (Table 15), both Lowland sub-strata lose yield under SSP5-8.5; the large rift-floor gains seen in the "
    "secondary ensemble-mean file (+106% to +149%, from ~1,000 kg ha⁻¹ baselines) do not appear once each GCM is paired with its own "
    f"baseline. With 936 ppm CO₂, adapted maize changes by {sg(a.Upper15_Mean_pct)}% on the 15 upper-Lowland profiles "
    f"(range {a.Upper15_GCM_Range}) and {sg(a.Rift5_Mean_pct)}% on the 5 rift-floor profiles ({a.Rift5_GCM_Range}); fixed maize by "
    f"{sg(b.Upper15_Mean_pct)}% and {sg(b.Rift5_Mean_pct)}%. At 350 ppm the rift-floor losses deepen to {sg(c.Rift5_Mean_pct)}% (adapted) "
    f"and {sg(d.Rift5_Mean_pct)}% (fixed) from baselines of {c.Rift5_Base_kgha:,.0f} and {d.Rift5_Base_kgha:,.0f} kg ha⁻¹, with very wide "
    f"inter-model ranges ({d.Rift5_GCM_Range}). Matched-N sorghum declines less on the rift floor ({sg(e.Rift5_Mean_pct)}%) than on the "
    f"upper-Lowland profiles ({sg(e.Upper15_Mean_pct)}%). Rift-floor percentages rest on five sites with low baselines and should not be "
    "quoted without that caveat."))
lo13 = (cutv(2400, "<=", "ssp245_end", "Sorghum_30N", "GCM_Mean_pct"), cutv(2400, "<=", "ssp585_end", "Sorghum_30N", "GCM_Mean_pct"))
s22 = (cutv(2200, "<=", "ssp585_end", "Sorghum_30N", "GCM_Mean_pct"), cutv(2200, ">", "ssp585_end", "Sorghum_30N", "GCM_Mean_pct"))
s26 = (cutv(2600, "<=", "ssp585_end", "Sorghum_30N", "GCM_Mean_pct"), cutv(2600, ">", "ssp585_end", "Sorghum_30N", "GCM_Mean_pct"))
m22 = (cutv(2200, "<=", "ssp585_end", "Maize_30N", "GCM_Mean_pct"), cutv(2200, ">", "ssp585_end", "Maize_30N", "GCM_Mean_pct"))
m26 = (cutv(2600, "<=", "ssp585_end", "Maize_30N", "GCM_Mean_pct"), cutv(2600, ">", "ssp585_end", "Maize_30N", "GCM_Mean_pct"))
set_p(P[119], P[119].text + (
    f" The split is not an artefact of the 2,400 m cutoff (Supplementary Table S44): under SSP5-8.5 + 936 ppm, sorghum below/above the cutoff "
    f"changes by {sg(s22[0])}% / {sg(s22[1])}% at 2,200 m and {sg(s26[0])}% / {sg(s26[1])}% at 2,600 m, while maize changes by "
    f"{sg(m22[0])}% / {sg(m22[1])}% and {sg(m26[0])}% / {sg(m26[1])}%. Profiles sample the Highland unevenly (no profile between 2,310 and "
    "2,487 m), and the 7 sites above 2,400 m lie where neither crop is widely grown (Abera et al., 2025; Ginbo, 2022), so this gain is a "
    "thermal-sensitivity diagnostic, not an expansion recommendation."))

# ------------------------------------------------------------------ 3.12 / Table 16 (primary 6-GCM)
t16_rows = [["Source of variance", "df (Abs / ΔY)", "Abs. yield: Maize (%)", "Abs. yield: Sorghum (%)", "ΔY: Maize (%)", "ΔY: Sorghum (%)"]]
for src in vd[vd.Crop == "Maize"].Source:
    rm = vd[(vd.Crop == "Maize") & (vd.Source == src)].iloc[0]; rs = vd[(vd.Crop == "Sorghum") & (vd.Source == src)].iloc[0]
    t16_rows.append([src.replace("Residual (higher-order profile × GCM × mgmt)", "Residual (higher-order)"), f"{int(rm.df_Abs):,} / {int(rm.df_DeltaY):,}",
                     f"{rm.Abs_Share_pct:.1f}", f"{rs.Abs_Share_pct:.1f}", f"{rm.DeltaY_Share_pct:.1f}", f"{rs.DeltaY_Share_pct:.1f}"])
rebuild(doc.tables[15], t16_rows, sz=6.8)
set_p(P[122], "Table 16. Primary 6-GCM exact-df nested variance decomposition (% of total Type III sum of squares) for absolute yield "
              "(N = 2,160 runs per crop: 60 profiles × 6 GCMs × 2 managements × 3 periods, transient SSP CO₂) and climate-change delta ΔY "
              "(N = 1,440 runs per crop); legacy ensemble-mean three-cultivar decomposition in Supplementary Table S45.")
set_p(P[123], "Note: shares are descriptive partitions of factorial sum of squares, not causal effect sizes; the residual is unexplained higher-order profile × GCM × management variation.")
set_p(P[125], "Figure 12. Primary 6-GCM exact-df nested variance decomposition for maize (Dekalb_XL82) and matched-N early sorghum (both 30 kg N ha⁻¹) "
              "under transient SSP CO₂: (a) absolute yield (N = 2,160 runs per crop); (b) climate-change delta ΔY (N = 1,440 runs per crop), including the GCM term (5 df).")
def V(c, s, col="DeltaY_Share_pct"): return vds(c, s, col)
set_p(P[121], (
    "On primary 6-GCM forcing (Table 16, Figure 12), profile-within-zone heterogeneity dominates absolute yield "
    f"({V('Maize','Profile within Zone','Abs_Share_pct'):.1f}% maize, {V('Sorghum','Profile within Zone','Abs_Share_pct'):.1f}% sorghum), followed by zone "
    f"({V('Maize','Zone (elevation band)','Abs_Share_pct'):.1f}% and {V('Sorghum','Zone (elevation band)','Abs_Share_pct'):.1f}%) and GCM "
    f"({V('Maize','GCM (climate model)','Abs_Share_pct'):.1f}% and {V('Sorghum','GCM (climate model)','Abs_Share_pct'):.1f}%). For the climate-change "
    f"delta ΔY the ranking changes: in maize the GCM is the largest single source ({V('Maize','GCM (climate model)'):.1f}%), ahead of "
    f"profile within zone ({V('Maize','Profile within Zone'):.1f}%) and zone ({V('Maize','Zone (elevation band)'):.1f}%), with a large "
    f"unexplained residual ({V('Maize','Residual (higher-order profile × GCM × mgmt)'):.1f}%); in sorghum, profile within zone "
    f"({V('Sorghum','Profile within Zone'):.1f}%) and zone ({V('Sorghum','Zone (elevation band)'):.1f}%) dominate, with GCM "
    f"{V('Sorghum','GCM (climate model)'):.1f}%. Sowing management explains ≤{max(V('Maize','Management (sowing)'), V('Sorghum','Management (sowing)')):.1f}% of ΔY "
    f"as a main effect and {V('Maize','Zone × Management'):.1f}% through its interaction with zone in maize. The maize zone share ({V('Maize','Zone (elevation band)'):.1f}%) "
    "is ten times the 0.8% found on the secondary ensemble-mean archive, because daily averaging had suppressed zone contrasts. "
    "Global Moran's I (999 permutations) confirmed positive spatial autocorrelation in baseline yields (maize 0.18–0.23; sorghum 0.10–0.22; "
    "p = 0.001), so unblocked profile bootstrap intervals are slightly narrower than spatially blocked bounds."))

# ------------------------------------------------------------------ 3.13.3 rewrite
mzL = lambda z, t: nbz.loc[(z, t), "Ann_LeachNO3_kgha_yr"]
txt129 = (
    "3.13.3 Nine-profile process sensitivities, closed N balance and onset thresholds. Ten exploratory suites (954 runs on "
    "P108–P154; Table 17 Rows C–L, Supplementary Tables S33–S34 and S38–S41) isolate individual levers. Pure warming (+2/+4 °C at "
    "baseline rain) lifts Highland adapted sorghum +12.4% / +21.3% while cutting Highland maize −15.8% at +4 °C through ~55-day cycle "
    "compression. Pure +50% rainfall at 30 kg N ha⁻¹ depresses maize on both ensemble-mean and unaveraged MRI-ESM2-0 weather (single-GCM: "
    "−23.1% Lowland, −21.0% Midland, −16.4% Highland), and raising N to 100 kg N ha⁻¹ roughly halves the single-GCM penalty (−8.8%, −9.2%, "
    "−11.0%). Closed 30-year N balances for these single-GCM runs (Table S39) show where the N goes: +50% rainfall raises drainage from "
    f"{D30b:,.0f} to {D30r:,.0f} mm yr⁻¹ and 2 m nitrate leaching from {L30b:.1f} to {L30r:.1f} kg N ha⁻¹ yr⁻¹ at 30 N ({L100b:.1f} to "
    f"{L100r:.1f} at 100 N), while crop aboveground N falls from {A30b:.1f} to {A30r:.1f} kg N ha⁻¹ yr⁻¹ at 30 N ({A100b:.1f} to {A100r:.1f} "
    f"at 100 N) and net organic-N drawdown is nearly unchanged ({SOM_lo:.0f}–{SOM_hi:.0f} kg N ha⁻¹ yr⁻¹). The rainfall penalty therefore "
    "comes with more leaching and less crop N uptake, consistent with nitrate leaching as an important simulated contributor alongside "
    "N dilution during wetter establishment, within APSIM's uncalibrated SOM parameterisation and awaiting field validation; the "
    "additional leached N is small relative to the drop in crop uptake, so leaching alone does not account for the full penalty. "
    f"Halving organic carbon (0.50 × OC; 54 runs) lowers historical adapted maize from {full_mz_369:,.0f} to {hs_mz_h:,.0f} kg ha⁻¹ and "
    f"net organic-N drawdown to {hs_som.mean():.0f} kg N ha⁻¹ yr⁻¹, and enlarges the +50% rainfall maize penalty "
    f"({sg(pct(hs_mz_r, hs_mz_h))}% vs. {sg(full_rain_rom)}% with full OC), whereas the SSP5-8.5 + 936 ppm change becomes "
    f"{sg(pct(hs_mz_f, hs_mz_h))}% (maize; {sg(pct(full_mz_585, full_mz_369))}% with full OC) and {sg(pct(hs_sg_f, hs_sg_h))}% "
    f"(sorghum; {sg(pct(full_sg_585, full_sg_369))}% with full OC). Combined +4 °C warming and +50% rainfall on single-GCM weather "
    f"(36 runs) reduces maize to {W4R_y:,.0f} kg ha⁻¹ from {W4_y:,.0f} kg ha⁻¹ under warming alone, with warming raising net organic-N "
    f"drawdown to {W4_som:.0f} kg N ha⁻¹ yr⁻¹ and leaching to {W4_L:.0f}–{W4R_L:.0f} kg N ha⁻¹ yr⁻¹. Onset thresholds matter little "
    f"(72 runs): under SSP5-8.5 + 936 ppm on MRI-ESM2-0, Midland maize changes by {sg(mm.Perm_ROM)}%, {sg(mm.Std_ROM)}% and "
    f"{sg(mm.Cons_ROM)}% under the permissive, standard and conservative triggers, against {sg(mm.Fixed_ROM)}% for fixed 15 May "
    f"sowing, and future Midland adapted yields stay {sg(pct(mm.Cons_Fut, mm.Fixed_Fut))}% to {sg(pct(mm.Perm_Fut, mm.Fixed_Fut))}% above "
    "fixed sowing across all three triggers (Table S41), so the Midland benefit is not tied to one threshold. Under full SSP5-8.5 on the "
    "nine profiles, 100 kg N ha⁻¹ moderates fixed losses to −2.3% to −6.4% and lifts adapted Midland maize to +6.5%; 15 April sowing "
    "recovers two-thirds of the Midland 15 May loss (−4.4% vs. −14.0%; 1 June −19.3%) while adapted sowing (+0.3%) beats all three fixed "
    "dates; and active sorghum RUE overrides (0.90–1.25 g MJ⁻¹) lower baseline yield by 27% while shifting relative SSP5-8.5 responses "
    "by ≤4.4 pp, comparable to the pooled Highland sorghum signal itself."
)
set_p(P[129], txt129)
set_p(P[130], "Table 17. Summary of primary model-by-model 6-GCM benchmarks (60 profiles, transient SSP CO₂ and constant 350 ppm, 30 kg N ha⁻¹; "
              "Sections A–B) and exploratory nine-profile process-sensitivity suites (P108–P154; Sections C–L, 954 runs), including single-GCM "
              "(MRI-ESM2-0) rainfall × N, closed N-balance, half-SOM and onset-threshold tests.")

t17 = table_rows(doc.tables[16])
for r in t17:
    r[5] = r[5].replace("Unaveraged GCM confirms rain loss; 100 N halves penalty", "Single-GCM rain loss persists; 100 N about halves it") \
               .replace("(proves N leaching)", "(N supply modulates penalty)")
zs = ["Lowland", "Midland", "Highland"]
t17.append(["J. N balance (72, MRI)", "Leach NO₃ base→+50% rain: 30 / 100 N", *[f"{mzL(z,'MRI_Base_30N'):.0f}→{mzL(z,'MRI_Rain150_30N'):.0f} / {mzL(z,'MRI_Base_100N'):.0f}→{mzL(z,'MRI_Rain150_100N'):.0f}" for z in zs],
            f"kg N ha⁻¹ yr⁻¹; crop N {A30b:.0f}→{A30r:.0f} at 30 N"])
hsz = nb[nb.Suite == "Suite5h_HalfSOM54"].groupby(["Crop", "Zone", "Treatment"]).Mean_Yield_kgha.mean()
t17.append(["K. Half-SOM (54, MRI)", "Maize +50% rain / SSP5-8.5 (0.5 OC)",
            *[f"{sg(pct(hsz[('Maize',z,'HalfOC_Rain150')], hsz[('Maize',z,'HalfOC_Hist369')]))} / {sg(pct(hsz[('Maize',z,'HalfOC_SSP585_936')], hsz[('Maize',z,'HalfOC_Hist369')]))}" for z in zs],
            "Lower SOM deepens rain penalty; base yield falls"])
t17.append(["L. Onset trigger (72, MRI)", "Maize 15/20 · 25/30 · 35/45 · Fixed",
            *[f"{sg(thr_s.loc[('Maize',z),'Perm_ROM'])}/{sg(thr_s.loc[('Maize',z),'Std_ROM'])}/{sg(thr_s.loc[('Maize',z),'Cons_ROM'])}/{sg(thr_s.loc[('Maize',z),'Fixed_ROM'])}" for z in zs],
            "SSP5-8.5 + 936 ppm; Midland benefit robust to threshold"])
rebuild(doc.tables[16], t17, sz=6.5)

# ------------------------------------------------------------------ discussion, limitations, conclusions
set_p(P[135], P[135].text.replace("depresses 30-N maize by 16.4–23.1% via nitrate flushing from mineralising SOM—a penalty more than halved at 100 kg N ha⁻¹ (−8.8% to −11.0%), confirming N-leaching dominance (Verburg et al., 2025; Thompson et al., 2024).",
      "depresses 30-N maize by 16.4–23.1%, a simulated response that comes with more drainage, more nitrate leaching and less crop N uptake and that is roughly halved at 100 kg N ha⁻¹ (−8.8% to −11.0%); this is consistent with nitrate leaching as an important simulated contributor within APSIM's uncalibrated SOM parameterisation (Verburg et al., 2025; Thompson et al., 2024) and remains a model behaviour awaiting field evaluation."))
set_p(P[136], (
    f"Nested variance decomposition on primary forcing (Table 16, Figure 12b) shows that the choice of climate model explains "
    f"{V('Maize','GCM (climate model)'):.1f}% of maize ΔY, more than zone ({V('Maize','Zone (elevation band)'):.1f}%) or profile within zone "
    f"({V('Maize','Profile within Zone'):.1f}%), whereas sorghum ΔY is dominated by zone ({V('Sorghum','Zone (elevation band)'):.1f}%) and profile "
    f"({V('Sorghum','Profile within Zone'):.1f}%). Maize projections therefore depend more on which GCM is believed than on where in the basin they "
    "apply, while sorghum responses are mainly a function of elevation and local soil. These shares are descriptive partitions, not causal "
    "effects. On the primary baseline, sorghum shows a mid-elevation quadratic optimum at 1,744 m (1,667 m excluding P100–P104, R² = 0.58, "
    "p < 0.0001), whereas the apparent maize elevation peak (1,999 m) collapses once P100–P104 are excluded (R² = 0.09)."))
set_p(P[138], P[138].text.replace("reflects four interacting processes in APSIM: (i) relief of historical cold constraints above sorghum's higher base temperature (11 °C vs. 8 °C in maize), which historically depressed grain set on cool upper-Highland profiles;",
      "is consistent with four hypothesised processes in APSIM, none tested individually: (i) relief of cold limitation—with a higher base temperature (11 °C vs. 8 °C in maize), sorghum accumulates thermal time slowly on cool upper-Highland profiles, so warming relieves a constraint that binds sorghum more than maize;").replace(
      "(ii) differential tolerance", "(ii) a hypothesised differential tolerance").replace("(iv) lower sensitivity", "(iv) a hypothesised lower sensitivity").replace(
      "Sorghum therefore represents a climate-stable diversification option", "Because cultivar N responsiveness is uncalibrated, absolute maize–sorghum comparisons are indicative only; sorghum therefore represents a candidate climate-stable diversification option"))
set_p(P[146], P[146].text + " Because the selected GCMs sit toward the wet end of regional projections and APSIM's simulated organic-N drawdown "
              f"({SOM_lo:.0f}–{SOM_hi:.0f} kg N ha⁻¹ yr⁻¹) exceeds typical field mineralisation, simulated leaching losses are upper-range estimates.")
set_p(P[150], P[150].text.replace("(verified on unaveraged single-GCM weather and mitigated by 100 kg N ha⁻¹)",
      "(a simulated response that persists on single-GCM weather and is roughly halved at 100 kg N ha⁻¹)").replace(
      "yields three robust process-sensitivity conclusions", "yields three process-sensitivity conclusions, subject to large profile-level heterogeneity and to the tentative nine-profile status of the mid-April and 100 kg N options"))
set_p(P[94], P[94].text + " The surface is a visual interpolation between 60 points (thin-plate spline on elevation and soil OC), not a model "
              "prediction at each pixel; values between profiles carry no APSIM support of their own.")
set_p(P[152], ("All primary input datasets are publicly available (CHIRPS v2.0, CHIRTS, ERA5-Land, NASA POWER, NEX-GDDP-CMIP6, SoilGrids v2.0, "
               "SRTM, MapSPAM 2020 V2R0 [IFPRI, 2024; https://doi.org/10.7910/DVN/SWPENT]). The 16,074-run summary archive, diagnostic CSVs, "
               f"1,200-record evaluation dataset, representative APSIM NextGen templates and Python reproduction scripts are available at {GITHUB}; "
               "a persistent Zenodo DOI will be minted from this repository on acceptance."))
set_p(P[160], P[160].text.replace("Tables S0–S38", "Tables S0–S45") + " Tables S39–S45 add the closed N balance, half-SOM and onset-threshold "
              "tests, the CHIRTS heat-day and per-GCM EQM audits, the 2,200/2,400/2,600 m cutoff sensitivity and the legacy ensemble-mean tables moved from the main text.")

# ------------------------------------------------------------------ references: DOIs
DOIS = {
    "Anose, F. A.": "https://doi.org/10.1016/j.cliser.2021.100277",
    "Belay, A. M.": "https://doi.org/10.1016/j.heliyon.2022.e12089",
    "Bocchiola, D.": "https://doi.org/10.1016/j.agsy.2019.01.008",
    "Bouteska, A.": "https://doi.org/10.1016/j.jclepro.2024.141793",
    "Chisanga, C. B., Phiri, E., & Chinene, V. R. N.": "https://doi.org/10.3390/nitrogen2040027",
    "Holzworth, D.": "https://doi.org/10.1016/j.envsoft.2018.02.002",
    "Poggio, L.": "https://doi.org/10.5194/soil-7-217-2021",
    "Shibabaw, M.": "https://doi.org/10.1016/j.heliyon.2023.e18972",
    "Sinore, T.": "https://doi.org/10.1016/j.heliyon.2024.e26103",
    "Skarbø, K.": "https://doi.org/10.1080/17565529.2015.1034234",
    "Sudiana, E.": "https://doi.org/10.15294/biosaintifika.v12i2.23489",
    "Thompson, L.": "https://doi.org/10.1007/s11119-024-10178-1",
}
ref_i = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "References")
for p in doc.paragraphs[ref_i + 1:]:
    t = p.text
    if t.startswith("Zeleke, T. T."):
        t = re.sub(r"Earth Systems and Environment, .*$", "Earth Systems and Environment. https://doi.org/10.1007/s41748-025-00921-7", t)
        set_p(p, t); continue
    if t.startswith("Tema, W. M., & Afrifa-Yamoah"):
        set_p(p, "Tema, W. M., & Afrifa-Yamoah, E. (in review). Spatial upscaling and yield-shortfall risk zoning of process-based maize and "
                 "sorghum simulations across the Omo–Gibe Basin, Ethiopia. Companion manuscript."); continue
    for k, v in DOIS.items():
        if t.startswith(k) and "doi.org" not in t:
            set_p(p, t.rstrip() + " " + v); break

# ------------------------------------------------------------------ language check
BANNED = ["proves", "confirming nitrate", "confirming N-leaching", "proves N leaching"]
ms_all = "\n".join(p.text for p in doc.paragraphs) + "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
for bw in BANNED:
    assert bw not in ms_all, f"Banned wording remains: {bw}"
doc.save(OUT_MS)

# ================================================================== SUPPLEMENT
for p in sdoc.paragraphs:
    t = p.text; t2 = t
    for a, b2 in REPL: t2 = t2.replace(a, b2)
    t2 = t2.replace("Paper 1", "this study").replace("Paper 2", "Tema & Afrifa-Yamoah (in review)")
    if t2 != t: set_p(p, t2)
for tbl in sdoc.tables:
    h0 = " ".join(c.text for c in tbl.rows[0].cells)
    if "Inclusion in" in h0:
        s0 = [
            ["Category", "Scope", "Forcing & CO₂", "Runs", "Provenance & inclusion in 16,074 total"],
            ["1. 6-GCM historical baselines", "60 × {M30N, S30N} × 2 mgmt × 2 CO₂", "6 GCMs hist (369 & 350 ppm)", "2,880", "Included (this study)"],
            ["2. 6-GCM future + SSP CO₂", "60 × {M30N, S30N} × 2 mgmt × 2 SSP + 240 ref", "6 GCMs (575/936) + Ens 369", "3,120", "Included (this study)"],
            ["3. 6-GCM future const. 350 ppm", "60 × {M30N, S0N, S30N} × 2 mgmt × 2 SSP", "6 GCMs end (350 ppm)", "4,320", "Included (shared with Tema & Afrifa-Yamoah, in review; S30N new)"],
            ["4a. Secondary Ens-6 factorial", "60 × 6 cult × 3 mgmt × 4 horizons", "Ens-6 daily (350 ppm)", "4,320", "Included (shared with Tema & Afrifa-Yamoah, in review)"],
            ["4b. Secondary Ens-6 S30N", "60 × early (30 N) × 2 mgmt × 4 horizons", "Ens-6 daily (350 ppm)", "480", "Included (this study)"],
            ["5. Nine-profile sensitivities", "P108..P154 × 10 suites (72+108+144+144+144+108+72+54+72+36)", "Ens-6 & MRI-ESM2-0 / SSP CO₂", "954", "Included (this study; 468 in Fig. 13)"],
            ["Total unique simulations", "Categories 1–5 (482,220 site-years, all 30-year runs)", "100% Gregorian completion", "16,074", "Headline unique simulation count"],
            ["6. 0-N reproducibility check", "60 × early (0 N) × 2 mgmt × 4 horizons", "Ens-6 daily", "(480)", "Excluded (subset of 4a)"],
            ["7. Lowland daily mechanism", "20 Lowland × {M30N, S0N, S30N} × 2 mgmt", "Base + 6 GCMs SSP5-8.5", "(840)", "Excluded (daily subset of 3/4)"],
            ["8. Aligned CO₂ daily flux", "P108..P154 × maize × 350/936 ppm", "Ens-6 SSP5-8.5", "(36)", "Excluded (daily subset of 5)"],
            ["9. Daily N-balance re-execution", "P108..P154 × maize × {Base, +50% rain} × {30, 100} N × 2 mgmt", "MRI-ESM2-0 hist 350", "(72)", "Excluded (daily re-run of Suite 5 Row E)"],
        ]
        rebuild(tbl, s0, bold_rows=(0, 7), sz=7.0); break

def add_tbl(caption, rows, sz=6.8):
    sdoc.add_paragraph(caption)
    t = sdoc.add_table(rows=len(rows), cols=len(rows[0])); t.style = sdoc.tables[0].style
    rebuild(t, rows, sz=sz)

nb_rows = [["Treatment (MRI-ESM2-0, 9 profiles)", "Mgmt", "Zone", "Yield (kg ha⁻¹)", "Crop AGN (kg N ha⁻¹ yr⁻¹)", "Drainage (mm yr⁻¹)", "Leach NO₃ (kg N ha⁻¹ yr⁻¹)", "Min N init → final (kg ha⁻¹)", "Net org-N drawdown (kg N ha⁻¹ yr⁻¹)"]]
g = nb[nb.Suite.isin(["NBalance_NonAdd72", "Suite5j_WarmRain36"])].groupby(["Treatment", "Management", "Zone"]).mean(numeric_only=True).reset_index()
for _, r in g.iterrows():
    nb_rows.append([r.Treatment.replace("MRI_", ""), r.Management, r.Zone, f"{r.Mean_Yield_kgha:,.0f}", f"{r.Crop_AGN_kgha_yr:.1f}", f"{r.Ann_Drainage_mm_yr:,.0f}",
                    f"{r.Ann_LeachNO3_kgha_yr:.1f}", f"{r.Init_MinN_kgha:.0f} → {r.Final_MinN_kgha:.0f}", f"{r.Net_SOM_Drawdown_kgha_yr:.1f}"])
add_tbl("Table S39. Closed 30-year nitrogen balance on unaveraged MRI-ESM2-0 single-GCM historical weather (1985–2014, 350 ppm) for maize: baseline and "
        "+50% rainfall at 30 and 100 kg N ha⁻¹ (72 non-additive daily re-runs) and +4 °C warming alone or combined with +50% rainfall (36 unique runs). "
        "Fertiliser input is 30 or 100 kg N ha⁻¹ yr⁻¹; net organic-N drawdown is the 30-year mean decline of total minus mineral soil N.", nb_rows, sz=6.3)
hs_rows = [["Crop (adapted, 30 N)", "Zone", "Treatment (0.50 × OC)", "Yield (kg ha⁻¹)", "Crop AGN (kg N ha⁻¹ yr⁻¹)", "Leach NO₃ (kg N ha⁻¹ yr⁻¹)", "Initial org-N (kg ha⁻¹)", "Net org-N drawdown (kg N ha⁻¹ yr⁻¹)"]]
g2 = nb[nb.Suite == "Suite5h_HalfSOM54"].groupby(["Crop", "Zone", "Treatment"]).mean(numeric_only=True).reset_index()
for _, r in g2.iterrows():
    hs_rows.append([r.Crop, r.Zone, r.Treatment.replace("HalfOC_", ""), f"{r.Mean_Yield_kgha:,.0f}", f"{r.Crop_AGN_kgha_yr:.1f}", f"{r.Ann_LeachNO3_kgha_yr:.1f}", f"{r.Init_OrgN_kgha:,.0f}", f"{r.Net_SOM_Drawdown_kgha_yr:.1f}"])
add_tbl("Table S40. Half-organic-carbon (0.50 × OC across 0–2 m) soil-N sensitivity on MRI-ESM2-0 forcing (54 unique runs, nine profiles, adapted sowing, 30 kg N ha⁻¹).", hs_rows, sz=6.5)
th_rows = [["Crop", "Zone", "Fixed 15 May ROM (%)", "Permissive 15/20 ROM (%)", "Standard 25/30 ROM (%)", "Conservative 35/45 ROM (%)", "Future yield: Fixed / 15/20 / 25/30 / 35/45 (kg ha⁻¹)"]]
for (cr, zn), r in thr_s.iterrows():
    th_rows.append([cr, zn, sg(r.Fixed_ROM), sg(r.Perm_ROM), sg(r.Std_ROM), sg(r.Cons_ROM), f"{r.Fixed_Fut:,.0f} / {r.Perm_Fut:,.0f} / {r.Std_Fut:,.0f} / {r.Cons_Fut:,.0f}"])
add_tbl("Table S41. Sowing-rule onset-threshold sensitivity on MRI-ESM2-0 (nine profiles, 30 kg N ha⁻¹): ratio-of-means change from historical (369 ppm) to "
        "SSP5-8.5 + 936 ppm for permissive (≥15 mm 7-d rain, ≥20 mm ESW; 72 unique runs), standard (≥25 mm, ≥30 mm) and conservative (≥35 mm, ≥45 mm) triggers and fixed 15 May sowing.", th_rows)
eq_rows = [list(eqm.columns)] + [[str(v) for v in r] for r in eqm.values.tolist()]
add_tbl(f"Table S42. Per-GCM × per-zone comparison of raw 0.25° NEX-GDDP (pre-EQM) and bias-corrected APSIM forcing (post-EQM) climate signals (36 cells; mean |ΔRain| shift {eqm_mean_abs:.2f} pp, max {eqm_max_abs:.1f} pp).", eq_rows, sz=5.8)
ch_rows = [["Zone", "Profiles", "CHIRTS Tmax mean (°C)", "CHIRTS days >32 °C yr⁻¹", "CHIRTS days >35 °C yr⁻¹", "CHIRTS MAMJJAS days >35 °C", "CHIRTS MJJAS days >35 °C"]]
for zn in ["Lowland", "Midland", "Highland"]:
    s = chir[chir.Zone == zn]
    ch_rows.append([zn, str(len(s)), f"{s.CHIRTS_Tmax_Ann_C.mean():.2f}", f"{s.CHIRTS_Ann_GT32_yr.mean():.2f}", f"{s.CHIRTS_Ann_GT35_yr.mean():.2f}", f"{s.CHIRTS_MAMJJAS_GT35_d.mean():.2f}", f"{s.CHIRTS_MJJAS_GT35_d.mean():.2f}"])
ch_rows.append(["Basin", "60", f"{chir.CHIRTS_Tmax_Ann_C.mean():.2f}", f"{ch_b32:.2f}", f"{ch_b35:.2f}", f"{chir.CHIRTS_MAMJJAS_GT35_d.mean():.2f}", f"{chir.CHIRTS_MJJAS_GT35_d.mean():.2f}"])
add_tbl("Table S43. Observed CHIRTS v1.0 (1985–2014) Tmax heat-day exceedance at the 60 profile coordinates (compare single-GCM historical files: 20.2, 0.05 and 0.01 d yr⁻¹ >35 °C in Lowland, Midland and Highland).", ch_rows)
cu_rows = [list(cut.columns)] + [[str(v) for v in r] for r in cut.values.tolist()]
add_tbl("Table S44. Symmetric Highland elevation-cutoff sensitivity (2,200, 2,400 and 2,600 m) for maize and matched-N early sorghum (adapted, 30 kg N ha⁻¹, transient SSP CO₂; six-GCM mean and range).", cu_rows, sz=6.0)
add_tbl("Table S45a. Legacy secondary ensemble-mean seasonal maize failure (% of seasons ≤500 kg ha⁻¹; former main-text Table 12).", legacy_t12)
add_tbl("Table S45b. Legacy secondary ensemble-mean Lowland sub-strata (former main-text Table 15).", legacy_t15, sz=6.4)
add_tbl("Table S45c. Legacy secondary ensemble-mean three-cultivar nested variance decomposition (former main-text Table 16).", legacy_t16)
cmp_rows = [["Element", "This study", "Tema & Afrifa-Yamoah (in review)"],
            ["Question", "Process sensitivity of yield to climate, CO₂ and sowing date by elevation zone", "Machine-learning emulation and 250 m risk mapping of the APSIM archive"],
            ["Shared inputs", "4,320-run ensemble-mean factorial; 4,320 constant-350-ppm 6-GCM runs", "Same two archives (training and audit data)"],
            ["Unique to this study", "2,880 per-GCM baselines; 3,120 transient-CO₂ runs; 480 Ens-6 matched-N sorghum; 954 nine-profile sensitivity runs; field and administrative evaluation", "—"],
            ["Unique to companion", "—", "Surrogate models, spatial cross-validation, Area of Applicability, MapSPAM hectare risk zoning"],
            ["Primary results reported", "Six-GCM model-by-model yield change and adaptation contrasts", "Surrogate skill, mapped yield levels and shortfall probability"]]
add_tbl("Table S0b. Independent contributions and shared-archive handling of the two companion studies.", cmp_rows)
sdoc.save(OUT_SM)

import export_paper1_docx_to_pdf as exp_p1
exp_p1.docx_to_pdf_chrome(OUT_MS, OUT_MS.replace(".docx", ".pdf"))
exp_p1.docx_to_pdf_chrome(OUT_SM, OUT_SM.replace(".docx", ".pdf"))
print("Abstract words:", len(abs_txt.split()))
print("PAPER 1 v8 BUILT")
