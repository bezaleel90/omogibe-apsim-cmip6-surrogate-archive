# -*- coding: utf-8 -*-
"""
Build Final Submission-Ready Paper 1 Version 9:
  - Fig2_Workflow_v9_300dpi.png (16,344 unique sims = 490,680 site-years; 1,224 9-profile runs)
  - Manuscript_v9_Validated.{docx, pdf}
  - Supplementary_Material_v9_Validated.{docx, pdf}

Addresses EVERY single substantive, statistical, cross-reference, numbering, visual, and editorial point
across all three referee evaluations of Manuscript_v8_Validated.pdf (zero fabrication).
"""
import os, copy, re
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import docx
from docx.shared import Pt, Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SRC_MS, SRC_SM = "Manuscript_v8_Validated.docx", "Supplementary_Material_v8_Validated.docx"
OUT_MS, OUT_SM = "Manuscript_v9_Validated.docx", "Supplementary_Material_v9_Validated.docx"
D8, D9 = "P1_Diagnostics_v8", "P1_Diagnostics_v9"
GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
M = "−"

# ------------------------------------------------------------------ 1. REGENERATE FIG 2 v9 (16,344 runs)
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans", "Arial"], "savefig.dpi": 300, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(10.5, 4.02), dpi=300)
ax.set_xlim(0, 10.6); ax.set_ylim(0, 4.22); ax.axis("off")
def draw_box(x, y, w, h, title, body, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12", facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=2))
    ax.text(x + w/2, y + h - 0.19, title, ha="center", va="top", fontsize=9.0, fontweight="bold", color="#1A2634", zorder=3)
    ax.text(x + w/2, y + h - 0.49, body, ha="center", va="top", fontsize=7.55, color="#26323F", linespacing=1.34, zorder=3)
draw_box(0.18, 2.30, 3.04, 1.66, "Inputs",
         "CHIRPS v2.0, CHIRTS, ERA5-Land\nNEX-GDDP-CMIP6 (6 GCMs, hist+fut)\nSoilGrids v2.0 (2 m), SRTM,\nMapSPAM 2020 V2R0 (IFPRI, 2024)",
         fc="#EDF3F8", ec="#2B6A94")
draw_box(3.78, 2.30, 3.04, 1.66, "Experimental design",
         "60 profiles, 3 elevation zones\nModel-by-model hist vs. future\nLead: transient SSP CO₂ (369→575/936)\n+ 6-GCM ΔT/ΔP, spin-up & trigger tests",
         fc="#EDF6F4", ec="#4A9386")
draw_box(7.38, 2.30, 3.04, 1.66, "APSIM NextGen (16,344 runs)",
         "2,880 6-GCM historical (1985–2014)\n+ 7,440 6-GCM future (SSP CO₂ & 350)\n+ 4,800 secondary Ens-6 runs\n+ 1,224 9-prof suites (18 × 50-yr)",
         fc="#FBF0ED", ec="#B5432E")
draw_box(0.18, 0.20, 3.04, 1.64, "Quality & ledger control",
         "100% completion (490,680 site-years)\n0 Tmax < Tmin (1,320 unique series)\nCHIRPS wet-day & CHIRTS >35 °C check\nClosed N balance (leach + denit)",
         fc="#F4F0F8", ec="#7B5EA7")
draw_box(3.78, 0.20, 3.04, 1.64, "Three-tier paired metrics",
         "Model-by-model ROM (%) & ΔY\nDirect Ad/Fx future ratio & DiD\nViability cutoffs (2.2/2.4/2.6 km)\nMapSPAM area-weighted basin",
         fc="#FBF6EB", ec="#DDA032")
draw_box(7.38, 0.20, 3.04, 1.64, "Uncertainty & evaluation",
         "Inter-GCM spread & LOGO / Mod-4\nPaired spatial boot CI & BH-FDR\nTAMASA (n=329), CSA & HarvestStat",
         fc="#EDF2F6", ec="#234E70")
akw = dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color="#26323F", lw=1.35)
ax.annotate("", xy=(3.70, 3.13), xytext=(3.30, 3.13), arrowprops=akw)
ax.annotate("", xy=(7.30, 3.13), xytext=(6.90, 3.13), arrowprops=akw)
ax.annotate("", xy=(8.90, 1.90), xytext=(8.90, 2.24), arrowprops=akw)
ax.text(9.05, 2.07, "archive", ha="left", va="center", fontsize=8.2, style="italic", color="#26323F")
ax.annotate("", xy=(6.90, 1.02), xytext=(7.30, 1.02), arrowprops=akw)
ax.annotate("", xy=(3.30, 1.02), xytext=(3.70, 1.02), arrowprops=akw)
fig.savefig("Fig2_Workflow_v9_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.08)
fig.savefig("Fig2_Workflow_v9_300dpi.pdf", bbox_inches="tight", pad_inches=0.08)
plt.close(fig)

# ------------------------------------------------------------------ 2. LOAD ALL v9 VERIFIED CSVs
logo = pd.read_csv(os.path.join(D9, "P1_v9_LOGO_and_Moderate4_GCM_Sensitivity.csv"))
dfac = pd.read_csv(os.path.join(D9, "P1_v9_6GCM_DeltaFactorial_Summary.csv"))
cnb  = pd.read_csv(os.path.join(D9, "P1_v9_TrueClosedNBalance_WithDenit_45runs.csv"))
drft = pd.read_csv(os.path.join(D9, "P1_v9_FullNBalance_Denit_and_30yrDrift.csv"))
spin = pd.read_csv(os.path.join(D9, "P1_v9_SpinUp20yr_Comparison.csv"))
acct = pd.read_csv(os.path.join(D9, "P1_v9_ACCESS_WetEnd_TriggerSensitivity_36runs.csv"))
eqm  = pd.read_csv(os.path.join(D8, "P1_v8_PerGCM_Pre_vs_Post_EQM_36rows.csv"))
chir = pd.read_csv(os.path.join(D8, "P1_v8_CHIRTS_HeatExceedance_60Profiles.csv"))
cut  = pd.read_csv(os.path.join(D8, "P1_v8_Highland_Cutoff_Sensitivity_2200_2400_2600.csv"))
thrs = pd.read_csv(os.path.join(D8, "P1_v8_SowingRule_Threshold_Summary.csv"))

cnb_m = cnb.groupby("Treatment")[["Yield","N_Fert","Crop_AGN","GrainN_Export","Drain_mm","LeachNO3","DenitN","Net_OrgN_Drawdown","dSystemN_yr","MassBal_Resid"]].mean()
dr_m  = drft.groupby("Treatment")[["Yield_Mean","Yield_Dec1","Yield_Dec3","Yield_Slope_kgha_yr","OrgN_Loss_pct","Net_OrgN_Drawdown_yr"]].mean()

def sg(v, d=1):
    v = round(float(v), d)
    if abs(v) < 0.5 * 10**(-d): return f"{0:.{d}f}"
    return (f"{M}{abs(v):,.{d}f}" if v < 0 else f"+{v:,.{d}f}")

def set_p(p, txt):
    if p.runs:
        r0 = p.runs[0]; fn, fs, fb = r0.font.name, r0.font.size, r0.bold
        p.text = txt
        if p.runs:
            p.runs[0].font.name = fn; p.runs[0].font.size = fs; p.runs[0].bold = fb; p.runs[0].italic = False
    else:
        p.text = txt

def style_cell(c, sz=7.1, bold=False):
    for p in c.paragraphs:
        for r in p.runs: r.font.size = Pt(sz); r.bold = bold

def rebuild(tbl, rows, bold_rows=(0,), sz=6.9):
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

def trows(tbl): return [[c.text for c in r.cells] for r in tbl.rows]

doc = docx.Document(SRC_MS); sdoc = docx.Document(SRC_SM)
P = doc.paragraphs

# ------------------------------------------------------------------ 3. ABSTRACT & HIGHLIGHTS (CONCISE, BALANCED, ZERO OVERCLAIM)
abs_v9 = (
    "Using APSIM NextGen as an uncalibrated process-based sensitivity framework across 60 elevation-stratified profiles in "
    "Ethiopia's Omo-Gibe Basin (365–3,428 m), we separate relative climate and sowing-date responses from absolute yields "
    "for rainfed maize and matched-nitrogen early sorghum (30 kg N ha⁻¹). Six bias-corrected CMIP6 models (post-correction "
    "SSP5-8.5 rainfall +52–62%) were paired individually against each model's own 1985–2014 baseline over 2070–2099 under "
    "transient SSP CO₂ (575 and 936 ppm). Fixed 15 May maize declines across profiles by a six-model mean of 8.5% under "
    "SSP2-4.5 and 13.6% under SSP5-8.5 (area-weighted −12.2%; −9.0% excluding the two warmest/wettest GCMs). Under SSP5-8.5, "
    "rainfall-triggered sowing lifts Midland maize 17.6% above fixed planting (+715 kg ha⁻¹; climate-specific increment +7.7 "
    "percentage points; +15.6% excluding hot/wet GCMs), gives no consistent Highland gain (+3.0%), and trends slightly negative "
    "across 15 post hoc upper-Lowland sites (−4.6%, interval spanning zero). Pooled Highland early sorghum shows gains of 8.4% "
    "(SSP2-4.5) and a borderline-significant 9.2% (SSP5-8.5; spatial-consistency q = 0.049), concentrated at seven sites above "
    "2,400 m; lower-Highland sorghum varies in sign across 2,200–2,600 m cutoffs (−1.8% to +1.5%; +0.2% to +2.7% across the "
    "13 sampled 1,875–2,310 m sites), yields less grain than maize, and shifts by up to 4.4 percentage points under RUE "
    "perturbation. Conditional on this six-GCM set, GCM choice explains 28% of maize climate-delta variance (37% higher-order "
    "residual) versus 14% in sorghum (68% zone plus profile). Bounded evaluation (TAMASA n = 329) frames findings strictly as "
    "candidate options for local calibration and trials."
)
hl_v9 = [
    "Single-GCM baselines match CHIRPS wet-day frequency (25.1%) and CHIRTS >35 °C days.",
    "Fixed maize loses 8.5–13.6% (SSP CO₂; −9.0% excl. hot/wet GCMs), mainly via wetting.",
    "Triggered sowing lifts Midland maize +17.6% (DiD +7.7 pp) across onset thresholds.",
    "Highland sorghum gains concentrate >2,400 m; lower-Highland sign depends on cutoff.",
    "GCM choice explains 28% of maize ΔY variance; zone + profile explain 68% in sorghum.",
]
for h in hl_v9: assert len(h) <= 85, (len(h), h)
set_p(P[3], abs_v9)
for i, h in enumerate(hl_v9): set_p(P[5 + i], h)

# ------------------------------------------------------------------ 4. GLOBAL RUN-LEDGER UPDATE (16,344 UNIQUE RUNS / 490,680 SITE-YEARS)
G_REPL = [
    ("16,074", "16,344"),
    ("482,220", "490,680"),
    ("954 new nine-profile", "1,224 new nine-profile"),
    ("954 nine-profile", "1,224 nine-profile"),
    ("954 unique runs", "1,224 unique runs"),
    ("of the 954-run", "of the 1,224-run"),
    ("954 runs", "1,224 runs"),
    ("1,428 non-additive", "1,473 non-additive"),
    ("Ten exploratory nine-profile process-sensitivity suites", "Thirteen exploratory nine-profile process-sensitivity suites"),
    ("Ten exploratory suites", "Thirteen exploratory suites"),
]
for p in doc.paragraphs:
    t = p.text; t2 = t
    for a, b in G_REPL: t2 = t2.replace(a, b)
    if t2 != t: set_p(p, t2)

# ------------------------------------------------------------------ 5. SURGICAL FIXES ACROSS METHODS, RESULTS, DISCUSSION, LIMITATIONS & CONCLUSIONS
# P16 (Intro): mention 1,224 runs + delta factorial/spin-up
set_p(P[16], P[16].text.replace(
    "1,224 nine-profile process-sensitivity experiments (including a 72-run +50% rainfall × 100 kg N single-GCM leaching verification)",
    "1,224 nine-profile process-sensitivity runs across 13 suites (including a 216-run six-GCM ΔT vs. ΔP factorial, a 20-year spin-up check, and wet-end onset-threshold tests)"))

# P23 (Sec 2.2): reconcile 1,320 unique 30-yr weather series & Table S44 (EQM)
set_p(P[23], P[23].text.replace(
    "across all 1,080 unique 30-year single-GCM daily weather series (11.83 million station-days; 1,440 .met files across CO₂ headers) as well as all 240 secondary ensemble-mean .met files (2.63 million station-days)",
    "across all 1,320 unique 30-year daily weather series—comprising 1,080 unique single-GCM series (11.83 million station-days; written as 1,440 .met files on disk across 350 and 369 ppm CO₂ headers) plus 240 secondary ensemble-mean series (2.63 million station-days)").replace(
    "(Supplementary Table S42)", "(Supplementary Table S44)"))

# Table 1 (idx 0): Fix Bias correction cell (ensemble-mean caveat) + 1,320 series note
t1 = trows(doc.tables[0])
t1[6][2] = "Station-scale alignment preserving raw ensemble-mean ΔT (≤0.05 °C) & ΔRain (≤1.9 pp); per-GCM×zone shifts up to 0.50 °C / 7.6 pp in Table S44"
rebuild(doc.tables[0], t1, sz=7.0)

# P26 (Sec 2.3): Fix broken sentence ('mineralisable pools—Closed...') + cite ~100 kg N/ha/yr literature & SOM drift/spin-up note!
set_p(P[26], P[26].text.replace(
    "in active (non-inert) mineralisable pools—Closed 30-year N balances on single-GCM weather (Section 3.13.3) give a simulated net organic-N drawdown of 163–172 kg N ha⁻¹ yr⁻¹ on these pools, above the ~100 kg N ha⁻¹ yr⁻¹ often reported for tropical soils with 1–1.6% OC; APSIM's uncalibrated SOM turnover (Verburg et al., 2025) therefore probably overstates N supply and leaching, and a half-OC sensitivity test is reported.",
    "in active (non-inert) mineralisable pools. Profiles were initialised directly from SoilGrids v2.0 without a multi-decade pre-run spin-up; closed 30-year N balances on single-GCM weather (Section 3.13.3) yield simulated net organic-N drawdowns of 163–172 kg N ha⁻¹ yr⁻¹ at baseline (222 kg N ha⁻¹ yr⁻¹ under SSP5-8.5), exceeding typical ~50–100 kg N ha⁻¹ yr⁻¹ net mineralisation reported for tropical savanna and highland soils with 1.0–1.6% OC (Verburg et al., 2025; Akinseye et al., 2020a). APSIM's uncalibrated SOM turnover therefore causes 24–31% 30-year organic-N drift that interacts with warming; both a half-OC (0.50 × OC) test and a 20-year pre-run spin-up check are reported in Section 3.13.3."))

# P31 (Sec 2.4): update CHIRTS table ref S43 -> S45
set_p(P[31], P[31].text.replace("(Supplementary Table S43)", "(Supplementary Table S45)"))

# P33 (Sec 2.5): note explicitly no frost/chilling damage module in APSIM sorghum template!
set_p(P[33], P[33].text + " Inspection of the APSIM NextGen sorghum parameterisation confirms that high-temperature heat response is active whereas no explicit frost or cold-chilling tissue-mortality module is represented, so cool high-altitude (>2,400 m) sorghum responses reflect thermal-time accumulation above Tbase = 11 °C without frost kill.")

# P37 (Sec 2.6): update to 13 suites (1,224 runs) + Table S0c pointer
set_p(P[37], P[37].text.replace(
    "and a +4 °C × +50% rainfall interaction test with daily N fluxes (36 runs).",
    "a +4 °C × +50% rainfall interaction test with daily N fluxes (36 runs), a wet-end GCM (ACCESS-CM2) onset-threshold test (36 runs), a 20-year pre-run spin-up check (18 fifty-year runs), and a six-GCM individual delta-perturbation factorial (ΔT-only and ΔP-only vs. full SSP5-8.5 across all six GCMs; 216 runs; complete 13-suite specification in Supplementary Table S0c)."))

# P39 & P40 & Table 4 (Sec 2.7): exact 16,344 unique runs (16,326 x 30-yr + 18 x 50-yr = 490,680 site-years) + 1,473 non-additive daily re-runs!
set_p(P[39], P[39].text.replace(
    "16,344 unique 30-year simulations (490,680 simulated site-years)",
    "16,344 unique simulations (16,326 thirty-year runs plus 18 fifty-year spin-up runs = 490,680 simulated site-years)").replace(
    "and 72 daily N-balance re-executions for Table S39)",
    "72 daily N-balance re-executions, and 45 closed denitrification/grain-N re-executions for Table S40)"))
set_p(P[40], "Table 4. Summary ledger of all 16,344 unique APSIM NextGen simulations (16,326 thirty-year runs + 18 fifty-year spin-up runs = 490,680 site-years), distinguishing newly executed benchmarks in this study from shared companion-study archives (1,473 non-additive daily re-executions are excluded here and itemised in Supplementary Table S0; all 13 nine-profile sensitivity suites are itemised in Table S0c).")
t4 = trows(doc.tables[3])
t4[5] = ["5. Nine-profile process sensitivities", "9 prof × 13 suites (468 in Fig. 13; Table S0c)", "Ens-6, MRI, ACCESS & 6-GCM ΔT/ΔP", "1,224",
         "This study: warming, rain×N, CO₂, N, dates, RUE, half-SOM, triggers, spin-up, 6-GCM ΔT/ΔP"]
t4[6] = ["Total unique simulations", "Suites 1–5 (490,680 site-years; 18 × 50-yr)", "100% completion (0 missing)", "16,344",
         "1,473 non-additive daily re-runs in Supp. Table S0"]
rebuild(doc.tables[3], t4, bold_rows=(0, 6), sz=6.9)

# P42 (Fig 2 caption) + embed Fig2 v9 and Fig9 v9!
set_p(P[42], "Figure 2. Study workflow showing data inputs, model-by-model individual-GCM experimental design (leading with transient SSP CO₂ alongside constant 350 ppm, six-GCM ΔT/ΔP factorial, spin-up and onset-trigger checks), all 16,344 unique APSIM NextGen simulations (Table 4; 490,680 site-years), diurnal/wet-day/CHIRTS >35 °C quality control across 1,320 unique series, three-tier paired metrics, and geographically bounded evaluation.")
for pidx, fp, w in [(41, "Fig2_Workflow_v9_300dpi.png", 6.35), (93, "Fig9_Primary_6GCM_SpatialMap_v9_300dpi.png", 6.30)]:
    P[pidx].text = ""; P[pidx].add_run().add_picture(fp, width=Inches(w))

# P44 (Sec 2.8) & P52 (Sec 2.12 Reproducibility -> match Data availability exactly!)
set_p(P[44], P[44].text.replace(
    "all 16,344 unique production and sensitivity simulations (490,680 simulated site-years across Suites 1–5 in Table 4) as well as all 1,473 non-additive daily-logging and reproducibility re-runs (Supplementary Table S0), with zero missing site-years and zero Tmax < Tmin diurnal inversions across all 1,080 unique single-GCM and 240 ensemble-mean .met series.",
    "all 16,344 unique simulations (16,326 thirty-year runs plus 18 fifty-year spin-up runs = 490,680 simulated site-years across Suites 1–5 in Table 4) as well as all 1,473 non-additive daily-logging re-runs (Supplementary Table S0), with zero missing site-years and zero Tmax < Tmin diurnal inversions across all 1,320 unique daily weather series (1,080 single-GCM + 240 ensemble-mean)."))
set_p(P[52], (
    "All tables, statistical tests and figures were generated programmatically from the 16,344-run simulation archive "
    "(Table 4, Supplementary Tables S0 and S0c) and the 1,200-record evaluation dataset. Summary simulation archives, "
    "diagnostic CSVs, validation tables, representative APSIM NextGen (.apsimx) templates and complete Python analysis "
    f"and reproduction scripts are publicly available at {GITHUB} (full raw gridded NetCDFs and per-profile .met files "
    "are regenerated from public sources listed in Table 1 via the archived scripts; a full copy of the companion "
    "manuscript, Tema & Afrifa-Yamoah, in review, is supplied to the editor)."))

# P54 (Fig 3 caption) — explicitly flag Ens-6 mid-century!
set_p(P[54], P[54].text.replace("(primary unaveraged 6-GCM MAMJJAS, MJJAS and annual heat-day counts are detailed in Table 5).",
      "(mid-century uses the secondary ensemble-mean forcing file; primary unaveraged 6-GCM MAMJJAS, MJJAS and annual heat-day counts are detailed in Table 5)."))

# P70 (Sec 3.2): Fix stale 'Table 12' -> 'Supplementary Table S47' & lowercase 'note that'!
set_p(P[70], P[70].text.replace("Note that on the secondary ensemble-mean archive, early onset raised Midland baseline maize CV from 13.8% to 22.5% and failure from 0.2% to 3.5%, Table 12",
      "note that on the secondary ensemble-mean archive, early onset raised Midland baseline maize CV from 13.8% to 22.5% and failure from 0.2% to 3.5%, Supplementary Table S47"))

# P72 & P78 (Secs 3.3 & 3.4): replace 'declines significantly' with 'declines consistently across profiles' + borderline-significant q = 0.049!
set_p(P[72], P[72].text.replace("declines significantly in every zone (all BH-FDR q < 0.001)",
      "declines consistently across profiles in every zone (all spatial-consistency BH-FDR q < 0.001)").replace(
      "statistically non-significant −4.5%", "spatially inconsistent −4.5%"))
set_p(P[78], P[78].text.replace("decline significantly (q ≤ 0.008)", "decline consistently across profiles (q ≤ 0.008)").replace(
      "(1,875–2,310 m, mean 2,088 m)", "(sampled elevations 1,875–2,310 m, mean 2,088 m)"))

# P96, P97, P102 (Sec 3.7 & Fig 10 caption): update legacy refs to S47 & label Fig 10 Ens-6 + 0 N sorghum!
set_p(P[96], P[96].text.replace("Supplementary Table S45", "Supplementary Table S47"))
set_p(P[97], P[97].text.replace("Supplementary Table S45", "Supplementary Table S47"))
set_p(P[102], "Figure 10. Exploratory pooled yield by cultivar for maize (a) and sorghum at archived 0 kg N ha⁻¹ (b) under adapted and fixed management at baseline and end-century SSP5-8.5 on the secondary ensemble-mean daily forcing file (constant ~350 ppm CO₂; carries no weight for primary conclusions).")

# P108 & P109 (Sec 3.10 Validation): smooth back-to-back parens, soften Jimma causal claim, explicitly state no phenology/temp-response validation!
set_p(P[108], P[108].text.replace("validation) (Midland 6-GCM:", "validation; Midland 6-GCM:"))
set_p(P[109], P[109].text.replace(
    "The positive bias of the hybrids in Jimma therefore reflects the gap between water- and nitrogen-limited potential and heterogeneous smallholder input intensity.",
    "Because 30/30 simulated historical years exceed Jimma's 2016 mean, single-year weather alone cannot explain the +43–50% gap; plausible unmodelled candidates include phosphorus limitation, soil acidity (Midland mean pH 5.78), weeds and pests, lower planting density, and lower farmer fertiliser rates, none of which were separately tested here. Crucially, no empirical phenology-timing or temperature-response validation dataset was available, so thermal and cycle-length sensitivities remain unvalidated model behaviour."))

# P118, P119 (Sec 3.11): update legacy ref S45 -> S48, cutoff ref S44 -> S46, cite Hurni (1998) for 2,300-2,400 m ceiling (not Ginbo 2022) & note cutoff sign instability + no frost kill!
set_p(P[118], P[118].text.replace("Supplementary Table S45", "Supplementary Table S48"))
set_p(P[119], P[119].text.replace("(Supplementary Table S44)", "(Supplementary Table S46)").replace(
    "and the 7 sites above 2,400 m lie where neither crop is widely grown (Abera et al., 2025; Ginbo, 2022), so this gain is a thermal-sensitivity diagnostic, not an expansion recommendation.",
    "demonstrating sign instability in the lower Highland (−1.8% below 2,200 m vs. +1.5% below 2,600 m; sampled 1,875–2,310 m band +0.2% to +2.7%). The 7 sites above 2,400 m sit above Ethiopia's traditional Weyna Dega–Dega cereal ceiling (~2,300–2,400 m; Hurni, 1998; Abera et al., 2025) where cropping shifts to barley and wheat and APSIM omits frost/chilling mortality, so this gain is strictly a thermal-sensitivity diagnostic, not an expansion recommendation."))

# P122 (Table 16 caption): S45 -> S49
set_p(P[122], P[122].text.replace("Supplementary Table S45", "Supplementary Table S49"))

# P127 (Sec 3.13.1): add LOGO & Moderate-4 GCM uncertainty check right after spatial weighting!
l_mod4 = logo[logo.GCM_Subset.str.startswith("Moderate 4")].iloc[0]
l_dr   = logo[logo.GCM_Subset.str.startswith("Drop ")]
set_p(P[127], P[127].text + (
    f" Because GCM choice accounts for 28.3% of maize ΔY variance (Table 16), we audited sensitivity to climate-model "
    f"inclusion via leave-one-GCM-out (LOGO) and a Moderate-4 subset excluding the two warmest/wettest models "
    f"(UKESM1-0-LL and ACCESS-CM2; Supplementary Table S46): across all six LOGO drops, fixed SSP5-8.5 basin maize "
    f"stays negative ({sg(l_dr.Mz_Fx_SSP585_Basin.min())}% to {sg(l_dr.Mz_Fx_SSP585_Basin.max())}%) and Midland "
    f"adapted maize retains strong direct gains ({sg(l_dr.Mid_Mz_AdVsFx_pct.min())}% to {sg(l_dr.Mid_Mz_AdVsFx_pct.max())}%, "
    f"+{l_dr.Mid_Mz_AdVsFx_kgha.min():.0f} to +{l_dr.Mid_Mz_AdVsFx_kgha.max():.0f} kg ha⁻¹, DiD {sg(l_dr.Mid_Mz_DiD_pp.min())} to "
    f"{sg(l_dr.Mid_Mz_DiD_pp.max())} pp); dropping both UKESM1-0-LL and ACCESS-CM2 moderates fixed maize loss to "
    f"{sg(l_mod4.Mz_Fx_SSP585_Basin)}% (SPAM {sg(l_mod4.Mz_Fx_SSP585_SPAM)}%; SSP2-4.5 {sg(l_mod4.Mz_Fx_SSP245_Basin)}%) "
    f"while preserving the Midland adaptation gain ({sg(l_mod4.Mid_Mz_AdVsFx_pct)}%, +{l_mod4.Mid_Mz_AdVsFx_kgha:.0f} kg ha⁻¹, "
    f"DiD {sg(l_mod4.Mid_Mz_DiD_pp)} pp) and lifting pooled Highland sorghum to {sg(l_mod4.High_Sg_SSP585_All20)}% "
    f"(sampled 1,875–2,310 m band {sg(l_mod4.High_Sg_SSP585_le2400)}%)."))

# P128 (Sec 3.13.2): Fix Table 17 Row E -> Row F!
set_p(P[128], P[128].text.replace("Table 17 Row E", "Table 17 Row F"))

# P129 (Sec 3.13.3): COMPLETE, EXACT v9 MECHANISM SECTION (6-GCM Delta Factorial, True Closed N Balance w/ Denit, 30-yr Drift & 20-yr Spin-Up, ACCESS-CM2 Wet-End Triggers)!
df_fx = dfac[(dfac.Management=="fixed")&(dfac.Zone=="All9")].iloc[0]
df_ad = dfac[(dfac.Management=="adapted")&(dfac.Zone=="All9")].iloc[0]
df_fx_lo = dfac[(dfac.Management=="fixed")&(dfac.Zone=="Lowland")].iloc[0]
df_fx_mi = dfac[(dfac.Management=="fixed")&(dfac.Zone=="Midland")].iloc[0]
df_fx_hi = dfac[(dfac.Management=="fixed")&(dfac.Zone=="Highland")].iloc[0]
df_ad_hi = dfac[(dfac.Management=="adapted")&(dfac.Zone=="Highland")].iloc[0]

b30 = cnb_m.loc["Base_30N"]; r30 = cnb_m.loc["Rain150_30N"]; r100 = cnb_m.loc["Rain150_100N"]; s936 = cnb_m.loc["SSP585_936_30N"]
sp_u_rom = 100*(spin.Unspun_Fut.mean()-spin.Unspun_Hist.mean())/spin.Unspun_Hist.mean()
sp_p_rom = 100*(spin.SSP585_936.mean()-spin.Hist369.mean())/spin.Hist369.mean()

set_p(P[129], (
    "3.13.3 Nine-profile process sensitivities, six-GCM ΔT/ΔP factorial, closed N balance (with denitrification), SOM spin-up and onset thresholds. "
    "Thirteen exploratory suites (1,224 unique runs on P108–P154; Table 17 Rows C–O, complete specification in Supplementary Table S0c and Tables S33–S43) "
    "dissect physical and structural controls. First, applying each of the six GCMs' own SSP5-8.5 warming (ΔT-only) and rainfall scaling (ΔP-only) "
    "separately to its own historical weather at 350 ppm (216 unique runs; Table 17 Row M, Table S43) directly isolates thermal versus hydrological "
    f"drivers on the primary 6-GCM design: across all nine profiles, ΔP-only accounts for the overwhelming share of simulated maize loss "
    f"({sg(df_fx.dP_only_pct)}% {df_fx.dP_range} fixed; {sg(df_ad.dP_only_pct)}% {df_ad.dP_range} adapted), whereas ΔT-only averages only "
    f"{sg(df_fx.dT_only_pct)}% {df_fx.dT_range} fixed ({sg(df_fx_lo.dT_only_pct)}% Lowland, {sg(df_fx_mi.dT_only_pct)}% Midland, "
    f"{sg(df_fx_hi.dT_only_pct)}% Highland) and {sg(df_ad.dT_only_pct)}% adapted (Highland {sg(df_ad_hi.dT_only_pct)}%), with a positive "
    f"{sg(df_fx.Interaction_pp)} to {sg(df_ad.Interaction_pp)} pp warming × wetting interaction buffering full SSP5-8.5 losses "
    f"({sg(df_fx.Full_SSP585_pct)}% fixed; {sg(df_ad.Full_SSP585_pct)}% adapted) as warming accelerates SOM mineralisation. "
    "Second, pure +50% rainfall on unaveraged MRI-ESM2-0 weather cuts 30-N adapted maize by −23.1% (Lowland), −21.0% (Midland) and −16.4% (Highland), "
    "roughly halved at 100 kg N ha⁻¹ (−8.8%, −9.2%, −11.0%). Auditing APSIM NextGen's full 30-year nitrogen mass balance including active gaseous "
    f"denitrification ([Soil].Nutrient.DenitrifiedN) and harvested grain N export (45 non-additive daily re-runs; Table 17 Row J†, Table S40) achieves "
    f"93–95% mass-balance closure: at 30 N, +50% rainfall lifts 2 m nitrate leaching from {b30.LeachNO3:.1f} to {r30.LeachNO3:.1f} kg N ha⁻¹ yr⁻¹ "
    f"(+{r30.LeachNO3-b30.LeachNO3:.1f}) and active denitrification from {b30.DenitN:.1f} to {r30.DenitN:.1f} kg N ha⁻¹ yr⁻¹ "
    f"(+{r30.DenitN-b30.DenitN:.1f}; combined extra loss +{r30.LeachNO3-b30.LeachNO3+r30.DenitN-b30.DenitN:.1f} kg N ha⁻¹ yr⁻¹), matching the "
    f"drop in grain N export ({b30.GrainN_Export:.1f} → {r30.GrainN_Export:.1f} kg N ha⁻¹ yr⁻¹; total aboveground N {b30.Crop_AGN:.1f} → {r30.Crop_AGN:.1f}); "
    f"under SSP5-8.5 + 936 ppm, leaching reaches {s936.LeachNO3:.1f} and denitrification {s936.DenitN:.1f} kg N ha⁻¹ yr⁻¹. "
    f"Third, 30-year organic-N trajectories (Table S40) expose substantial unspun SOM drift: baseline organic N declines {dr_m.loc['MRI_Base_30N','OrgN_Loss_pct']:.1f}% "
    f"({dr_m.loc['MRI_Base_30N','Net_OrgN_Drawdown_yr']:.0f} kg N ha⁻¹ yr⁻¹; maize yield slope {dr_m.loc['MRI_Base_30N','Yield_Slope_kgha_yr']:+.1f} kg ha⁻¹ yr⁻¹), "
    f"steepening under SSP5-8.5 to {dr_m.loc['MRI_SSP585_936','OrgN_Loss_pct']:.1f}% ({dr_m.loc['MRI_SSP585_936','Net_OrgN_Drawdown_yr']:.0f} kg N ha⁻¹ yr⁻¹; "
    f"yield slope {dr_m.loc['MRI_SSP585_936','Yield_Slope_kgha_yr']:+.1f} kg ha⁻¹ yr⁻¹; +4 °C alone reaches 233 kg N ha⁻¹ yr⁻¹). "
    f"Pre-running a 20-year spin-up (18 fifty-year runs; Table 17 Row N, Table S41) reduces transient fresh-SOM mineral-N subsidies and deepens "
    f"nine-profile MRI-ESM2-0 SSP5-8.5 adapted maize losses from {sg(sp_u_rom)}% (unspun) to {sg(sp_p_rom)}% (spun; Midland −3.8% → −14.0%, −10.2 pp), "
    "while halving initial OC (0.50 × OC; 54 runs) cuts baseline yield 22% (5,165 → 4,001 kg ha⁻¹) and deepens the +50% rain penalty (−27.2% vs. −20.3%); "
    "all simulated leaching and denitrification fluxes therefore represent internal APSIM behaviour conditional on uncalibrated SOM turnover rather than validated field rates. "
    "Fourth, onset-threshold tests (permissive 15/20, standard 25/30, conservative 35/45 mm rain/ESW; 72 MRI-ESM2-0 + 36 wet-end ACCESS-CM2 runs; Table 17 Rows L & O, Table S42) "
    "show that Midland adapted maize beats fixed 15 May across all three triggers on both moderate MRI-ESM2-0 (+17.5% to +20.8% direct; ROM −2.6% to −3.8% vs. −11.2% fixed) "
    "and wet-end ACCESS-CM2 (+25.0% to +28.5% direct; ROM −16.8% to −17.8% vs. −30.2% fixed), whereas window start/end dates and 7-day duration were not varied. "
    "Finally, under ensemble-mean SSP5-8.5, 100 kg N ha⁻¹ moderates fixed losses to −2.3% to −6.4% (adapted Midland +6.5%), 15 April fixed sowing recovers "
    "two-thirds of Midland 15 May loss (−4.4% vs. −14.0%; 1 June −19.3%), pure +4 °C warming lifts Highland sorghum +21.3% while cutting Highland maize −15.8%, "
    "and active sorghum RUE overrides (0.90–1.25 g MJ⁻¹) shift relative responses by ≤4.4 pp (comparable to the pooled Highland sorghum signal)."
))

# P130 (Table 17 caption) & Table 17 (fix Row A -10.3/-3.6, label Row J† non-additive, add Rows M/N/O + 36-run Warm×Rain note!)
set_p(P[130], "Table 17. Summary of primary model-by-model 6-GCM benchmarks (60 profiles, transient SSP CO₂ and constant 350 ppm, 30 kg N ha⁻¹; Sections A–B) and exploratory nine-profile process-sensitivity suites (P108–P154; 1,224 unique runs across 13 suites in Sections C–I and K–O, plus †non-additive daily N-balance re-runs in Row J; full suite ledger in Supplementary Table S0c).")
t17 = trows(doc.tables[16])
# Fix Row A Sorghum SSP5-8.5 Fixed values to match Table 9 verbatim (-10.3 / -3.6)!
for r in t17:
    if "Sorghum 30 N: SSP5-8.5" in r[1] and "−11.5" in r[2]:
        r[2] = "−11.5 / −10.3"; r[3] = "−5.5 / −3.6"
    if r[0].startswith("J. N balance"):
        r[0] = "J†. Closed N bal. (45)"
        r[1] = "MRI Base→+50% rain (30 N, non-add.)"
        r[2] = f"Leach {b30.LeachNO3:.0f}→{r30.LeachNO3:.0f}"
        r[3] = f"Denit {b30.DenitN:.0f}→{r30.DenitN:.0f}"
        r[4] = f"GrainN {b30.GrainN_Export:.0f}→{r30.GrainN_Export:.0f}"
        r[5] = "kg N ha⁻¹ yr⁻¹ (93–95% closure; SSP5: Leach 108, Denit 71)"
t17.append(["M. 6-GCM ΔT/ΔP (216)", "Maize 30 N Fx: ΔT / ΔP / Full (350)",
            f"{sg(df_fx_lo.dT_only_pct)} / {sg(df_fx_lo.dP_only_pct)} / {sg(df_fx_lo.Full_SSP585_pct)}",
            f"{sg(df_fx_mi.dT_only_pct)} / {sg(df_fx_mi.dP_only_pct)} / {sg(df_fx_mi.Full_SSP585_pct)}",
            f"{sg(df_fx_hi.dT_only_pct)} / {sg(df_fx_hi.dP_only_pct)} / {sg(df_fx_hi.Full_SSP585_pct)}",
            f"Wetting (−20.3%) dominates warming (−2.3%); +7.8 pp interaction (Table S43)"])
t17.append(["N. Spin-up & +4°×R (54)", "20-yr spin-up (18) & +4 °C×+50% R (36)", "−1.5→−11.5 (spin)", "−3.8→−14.0 (spin)", "+1.2→−4.3 (spin)",
            "Spin-up deepens 9-prof loss −8.5 pp; +4 °C×R cuts maize to 4,119 kg ha⁻¹"])
t17.append(["O. Wet-end trig. (36)", "ACCESS-CM2 Maize 15/20 · 25/30 · 35/45", "−25.3/−27.1/−27.2", "−16.8/−17.1/−17.8", "−23.7/−24.1/−24.4",
            "Midland beats Fixed (−30.2%) by +25.0 to +28.5% across all 3 triggers"])
rebuild(doc.tables[16], t17, sz=6.3)

# P133 (Fig 13 caption): update 792/954 -> 1,224, D-I -> D-O, explicitly state Ens-6 forcing for panels b-c!
set_p(P[133], "Figure 13. Selected nine-profile sensitivity diagnostics (468-run core subset of the 1,224-run nine-profile sensitivity programme; panels b and c use secondary ensemble-mean forcing, whereas single- and six-GCM suites—ΔT/ΔP factorial, closed N balance, half-SOM, 20-year spin-up, multi-threshold onset triggers and sorghum RUE—are summarised in Table 17 Rows E–O and Supplementary Table S0c): (a) single-GCM spread vs. Ens-6 under SSP5-8.5 adapted management; (b) pure warming (+2 °C, +4 °C at baseline rain; 72 runs); and (c) maize N-rate (0, 30 basal, 30 split, 100 kg N ha⁻¹) and sowing decomposition (144 runs).")

# P135 & P136 (Sec 4.1 Discussion): integrate 6-GCM ΔT/ΔP finding, denitrification + leaching closure, SOM spin-up caveat, & conditional 28.3% GCM + 37.4% residual explanation!
set_p(P[135], (
    "4.1 Wetting-driven N losses, thermal compression, SOM drift and transient CO₂ interactions. Leading with transient "
    "SSP CO₂ across model-by-model 6-GCM baselines indicates end-century fixed-sowing maize declines of 8.5% (SSP2-4.5) "
    "to 13.6% (SSP5-8.5; −9.0% excluding UKESM1-0-LL and ACCESS-CM2; 10.0–16.6% without elevated CO₂), consistent in "
    "direction with continental ensembles (Stuch et al., 2021) and southern Ethiopian studies (Zeleke et al., 2025; "
    "Abebaw, 2025). Crucially, however, our six-GCM delta-perturbation factorial (Table 17 Row M, Table S43) shows that "
    "simulated maize losses at 30 kg N ha⁻¹ are overwhelmingly wetting-driven (ΔP-only −20.3% fixed, −21.3% adapted) "
    "rather than purely thermal (ΔT-only −2.3% fixed, −1.2% adapted; warming drives Highland adapted losses [−5.4%] and "
    "Lowland fixed losses [−8.8%] via 24–27% cycle shortening but slightly lifts Midland fixed yields [+4.1%] via "
    "faster SOM mineralisation). Full closed N balances on single-GCM weather show that +50% rainfall raises both 2 m "
    "nitrate leaching (+11.8 kg N ha⁻¹ yr⁻¹) and active denitrification (+7.4 kg N ha⁻¹ yr⁻¹; reaching 107.5 and 70.6 "
    "kg N ha⁻¹ yr⁻¹ under SSP5-8.5), accounting for the drop in grain N export and roughly halved at 100 kg N ha⁻¹. "
    "Equally important, 30-year organic-N drawdown (24–31%) and the 20-year spin-up test (−8.5 pp deeper maize loss) "
    "demonstrate that these internal APSIM N fluxes depend strongly on uncalibrated SoilGrids SOM pools and our wet-end "
    "GCM ensemble (+52–62% rain) rather than representing validated field leaching or denitrification rates (Verburg et al., 2025)."))
set_p(P[136], P[136].text + " Because the six CMIP6 models were deliberately chosen to span the regional dry–wet range and share structural lineages, the 28.3% maize GCM share is conditional on this ensemble rather than a universal uncertainty estimate, and the 37.4% residual represents unexplained higher-order factorial variation rather than a single physical process.")

# P138 (Sec 4.2): emphasize borderline-significant q=0.049, RUE sensitivity (<=4.4 pp) prominently, & no frost kill!
set_p(P[138], P[138].text.replace(
    "lifting pooled Highland sorghum from a statistically non-significant +3.1% [q = 0.43] at 350 ppm to a borderline-significant +9.2% [q = 0.049]",
    "lifting pooled Highland sorghum from a spatially inconsistent +3.1% [q = 0.43] at 350 ppm to only a borderline-significant +9.2% [q = 0.049]—a shift comparable in size to active RUE parameter uncertainty [≤4.4 pp]").replace(
    "where neither crop is traditionally cultivated",
    "above Ethiopia's ~2,300–2,400 m Weyna Dega–Dega cereal ceiling (Hurni, 1998) where APSIM omits frost/chilling mortality"))

# P145, P146, P147, P148 (Sec 5 Limitations): FIX ALL STALE COUNTS (6/13 Ens-6, 3 onset thresholds on MRI + ACCESS, REMOVE FALSE DENITRIFICATION OMISSION CLAIM!)
set_p(P[146], P[146].text.replace(
    "and five of the seven nine-profile process suites (excluding the single-GCM +50% rainfall × 100 N check) used secondary ensemble-mean forcing.",
    "and six of the thirteen nine-profile process suites (warming, pure rainfall, CO₂ trajectory, maize N-rate, fixed dates, and sorghum RUE) used secondary ensemble-mean forcing while seven used single- or six-GCM weather (Table S0c). In addition, profiles were not spun up to SOM equilibrium before baseline/future runs (our 20-year spin-up check deepens nine-profile maize losses by 8.5 pp)."))
set_p(P[147], P[147].text.replace(
    "Only one West African savanna onset rule (≥25 mm 7-d rain and ≥30 mm ESW over 15 March–15 June) was tested across all zones",
    "Only one West African savanna onset rule (≥25 mm 7-d rain and ≥30 mm ESW over 15 March–15 June) was applied across all 60 profiles (though nine-profile tests varying rainfall/ESW thresholds from 15/20 to 35/45 mm on both moderate MRI-ESM2-0 and wet-end ACCESS-CM2 confirmed robust Midland gains; window dates and 7-day duration were not varied)"))
set_p(P[148], P[148].text.replace(
    "waterlogging, aeration stress and denitrification losses under extreme wetting, and phosphorus or micronutrient limitations.",
    "direct waterlogging/root-anoxia crop damage, frost or cold-chilling mortality at high altitude (>2,400 m), and phosphorus, acidity (Midland pH 5.78) or micronutrient limitations (while APSIM NextGen's Nutrient module does actively simulate gaseous denitrification [45.5–70.6 kg N ha⁻¹ yr⁻¹], neither leaching nor denitrification rates are field-validated here)."))

# P150 (Sec 6 Conclusions): ACCURATE WETTING-DRIVEN + SOM-CONDITIONAL ATTRIBUTION (Review 1 Pt 1!)
set_p(P[150], (
    "Pairing six bias-corrected CMIP6 models individually against their own 1985–2014 historical baselines under transient "
    "SSP CO₂ (369 → 575 / 936 ppm) and matched nitrogen (30 kg N ha⁻¹) across 60 Omo-Gibe Basin profiles yields three "
    "process-sensitivity conclusions, subject to large profile-level heterogeneity, uncalibrated cultivar and SOM parameters, "
    "and the exploratory nine-profile status of the mid-April and 100 kg N options. First, fixed 15 May rainfed maize "
    "declines consistently across profiles by a six-model mean of 8.5% under SSP2-4.5 and 13.6% under SSP5-8.5 with "
    "transient CO₂ (area-weighted −12.2%; −9.0% excluding UKESM1-0-LL and ACCESS-CM2; −10.0% and −16.6% at 350 ppm). "
    "Six-GCM delta-perturbation tests show that these simulated losses are predominantly wetting-driven (−20.3% ΔP-only vs. "
    "−2.3% ΔT-only fixed) via elevated nitrate leaching and active denitrification in APSIM's uncalibrated SOM pools "
    "(with thermal cycle shortening contributing mainly in the Highland and Lowland fixed runs, and 20-year SOM spin-up "
    "deepening nine-profile losses by 8.5 pp). Second, rainfall-triggered sowing provides a candidate adaptation advantage "
    "in Midland maize—directly lifting future SSP5-8.5 yield by 17.6% (+715 kg ha⁻¹; baseline-adjusted DiD +7.7 pp; +15.6% "
    "excluding hot/wet GCMs; robust across 15/20 to 35/45 mm triggers on both moderate and wet-end GCMs)—but offers no "
    "consistent net gain in the Highland (+3.0%) and trends slightly negative across the 15 post hoc upper-Lowland profiles "
    "(−4.6%, spatial CI spanning zero). Third, while pooled Highland matched-N early sorghum gains 8.4% (SSP2-4.5) and a "
    "borderline-significant 9.2% (SSP5-8.5, q = 0.049) under transient CO₂ (spatially inconsistent +3.1%, q = 0.43 at "
    "350 ppm), gains concentrate at seven sites above 2,400 m without frost-mortality representation, whereas lower-Highland "
    "responses vary in sign across 2,200–2,600 m cutoffs (−1.8% to +1.5%; +0.2% to +2.7% across sampled 1,875–2,310 m "
    "profiles), remain below maize in absolute grain yield, and shift by up to 4.4 pp under RUE perturbation. As an "
    "uncalibrated process-based sensitivity framework bounded by constrained field evaluation, these results prioritise "
    "local Ethiopian cultivar and SOM calibration alongside on-farm trials of early Midland maize calendars, higher split "
    "nitrogen, and lower-Highland sorghum diversification."
))

# P152 (Data availability) & P160 (Supplementary Material summary)
set_p(P[152], (
    "All primary input datasets are publicly available (CHIRPS v2.0, CHIRTS, ERA5-Land, NASA POWER, NEX-GDDP-CMIP6, "
    "SoilGrids v2.0, SRTM, MapSPAM 2020 V2R0 [IFPRI, 2024; https://doi.org/10.7910/DVN/SWPENT]). The 16,344-run summary "
    "archive, diagnostic CSVs, 1,200-record evaluation dataset, representative APSIM NextGen templates and Python "
    f"reproduction scripts are publicly available at {GITHUB} (with shared vs. study-specific materials documented in "
    "Table 4, Table S0b and the repository README; a persistent Zenodo DOI will be minted from this repository upon "
    "manuscript acceptance)."
))
set_p(P[160], (
    "Supplementary Material (Tables S0–S49, including the complete 16,344-run ledger in Table S0, companion-study scope "
    "in Table S0b, the 13-suite nine-profile sensitivity ledger in Table S0c, Highland viability & rain×100 N in S38–S39, "
    "true closed N balance with denitrification & 30-year SOM drift in S40, half-SOM & 20-year spin-up in S41, MRI & "
    "ACCESS onset-threshold checks in S42, six-GCM ΔT/ΔP factorial in S43, per-GCM×zone EQM & CHIRTS >35 °C audits in "
    "S44–S45, LOGO/Moderate-4 GCM & symmetric Highland cutoff sensitivities in S46, and legacy secondary ensemble-mean "
    "tables in S47–S49) accompanies this manuscript."
))

# REFERENCES: Fix Abdisa style to Bibliography, restore Zeleke 10(5) 6119-6142, and add Hurni (1998)!
ref_i = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "References")
if P[ref_i + 1].style.name != "Bibliography":
    try: P[ref_i + 1].style = doc.styles["Bibliography"]
    except Exception: pass
