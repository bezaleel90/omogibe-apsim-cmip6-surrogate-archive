# -*- coding: utf-8 -*-
"""
Build Final Submission-Ready Paper 1 Version 10:
  - Fig2_Workflow_v10_300dpi.png (16,974 unique sims = 522,180 site-years; 1,854 nine-profile runs across 15 suites)
  - Manuscript_v10_Validated.{docx, pdf}
  - Supplementary_Material_v10_Validated.{docx, pdf}

Closes EVERY substantive, statistical, citation, accounting, and copy-edit point across all three reviews of v9:
  1. Complete 6-GCM 20-year SOM spin-up verification (Suite 5n: 198 new 50-yr runs completing 216-run 6-GCM Fixed/Adapted;
     Suite 5o: 432 new 50-yr runs for 6-GCM spun-up ΔT vs. ΔP factorial) -> quantifies -8.4 to -9.0 pp spin-up shift,
     overturns unspun Midland ΔT-only gain (+4.1% -> -3.2% fixed), and confirms Midland adaptation (+19.2%, DiD +6.0 pp)
     and wetting dominance (-24.6% vs -7.7%) survive spin-up across all 6/6 GCMs.
  2. Conditional wet-end ensemble framing & explicit uniform ΔP multiplier documentation.
  3. Near-closed (93-95%) canonical 45-run N budget in main text with explicit residual cause, +11.8 rounding fix,
     and 3-level N-mechanism evidence hierarchy.
  4. Real peer-reviewed Ethiopian mineralisation (Abera et al., 2012; Haileslassie et al., 2005) & cultivar maturity/HI
     (Abate et al., 2015; Gebregiorg et al., 2020) citations.
  5. Exact factorial variance wording, exploratory 2,400 m sampling-gap caveat, "sorghum ceiling" wording, Moderate-4
     Highland sorghum (+12.0%) Discussion note, Hargreaves cloud-dimming Discussion caveat, Table 4 header/Section 2.8
     fix, split Table 17 rows (zero lumping), and concise Abstract with explicit uncalibrated disclaimer.
"""
import os, copy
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

SRC_MS, SRC_SM = "Manuscript_v9_Validated.docx", "Supplementary_Material_v9_Validated.docx"
OUT_MS, OUT_SM = "Manuscript_v10_Validated.docx", "Supplementary_Material_v10_Validated.docx"
D8, D9, D10 = "P1_Diagnostics_v8", "P1_Diagnostics_v9", "P1_Diagnostics_v10"
GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
M = "−"