for p in doc.paragraphs[ref_i + 1:]:
    if p.text.startswith("Zeleke, T. T."):
        set_p(p, "Zeleke, T. T., Alemayehu, S., Lule, D., Gelaw, A. M., Dejene, S. W., Tesfaye, L., Chilambe, P., & Girvetz, E. (2025). Advancing spatiotemporal analysis of climate variability: Current trends, future projections, causes, and impacts on maize production in southern Ethiopia. Earth Systems and Environment, 10(5), 6119–6142. https://doi.org/10.1007/s41748-025-00921-7")
    if p.text.startswith("Holzworth, D."):
        # Insert Hurni (1998) right after Holzworth!
        p_new = doc.paragraphs[ref_i + 1]._p.getparent()
        # Cleanly insert via insert_paragraph_before on the paragraph right after Holzworth
        idx_h = [i for i, pp in enumerate(doc.paragraphs) if pp.text.startswith("Holzworth, D.")][0]
        if not any(pp.text.startswith("Hurni, H.") for pp in doc.paragraphs[ref_i+1:]):
            ph = doc.paragraphs[idx_h + 1].insert_paragraph_before(
                "Hurni, H. (1998). Agroecological belts of Ethiopia: Explanatory notes on three maps at a scale of 1:1,000,000. Addis Ababa, Ethiopia: Soil Conservation Research Programme, Ministry of Agriculture."
            )
            try: ph.style = doc.styles["Bibliography"]
            except Exception: pass

doc.save(OUT_MS)

# ================================================================== 6. REBUILD CLEAN SEQUENTIAL SUPPLEMENT v9 (TABLES S0..S49, ZERO DUPLICATES!)
# First trim v8's appended S39..S45 & S0b paragraphs/tables (everything after Table S38's table) so we append a spotless, sequential S39..S49 + S0b + S0c!
s38_pidx = next(i for i, p in enumerate(sdoc.paragraphs) if p.text.startswith("Table S38."))
# Update Table S0 in place to 16,344 unique + 1,473 non-additive
for p in sdoc.paragraphs[:s38_pidx+1]:
    t = p.text; t2 = t
    for a, b in G_REPL: t2 = t2.replace(a, b)
    if t2 != t: set_p(p, t2)
for tbl in sdoc.tables:
    h0 = " ".join(c.text for c in tbl.rows[0].cells)
    if "Inclusion in" in h0 or "Provenance" in h0:
        s0 = [
            ["Category", "Scope", "Forcing & CO₂", "Runs", "Provenance & inclusion in 16,344 total"],
            ["1. 6-GCM historical baselines", "60 × {M30N, S30N} × 2 mgmt × 2 CO₂", "6 GCMs hist (369 & 350 ppm)", "2,880", "Included (this study)"],
            ["2. 6-GCM future + SSP CO₂", "60 × {M30N, S30N} × 2 mgmt × 2 SSP + 240 ref", "6 GCMs (575/936) + Ens 369", "3,120", "Included (this study)"],
            ["3. 6-GCM future const. 350 ppm", "60 × {M30N, S0N, S30N} × 2 mgmt × 2 SSP", "6 GCMs end (350 ppm)", "4,320", "Included (shared with Tema & Afrifa-Yamoah, in review; S30N new)"],
            ["4a. Secondary Ens-6 factorial", "60 × 6 cult × 3 mgmt × 4 horizons", "Ens-6 daily (350 ppm)", "4,320", "Included (shared with Tema & Afrifa-Yamoah, in review)"],
            ["4b. Secondary Ens-6 S30N", "60 × early (30 N) × 2 mgmt × 4 horizons", "Ens-6 daily (350 ppm)", "480", "Included (this study)"],
            ["5. Nine-profile sensitivities", "P108..P154 × 13 suites (Table S0c; 18 × 50-yr)", "Ens-6, MRI, ACCESS, 6-GCM ΔT/ΔP", "1,224", "Included (this study; 468 in Fig. 13)"],
            ["Total unique simulations", "Categories 1–5 (490,680 site-years)", "100% completion (0 missing)", "16,344", "Headline unique simulation count"],
            ["6. 0-N reproducibility check", "60 × early (0 N) × 2 mgmt × 4 horizons", "Ens-6 daily", "(480)", "Excluded (subset of 4a)"],
            ["7. Lowland daily mechanism", "20 Lowland × {M30N, S0N, S30N} × 2 mgmt", "Base + 6 GCMs SSP5-8.5", "(840)", "Excluded (daily subset of 3/4)"],
            ["8. Aligned CO₂ daily flux", "P108..P154 × maize × 350/936 ppm", "Ens-6 SSP5-8.5", "(36)", "Excluded (daily subset of 5)"],
            ["9. Daily N-balance & denit re-runs", "P108..P154 × maize (72 rain×N + 45 closed denit)", "MRI-ESM2-0 (Table S40)", "(117)", "Excluded (daily subset of Suite 5)"],
        ]
        rebuild(tbl, s0, bold_rows=(0, 7), sz=6.9); break