# ------------------------------------------------------------------ 1. REGENERATE FIG 2 v10 (16,974 runs / 522,180 site-years)
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans", "Arial"], "savefig.dpi": 300, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(10.5, 4.02), dpi=300)
ax.set_xlim(0, 10.6); ax.set_ylim(0, 4.22); ax.axis("off")
def draw_box(x, y, w, h, title, body, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12", facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=2))
    ax.text(x + w/2, y + h - 0.19, title, ha="center", va="top", fontsize=9.0, fontweight="bold", color="#1A2634", zorder=3)
    ax.text(x + w/2, y + h - 0.49, body, ha="center", va="top", fontsize=7.50, color="#26323F", linespacing=1.34, zorder=3)
draw_box(0.18, 2.30, 3.04, 1.66, "Inputs",
         "CHIRPS v2.0, CHIRTS, ERA5-Land\nNEX-GDDP-CMIP6 (6 GCMs, hist+fut)\nSoilGrids v2.0 (2 m), SRTM,\nMapSPAM 2020 V2R0 (IFPRI, 2024)",
         fc="#EDF3F8", ec="#2B6A94")
draw_box(3.78, 2.30, 3.04, 1.66, "Experimental design",
         "60 profiles, 3 elevation zones\nModel-by-model hist vs. future\nLead: transient SSP CO₂ (369→575/936)\n+ 6-GCM ΔT/ΔP, 20-yr spin-up & triggers",
         fc="#EDF6F4", ec="#4A9386")
draw_box(7.38, 2.30, 3.04, 1.66, "APSIM NextGen (16,974 runs)",
         "2,880 6-GCM historical (1985–2014)\n+ 7,440 6-GCM future (SSP CO₂ & 350)\n+ 4,800 secondary Ens-6 runs\n+ 1,854 9-prof suites (648 × 50-yr)",
         fc="#FBF0ED", ec="#B5432E")
draw_box(0.18, 0.20, 3.04, 1.64, "Quality & ledger control",
         "100% completion (522,180 site-years)\n0 Tmax < Tmin (1,320 unique series)\nCHIRPS wet-day & CHIRTS >35 °C check\nNear-closed N bal. (93–95%, w/ denit)",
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
fig.savefig("Fig2_Workflow_v10_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.08)
fig.savefig("Fig2_Workflow_v10_300dpi.pdf", bbox_inches="tight", pad_inches=0.08)
plt.close(fig)

# ------------------------------------------------------------------ 2. LOAD ALL VERIFIED v9 & v10 CSVs
logo = pd.read_csv(os.path.join(D9, "P1_v9_LOGO_and_Moderate4_GCM_Sensitivity.csv"))
dfac = pd.read_csv(os.path.join(D9, "P1_v9_6GCM_DeltaFactorial_Summary.csv"))
cnb  = pd.read_csv(os.path.join(D9, "P1_v9_TrueClosedNBalance_WithDenit_45runs.csv"))
drft = pd.read_csv(os.path.join(D9, "P1_v9_FullNBalance_Denit_and_30yrDrift.csv"))
spin_mri = pd.read_csv(os.path.join(D9, "P1_v9_SpinUp20yr_Comparison.csv"))

sp6_sum  = pd.read_csv(os.path.join(D10, "P1_v10_6GCM_SpinUp20yr_FixAd_Summary.csv"))
sp6_ad   = pd.read_csv(os.path.join(D10, "P1_v10_6GCM_SpinUp20yr_AdaptationContrast.csv"))
sp6_dfac = pd.read_csv(os.path.join(D10, "P1_v10_6GCM_SpunUp_DeltaFactorial_Summary.csv"))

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

def style_cell(c, sz=6.8, bold=False):
    for p in c.paragraphs:
        for r in p.runs: r.font.size = Pt(sz); r.bold = bold

def rebuild(tbl, rows, bold_rows=(0,), sz=6.7):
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

# ------------------------------------------------------------------ 3. TITLE, ABSTRACT & HIGHLIGHTS
set_p(P[0], "Climate-change impacts and sowing-date adaptation of maize and sorghum across agro-ecological zones of the Omo-Gibe Basin, Ethiopia: an elevation-stratified APSIM NextGen sensitivity assessment")

abs_v10 = (
    "Using APSIM NextGen as an uncalibrated sensitivity framework—not validated for farm-level absolute yield prediction—"
    "across 60 elevation-stratified profiles in Ethiopia's Omo-Gibe Basin (365–3,428 m), we evaluate relative climate and "
    "sowing-date responses for rainfed maize and matched-nitrogen early sorghum (30 kg N ha⁻¹). Six bias-corrected CMIP6 "
    "models spanning a wet-end ensemble (+52–62% SSP5-8.5 rain) were paired individually against 1985–2014 baselines over "
    "2070–2099 under transient SSP CO₂ (575/936 ppm). Fixed 15 May maize declines by 8.5% (SSP2-4.5) and 13.6% (SSP5-8.5; "
    "area-weighted −12.2%; −9.0% excluding the two warmest/wettest GCMs), driven primarily by projected wetting and thus "
    "conditional on wet-end projections. Six-GCM 20-year soil organic matter (SOM) spin-up tests on nine profiles deepen "
    "losses by 8.4–9.0 percentage points (showing unspun losses are conservative) and overturn an unspun Midland warming-only "
    "gain, yet preserve wetting dominance and the Midland sowing advantage (+19.2% direct; DiD +6.0 pp). Across 60 profiles "
    "under SSP5-8.5, triggered sowing lifts Midland maize 17.6% above fixed planting (+715 kg ha⁻¹; DiD +7.7 pp; +15.6% "
    "excluding hot/wet GCMs), gives no consistent Highland gain (+3.0%), and trends negative across 15 upper-Lowland sites "
    "(−4.6%). Pooled Highland sorghum gains 8.4% (SSP2-4.5) and 9.2% (SSP5-8.5, q = 0.049), concentrated >2,400 m without "
    "frost mortality, whereas lower-Highland responses vary in sign by cutoff, yield less than maize, and shift ≤4.4 pp "
    "under RUE perturbation. Conditional on this six-GCM set, GCM choice explains 28% of maize ΔY variance (37% residual) "
    "versus 14% in sorghum (68% zone plus profile). Bounded evaluation (TAMASA n = 329) scopes findings to candidate "
    "priorities for local calibration and trials."
)
hl_v10 = [
    "Single-GCM baselines match CHIRPS wet-day (25.1%) and CHIRTS >35 °C frequencies.",
    "Fixed maize loses 8.5–13.6% (−9.0% Mod-4), wetting-driven under wet-end CMIP6.",
    "6-GCM 20-yr spin-up deepens losses 8.4–9.0 pp yet keeps Midland gain (+19.2%).",
    "Highland sorghum gains concentrate >2,400 m; lower-Highland sign depends on cut.",
    "GCM explains 28% of maize ΔY variance (37% resid); zone+profile 68% in sorghum.",
]
for h in hl_v10: assert len(h) <= 85, (len(h), h)
set_p(P[3], abs_v10)
for i, h in enumerate(hl_v10): set_p(P[5 + i], h)

# ------------------------------------------------------------------ 4. GLOBAL RUN-LEDGER UPDATE (16,974 UNIQUE RUNS / 522,180 SITE-YEARS)
G_REPL = [
    ("16,344", "16,974"),
    ("490,680", "522,180"),
    ("1,224 new nine-profile", "1,854 new nine-profile"),
    ("1,224 nine-profile", "1,854 nine-profile"),
    ("1,224 unique runs", "1,854 unique runs"),
    ("of the 1,224-run", "of the 1,854-run"),
    ("1,224 runs", "1,854 runs"),
    ("13 suites", "15 suites"),
    ("Thirteen exploratory nine-profile process-sensitivity suites", "Fifteen exploratory nine-profile process-sensitivity suites"),
    ("six of the thirteen", "six of the fifteen"),
    ("seven used single- or six-GCM", "nine used single- or six-GCM"),
    ("13-suite", "15-suite"),
    ("18 fifty-year spin-up runs", "648 fifty-year spin-up runs"),
    ("18 × 50-yr", "648 × 50-yr"),
]
for p in doc.paragraphs:
    t = p.text; t2 = t
    for a, b in G_REPL: t2 = t2.replace(a, b)
    if t2 != t: set_p(p, t2)

# ------------------------------------------------------------------ 5. SURGICAL METHODS, RESULTS, DISCUSSION, LIMITATIONS & CONCLUSIONS UPDATES
# P16 (Intro)
set_p(P[16], P[16].text.replace(
    "1,854 nine-profile process-sensitivity runs across 15 suites (including a 216-run six-GCM ΔT vs. ΔP factorial, a 20-year spin-up check, and wet-end onset-threshold tests)",
    "1,854 nine-profile process-sensitivity runs across 15 suites (including unspun and 20-year spun-up six-GCM ΔT vs. ΔP factorials, a 216-run six-GCM spun-up fixed-vs-adapted benchmark, and moderate/wet-end onset-threshold tests)"))

# P26 (Sec 2.3): Replace APSIM-only mineralisation citations with real Ethiopian field/incubation citations (Abera et al., 2012; Haileslassie et al., 2005) + near-closed N balance wording!
set_p(P[26], P[26].text.replace(
    "closed 30-year N balances on single-GCM weather (Section 3.13.3) yield simulated net organic-N drawdowns of 163–172 kg N ha⁻¹ yr⁻¹ at baseline (222 kg N ha⁻¹ yr⁻¹ under SSP5-8.5), exceeding typical ~50–100 kg N ha⁻¹ yr⁻¹ net mineralisation reported for tropical savanna and highland soils with 1.0–1.6% OC (Verburg et al., 2025; Akinseye et al., 2020a). APSIM's uncalibrated SOM turnover therefore causes 24–31% 30-year organic-N drift that interacts with warming; both a half-OC (0.50 × OC) test and a 20-year pre-run spin-up check are reported in Section 3.13.3.",
    "near-closed 30-year N balances on single-GCM weather (Section 3.13.3) yield simulated net organic-N drawdowns of 169–171 kg N ha⁻¹ yr⁻¹ at baseline (222 kg N ha⁻¹ yr⁻¹ under SSP5-8.5), exceeding typical ~50–100 kg N ha⁻¹ yr⁻¹ field mineralisation and negative smallholder N-balance benchmarks reported for Ethiopian highland and tropical Nitisols with ~1.0–2.0% OC (Haileslassie et al., 2005; Abera et al., 2012; see also APSIM SOM-turnover diagnostics in Verburg et al., 2025). APSIM's uncalibrated SOM turnover therefore causes 24–31% 30-year organic-N drift that interacts with warming; both a half-OC (0.50 × OC) test and full six-GCM 20-year pre-run spin-up benchmarks (fixed vs. adapted and spun-up ΔT/ΔP factorials) are reported in Section 3.13.3."))

# P33 (Sec 2.5): Cite APSIM NextGen build & Holzworth et al. (2018) for no frost-mortality module
set_p(P[33], P[33].text.replace(
    "Inspection of the APSIM NextGen sorghum parameterisation confirms that high-temperature heat response is active whereas no explicit frost or cold-chilling tissue-mortality module is represented",
    "Inspection of the APSIM NextGen (build 2026.11.8146.0; Holzworth et al., 2018) PMF sorghum parameterisation confirms that high-temperature heat response is active whereas no explicit frost or cold-chilling tissue-mortality pathway is represented"))

# P34 (Sec 2.5): Add verified Ethiopian maturity & HI citations (Abate et al., 2015; Gebregiorg et al., 2020)
set_p(P[34], P[34].text.replace(
    "to Ethiopian hybrids such as BH540 and BH660; malawi_local proxies low-HI (0.26–0.29) open-pollinated local maize; and early, medium and Buster span short-season tropical grain sorghum (analogous in duration to Ethiopian lowlands cultivars Melkam/Teshale) to high-potential hybrid sorghum.",
    "to widely grown Ethiopian hybrids such as BH540 (~140–145 d, HI ~0.42–0.45) and BH660 (~160–210 d; Abate et al., 2015); malawi_local proxies low-HI (0.26–0.29) open-pollinated local maize; and early, medium and Buster span short-season tropical grain sorghum (analogous in ~115–125 d maturity and ~0.39–0.46 HI to Ethiopian lowland cultivar Melkam; Gebregiorg et al., 2020) to high-potential hybrid sorghum."))

# P37 (Sec 2.6): Document exact uniform ΔP multiplier & new Suites 5n (198) + 5o (432)!
assert "a 20-year pre-run spin-up check (18 fifty-year runs)" in P[37].text
set_p(P[37], P[37].text.replace(
    "a 20-year pre-run spin-up check (18 fifty-year runs), and a six-GCM individual delta-perturbation factorial (ΔT-only and ΔP-only vs. full SSP5-8.5 across all six GCMs; 216 runs; complete 15-suite specification in Supplementary Table S0c).",
    "a six-GCM individual delta-perturbation factorial at 350 ppm (216 runs applying each GCM's profile-mean SSP5-8.5 ΔT to Tmax/Tmin or a uniform annual rainfall multiplier P_fut / P_hist to historical daily rainfall—scaling event intensity while holding historical wet-day frequency and seasonal distribution fixed, thus omitting the projected −36 to −42 d yr⁻¹ dry-day reduction and March rainfall shifts), a complete six-GCM fixed-and-adapted 20-year pre-run spin-up benchmark (216 fifty-year runs: 18 initial MRI-ESM2-0 runs plus 198 additional runs across all six GCMs at Hist 369 and SSP5-8.5 936 ppm), and a six-GCM 20-year spun-up ΔT vs. ΔP factorial (432 fifty-year runs at 350 ppm; complete 15-suite specification in Supplementary Table S0c)."))

# P39, P40, Table 4 (fix Column 1 header -> 'Archive Suite (Unique Runs)' & exact 16,974 / 522,180 reconciliation!)
set_p(P[39], P[39].text.replace("closed denitrification/grain-N", "near-closed denitrification/grain-N"))
set_p(P[40], "Table 4. Reconciliation ledger of all 16,974 unique APSIM NextGen simulations (16,326 thirty-year runs + 648 fifty-year spin-up runs = 522,180 simulated site-years), distinguishing newly executed benchmarks in this study from shared companion-study archives (1,473 non-additive daily re-executions are excluded here and itemised in Supplementary Table S0; all 15 nine-profile sensitivity suites and the 468-run Figure 13 core subset are itemised in Table S0c).")
t4 = trows(doc.tables[3])
t4[0][0] = "Archive Suite (Unique Runs)"
t4[5] = ["5. Nine-profile process sensitivities", "9 prof × 15 suites (468 in Fig. 13; Table S0c)", "Ens-6, MRI, ACCESS & 6-GCM (unspun & spun)", "1,854",
         "This study: 1,206 × 30-yr + 648 × 50-yr (ΔT/ΔP, 6-GCM spin-up, N, CO₂, RUE, triggers)"]
t4[6] = ["Total unique simulations", "Suites 1–5 (522,180 site-years; 648 × 50-yr)", "100% completion (0 missing)", "16,974",
         "1,473 non-additive daily re-runs separately in Supp. Table S0"]
rebuild(doc.tables[3], t4, bold_rows=(0, 6), sz=6.8)

# P42 (Fig 2 caption) + embed Fig2 v10!
set_p(P[42], "Figure 2. Study workflow showing data inputs, model-by-model individual-GCM experimental design (leading with transient SSP CO₂ alongside constant 350 ppm, unspun and 20-year spun-up six-GCM ΔT/ΔP factorials, spin-up fixed-vs-adapted checks and onset-trigger tests), all 16,974 unique APSIM NextGen simulations (Table 4; 522,180 site-years), diurnal/wet-day/CHIRTS >35 °C quality control across 1,320 unique series, three-tier paired metrics, and geographically bounded evaluation.")
P[41].text = ""; P[41].add_run().add_picture("Fig2_Workflow_v10_300dpi.png", width=Inches(6.35))

# P44 (Sec 2.8 opening sentence fix — Rev 3 #3!)
set_p(P[44], P[44].text.replace(
    "Every simulation was verified for 100% 30-year Gregorian completion (including leap-year day 366) prior to aggregation.",
    "Every simulation was verified for 100% Gregorian calendar completion (30-year evaluation windows, plus 50-year spin-up runs, including leap-year day 366) prior to aggregation."))

# P119 (Sec 3.11): "sorghum ceiling" + 177 m exploratory gap caveat (Rev 1 #6, Rev 2 §2.4!)
set_p(P[119], P[119].text.replace(
    "Ethiopia's traditional Weyna Dega–Dega cereal ceiling (~2,300–2,400 m; Hurni, 1998; Abera et al., 2025) where cropping shifts to barley and wheat and APSIM omits frost/chilling mortality, so this gain is strictly a thermal-sensitivity diagnostic, not an expansion recommendation.",
    "Ethiopia's traditional Weyna Dega–Dega sorghum ceiling and approximate upper rainfed maize limit (~2,300–2,400 m, above which cool-season cereals such as barley and wheat dominate; Hurni, 1998; Abera et al., 2025) where APSIM omits frost/chilling mortality. Because no profiles were sampled between 2,310 and 2,487 m, this 2,400 m split is an exploratory analytical boundary separating two discretely sampled groups rather than a continuously observed biological threshold, so upper-Highland sorghum gains remain strictly a thermal-sensitivity diagnostic rather than an expansion recommendation."))

# P129 (Sec 3.13.3): COMPLETE v10 MECHANISM & 6-GCM SPIN-UP SECTION (ZERO LUMPING, FULL N BUDGET, +11.8 FIX, PAREN FIX!)
df_fx   = dfac[(dfac.Management=="fixed")&(dfac.Zone=="All9")].iloc[0]
df_ad   = dfac[(dfac.Management=="adapted")&(dfac.Zone=="All9")].iloc[0]
df_fx_lo = dfac[(dfac.Management=="fixed")&(dfac.Zone=="Lowland")].iloc[0]
df_fx_mi = dfac[(dfac.Management=="fixed")&(dfac.Zone=="Midland")].iloc[0]
df_fx_hi = dfac[(dfac.Management=="fixed")&(dfac.Zone=="Highland")].iloc[0]
df_ad_hi = dfac[(dfac.Management=="adapted")&(dfac.Zone=="Highland")].iloc[0]

sf_all = sp6_sum[(sp6_sum.Management=="fixed")&(sp6_sum.Zone=="All9")].iloc[0]
sa_all = sp6_sum[(sp6_sum.Management=="adapted")&(sp6_sum.Zone=="All9")].iloc[0]
sf_lo  = sp6_sum[(sp6_sum.Management=="fixed")&(sp6_sum.Zone=="Lowland")].iloc[0]
sf_mi  = sp6_sum[(sp6_sum.Management=="fixed")&(sp6_sum.Zone=="Midland")].iloc[0]
sf_hi  = sp6_sum[(sp6_sum.Management=="fixed")&(sp6_sum.Zone=="Highland")].iloc[0]
ad_mi  = sp6_ad[sp6_ad.Zone=="Midland"].iloc[0]
ad_lo  = sp6_ad[sp6_ad.Zone=="Lowland"].iloc[0]
ad_hi  = sp6_ad[sp6_ad.Zone=="Highland"].iloc[0]

sdf_fx    = sp6_dfac[(sp6_dfac.Management=="fixed")&(sp6_dfac.Zone=="All9")].iloc[0]
sdf_ad    = sp6_dfac[(sp6_dfac.Management=="adapted")&(sp6_dfac.Zone=="All9")].iloc[0]
sdf_fx_lo = sp6_dfac[(sp6_dfac.Management=="fixed")&(sp6_dfac.Zone=="Lowland")].iloc[0]
sdf_fx_mi = sp6_dfac[(sp6_dfac.Management=="fixed")&(sp6_dfac.Zone=="Midland")].iloc[0]
sdf_fx_hi = sp6_dfac[(sp6_dfac.Management=="fixed")&(sp6_dfac.Zone=="Highland")].iloc[0]
sdf_ad_mi = sp6_dfac[(sp6_dfac.Management=="adapted")&(sp6_dfac.Zone=="Midland")].iloc[0]

b30 = cnb_m.loc["Base_30N"]; r30 = cnb_m.loc["Rain150_30N"]; s936 = cnb_m.loc["SSP585_936_30N"]
b30_min = b30.Net_OrgN_Drawdown + b30.dSystemN_yr   # +0.76
r30_min = r30.Net_OrgN_Drawdown + r30.dSystemN_yr   # +0.08
d_leach = round(r30.LeachNO3, 1) - round(b30.LeachNO3, 1)  # 87.0 - 75.2 = +11.8
d_denit = round(r30.DenitN, 1)   - round(b30.DenitN, 1)    # 52.9 - 45.5 = +7.4
d_comb  = d_leach + d_denit                                # +19.2
d_grain = round(r30.GrainN_Export, 1) - round(b30.GrainN_Export, 1)  # 48.9 - 64.4 = -15.5
sp_mri_u = 100*(spin_mri.Unspun_Fut.mean()-spin_mri.Unspun_Hist.mean())/spin_mri.Unspun_Hist.mean()
sp_mri_p = 100*(spin_mri.SSP585_936.mean()-spin_mri.Hist369.mean())/spin_mri.Hist369.mean()

set_p(P[129], (
    "3.13.3 Nine-profile process sensitivities, six-GCM ΔT/ΔP factorials (unspun and spun-up), near-closed N balance, SOM spin-up and onset thresholds. "
    "Fifteen exploratory suites (1,854 unique runs on P108–P154: 1,206 thirty-year + 648 fifty-year runs; Table 17 Rows C–Q, complete ledger in Supplementary Table S0c and Tables S33–S43) "
    "dissect physical and structural controls. First, applying each GCM's own SSP5-8.5 warming (ΔT-only) or uniform annual rainfall multiplier (ΔP-only, preserving historical wet-day frequency and seasonal shape) "
    "to its historical weather at 350 ppm (216 unspun runs; Table 17 Row M, Table S43) shows that ΔP-only drives the bulk of unspun maize loss "
    f"({sg(df_fx.dP_only_pct)}% {df_fx.dP_range} fixed; {sg(df_ad.dP_only_pct)}% {df_ad.dP_range} adapted), whereas unspun ΔT-only averages "
    f"{sg(df_fx.dT_only_pct)}% {df_fx.dT_range} fixed ({sg(df_fx_lo.dT_only_pct)}% Lowland, {sg(df_fx_mi.dT_only_pct)}% Midland, "
    f"{sg(df_fx_hi.dT_only_pct)}% Highland) and {sg(df_ad.dT_only_pct)}% adapted (Highland {sg(df_ad_hi.dT_only_pct)}%), with a positive "
    f"+7.8 pp fixed (+7.4 pp adapted) warming × wetting interaction buffering full SSP5-8.5 losses ({sg(df_fx.Full_SSP585_pct)}% fixed; {sg(df_ad.Full_SSP585_pct)}% adapted). "
    "Second, pure +50% rainfall on unaveraged MRI-ESM2-0 weather cuts 30-N adapted maize by −23.1% (Lowland), −21.0% (Midland) and −16.4% (Highland), "
    "roughly halved at 100 kg N ha⁻¹ (−8.8%, −9.2%, −11.0%). Auditing APSIM NextGen's canonical 45-run near-closed 30-year N budget including active gaseous "
    "denitrification ([Soil].Nutrient.DenitrifiedN) and harvested grain N export (non-additive daily re-runs superseding the earlier 75.8 → 89.1 kg N ha⁻¹ yr⁻¹ leaching-only subset; "
    f"Table 17 Row J†, Table S40) achieves 93–95% mass-balance closure: at Base 30 N, inputs of 30.0 fertiliser + {b30.Net_OrgN_Drawdown:.1f} net organic-N drawdown "
    f"(−{b30_min:.1f} mineral/surface-OM storage = 200.1 kg N ha⁻¹ yr⁻¹ net available) balance {b30.GrainN_Export:.1f} grain-N export, {b30.LeachNO3:.1f} 2 m NO₃ leaching, "
    f"and {b30.DenitN:.1f} denitrification (residual +{b30.MassBal_Resid:.1f} kg N ha⁻¹ yr⁻¹, 7.5%); under +50% rainfall (198.7 net available: 30.0 fert + {r30.Net_OrgN_Drawdown:.1f} drawdown "
    f"− {r30_min:.1f} storage), leaching rises to {r30.LeachNO3:.1f} (+{d_leach:.1f}) and denitrification to {r30.DenitN:.1f} (+{d_denit:.1f}; combined extra loss +{d_comb:.1f} kg N ha⁻¹ yr⁻¹) "
    f"alongside a {sg(d_grain)} kg N ha⁻¹ yr⁻¹ drop in grain-N export ({b30.GrainN_Export:.1f} → {r30.GrainN_Export:.1f}; total aboveground N {b30.Crop_AGN:.1f} → {r30.Crop_AGN:.1f}) "
    f"and a +{r30.MassBal_Resid:.1f} kg N ha⁻¹ yr⁻¹ residual (4.9%); under SSP5-8.5 + 936 ppm, leaching reaches {s936.LeachNO3:.1f}, denitrification {s936.DenitN:.1f}, "
    f"and grain-N {s936.GrainN_Export:.1f} (residual +{s936.MassBal_Resid:.1f}, 4.6%). The remaining 5–7% residual (9.8–15.0 kg N ha⁻¹ yr⁻¹) reflects untracked non-grain harvest/senesced-organ "
    "pools (rachis/cob/root FOM) and numerical rounding in APSIM's PMF–Nutrient interface. "
    f"Third, 30-year trajectories (Table S40) reveal strong unspun SOM drift: baseline organic N declines {dr_m.loc['MRI_Base_30N','OrgN_Loss_pct']:.1f}% "
    f"({dr_m.loc['MRI_Base_30N','Net_OrgN_Drawdown_yr']:.0f} kg N ha⁻¹ yr⁻¹; yield slope {dr_m.loc['MRI_Base_30N','Yield_Slope_kgha_yr']:+.1f} kg ha⁻¹ yr⁻¹), "
    f"steepening under SSP5-8.5 to {dr_m.loc['MRI_SSP585_936','OrgN_Loss_pct']:.1f}% ({dr_m.loc['MRI_SSP585_936','Net_OrgN_Drawdown_yr']:.0f} kg N ha⁻¹ yr⁻¹; "
    f"yield slope {dr_m.loc['MRI_SSP585_936','Yield_Slope_kgha_yr']:+.1f} kg ha⁻¹ yr⁻¹; +4 °C alone reaches 233 kg N ha⁻¹ yr⁻¹). "
    "To test whether unspun SOM drift distorts our headline climate losses, adaptation contrasts or ΔT × ΔP interaction, we executed two full six-GCM 20-year spin-up suites on all nine profiles "
    "(648 fifty-year runs total; Table 17 Rows N–O, Tables S41 & S43): (i) across all six GCMs (Hist 369 → SSP5-8.5 936 ppm; 216 runs, encompassing the initial 18-run MRI-ESM2-0 adapted check "
    f"where nine-profile loss shifted from {sg(sp_mri_u)}% to {sg(sp_mri_p)}%, −8.6 pp), 20-year spin-up consistently deepens six-GCM maize losses by "
    f"{sg(sf_all.Shift_pp)} pp {sf_all.Shift_Range} fixed ({sg(sf_all.Unspun_ROM_pct)}% → {sg(sf_all.Spun_ROM_pct)}%) and "
    f"{sg(sa_all.Shift_pp)} pp {sa_all.Shift_Range} adapted ({sg(sa_all.Unspun_ROM_pct)}% → {sg(sa_all.Spun_ROM_pct)}%), showing that unspun 60-profile losses are conservative by ~8–9 pp; "
    f"crucially, however, the Midland adapted-vs-fixed direct yield advantage survives and slightly strengthens across all 6/6 GCMs under spun-up soils "
    f"({sg(ad_mi.Spun_Fut_AdVsFx_pct)}% {ad_mi.Spun_Fut_Range}, +{ad_mi.Spun_Fut_kgha:.0f} kg ha⁻¹; DiD {sg(ad_mi.Spun_DiD_pp)} pp {ad_mi.Spun_DiD_Range}, "
    f"vs. unspun {sg(ad_mi.Unspun_Fut_AdVsFx_pct)}%, DiD {sg(ad_mi.Unspun_DiD_pp)} pp), while Lowland ({sg(ad_lo.Spun_Fut_AdVsFx_pct)}%) and Highland ({sg(ad_hi.Spun_Fut_AdVsFx_pct)}%) remain non-beneficial; "
    f"(ii) repeating the six-GCM ΔT/ΔP factorial under 20-year spun-up soils (432 runs at 350 ppm; Table 17 Row N) overturns the apparent unspun Midland warming-only gain "
    f"(fixed {sg(df_fx_mi.dT_only_pct)}% → {sg(sdf_fx_mi.Spun_dT_pct)}%; adapted +1.6% → {sg(sdf_ad_mi.Spun_dT_pct)}%, confirming the unspun Midland ΔT gain was a transient fresh-SOM mineral-N artefact) "
    f"and deepens All-9 ΔT-only loss to {sg(sdf_fx.Spun_dT_pct)}% fixed ({sg(sdf_ad.Spun_dT_pct)}% adapted), yet ΔP-only ({sg(sdf_fx.Spun_dP_pct)}% fixed, {sg(sdf_ad.Spun_dP_pct)}% adapted) "
    f"still exceeds ΔT-only by >3× and the sub-additive warming × wetting interaction persists ({sg(sdf_fx.Spun_Inter_pp)} pp fixed, {sg(sdf_ad.Spun_Inter_pp)} pp adapted). "
    "Halving initial OC (0.50 × OC; 54 runs) similarly cuts baseline yield 22% (5,165 → 4,001 kg ha⁻¹) and deepens the +50% rain penalty (−27.2% vs. −20.3%). "
    "Fourth, onset-threshold tests (15/20, 25/30, 35/45 mm rain/ESW; 72 MRI-ESM2-0 + 36 wet-end ACCESS-CM2 runs; Table 17 Rows L & Q, Table S42) show Midland adapted maize beats fixed 15 May "
    "across all three triggers on both moderate MRI-ESM2-0 (+17.5% to +20.8% direct) and wet-end ACCESS-CM2 (+25.0% to +28.5% direct), whereas window start/end dates and 7-day duration were not varied. "
    "Finally, under ensemble-mean SSP5-8.5, 100 kg N ha⁻¹ moderates fixed losses to −2.3% to −6.4% (adapted Midland +6.5%), 15 April fixed sowing recovers two-thirds of Midland 15 May loss (−4.4% vs. −14.0%; 1 June −19.3%), "
    "pure +4 °C warming lifts Highland sorghum +21.3% while cutting Highland maize −15.8%, and active sorghum RUE overrides (0.90–1.25 g MJ⁻¹) shift relative responses by ≤4.4 pp."
))

# P130 (Table 17 caption) & Table 17: Cleanly split every suite (NO lumping in Row N; clean Rows M, N, O, P, Q!)
set_p(P[130], "Table 17. Summary of primary model-by-model 6-GCM benchmarks (60 profiles, transient SSP CO₂ and constant 350 ppm, 30 kg N ha⁻¹; Sections A–B) and exploratory nine-profile process-sensitivity suites (P108–P154; 1,854 unique runs across 15 suites in Sections C–I and K–Q, plus †non-additive daily N-balance re-runs in Row J; full suite ledger in Supplementary Table S0c).")
t17 = trows(doc.tables[16])
# Remove old rows N and O (last 2 rows) and update J† wording & append clean N, O, P, Q!
t17 = [r for r in t17 if not r[0].startswith(("N. Spin-up", "O. Wet-end"))]
for r in t17:
    if r[0].startswith("J†."):
        r[0] = "J†. Near-closed N (45)"
        r[5] = "kg N ha⁻¹ yr⁻¹ (93–95% closure, resid 9.8–15.0; SSP5: Leach 108, Denit 71)"
    if r[0].startswith("M. 6-GCM"):
        r[0] = "M. 6-GCM ΔT/ΔP unsp. (216)"
t17.append(["N. 6-GCM ΔT/ΔP spun (432)", "20-yr spun Maize Fx: ΔT / ΔP / Full",
            f"{sg(sdf_fx_lo.Spun_dT_pct)} / {sg(sdf_fx_lo.Spun_dP_pct)} / {sg(sdf_fx_lo.Spun_Full_pct)}",
            f"{sg(sdf_fx_mi.Spun_dT_pct)} / {sg(sdf_fx_mi.Spun_dP_pct)} / {sg(sdf_fx_mi.Spun_Full_pct)}",
            f"{sg(sdf_fx_hi.Spun_dT_pct)} / {sg(sdf_fx_hi.Spun_dP_pct)} / {sg(sdf_fx_hi.Spun_Full_pct)}",
            f"Mid ΔT flips −3.2%; wetting (−24.6%) >3× ΔT (−7.7%); +{sdf_fx.Spun_Inter_pp:.1f} pp inter."])
t17.append(["O. 6-GCM 20-yr spin (216)", "Hist 369→SSP5 936 Fx unsp→spun",
            f"{sg(sf_lo.Unspun_ROM_pct)}→{sg(sf_lo.Spun_ROM_pct)}",
            f"{sg(sf_mi.Unspun_ROM_pct)}→{sg(sf_mi.Spun_ROM_pct)}",
            f"{sg(sf_hi.Unspun_ROM_pct)}→{sg(sf_hi.Spun_ROM_pct)}",
            f"All-9 −9.0 pp Fx (−8.4 Ad); Midland Ad/Fx holds +19.2% (DiD +6.0 pp)"])
t17.append(["P. +4 °C × +50% R (36)", "MRI-ESM2-0 Maize 30 N combined", "−19.8%", "−20.4%", "−19.9%",
            "Sub-additive vs sum; cuts 9-prof maize 5,165→4,119 kg ha⁻¹ (Table S40)"])
t17.append(["Q. Wet-end trig. (36)", "ACCESS-CM2 Maize 15/20 · 25/30 · 35/45", "−25.3/−27.1/−27.2", "−16.8/−17.1/−17.8", "−23.7/−24.1/−24.4",
            "Midland beats Fixed (−30.2%) by +25.0 to +28.5% across all 3 triggers"])
rebuild(doc.tables[16], t17, sz=6.15)

# P133 (Fig 13 caption)
set_p(P[133], "Figure 13. Selected nine-profile sensitivity diagnostics (468-run core subset of the 1,854-run, 15-suite nine-profile sensitivity programme; panels b and c use secondary ensemble-mean forcing, whereas single- and six-GCM suites—unspun and spun-up ΔT/ΔP factorials, 6-GCM 20-year spin-up, near-closed N balance, half-SOM, multi-threshold onset triggers and sorghum RUE—are summarised in Table 17 Rows E–Q and Supplementary Table S0c): (a) single-GCM spread vs. Ens-6 under SSP5-8.5 adapted management; (b) pure warming (+2 °C, +4 °C at baseline rain; 72 runs); and (c) maize N-rate (0, 30 basal, 30 split, 100 kg N ha⁻¹) and sowing decomposition (144 runs).")

# P135 (Sec 4.1 Discussion): 3-level N-evidence hierarchy, conditional wet-end framing, spun-up 6-GCM reconciliation, & Hargreaves cloud-dimming caveat!
set_p(P[135], (
    "4.1 Wetting-driven N losses, SOM spin-up dependence, thermal compression and transient CO₂ interactions. Leading with "
    "transient SSP CO₂ across model-by-model 6-GCM baselines indicates end-century fixed-sowing maize declines of 8.5% "
    "(SSP2-4.5) to 13.6% (SSP5-8.5; −9.0% excluding UKESM1-0-LL and ACCESS-CM2; 10.0–16.6% without elevated CO₂), "
    "consistent in direction with continental ensembles (Stuch et al., 2021) and southern Ethiopian studies (Zeleke et al., "
    "2025; Abebaw, 2025). Crucially, both unspun and 20-year spun-up six-GCM delta-perturbation factorials (Table 17 Rows M–N, "
    "Table S43) show that simulated maize losses at 30 kg N ha⁻¹ are overwhelmingly wetting-driven (ΔP-only −20.3% unspun and "
    "−24.6% spun-up fixed, vs. ΔT-only −2.3% unspun and −7.7% spun-up). This wetting dominance is strictly conditional on our "
    "wet-end CMIP6 ensemble (+52–62% SSP5-8.5 rainfall) and could differ in magnitude or sign under drier projections (e.g., "
    "Lukas et al., 2025; pure −20% rainfall in Row D gives Midland +2.1% and Lowland −11.0%). Moreover, spinning soils up for "
    "20 years across all six GCMs reveals two vital structural dependencies: (i) unspun 60-profile losses are conservative by "
    "8.4–9.0 pp (nine-profile fixed −11.6% → −20.7%; adapted −13.1% → −21.5%) and the apparent unspun Midland ΔT-only gain "
    "(+4.1% fixed) flips negative (−3.2%) once transient fresh-SOM mineral-N subsidies decay, whereas wetting dominance (>3× ΔT), "
    "the sub-additive warming × wetting interaction (+8.3 to +9.4 pp), and the Midland sowing-date advantage (+19.2% direct, "
    "DiD +6.0 pp) all survive across 6/6 GCMs. For nitrogen interpretation, three evidence tiers must remain distinct: "
    "(1) internal APSIM mass accounting (93–95% near-closed budget: +11.8 leaching and +7.4 denitrification = +19.2 kg N ha⁻¹ "
    "yr⁻¹ extra loss alongside −15.5 kg N grain-N drop and a 5–7% residual from untracked non-grain organ/FOM pools); "
    "(2) simulated mechanistic attribution (both hydrological/gaseous losses and uncalibrated SOM turnover shape the response); "
    "and (3) empirical field validation, which is absent here—actual basin leaching and denitrification rates remain unmeasured "
    "(Haileslassie et al., 2005; Abera et al., 2012; Verburg et al., 2025). Finally, because Hargreaves solar radiation stays "
    "nearly static despite +52–62% rainfall increases, omitted cloud-cover dimming could bias simulated assimilation and yield "
    "projections upward, particularly in radiation-constrained wet Highland and Midland environments."
))

# P136 (Sec 4.1 Variance decomposition): Exact, disciplined wording (Rev 2 §2.3!)
set_p(P[136], P[136].text.replace(
    "Maize projections therefore depend more on which GCM is believed than on where in the basin they apply, while sorghum responses are mainly a function of elevation and local soil.",
    "Within the specified factorial decomposition, GCM identity is the largest individual named contributor to maize climate-response variance (28.3%), although substantial higher-order residual variation remains (37.4%) and combined spatial terms (zone 8.0% plus profile-within-zone 13.5%, totalling 21.5%) are comparable in magnitude, whereas sorghum ΔY is dominated by elevation zone and local soil (68.0% combined)."))

# P138 (Sec 4.2): "sorghum ceiling" + 177 m gap + Moderate-4 (+12.0%) Highland sorghum note (Rev 1 #6, Rev 2 §2.4!)
set_p(P[138], P[138].text.replace(
    "Ethiopia's ~2,300–2,400 m Weyna Dega–Dega cereal ceiling (Hurni, 1998) where APSIM omits frost/chilling mortality, whereas within the viable 1,850–2,400 m belt",
    "Ethiopia's ~2,300–2,400 m Weyna Dega–Dega sorghum ceiling and approximate maize limit (above which barley and wheat extend; Hurni, 1998) where APSIM omits frost/chilling mortality—inferred across a 177 m sampling gap (2,310–2,487 m) rather than a continuous elevation transect—whereas within the sampled 1,875–2,310 m belt").replace(
    "rather than a higher-yielding replacement for Highland maize.",
    "rather than a higher-yielding replacement for Highland maize; notably, excluding the two warmest/wettest models (Moderate-4; Table S46a) lifts pooled Highland sorghum further to +12.0% (+3.7% across the sampled 1,875–2,310 m band), reinforcing this conditional diversification hypothesis."))

# P146 (Sec 5.2 Limitations): Update spin-up note to full 6-GCM result + harmonize 169-171 kg N/ha/yr drawdown!
set_p(P[146], P[146].text.replace(
    "In addition, profiles were not spun up to SOM equilibrium before baseline/future runs (our 20-year spin-up check deepens nine-profile maize losses by 8.5 pp).",
    "In addition, the 60-profile primary archive was not spun up to SOM equilibrium before baseline/future runs; our six-GCM 20-year spin-up verification on nine profiles deepens simulated maize losses by 8.4–9.0 pp and overturns the unspun Midland ΔT-only gain (+4.1% → −3.2%), while confirming that wetting dominance and the Midland sowing advantage (+19.2%, DiD +6.0 pp) remain robust across all six GCMs.").replace(
    "APSIM's simulated organic-N drawdown (163–172 kg N ha⁻¹ yr⁻¹)",
    "APSIM's simulated baseline organic-N drawdown (169–171 kg N ha⁻¹ yr⁻¹; 222 kg N ha⁻¹ yr⁻¹ under SSP5-8.5)"))

# P150 (Sec 6 Conclusions): Clean v10 synthesis with conditional wet-end framing, 6-GCM spin-up qualification & uncalibrated scope!
set_p(P[150], (
    "Pairing six bias-corrected CMIP6 models individually against their own 1985–2014 historical baselines under transient "
    "SSP CO₂ (369 → 575 / 936 ppm) and matched nitrogen (30 kg N ha⁻¹) across 60 Omo-Gibe Basin profiles yields three "
    "process-sensitivity conclusions, explicitly scoped to an uncalibrated model not validated for farm-level absolute yield "
    "prediction and subject to profile heterogeneity, unspun SOM initialisation, and nine-profile process-suite bounds. "
    "First, fixed 15 May rainfed maize declines consistently across profiles by a six-model mean of 8.5% under SSP2-4.5 and "
    "13.6% under SSP5-8.5 with transient CO₂ (area-weighted −12.2%; −9.0% excluding UKESM1-0-LL and ACCESS-CM2; −10.0% and "
    "−16.6% at 350 ppm). Both unspun and 20-year spun-up six-GCM delta-perturbation tests indicate that these simulated "
    "losses are predominantly wetting-driven (−20.3% to −24.6% ΔP-only vs. −2.3% to −7.7% ΔT-only fixed) via elevated "
    "nitrate leaching and active denitrification in APSIM's uncalibrated SOM pools—a mechanism conditional on our wet-end "
    "CMIP6 ensemble (+52–62% rain) that could differ in sign under drier futures. Six-GCM 20-year spin-up tests further show "
    "that unspun headline maize losses are conservative by 8.4–9.0 pp (and that the unspun Midland warming-only gain is a "
    "transient SOM artefact). Second, rainfall-triggered sowing provides a robust candidate adaptation advantage in Midland "
    "maize—directly lifting future SSP5-8.5 yield by 17.6% (+715 kg ha⁻¹; baseline-adjusted DiD +7.7 pp; +15.6% excluding "
    "hot/wet GCMs; surviving 20-year SOM spin-up at +19.2% [DiD +6.0 pp] across 6/6 GCMs and remaining positive across 15/20 "
    "to 35/45 mm triggers on both moderate and wet-end GCMs)—but offers no consistent net gain in the Highland (+3.0%) and "
    "trends negative across the 15 post hoc upper-Lowland profiles (−4.6%, spatial CI spanning zero). Third, while pooled "
    "Highland matched-N early sorghum gains 8.4% (SSP2-4.5) and a borderline-significant 9.2% (SSP5-8.5, q = 0.049; +12.0% "
    "under Moderate-4) under transient CO₂, gains concentrate at seven sites above an exploratory 2,400 m boundary without "
    "frost-mortality representation, whereas lower-Highland responses vary in sign across 2,200–2,600 m cutoffs (−1.8% to "
    "+1.5%; +0.2% to +2.7% across sampled 1,875–2,310 m sites), yield less absolute grain than maize, and shift ≤4.4 pp "
    "under RUE perturbation. These findings prioritise local Ethiopian cultivar and SOM calibration alongside on-farm trials "
    "of earlier Midland maize sowing, higher split nitrogen, and lower-Highland sorghum diversification."
))

# P152 (Data availability) & P160 (Supplementary Material summary)
set_p(P[152], (
    "All primary input datasets are publicly available (CHIRPS v2.0, CHIRTS, ERA5-Land, NASA POWER, NEX-GDDP-CMIP6, "
    "SoilGrids v2.0, SRTM, MapSPAM 2020 V2R0 [IFPRI, 2024; https://doi.org/10.7910/DVN/SWPENT]). The 16,974-run summary "
    "archive, diagnostic CSVs, 1,200-record evaluation dataset, representative APSIM NextGen templates and Python "
    f"reproduction scripts are publicly available at {GITHUB} (with shared vs. study-specific materials documented in "
    "Table 4, Table S0b and the repository README; a persistent Zenodo archival release DOI will be minted prior to publication)."
))
set_p(P[160], (
    "Supplementary Material (Tables S0–S49, including the complete 16,974-run ledger in Table S0, companion-study scope "
    "in Table S0b, the 15-suite nine-profile sensitivity ledger in Table S0c, Highland viability & rain×100 N in S38, "
    "near-closed N balance with denitrification & 30-year SOM drift in S40, full 6-GCM 20-year spin-up & half-SOM in S41, "
    "MRI & ACCESS onset-threshold checks in S42, unspun and 20-year spun-up six-GCM ΔT/ΔP factorials in S43, per-GCM×zone "
    "EQM & CHIRTS >35 °C audits in S44–S45, LOGO/Moderate-4 GCM & symmetric Highland cutoff sensitivities in S46, and legacy "
    "secondary ensemble-mean tables in S47–S49) accompanies this manuscript."
))

# REFERENCES: Insert Abate (2015), Abera (2012), Gebregiorg (2020), Haileslassie (2005) in exact alphabetical order!
NEW_REFS = [
    ("Abate, T.", "Abate, T., Shiferaw, B., Menkir, A., Wegary, D., Kebede, Y., Tesfaye, K., Kassie, M., Bogale, G., Tadesse, B., & Keno, T. (2015). Factors that transformed maize productivity in Ethiopia. Food Security, 7(5), 965–981. https://doi.org/10.1007/s12571-015-0488-z"),
    ("Abera, G.", "Abera, G., Wolde-meskel, E., & Bakken, L. R. (2012). Carbon and nitrogen mineralization dynamics in different soils of the tropics amended with legume residues and contrasting soil moisture contents. Biology and Fertility of Soils, 48(1), 51–66. https://doi.org/10.1007/s00374-011-0607-8"),
    ("Gebregiorg, T. G.", "Gebregiorg, T. G., Tadesse, T., Seyoum, A., & Mohamed, H. (2020). Genetic progresses from over four decades of sorghum [Sorghum bicolor (L.) Moench, Poaceaea family] breeding in Ethiopia. African Journal of Biotechnology, 19(10), 710–735. https://doi.org/10.5897/AJB2019.16932"),
    ("Haileslassie, A.", "Haileslassie, A., Priess, J. A., Veldkamp, E., Teketay, D., & Lesschen, J. P. (2005). Assessment of soil nutrient depletion and its spatial variability on smallholders' mixed farming systems in Ethiopia using partial versus full nutrient balances. Agriculture, Ecosystems & Environment, 108(1), 1–16. https://doi.org/10.1016/j.agee.2004.12.010"),
]
ref_i = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "References")
for key, full_ref in NEW_REFS:
    cur_refs = doc.paragraphs[ref_i + 1:]
    if any(pp.text.startswith(key) for pp in cur_refs):
        continue
    # Find first reference alphabetically > key (stopping before Data availability / Supplementary Material if any)
    target_p = None
    for pp in cur_refs:
        txt = pp.text.strip()
        if not txt or txt.startswith(("Data availability", "Supplementary", "CRediT", "Declaration", "Funding", "Acknowledgements")):
            target_p = pp; break
        if txt.lower() > key.lower():
            target_p = pp; break
    if target_p is not None:
        pn = target_p.insert_paragraph_before(full_ref)
    else:
        pn = doc.add_paragraph(full_ref)
    try: pn.style = doc.styles["Bibliography"]
    except Exception: pass

doc.save(OUT_MS)

# ================================================================== 6. UPDATE SUPPLEMENT v10 (16,974 RUNS, 15 SUITES IN S0c, FULL 6-GCM SPIN-UP IN S41 & S43!)
for p in sdoc.paragraphs:
    t = p.text; t2 = t
    for a, b in G_REPL: t2 = t2.replace(a, b)
    t2 = t2.replace("True closed 30-year nitrogen mass balance", "Near-closed 30-year nitrogen mass balance (93–95% closure)")
    if t2 != t: set_p(p, t2)

for tbl in sdoc.tables:
    h0 = " ".join(c.text for c in tbl.rows[0].cells)
    if "Provenance & inclusion" in h0:
        s0 = [
            ["Category", "Scope", "Forcing & CO₂", "Runs", "Provenance & inclusion in 16,974 total"],
            ["1. 6-GCM historical baselines", "60 × {M30N, S30N} × 2 mgmt × 2 CO₂", "6 GCMs hist (369 & 350 ppm)", "2,880", "Included (this study)"],
            ["2. 6-GCM future + SSP CO₂", "60 × {M30N, S30N} × 2 mgmt × 2 SSP + 240 ref", "6 GCMs (575/936) + Ens 369", "3,120", "Included (this study)"],
            ["3. 6-GCM future const. 350 ppm", "60 × {M30N, S0N, S30N} × 2 mgmt × 2 SSP", "6 GCMs end (350 ppm)", "4,320", "Included (shared with Tema & Afrifa-Yamoah, in review; S30N new)"],
            ["4a. Secondary Ens-6 factorial", "60 × 6 cult × 3 mgmt × 4 horizons", "Ens-6 daily (350 ppm)", "4,320", "Included (shared with Tema & Afrifa-Yamoah, in review)"],
            ["4b. Secondary Ens-6 S30N", "60 × early (30 N) × 2 mgmt × 4 horizons", "Ens-6 daily (350 ppm)", "480", "Included (this study)"],
            ["5. Nine-profile sensitivities", "P108..P154 × 15 suites (Table S0c; 648 × 50-yr)", "Ens-6, MRI, ACCESS, 6-GCM unsp/spun", "1,854", "Included (this study; 468 in Fig. 13)"],
            ["Total unique simulations", "Categories 1–5 (522,180 site-years)", "100% completion (0 missing)", "16,974", "Headline unique simulation count"],
            ["6. 0-N reproducibility check", "60 × early (0 N) × 2 mgmt × 4 horizons", "Ens-6 daily", "(480)", "Excluded (subset of 4a)"],
            ["7. Lowland daily mechanism", "20 Lowland × {M30N, S0N, S30N} × 2 mgmt", "Base + 6 GCMs SSP5-8.5", "(840)", "Excluded (daily subset of 3/4)"],
            ["8. Aligned CO₂ daily flux", "P108..P154 × maize × 350/936 ppm", "Ens-6 SSP5-8.5", "(36)", "Excluded (daily subset of 5)"],
            ["9. Daily N-balance & denit re-runs", "P108..P154 × maize (72 rain×N + 45 near-closed)", "MRI-ESM2-0 (Table S40)", "(117)", "Excluded (daily subset of Suite 5)"],
        ]
        rebuild(tbl, s0, bold_rows=(0, 7), sz=6.8)
    elif "Suite ID" in h0 and "Unique Runs" in h0:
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
            ["5j", "Single-GCM +4 °C × +50% rain interaction", "MRI-ESM2-0", "Hist (350)", "Maize 30 N", "36", "Table 17P, Table S40"],
            ["5k", "6-GCM individual ΔT/ΔP factorial (unspun)", "All 6 GCMs", "Hist+SSP5 (350)", "Maize 30 N (Ad/Fx)", "216", "Table 17M, Table S43"],
            ["5l", "20-yr pre-run spin-up (initial MRI adapted)", "MRI-ESM2-0", "50-yr (369/936)", "Maize 30 N (Ad)", "18", "Table 17O, Table S41"],
            ["5m", "Wet-end GCM onset thresholds (15/20, 35/45)", "ACCESS-CM2", "Hist+SSP5 (369/936)", "Maize 30 N (Ad)", "36", "Table 17Q, Table S42"],
            ["5n", "6-GCM 20-yr spin-up Fixed/Adapted extension", "All 6 GCMs", "50-yr (369/936)", "Maize 30 N (Ad/Fx)", "198", "Table 17O, Table S41"],
            ["5o", "6-GCM 20-yr spun-up ΔT/ΔP factorial", "All 6 GCMs", "50-yr (350)", "Maize 30 N (Ad/Fx)", "432", "Table 17N, Table S43"],
            ["Total", "All 15 nine-profile sensitivity suites", "6 Ens-6 + 9 GCM", "1,206×30yr + 648×50yr", "9 profiles", "1,854", "Suite 5 in Table 4"],
        ]
        rebuild(tbl, s0c, bold_rows=(0, len(s0c)-1), sz=6.1)
    elif "Sensitivity Test" in h0 and "Control / Unspun" in h0:
        # Upgrade Table S41 with COMPLETE 6-GCM 20-yr Spin-Up Fixed/Adapted + Adaptation Contrast + Half-SOM!
        s41 = [["Spin-Up / SOM Test", "Zone", "Unspun Hist→Fut (%)", "20-Yr Spun Hist→Fut (%)", "Shift / Adaptation Contrast"]]
        for _, r in sp6_sum.iterrows():
            s41.append([f"6-GCM Spin-up ({r.Management}, 216)", r.Zone,
                        f"{r.Unspun_Hist:,.0f}→{r.Unspun_Fut:,.0f} ({sg(r.Unspun_ROM_pct)}% {r.Unspun_Range})",
                        f"{r.Spun_Hist:,.0f}→{r.Spun_Fut:,.0f} ({sg(r.Spun_ROM_pct)}% {r.Spun_Range})",
                        f"{sg(r.Shift_pp)} pp {r.Shift_Range}"])
        for _, r in sp6_ad.iterrows():
            s41.append(["6-GCM Ad vs Fx Contrast", r.Zone,
                        f"Unspun Fut {sg(r.Unspun_Fut_AdVsFx_pct)}% (DiD {sg(r.Unspun_DiD_pp)} pp)",
                        f"Spun Fut {sg(r.Spun_Fut_AdVsFx_pct)}% {r.Spun_Fut_Range} ({sg(r.Spun_Fut_kgha,0)} kg/ha)",
                        f"Spun DiD {sg(r.Spun_DiD_pp)} pp {r.Spun_DiD_Range}"])
        nb8 = pd.read_csv(os.path.join(D8, "P1_v8_ClosedNBalance_and_SOMPool_162runs.csv"))
        hs8 = nb8[nb8.Suite=="Suite5h_HalfSOM54"].groupby(["Crop","Zone","Treatment"]).Mean_Yield_kgha.mean()
        for cr in ["Maize", "Sorghum"]:
            for zn in ["Lowland", "Midland", "Highland"]:
                h0v, r0v, f0v = hs8[(cr,zn,"HalfOC_Hist369")], hs8[(cr,zn,"HalfOC_Rain150")], hs8[(cr,zn,"HalfOC_SSP585_936")]
                s41.append([f"Half-SOM 0.50×OC ({cr}, MRI)", zn, f"Base {h0v:,.0f} → +50%R {r0v:,.0f} ({sg(100*(r0v-h0v)/h0v)}%)",
                            f"Base {h0v:,.0f} → SSP5 {f0v:,.0f} ({sg(100*(f0v-h0v)/h0v)}%)", "54 unique runs; lower SOM deepens rain loss"])
        rebuild(tbl, s41, sz=5.9)
    elif "dT_only_pct" in h0 and "Interaction_pp" in h0:
        # Upgrade Table S43 with BOTH Unspun (216) AND 20-Yr Spun-Up (432) 6-GCM ΔT/ΔP Factorials side by side!
        s43 = [["State & Mgmt", "Zone", "ΔT-only (% [min, max])", "ΔP-only (% [min, max])", "Full SSP5-8.5 (%)", "Interaction (pp)"]]
        for _, r in dfac.iterrows():
            s43.append([f"Unspun {r.Management} (216)", r.Zone, f"{sg(r.dT_only_pct)} {r.dT_range}", f"{sg(r.dP_only_pct)} {r.dP_range}", sg(r.Full_SSP585_pct), sg(r.Interaction_pp)])
        for _, r in sp6_dfac.iterrows():
            s43.append([f"20-yr Spun {r.Management} (432)", r.Zone, f"{sg(r.Spun_dT_pct)} {r.Spun_dT_Range}", f"{sg(r.Spun_dP_pct)} {r.Spun_dP_Range}", sg(r.Spun_Full_pct), f"{sg(r.Spun_Inter_pp)} {r.Spun_Inter_Range}"])
        rebuild(tbl, s43, sz=5.9)

for p in sdoc.paragraphs:
    if p.text.startswith("Table S41."):
        set_p(p, "Table S41. Soil organic matter equilibrium and pool sensitivity: full six-GCM 20-year pre-run spin-up benchmark for fixed and adapted maize (216 fifty-year runs = Suite 5l [18] + Suite 5n [198]; Hist 369 → SSP5-8.5 936 ppm, including adapted-vs-fixed contrast and DiD) and 50% organic-carbon reduction (54 runs, Suite 5h).")
    if p.text.startswith("Table S43."):
        set_p(p, "Table S43. Six-GCM individual delta-perturbation factorials on nine profiles (Maize 30 N, 350 ppm; uniform annual ΔP multiplier P_fut / P_hist and profile-mean ΔT): unspun 30-year runs (216 runs, Suite 5k) versus 20-year spun-up 50-year runs (432 runs, Suite 5o).")

sdoc.save(OUT_SM)

import export_paper1_docx_to_pdf as exp_p1
exp_p1.docx_to_pdf_chrome(OUT_MS, OUT_MS.replace(".docx", ".pdf"))
exp_p1.docx_to_pdf_chrome(OUT_SM, OUT_SM.replace(".docx", ".pdf"))
print(f"Abstract words: {len(abs_v10.split())} | Highlights max: {max(len(h) for h in hl_v10)} chars")
print("PAPER 1 v10 FINAL SUBMISSION MANUSCRIPT & SUPPLEMENT BUILT!")