# Grab legacy Ens-6 tables (S45a/b/c) from v8 supplement before removing appended tail after Table S38
body = sdoc.element.body
children = list(body)
# Find index of paragraph starting with "Table S39." in body children
cut_el_idx = next(i for i, ch in enumerate(children) if ch.tag.endswith("}p") and "".join(ch.itertext()).startswith("Table S39."))
legacy_t47 = trows(sdoc.tables[-4]); legacy_t48 = trows(sdoc.tables[-3]); legacy_t49 = trows(sdoc.tables[-2]); cmp_s0b = trows(sdoc.tables[-1])
# Remove old S39..S0b elements cleanly (preserving final sectPr!)
for ch in children[cut_el_idx:]:
    if not ch.tag.endswith("}sectPr"):
        body.remove(ch)

# Rename Table S38 caption cleanly so S38 = Highland viability split ONLY and S39 = Rain x 100 N!
for p in sdoc.paragraphs:
    if p.text.startswith("Table S38."):
        set_p(p, "Table S38. Post hoc Highland elevation-viability split (13 sampled lower-to-mid Highland profiles at 1,875–2,310 m vs. 7 upper-Highland profiles at 2,487–3,428 m, adapted management, 30 kg N ha⁻¹) and 72-run +50% rainfall × {30, 100} kg N ha⁻¹ verification on MRI-ESM2-0 single-GCM forcing.")

def add_stbl(cap, rows, sz=6.5):
    sdoc.add_paragraph(cap)
    t = sdoc.add_table(rows=len(rows), cols=len(rows[0])); t.style = sdoc.tables[0].style
    rebuild(t, rows, sz=sz)

# Table S0b (Companion comparison) & Table S0c (Complete 13-suite nine-profile sensitivity ledger — Review 2 Pt 1!)
add_stbl("Table S0b. Independent contributions and shared-archive handling of the two companion studies.", cmp_s0b, sz=6.8)
s0c = [
    ["Suite ID", "Experiment (9 profiles P108–P154)", "Forcing", "Period & CO₂", "Crop(s)", "Unique Runs", "Table / Fig"],
    ["5a", "Pure warming (+2, +4 °C, 0 ΔRain)", "Ens-6", "Base (350)", "Maize, Sorghum", "72", "Table 17C, Fig 13b"],
    ["5b", "Pure rainfall (−20%, +50%, 0 ΔT)", "Ens-6", "Base (350)", "Maize, Sorghum", "108", "Table 17D"],
    ["5c", "Four-horizon CO₂ trajectory", "Ens-6", "4 hor (350–936)", "Maize, Sorghum", "144", "Table 17F, Table S27"],
    ["5d", "Maize N-rate & split timing (0/30b/30s/100)", "Ens-6", "Base+SSP5 (350)", "Maize", "144", "Table 17G, Fig 13c"],
    ["5e", "Alternative fixed dates (15 Apr/May/1 Jun)", "Ens-6", "Base+SSP5 (350)", "Maize, Sorghum", "144", "Table 17H, Table S33"],
    ["5f", "Active sorghum RUE (0.90/1.10/1.25 g MJ⁻¹)", "Ens-6", "Base+SSP5 (350)", "Sorghum 30 N", "108", "Table 17I, Table S34"],
    ["5g", "+50% rain × {30, 100} N verification", "MRI + Ens-6", "Hist (350)", "Maize", "72", "Table 17E, Table S38"],
    ["5h", "Half-organic-carbon (0.50 × OC) soil-N test", "MRI-ESM2-0", "Hist/+50%R/SSP5", "Maize, Sorghum", "54", "Table 17K, Table S41"],
    ["5i", "Onset thresholds (15/20, 35/45 mm/ESW)", "MRI-ESM2-0", "Hist+SSP5 (369/936)", "Maize, Sorghum", "72", "Table 17L, Table S42"],
    ["5j", "Single-GCM +4 °C × +50% rain interaction", "MRI-ESM2-0", "Hist (350)", "Maize 30 N", "36", "Table 17N, Table S40"],
    ["5k", "6-GCM individual ΔT-only & ΔP-only factorial", "All 6 GCMs", "Hist+SSP5 (350)", "Maize 30 N (Ad/Fx)", "216", "Table 17M, Table S43"],
    ["5l", "20-year pre-run spin-up equilibrium check", "MRI-ESM2-0", "50-yr (369/936)", "Maize 30 N (Ad)", "18", "Table 17N, Table S41"],
    ["5m", "Wet-end GCM onset thresholds (15/20, 35/45)", "ACCESS-CM2", "Hist+SSP5 (369/936)", "Maize 30 N (Ad)", "36", "Table 17O, Table S42"],
    ["Total", "All 13 nine-profile sensitivity suites", "6 Ens-6 + 7 GCM", "1,206×30yr + 18×50yr", "9 profiles", "1,224", "Suite 5 in Table 4"],
]
add_stbl("Table S0c. Complete accounting of all 13 nine-profile process-sensitivity suites (1,224 unique runs: 6 ensemble-mean suites + 7 single-/six-GCM suites; excludes non-additive daily re-executions in Table S0).", s0c, sz=6.2)

# Table S40: True Closed 30-Year N Mass Balance (with DenitrifiedN, GrainN export, MassBal residual) + 30-Yr Drift!
s40 = [["Treatment (MRI-ESM2-0, 9 prof, adapted)", "N Fert", "Yield (Dec1→Dec3; slope)", "Crop AGN", "Grain N", "Leach NO₃", "Denit N", "Org-N Drawdown (% loss)", "MassBal Resid"]]
for trt in ["Base_30N", "Rain150_30N", "Base_100N", "Rain150_100N", "SSP585_936_30N"]:
    r = cnb_m.loc[trt]
    dk = f"MRI_{trt.replace('_30N','')}" if trt == "SSP585_936_30N" else f"MRI_{trt}"
    if dk in dr_m.index:
        dr = dr_m.loc[dk]
        y_s = f"{r.Yield:,.0f} ({dr.Yield_Dec1:,.0f}→{dr.Yield_Dec3:,.0f}; {dr.Yield_Slope_kgha_yr:+.1f}/yr)"
        o_s = f"{r.Net_OrgN_Drawdown:.1f} ({dr.OrgN_Loss_pct:.1f}%)"
    else:
        y_s = f"{r.Yield:,.0f}"; o_s = f"{r.Net_OrgN_Drawdown:.1f}"
    s40.append([trt, f"{r.N_Fert:.0f}", y_s, f"{r.Crop_AGN:.1f}", f"{r.GrainN_Export:.1f}", f"{r.LeachNO3:.1f}", f"{r.DenitN:.1f}", o_s, f"{r.MassBal_Resid:+.1f}"])
add_stbl("Table S40. True closed 30-year nitrogen mass balance (kg N ha⁻¹ yr⁻¹) including APSIM NextGen active gaseous denitrification ([Soil].Nutrient.DenitrifiedN), harvested grain N export, 2 m nitrate leaching, net organic-N drawdown, mass-balance residual (93–95% closure), and 30-year within-run yield/organic-N drift (45 non-additive daily re-runs on MRI-ESM2-0).", s40, sz=6.2)

# Table S41: Half-SOM (0.50 x OC) + 20-Year Pre-Run Spin-Up Check
s41 = [["Sensitivity Test", "Zone", "Control / Unspun Hist→Fut (%)", "Perturbed / Spun Hist→Fut (%)", "Shift / Note"]]
for zn in ["Lowland", "Midland", "Highland", "All9"]:
    s = spin if zn == "All9" else spin[spin.Zone == zn]
    ur = 100*(s.Unspun_Fut.mean()-s.Unspun_Hist.mean())/s.Unspun_Hist.mean()
    pr = 100*(s.SSP585_936.mean()-s.Hist369.mean())/s.Hist369.mean()
    s41.append(["20-yr Spin-up (18 × 50-yr, MRI)", zn, f"{s.Unspun_Hist.mean():,.0f}→{s.Unspun_Fut.mean():,.0f} ({sg(ur)}%)",
                f"{s.Hist369.mean():,.0f}→{s.SSP585_936.mean():,.0f} ({sg(pr)}%)", f"{sg(pr-ur)} pp deeper after spin-up"])
nb8 = pd.read_csv(os.path.join(D8, "P1_v8_ClosedNBalance_and_SOMPool_162runs.csv"))
hs8 = nb8[nb8.Suite=="Suite5h_HalfSOM54"].groupby(["Crop","Zone","Treatment"]).Mean_Yield_kgha.mean()
for cr in ["Maize", "Sorghum"]:
    for zn in ["Lowland", "Midland", "Highland"]:
        h0, r0, f0 = hs8[(cr,zn,"HalfOC_Hist369")], hs8[(cr,zn,"HalfOC_Rain150")], hs8[(cr,zn,"HalfOC_SSP585_936")]
        s41.append([f"Half-SOM 0.50×OC ({cr}, MRI)", zn, f"Base {h0:,.0f} → +50%R {r0:,.0f} ({sg(100*(r0-h0)/h0)}%)",
                    f"Base {h0:,.0f} → SSP5 {f0:,.0f} ({sg(100*(f0-h0)/h0)}%)", "54 unique runs; lower SOM deepens rain loss"])
add_stbl("Table S41. Soil organic matter equilibrium and pool sensitivity on MRI-ESM2-0: 20-year pre-run spin-up check (18 fifty-year runs, Suite 5l) and 50% organic-carbon reduction (54 runs, Suite 5h).", s41, sz=6.3)

# Table S42: Onset-Threshold Sensitivity on BOTH Moderate MRI-ESM2-0 & Wet-End ACCESS-CM2
h6_raw = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fc_raw = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
sub9 = sorted(spin.Profile_ID.unique())
s42 = [["GCM & Crop", "Zone", "Fixed 15 May ROM (%)", "Permissive 15/20 (%)", "Standard 25/30 (%)", "Conservative 35/45 (%)", "Direct Ad vs Fx range (%)"]]
for _, r in thrs.iterrows():
    p_vs_fx = 100*(r.Perm_Fut - r.Fixed_Fut)/r.Fixed_Fut; c_vs_fx = 100*(r.Cons_Fut - r.Fixed_Fut)/r.Fixed_Fut
    s42.append([f"MRI-ESM2-0 {r.Crop}", r.Zone, sg(r.Fixed_ROM), sg(r.Perm_ROM), sg(r.Std_ROM), sg(r.Cons_ROM), f"{sg(min(p_vs_fx,c_vs_fx))} to {sg(max(p_vs_fx,c_vs_fx))}"])
for zn in ["Lowland", "Midland", "Highland"]:
    ah = h6_raw[(h6_raw.GCM=="ACCESS-CM2")&(h6_raw.CO2_ppm==369)&(h6_raw.Crop_N=="Maize_30N")&(h6_raw.Profile_ID.isin(sub9))&(h6_raw.Zone==zn)]
    af = fc_raw[(fc_raw.GCM=="ACCESS-CM2")&(fc_raw.Scenario=="ssp585_end")&(fc_raw.Crop_N=="Maize_30N")&(fc_raw.Profile_ID.isin(sub9))&(fc_raw.Zone==zn)]
    fxh, fxf = ah[ah.Management=="fixed"].Hist_Yield.mean(), af[af.Management=="fixed"].Mean_Yield.mean()
    sdh, sdf = ah[ah.Management=="adapted"].Hist_Yield.mean(), af[af.Management=="adapted"].Mean_Yield.mean()
    ph = acct[(acct.Zone==zn)&(acct.Rule=="Permissive_15_20")&(acct.Period=="Hist369")].Mean_Yield.mean()
    pf = acct[(acct.Zone==zn)&(acct.Rule=="Permissive_15_20")&(acct.Period=="SSP585_936")].Mean_Yield.mean()
    ch = acct[(acct.Zone==zn)&(acct.Rule=="Conservative_35_45")&(acct.Period=="Hist369")].Mean_Yield.mean()
    cf = acct[(acct.Zone==zn)&(acct.Rule=="Conservative_35_45")&(acct.Period=="SSP585_936")].Mean_Yield.mean()
    d_lo, d_hi = min(100*(pf-fxf)/fxf, 100*(cf-fxf)/fxf), max(100*(pf-fxf)/fxf, 100*(cf-fxf)/fxf)
    s42.append(["ACCESS-CM2 Maize", zn, sg(100*(fxf-fxh)/fxh), sg(100*(pf-ph)/ph), sg(100*(sdf-sdh)/sdh), sg(100*(cf-ch)/ch), f"{sg(d_lo)} to {sg(d_hi)}"])
add_stbl("Table S42. Sowing-rule onset-threshold sensitivity (15/20, 25/30 and 35/45 mm rain/ESW vs. Fixed 15 May) on moderate MRI-ESM2-0 (72 runs, Suite 5i) and wet-end ACCESS-CM2 (36 runs, Suite 5m; Hist 369 → SSP5-8.5 936 ppm).", s42, sz=6.3)

# Table S43: 6-GCM Individual Delta-Perturbation Factorial (dT-only vs dP-only vs Full SSP5-8.5; 216 runs)
s43 = [list(dfac.columns)] + [[str(v) for v in r] for r in dfac.values.tolist()]
add_stbl("Table S43. Six-GCM individual delta-perturbation factorial on nine profiles (216 unique runs, Suite 5k; Maize 30 N, 350 ppm): each GCM's own SSP5-8.5 ΔT-only, ΔP-only, full SSP5-8.5 response, and warming × wetting interaction (pp).", s43, sz=6.3)

# Table S44 (Per-GCM EQM 36 cells), S45 (CHIRTS >35 C), S46 (LOGO + Moderate-4 GCM + Cutoffs), S47..S49 (Legacy Ens-6 tables)
add_stbl(f"Table S44. Per-GCM × per-zone comparison of raw 0.25° NEX-GDDP (pre-EQM) and bias-corrected APSIM forcing (post-EQM) climate signals (36 cells; mean |ΔRain| shift {eqm.Diff_dRain_pp.abs().mean():.2f} pp, max {eqm.Diff_dRain_pp.abs().max():.1f} pp).", [list(eqm.columns)] + [[str(v) for v in r] for r in eqm.values.tolist()], sz=5.7)
ch_r = [["Zone", "Profiles", "CHIRTS Tmax (°C)", "Days >32 °C yr⁻¹", "Days >35 °C yr⁻¹", "MAMJJAS >35 °C", "MJJAS >35 °C"]]
for zn in ["Lowland", "Midland", "Highland"]:
    s = chir[chir.Zone == zn]
    ch_r.append([zn, str(len(s)), f"{s.CHIRTS_Tmax_Ann_C.mean():.2f}", f"{s.CHIRTS_Ann_GT32_yr.mean():.2f}", f"{s.CHIRTS_Ann_GT35_yr.mean():.2f}", f"{s.CHIRTS_MAMJJAS_GT35_d.mean():.2f}", f"{s.CHIRTS_MJJAS_GT35_d.mean():.2f}"])
ch_r.append(["Basin", "60", f"{chir.CHIRTS_Tmax_Ann_C.mean():.2f}", f"{chir.CHIRTS_Ann_GT32_yr.mean():.2f}", f"{chir.CHIRTS_Ann_GT35_yr.mean():.2f}", f"{chir.CHIRTS_MAMJJAS_GT35_d.mean():.2f}", f"{chir.CHIRTS_MJJAS_GT35_d.mean():.2f}"])
add_stbl("Table S45. Observed CHIRTS v1.0 (1985–2014) Tmax heat-day exceedance at the 60 profile coordinates (single-GCM historical files give 20.2, 0.05 and 0.01 d yr⁻¹ >35 °C in Lowland, Midland and Highland).", ch_r, sz=6.5)
add_stbl("Table S46a. Leave-One-GCM-Out (LOGO) and Moderate-4 (excluding UKESM1-0-LL and ACCESS-CM2) sensitivity of headline 60-profile transient-CO₂ results.", [list(logo.columns)] + [[str(v) for v in r] for r in logo.values.tolist()], sz=5.4)
add_stbl("Table S46b. Symmetric Highland elevation-cutoff sensitivity (2,200, 2,400 and 2,600 m) for maize and matched-N early sorghum (adapted, 30 kg N ha⁻¹, transient SSP CO₂).", [list(cut.columns)] + [[str(v) for v in r] for r in cut.values.tolist()], sz=6.0)
add_stbl("Table S47. Legacy secondary ensemble-mean seasonal maize failure (% of seasons ≤500 kg ha⁻¹; moved from main text; superseded by primary 6-GCM Table 12).", legacy_t47, sz=6.8)
add_stbl("Table S48. Legacy secondary ensemble-mean Lowland sub-strata (moved from main text; superseded by primary 6-GCM Table 15).", legacy_t48, sz=6.3)
add_stbl("Table S49. Legacy secondary ensemble-mean three-cultivar nested variance decomposition (moved from main text; superseded by primary 6-GCM Table 16).", legacy_t49, sz=6.6)

sdoc.save(OUT_SM)

import export_paper1_docx_to_pdf as exp_p1
exp_p1.docx_to_pdf_chrome(OUT_MS, OUT_MS.replace(".docx", ".pdf"))
exp_p1.docx_to_pdf_chrome(OUT_SM, OUT_SM.replace(".docx", ".pdf"))
print(f"Abstract words: {len(abs_v9.split())} | Highlights max: {max(len(h) for h in hl_v9)} chars")
print("PAPER 1 v9 FINAL SUBMISSION MANUSCRIPT & SUPPLEMENT BUILT!")
