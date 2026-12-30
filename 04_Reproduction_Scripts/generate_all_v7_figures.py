# -*- coding: utf-8 -*-
"""
Generate All 8 Upgraded Publication-Grade Figures (300 DPI) for Paper 1 v7:
  1. Fig1_StudyArea_v7_300dpi.png            (removes phantom 'Woreda boundaries (2013)' legend row)
  2. Fig2_Workflow_v7_300dpi.png             (15,912 unique runs; leads with transient SSP CO2 + 6-GCM)
  3. Fig5_Primary6GCM_Baseline_v7_300dpi.png (primary 6-GCM matched-30N baseline; All-60 & N=55 curves + 2,400 m line)
  4. Fig6_Primary_6GCM_v7_300dpi.png         (leads with transient SSP CO2 [575 & 936 ppm] + 350 ppm counterfactual)
  5. Fig7_Primary_6GCM_CrossCrop_v7_300dpi.png (harmonized 0.0-pp-drift cross-crop; leads with 575 & 936 ppm CO2)
  6. Fig8_Primary_6GCM_Adaptation_v7_300dpi.png (direct future Ad/Fx % & DiD kg/ha across SSP2-4.5/5-8.5 transient CO2 & 350 ppm)
  7. Fig9_Primary_6GCM_SpatialMap_v7_300dpi.png (transient SSP CO2 6-GCM spatial maps; fixes panel 'd' label spacing)
  8. Fig13_Sensitivity_v7_300dpi.png         (cleanly nudges Mz Low (-0.9%) and Sg Mid (-5.3%) labels in panel b)
"""
import os, io
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
from scipy import stats
import shapefile
import docx
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Polygon as MplPolygon
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap

OUT = "Paper1_Revision_Figures"
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial"],
    "font.size": 9.1,
    "axes.edgecolor": "#262626",
    "axes.linewidth": 0.85,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": "#E2E6EA",
    "grid.linewidth": 0.65,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "pdf.fonttype": 42,
})

C_LOW   = "#B5432E"
C_MID   = "#DDA032"
C_HIGH  = "#2B6A94"
ZCOL    = {"Lowland": C_LOW, "Midland": C_MID, "Highland": C_HIGH}
C_S245  = "#3E7CB1"
C_S585  = "#B5432E"
C_CO2   = "#2E7D5B"
C_CO2_2 = "#1F6E8C"
C_MAIZE = "#234E70"
C_SORGH = "#C25938"
C_BASE  = "#8C9BA5"
C_S585M = "#4A9386"

m6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_ModelByModel_6GCM_Summary.csv")
a6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_Adaptation_DirectYield_and_DiD.csv")
xc7  = pd.read_csv(r"P1_Diagnostics_v7\P1_v7_CrossCrop_Harmonized_Table10.csv")
h6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
meta_df = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")[["Profile_ID","lat","lon","elevation_m"]].drop_duplicates().sort_values("Profile_ID")
meta_df["Zone"] = np.where(meta_df.elevation_m < 1200, "Lowland", np.where(meta_df.elevation_m < 1850, "Midland", "Highland"))

def parse_ci(s):
    lo, hi = s.strip("[]").split(",")
    return float(lo), float(hi)

def panel_tag(ax, lt, ttl, pad=10, x_off=-0.08, y_off=1.045, fs_ttl=10.0):
    ax.set_title(ttl, loc="center", pad=pad, fontsize=fs_ttl, color="#1A1A1A")
    ax.text(x_off, y_off, lt, transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="bottom", ha="left", color="#111111")

# ==============================================================================
# 1. FIGURE 1 (v7): Extract embedded Fig 1 from Manuscript_v6_Validated.docx & remove phantom 'Woreda boundaries (2013)' row
# ==============================================================================
doc_v6 = docx.Document(r"_archive_older_versions\old_manuscripts\Manuscript_v6_Validated.docx")
p20 = doc_v6.paragraphs[20]
blip = p20._p.xpath(".//*[local-name()='blip']")[0]
rid  = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
im1  = Image.open(io.BytesIO(p20.part.related_parts[rid].blob)).convert("RGB")
w1, h1 = im1.size
# In Fig 1 (right-bottom legend area: x > 0.62*w1, y between 0.905*h1 and 0.955*h1 sits '— Woreda boundaries (2013)')
# Let's locate the exact bounding box of the bottom-most legend text row in x > 0.62*w1, y > 0.88*h1!
arr1 = np.asarray(im1)
sub_leg = arr1[int(0.80*h1):int(0.98*h1), int(0.67*w1):w1, :]
non_white_rows = np.where(np.any(sub_leg < 220, axis=(1, 2)))[0] + int(0.80*h1)
gaps = np.where(np.diff(non_white_rows) >= 2)[0]
row_spans = []
st = non_white_rows[0]
for g in gaps:
    row_spans.append((st, non_white_rows[g]))
    st = non_white_rows[g + 1]
row_spans.append((st, non_white_rows[-1]))
print("Fig 1 bottom-right legend text row y-spans:", row_spans, "image size:", (w1, h1))
# The very last span in row_spans is '— Woreda boundaries (2013)'! Mask ONLY that bottom line cleanly!
y_lo, y_hi = row_spans[-1]
assert (y_hi - y_lo) < 40, f"Unexpected legend line height: {y_lo}..{y_hi}"
draw1 = ImageDraw.Draw(im1)
draw1.rectangle([int(0.66*w1), y_lo - 2, w1 - 1, y_hi + 4], fill=(255, 255, 255))
im1.save("Fig1_StudyArea_v7_300dpi.png", dpi=(300, 300))
# Also update Paper 2's study area PNG if same layout so companion stays clean
if os.path.exists(r"Paper2_Revision_Outputs\Figures_300dpi\Fig1_P2_StudyArea_OmoGibe_300dpi.png"):
    im1.save(r"Paper2_Revision_Outputs\Figures_300dpi\Fig1_P2_StudyArea_OmoGibe_300dpi.png", dpi=(300, 300))

# ==============================================================================
# 2. FIGURE 2 (v7): Clean Workflow (15,912 Unique Runs, Transient SSP CO2 Lead)
# ==============================================================================
fig, ax = plt.subplots(figsize=(10.4, 3.95), dpi=300)
ax.set_xlim(0, 10.6); ax.set_ylim(0, 4.20); ax.axis("off")

def draw_box(x, y, w, h, title, body, fc, ec):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12",
                         facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h - 0.20, title, ha="center", va="top",
            fontsize=9.0, fontweight="bold", color="#1A2634", zorder=3)
    ax.text(x + w/2, y + h - 0.50, body, ha="center", va="top",
            fontsize=7.65, color="#26323F", linespacing=1.34, zorder=3)

draw_box(0.18, 2.30, 3.04, 1.64, "Inputs",
         "CHIRPS v2.0, CHIRTS, ERA5-Land\nNEX-GDDP-CMIP6 (6 GCMs, hist+fut)\nSoilGrids v2.0 (2 m), SRTM,\nMapSPAM 2020 V2R0 (IFPRI, 2024)",
         fc="#EDF3F8", ec="#2B6A94")

draw_box(3.78, 2.30, 3.04, 1.64, "Experimental design",
         "60 profiles, 3 elevation zones\nModel-by-model hist vs. future\nLead: transient SSP CO₂ (369→575/936)\n+ const. 350 ppm & 9-prof process tests",
         fc="#EDF6F4", ec="#4A9386")

draw_box(7.38, 2.30, 3.04, 1.64, "APSIM NextGen (15,912 runs)",
         "2,880 6-GCM historical (1985–2014)\n+ 7,440 6-GCM future (SSP CO₂ & 350)\n+ 4,800 secondary Ens-6 runs\n+ 792 9-profile sensitivity runs",
         fc="#FBF0ED", ec="#B5432E")

draw_box(0.18, 0.20, 3.04, 1.62, "Quality & ledger control",
         "100% 30-yr Gregorian (477,360 yr)\n0 Tmax < Tmin (1,080 GCM + 240 Ens)\nCHIRPS wet-day & EQM signal audit\n(subset re-runs in Supp. Table S0)",
         fc="#F4F0F8", ec="#7B5EA7")

draw_box(3.78, 0.20, 3.04, 1.62, "Three-tier paired metrics",
         "Model-by-model ROM (%) & ΔY\nDirect Ad/Fx future ratio & DiD\nHighland viability split (≤/>2,400 m)\nMapSPAM area-weighted basin",
         fc="#FBF6EB", ec="#DDA032")

draw_box(7.38, 0.20, 3.04, 1.62, "Uncertainty & evaluation",
         "Inter-GCM spread [min, max]\nPaired spatial boot CI & BH-FDR\nTAMASA (n=329), CSA & HarvestStat",
         fc="#EDF2F6", ec="#234E70")

akw = dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color="#26323F", lw=1.35)
ax.annotate("", xy=(3.70, 3.12), xytext=(3.30, 3.12), arrowprops=akw)
ax.annotate("", xy=(7.30, 3.12), xytext=(6.90, 3.12), arrowprops=akw)
ax.annotate("", xy=(8.90, 1.88), xytext=(8.90, 2.22), arrowprops=akw)
ax.text(9.05, 2.05, "archive", ha="left", va="center", fontsize=8.2, style="italic", color="#26323F")
ax.annotate("", xy=(6.90, 1.01), xytext=(7.30, 1.01), arrowprops=akw)
ax.annotate("", xy=(3.30, 1.01), xytext=(3.70, 1.01), arrowprops=akw)

fig.savefig("Fig2_Workflow_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.08)
fig.savefig("Fig2_Workflow_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.08)
plt.close(fig)

# ==============================================================================
# 3. FIGURE 5 (v7): Primary 6-GCM Matched-30-N Historical Baseline (1985-2014, 369 ppm)
#    Shows All-60 curve (solid) AND N=55 excluding P100-P104 curve (dashed) + 2,400 m ceiling!
# ==============================================================================
Z3 = ["Lowland", "Midland", "Highland"]
pm369 = h6[(h6.CO2_ppm==369)&(h6.Management=="adapted")].groupby(["Crop_N","Profile_ID"], as_index=False)["Hist_Yield"].mean()
pm369 = pm369.merge(meta_df, on="Profile_ID")

fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.7), gridspec_kw={"hspace": 0.36, "wspace": 0.22})
rng = np.random.default_rng(7)
for col_i, (cn, lt, tt, lb, tb) in enumerate([
    ("Maize_30N",   "a", "Maize (Dekalb_XL82, 30 N) by zone",   "c", "Maize baseline yield vs. elevation"),
    ("Sorghum_30N", "b", "Matched-N Sorghum (early, 30 N) by zone", "d", "Matched-N sorghum yield vs. elevation"),
]):
    sub = pm369[pm369.Crop_N == cn].sort_values("Profile_ID")
    ax = axes[0, col_i]
    for zi, z in enumerate(Z3):
        vals = sub[sub.Zone == z]["Hist_Yield"].values
        jit = rng.uniform(-0.16, 0.16, size=len(vals))
        ax.scatter(np.full(len(vals), zi) + jit, vals, color=ZCOL[z], alpha=0.88, s=36, edgecolor="white", lw=0.5, zorder=3)
        ax.hlines(np.median(vals), zi - 0.26, zi + 0.26, color="#1A1A1A", lw=2.0, zorder=4)
        ax.hlines(np.mean(vals),   zi - 0.26, zi + 0.26, color="#1A1A1A", lw=1.4, ls="--", zorder=4)
    kw_h, kw_p = stats.kruskal(*[sub[sub.Zone==z]["Hist_Yield"].values for z in Z3])
    ax.text(0.98, 0.05, f"Kruskal–Wallis H = {kw_h:.2f}, p = {kw_p:.4f}", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=8.0, color="#333333")
    ax.set_xticks(range(3)); ax.set_xticklabels(Z3)
    ax.set_ylabel("6-GCM baseline yield (kg ha⁻¹)" if col_i==0 else "")
    ax.set_ylim(1250, 6400 if cn=="Maize_30N" else 4600)
    ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
    panel_tag(ax, lt, tt)

    ax = axes[1, col_i]
    x = sub["elevation_m"].values; y = sub["Hist_Yield"].values
    for z in Z3:
        m = sub.Zone == z
        ax.scatter(x[m], y[m], color=ZCOL[z], s=36, alpha=0.88, edgecolor="white", lw=0.5, zorder=3)
    ax.axvline(1200, color="#8C9BA5", ls=":", lw=1.0, zorder=1)
    ax.axvline(1850, color="#8C9BA5", ls=":", lw=1.0, zorder=1)
    if cn == "Sorghum_30N":
        ax.axvline(2400, color="#B5432E", ls="-.", lw=0.95, alpha=0.7, zorder=1)
        ax.text(2435, 4420, "2,400 m ceiling", fontsize=7.2, color="#B5432E", va="top")
    # All-60 quadratic fit
    xk = x / 1000.0; X2 = np.column_stack([np.ones_like(xk), xk, xk**2])
    b2 = np.linalg.lstsq(X2, y, rcond=None)[0]
    xg = np.linspace(x.min(), x.max(), 200)
    ax.plot(xg, b2[0] + b2[1]*(xg/1000.0) + b2[2]*(xg/1000.0)**2, color="#1A1A1A", lw=1.9, zorder=4)
    r2_60 = 1 - ((y - X2 @ b2)**2).sum() / ((y - y.mean())**2).sum()
    pk_60 = (-b2[1]/(2*b2[2])) * 1000.0
    # N=55 (excluding P100-P104) quadratic fit
    sub55 = sub[~sub.Profile_ID.isin([f"P{i}" for i in range(100,105)])]
    x55 = sub55.elevation_m.values / 1000.0; y55 = sub55.Hist_Yield.values
    X2_55 = np.column_stack([np.ones_like(x55), x55, x55**2])
    b2_55 = np.linalg.lstsq(X2_55, y55, rcond=None)[0]
    xg55 = np.linspace(sub55.elevation_m.min(), x.max(), 180)
    ax.plot(xg55, b2_55[0] + b2_55[1]*(xg55/1000.0) + b2_55[2]*(xg55/1000.0)**2, color="#555555", lw=1.5, ls="--", zorder=4)
    r2_55 = 1 - ((y55 - X2_55 @ b2_55)**2).sum() / ((y55 - y55.mean())**2).sum()
    pk_55 = (-b2_55[1]/(2*b2_55[2])) * 1000.0
    ax.text(0.98, 0.05,
            f"All 60: R² = {r2_60:.2f}, peak = {pk_60:,.0f} m\nExcl. P100–P104 (n=55): R² = {r2_55:.2f}, peak = {pk_55:,.0f} m",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7.65, color="#222222",
            bbox=dict(facecolor="white", alpha=0.88, edgecolor="none", pad=1.2), linespacing=1.3)
    ax.set_xlabel("Profile elevation (m a.s.l.)")
    ax.set_ylabel("6-GCM baseline yield (kg ha⁻¹)" if col_i==0 else "")
    ax.set_ylim(1250, 6400 if cn=="Maize_30N" else 4600)
    ax.grid(True, zorder=0); ax.set_axisbelow(True)
    panel_tag(ax, lb, tb)

leg_f5 = [
    Line2D([0],[0], marker="o", color="w", markerfacecolor=C_LOW,  markersize=7, label="Lowland (<1,200 m)"),
    Line2D([0],[0], marker="o", color="w", markerfacecolor=C_MID,  markersize=7, label="Midland (1,200–1,850 m)"),
    Line2D([0],[0], marker="o", color="w", markerfacecolor=C_HIGH, markersize=7, label="Highland (≥1,850 m)"),
    Line2D([0],[0], color="#1A1A1A", lw=2.0, label="Zone median / All-60 fit"),
    Line2D([0],[0], color="#555555", lw=1.5, ls="--", label="Zone mean / n=55 fit (excl. P100–P104)"),
]
fig.legend(handles=leg_f5, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.065), fontsize=8.1, columnspacing=1.3)
fig.savefig("Fig5_Primary6GCM_Baseline_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig5_Primary6GCM_Baseline_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

# ==============================================================================
# 4. FIGURE 6 (v7): Primary Model-by-Model 6-GCM Climate Response (Leads with Transient SSP CO2!)
# ==============================================================================
ZONES = ["Lowland", "Midland", "Highland", "Basin"]
fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.8), sharey=True, gridspec_kw={"wspace": 0.12})
specs6 = [
    ("TransientCO2", "ssp245_end", "adapted", -0.32, C_CO2_2, "o", True,  "SSP2-4.5 + 575 ppm CO₂ (Adapted)"),
    ("TransientCO2", "ssp245_end", "fixed",   -0.20, C_CO2_2, "s", False, "SSP2-4.5 + 575 ppm CO₂ (Fixed)"),
    ("TransientCO2", "ssp585_end", "adapted", -0.06, C_CO2,   "^", True,  "SSP5-8.5 + 936 ppm CO₂ (Adapted)"),
    ("TransientCO2", "ssp585_end", "fixed",   +0.06, C_CO2,   "v", False, "SSP5-8.5 + 936 ppm CO₂ (Fixed)"),
    ("Const350ppm",  "ssp585_end", "adapted", +0.20, C_S585,  "o", True,  "SSP5-8.5 const. 350 ppm (Adapted)"),
    ("Const350ppm",  "ssp585_end", "fixed",   +0.32, C_S585,  "s", False, "SSP5-8.5 const. 350 ppm (Fixed)"),
]
for ax, (cn, lt, ttl) in zip(axes, [
    ("Maize_30N",   "a", "Maize (Dekalb_XL82, 30 kg N ha⁻¹)"),
    ("Sorghum_30N", "b", "Matched-N Sorghum (early, 30 kg N ha⁻¹)"),
]):
    xb = np.arange(len(ZONES))
    ax.axhline(0, color="#333333", lw=0.9, ls="--", zorder=1)
    ax.axvline(2.5, color="#CBD5E0", lw=0.9, ls=":", zorder=1)
    for bas, sc, mg, off, col, mk, filled, lab in specs6:
        ys, lo_e, hi_e = [], [], []
        for z in ZONES:
            r = m6[(m6.Basis==bas)&(m6.Scenario==sc)&(m6.Crop_N==cn)&(m6.Management==mg)&(m6.Zone==z)].iloc[0]
            ys.append(r.GCM_Mean_pct); lo_e.append(r.GCM_Mean_pct - r.GCM_Min_pct); hi_e.append(r.GCM_Max_pct - r.GCM_Mean_pct)
        ax.errorbar(xb + off, ys, yerr=[lo_e, hi_e], fmt=mk, color=col, ecolor=col,
                    mfc=(col if filled else "white"), mec=col, mew=1.35, capsize=2.5, markersize=6.1, lw=1.25, label=lab, zorder=4)
    ax.set_xticks(xb); ax.set_xticklabels(ZONES, fontsize=9.2)
    ax.set_ylim(-45, 25)
    ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
    panel_tag(ax, lt, ttl)
axes[0].set_ylabel("Model-by-model yield change (%, 6-GCM mean & [min, max])")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.15), fontsize=8.1, columnspacing=1.3)
fig.savefig("Fig6_Primary_6GCM_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig6_Primary_6GCM_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

# ==============================================================================
# 5. FIGURE 7 (v7): Harmonized 0.0-pp-Drift Cross-Crop Comparison (Leads with Transient SSP CO2!)
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(12.8, 4.55), sharey=True, gridspec_kw={"wspace": 0.14})
p7_specs = [
    ("TransientCO2", "ssp245_end", "a", "SSP2-4.5 + 575 ppm CO₂"),
    ("TransientCO2", "ssp585_end", "b", "SSP5-8.5 + 936 ppm CO₂"),
    ("Const350ppm",  "ssp585_end", "c", "SSP5-8.5 (const. 350 ppm)"),
]
for ax, (bas, sc, lt, ttl) in zip(axes, p7_specs):
    x = np.arange(len(ZONES)); w = 0.34
    ax.axhline(0, color="#333333", lw=0.9, ls="--", zorder=1)
    ax.axvline(2.5, color="#CBD5E0", lw=0.9, ls=":", zorder=1)
    for cn, col, off, lab in [("Maize_30N", C_MAIZE, -w/2, "Maize (Dekalb_XL82, 30 N)"), ("Sorghum_30N", C_SORGH, +w/2, "Sorghum (early, 30 N)")]:
        ys, lo_e, hi_e = [], [], []
        for z in ZONES:
            r = m6[(m6.Basis==bas)&(m6.Scenario==sc)&(m6.Crop_N==cn)&(m6.Management=="adapted")&(m6.Zone==z)].iloc[0]
            ys.append(r.GCM_Mean_pct); lo_e.append(r.GCM_Mean_pct - r.GCM_Min_pct); hi_e.append(r.GCM_Max_pct - r.GCM_Mean_pct)
        ax.bar(x + off, ys, width=w, color=col, alpha=0.92, edgecolor="white", lw=0.6, label=lab, zorder=3)
        ax.errorbar(x + off, ys, yerr=[lo_e, hi_e], fmt="none", ecolor="#262626", capsize=2.4, lw=1.0, zorder=4)
    for zi, z in enumerate(ZONES):
        rr = xc7[(xc7.Basis==bas)&(xc7.Scenario==sc)&(xc7.Management=="adapted")&(xc7.Zone==z)].iloc[0]
        dpp = rr.Sorg_minus_Maize_pp; lo_d, hi_d = parse_ci(rr.CI95)
        sig = (lo_d > 0 or hi_d < 0)
        ax.text(zi, 26.8, f"{dpp:+.1f} pp{'*' if sig else ''}\n{rr.CI95}", ha="center", va="top",
                fontsize=6.35, fontweight=("bold" if sig else "normal"), color=("#111111" if sig else "#555555"))
    ax.set_xticks(x); ax.set_xticklabels(ZONES, fontsize=8.8)
    ax.set_ylim(-44, 29)
    ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
    panel_tag(ax, lt, ttl)
axes[0].set_ylabel("Adapted model-by-model change (%, 6-GCM mean & [min, max])")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.10), fontsize=8.7, columnspacing=2.0)
fig.savefig("Fig7_Primary_6GCM_CrossCrop_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig7_Primary_6GCM_CrossCrop_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

# ==============================================================================
# 6. FIGURE 8 (v7): Primary 6-GCM Direct Adapted-vs-Fixed Yield Advantage (%) & Climate DiD (kg/ha)
# ==============================================================================
fig, axes = plt.subplots(2, 2, figsize=(11.0, 7.1), gridspec_kw={"hspace": 0.36, "wspace": 0.18})
bar8 = [
    ("Base",         "ssp245_end", C_BASE,  "Historical 6-GCM (369 ppm)"),
    ("TransientCO2", "ssp245_end", C_CO2_2, "SSP2-4.5 + 575 ppm CO₂"),
    ("TransientCO2", "ssp585_end", C_CO2,   "SSP5-8.5 + 936 ppm CO₂"),
    ("Const350ppm",  "ssp585_end", C_S585,  "SSP5-8.5 (const. 350 ppm)"),
]
for col_i, (cn, lt, tt, lb, tb) in enumerate([
    ("Maize_30N",   "a", "Maize: direct future yield ratio (Adapted vs. Fixed, %)", "c", "Maize: climate-specific DiD (kg ha⁻¹)"),
    ("Sorghum_30N", "b", "Sorghum (30 N): direct yield ratio (Adapted vs. Fixed, %)", "d", "Sorghum (30 N): climate-specific DiD (kg ha⁻¹)"),
]):
    ax = axes[0, col_i]
    ax.axhline(0, color="#333333", lw=0.85, ls="--", zorder=1)
    ax.axvline(2.5, color="#CBD5E0", lw=0.85, ls=":", zorder=1)
    x = np.arange(len(ZONES)); w = 0.19
    for bi, (bas, sc, col, lab) in enumerate(bar8):
        ys, lo_e, hi_e = [], [], []
        for z in ZONES:
            if bas == "Base":
                r = a6[(a6.Basis=="TransientCO2")&(a6.Scenario=="ssp245_end")&(a6.Crop_N==cn)&(a6.Zone==z)].iloc[0]
                ys.append(r.Base_AdVsFx_pct); lo_e.append(0); hi_e.append(0)
            else:
                r = a6[(a6.Basis==bas)&(a6.Scenario==sc)&(a6.Crop_N==cn)&(a6.Zone==z)].iloc[0]
                lo, hi = parse_ci(r.Direct_CI95)
                ys.append(r.Direct_AdVsFx_pct); lo_e.append(r.Direct_AdVsFx_pct - lo); hi_e.append(hi - r.Direct_AdVsFx_pct)
        ax.bar(x + (bi-1.5)*w, ys, width=w, color=col, edgecolor="white", lw=0.5, label=lab, zorder=3)
        if bas != "Base":
            ax.errorbar(x + (bi-1.5)*w, ys, yerr=[lo_e, hi_e], fmt="none", ecolor="#262626", capsize=2.0, lw=0.95, zorder=4)
    ax.set_xticks(x); ax.set_xticklabels(ZONES)
    ax.set_ylabel("Adapted vs. Fixed yield (%)" if col_i==0 else "")
    ax.set_ylim(-10, 28 if cn=="Maize_30N" else 10)
    ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
    panel_tag(ax, lt, tt)

    ax = axes[1, col_i]
    ax.axhline(0, color="#333333", lw=0.85, ls="--", zorder=1)
    ax.axvline(2.5, color="#CBD5E0", lw=0.85, ls=":", zorder=1)
    w2 = 0.24
    for si, (bas, sc, col) in enumerate([("TransientCO2","ssp245_end",C_CO2_2), ("TransientCO2","ssp585_end",C_CO2), ("Const350ppm","ssp585_end",C_S585)]):
        ys = [a6[(a6.Basis==bas)&(a6.Scenario==sc)&(a6.Crop_N==cn)&(a6.Zone==z)].iloc[0].DiD_kgha for z in ZONES]
        ax.bar(x + (si-1)*w2, ys, width=w2, color=col, edgecolor="white", lw=0.5, zorder=3)
    ax.set_xticks(x); ax.set_xticklabels(ZONES)
    ax.set_ylabel("Climate increment DiD (kg ha⁻¹)" if col_i==0 else "")
    ax.set_ylim(-260, 410 if cn=="Maize_30N" else 120)
    ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
    panel_tag(ax, lb, tb)

h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.05), fontsize=8.4, columnspacing=1.3)
fig.savefig("Fig8_Primary_6GCM_Adaptation_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig8_Primary_6GCM_Adaptation_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

# ==============================================================================
# 7. FIGURE 9 (v7): FULL-BASIN CONTINUOUS INTERPOLATED SPATIAL MAP OF PRIMARY 6-GCM (30 N, Transient SSP CO2!)
#    Elevation- & Soil-OC-informed Thin-Plate-Spline RBF across 100% of Omo-Gibe Basin + 60 APSIM profile markers!
# ==============================================================================
import rasterio
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RBFInterpolator

ref_tif = r"ml research\ML_Outputs\V5_Canonical_3984\Rasters_250m\V5Clean_250m_Maize_Dekalb_XL82_adapted_baseline_Yield_kgha.tif"
stack_p = r"OmoGibe_Manuscript_Repo\01_data\inputs\spatial_and_soil\OmoGibe_FullBasin_ML_Covariate_Stack.tif"
full_base = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
p60_cov = full_base[full_base.Scenario=="baseline"][["Profile_ID","lon","lat","elevation_m","Soil_Mean_OC_pct"]].drop_duplicates("Profile_ID").sort_values("Profile_ID")

with rasterio.open(ref_tif) as ref, rasterio.open(stack_p) as st:
    H9, W9 = ref.height // 3, ref.width // 3
    ref_b9 = ref.read(1, out_shape=(H9, W9))
    nodata9 = ref.nodata
    bounds9 = ref.bounds
    g_elev9 = st.read(28, out_shape=(H9, W9))
    g_oc9   = np.nanmean(np.stack([st.read(b, out_shape=(H9, W9)) for b in (11, 12, 24, 25)], axis=0), axis=0) / 10.0

valid9 = (ref_b9 != nodata9) & np.isfinite(ref_b9) & np.isfinite(g_elev9)
bad_oc = valid9 & (~np.isfinite(g_oc9))
if bad_oc.any():
    g_oc9[bad_oc] = float(p60_cov["Soil_Mean_OC_pct"].median())

extent9 = [bounds9.left, bounds9.right, bounds9.bottom, bounds9.top]
xs9 = np.linspace(bounds9.left, bounds9.right, W9)
ys9 = np.linspace(bounds9.top, bounds9.bottom, H9)
XX9, YY9 = np.meshgrid(xs9, ys9)
basin_smooth9 = gaussian_filter(valid9.astype(np.float32), sigma=0.8)

# Standardized (lon, lat, 0.70*elev, 0.40*OC) coordinates for topography-aware TPS interpolation
lon_m, lon_s = p60_cov.lon.mean(), p60_cov.lon.std()
lat_m, lat_s = p60_cov.lat.mean(), p60_cov.lat.std()
elv_m, elv_s = p60_cov.elevation_m.mean(), p60_cov.elevation_m.std()
oc_m,  oc_s  = p60_cov.Soil_Mean_OC_pct.mean(), p60_cov.Soil_Mean_OC_pct.std()

X60_tps = np.column_stack([
    (p60_cov.lon.values - lon_m) / lon_s,
    (p60_cov.lat.values - lat_m) / lat_s,
    0.65 * (p60_cov.elevation_m.values - elv_m) / elv_s,
    0.35 * (p60_cov.Soil_Mean_OC_pct.values - oc_m) / oc_s,
])
Xpix_tps = np.column_stack([
    (XX9[valid9] - lon_m) / lon_s,
    (YY9[valid9] - lat_m) / lat_s,
    0.65 * (g_elev9[valid9] - elv_m) / elv_s,
    0.35 * (g_oc9[valid9] - oc_m) / oc_s,
])

def interp_full_basin(vals60, lo_clip, hi_clip, smooth_rbf=1.2):
    rbf = RBFInterpolator(X60_tps, vals60, kernel="thin_plate_spline", smoothing=smooth_rbf)
    pred = np.clip(rbf(Xpix_tps), lo_clip, hi_clip)
    grid = np.full((H9, W9), np.nan, dtype=np.float32)
    grid[valid9] = pred
    wm = valid9.astype(np.float32)
    gs = gaussian_filter(np.where(valid9, grid, 0.0), sigma=1.0) / np.maximum(gaussian_filter(wm, sigma=1.0), 1e-6)
    grid[valid9] = np.clip(gs[valid9], lo_clip, hi_clip)
    return grid

div_q1 = LinearSegmentedColormap.from_list("q1_terracotta_navy",
    ["#8E2E1D", "#B5432E", "#E3A494", "#F7F7F5", "#8EB4D0", "#2B6A94", "#16354D"], N=256)

h369_p = h6[h6.CO2_ppm==369].groupby(["Crop_N","Management","Profile_ID"])["Hist_Yield"].mean().unstack("Management")
f936_p = fco2[fco2.Scenario=="ssp585_end"].groupby(["Crop_N","Management","Profile_ID"])["Mean_Yield"].mean().unstack("Management")

v_maize_h = h369_p.loc["Maize_30N"]["adapted"].reindex(p60_cov.Profile_ID).values
v_maize_d = (f936_p.loc["Maize_30N"]["adapted"] - f936_p.loc["Maize_30N"]["fixed"]).reindex(p60_cov.Profile_ID).values
v_sorgh_h = h369_p.loc["Sorghum_30N"]["adapted"].reindex(p60_cov.Profile_ID).values
v_sorgh_d = (f936_p.loc["Sorghum_30N"]["adapted"] - f936_p.loc["Sorghum_30N"]["fixed"]).reindex(p60_cov.Profile_ID).values

fig, axes = plt.subplots(2, 2, figsize=(11.2, 10.9), gridspec_kw={"hspace": 0.27, "wspace": 0.38})
specs9 = [
    (axes[0,0], "a", "Maize (30 N): 6-GCM Historical (369 ppm)",
     v_maize_h, interp_full_basin(v_maize_h, 900, 6300, 1.0), "YlGnBu", 1000, 6200, "Mean grain yield (kg ha⁻¹)", False),
    (axes[0,1], "b", "Maize (30 N): SSP5-8.5 + 936 ppm (Adapted − Fixed)",
     v_maize_d, interp_full_basin(v_maize_d, -1300, 1700, 1.4), div_q1, -1200, 1600, "Adapted − Fixed yield (kg ha⁻¹)", True),
    (axes[1,0], "c", "Sorghum (30 N): 6-GCM Historical (369 ppm)",
     v_sorgh_h, interp_full_basin(v_sorgh_h, 900, 4900, 1.0), "YlGnBu", 1000, 4800, "Mean grain yield (kg ha⁻¹)", False),
    (axes[1,1], "d", "Sorghum (30 N): SSP5-8.5 + 936 ppm (Adapted − Fixed)",
     v_sorgh_d, interp_full_basin(v_sorgh_d, -650, 650, 1.4), div_q1, -600, 600, "Adapted − Fixed yield (kg ha⁻¹)", True),
]
for ax, lt, ttl, vals60, grid2d, cmap, vmin, vmax, cblab, is_diff in specs9:
    im = ax.imshow(grid2d, extent=extent9, origin="upper", cmap=cmap, vmin=vmin, vmax=vmax, zorder=2)
    if is_diff:
        wm9 = valid9.astype(np.float32)
        g_zc = gaussian_filter(np.where(valid9, grid2d, 0.0), sigma=5.0) / np.maximum(gaussian_filter(wm9, sigma=5.0), 1e-6)
        g_zc = np.where(valid9, g_zc, np.nan)
        ax.contour(XX9, YY9, g_zc, levels=[0.0], colors=["#262626"], linestyles="--", linewidths=1.0, zorder=3)
    ax.contour(XX9, YY9, basin_smooth9, levels=[0.5], colors=["#1A1A1A"], linewidths=0.95, zorder=4)
    ax.scatter(p60_cov.lon.values, p60_cov.lat.values, c=vals60, cmap=cmap, vmin=vmin, vmax=vmax,
               s=36, edgecolor="#111111", lw=0.75, zorder=5)
    cb = plt.colorbar(im, ax=ax, fraction=0.044, pad=0.03, shrink=0.86)
    cb.set_label(cblab, fontsize=8.4)
    if is_diff:
        cb.ax.axhline(0.0, color="#262626", lw=1.1, ls="--")
    ax.set_xlim(bounds9.left - 0.12, bounds9.right + 0.12)
    ax.set_ylim(bounds9.bottom - 0.12, bounds9.top + 0.15)
    ax.set_xlabel("Longitude (°E)", fontsize=8.6); ax.set_ylabel("Latitude (°N)", fontsize=8.6)
    ax.grid(True, alpha=0.32, zorder=0)
    ax.set_title(f"({lt})  {ttl}", loc="center", pad=10, fontsize=9.35, fontweight="bold", color="#1A1A1A")

leg9 = [
    Line2D([0], [0], marker="o", color="w", markerfacecolor="#8EB4D0", markeredgecolor="#111111", markersize=6.2,
           label="60 APSIM simulation profiles (exact site means) overlaid on elevation- & OC-informed thin-plate spline basin surface"),
    Line2D([0], [0], color="#333333", lw=1.0, ls="--", label="Zero-difference contour (Adapted = Fixed)"),
]
fig.legend(handles=leg9, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.025), fontsize=8.1, columnspacing=1.5)
fig.savefig("Fig9_Primary_6GCM_SpatialMap_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig9_Primary_6GCM_SpatialMap_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

# ==============================================================================
# 8. FIGURE 13 (v7): Cleanly Nudged Labels in Panel b (Zero collision between Mz Low & Sg Mid!)
# ==============================================================================
e1 = pd.read_csv("Paper1_Rev_Exp1_IndividualGCMs.csv")
e2 = pd.read_csv("Paper1_Rev_Exp2_TempSensitivity.csv")
e3 = pd.read_csv("Paper1_Rev_Exp3_NRate_and_SowingSplitN.csv")

fig, axes = plt.subplots(1, 3, figsize=(13.7, 4.95), gridspec_kw={"wspace": 0.31})

# Panel a
ax = axes[0]
g1 = e1[(e1["Scenario"]=="ssp585_end")&(e1["Management"]=="adapted")].groupby(["Crop","Zone","GCM"], as_index=False)[["Base_Yield","Ens6_Yield","GCM_Yield"]].mean()
g1["GCM_pct"]  = (g1["GCM_Yield"]  - g1["Base_Yield"]) / g1["Base_Yield"] * 100
g1["Ens6_pct"] = (g1["Ens6_Yield"] - g1["Base_Yield"]) / g1["Base_Yield"] * 100
cats  = [("Maize","Lowland"), ("Maize","Midland"), ("Maize","Highland"),
         ("Sorghum","Lowland"), ("Sorghum","Midland"), ("Sorghum","Highland")]
xlabs = ["Mz\nLow", "Mz\nMid", "Mz\nHigh", "Sg\nLow", "Sg\nMid", "Sg\nHigh"]
x = np.arange(len(cats))
ax.axhline(0, color="#333333", lw=0.85, ls="--", zorder=1)
ax.axvline(2.5, color="#CBD5E0", lw=0.9, ls=":", zorder=1)
gcm_styles = [
    ("MPI-ESM1-2-HR", C_S585M, "^", "MPI-ESM1-2-HR (cool/dry)"),
    ("MRI-ESM2-0",    C_S245,  "s", "MRI-ESM2-0 (moderate)"),
    ("UKESM1-0-LL",   C_S585,  "v", "UKESM1-0-LL (hot/wet)"),
]
for xi, (cr, zn) in enumerate(cats):
    sub_c = g1[(g1["Crop"]==cr)&(g1["Zone"]==zn)]
    vals = sub_c["GCM_pct"].values
    ax.plot([xi, xi], [vals.min(), vals.max()], color="#9AAAB8", lw=2.0, zorder=2)
    ax.scatter(xi, sub_c["Ens6_pct"].iloc[0], marker="D", s=46, color="#1F2933", zorder=5, label="6-GCM Ensemble" if xi==0 else None)
    for gcm, col, mk, lab in gcm_styles:
        gv = sub_c[sub_c["GCM"]==gcm]["GCM_pct"].iloc[0]
        ax.scatter(xi, gv, marker=mk, s=52, color=col, edgecolor="white", lw=0.5, zorder=4, label=lab if xi==0 else None)
ax.set_xticks(x); ax.set_xticklabels(xlabs, fontsize=8.3)
ax.set_ylabel("Yield change vs. baseline (%)")
ax.set_ylim(-52, 24)
ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
panel_tag(ax, "a", "Single-GCM spread vs. Ens-6 (SSP5-8.5)")
ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.17), ncol=2, fontsize=7.6, columnspacing=0.9, handletextpad=0.3)

# Panel b: Pure warming with WELL-SEPARATED direct labels!
ax = axes[1]
g2 = e2[e2["Management"]=="adapted"].groupby(["Crop","Zone","dT_C"], as_index=False)[["Base_Yield","Warm_Yield"]].mean()
g2["ROM_pct"] = (g2["Warm_Yield"] - g2["Base_Yield"]) / g2["Base_Yield"] * 100
ax.axhline(0, color="#333333", lw=0.85, ls="--", zorder=1)
dTs = [0, 2, 4]
curves = [
    ("Sorghum", "Highland", C_SORGH, "-",  "o", "Sg High (+21.3%)",  +21.3),
    ("Maize",   "Midland",  C_S585M, "--", "s", "Mz Mid (+0.5%)",    +2.8),
    ("Maize",   "Lowland",  "#5D6D7E", ":", "^","Mz Low (−0.9%)",    -0.8),
    ("Sorghum", "Midland",  "#B9770E", "--", "s", "Sg Mid (−5.3%)",  -4.8),
    ("Sorghum", "Lowland",  "#8C4A32", ":", "^","Sg Low (−7.3%)",    -8.8),
    ("Maize",   "Highland", C_MAIZE, "-",  "o", "Mz High (−15.8%)", -15.8),
]
for cr, zn, col, ls, mk, dlab, y_lab in curves:
    v2 = g2[(g2["Crop"]==cr)&(g2["Zone"]==zn)&(g2["dT_C"]==2.0)]["ROM_pct"].iloc[0]
    v4 = g2[(g2["Crop"]==cr)&(g2["Zone"]==zn)&(g2["dT_C"]==4.0)]["ROM_pct"].iloc[0]
    ax.plot(dTs, [0, v2, v4], color=col, ls=ls, marker=mk, lw=1.9, markersize=5.4, zorder=3)
    ax.text(4.15, y_lab, dlab, va="center", ha="left", fontsize=7.55,
            fontweight=("bold" if abs(v4) > 10 else "normal"), color=col)
ax.set_xticks([0, 2, 4]); ax.set_xticklabels(["0 °C\n(Baseline)", "+2 °C\n(Fixed rain)", "+4 °C\n(Fixed rain)"], fontsize=8.3)
ax.set_xlim(-0.25, 5.85)
ax.set_ylim(-21, 25.5)
ax.set_ylabel("Yield change vs. baseline (%)")
ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
panel_tag(ax, "b", "Pure warming (fixed baseline rain)")

# Panel c
ax = axes[2]
g3 = e3.groupby(["Zone","Management","N_Regime","Scenario"], as_index=False)["Mean_Yield"].mean()
p3 = g3.pivot(index=["Zone","Management","N_Regime"], columns="Scenario", values="Mean_Yield").reset_index()
p3["ROM_pct"] = (p3["ssp585_end"] - p3["baseline"]) / p3["baseline"] * 100
n_order = ["0N", "30N_basal", "30N_split", "100N_split"]
n_labs  = ["0 N", "30 N\n(basal)", "30 N\n(split)", "100 N\n(split)"]
xn = np.arange(len(n_order)); w = 0.19
ax.axhline(0, color="#333333", lw=0.85, ls="--", zorder=1)
series_c = [
    ("Midland", "adapted", C_HIGH,    -1.5*w, "Midland (Adapted)"),
    ("Midland", "fixed",   "#9ABDD8", -0.5*w, "Midland (Fixed)"),
    ("Lowland", "adapted", C_LOW,     +0.5*w, "Lowland (Adapted)"),
    ("Lowland", "fixed",   "#E4A899", +1.5*w, "Lowland (Fixed)"),
]
for zn, mg, col, off, lab in series_c:
    ys = [p3[(p3["Zone"]==zn)&(p3["Management"]==mg)&(p3["N_Regime"]==nr)]["ROM_pct"].iloc[0] for nr in n_order]
    ax.bar(xn + off, ys, width=w, color=col, edgecolor="white", lw=0.5, label=lab, zorder=3)
ax.set_xticks(xn); ax.set_xticklabels(n_labs, fontsize=8.3)
ax.set_ylabel("SSP5-8.5 maize yield change (%)")
ax.set_ylim(-43, 12)
ax.grid(axis="y", zorder=0); ax.set_axisbelow(True)
panel_tag(ax, "c", "Maize N-rate & sowing vs. split-N")
ax.legend(loc="upper center", bbox_to_anchor=(0.50, -0.17), ncol=2, fontsize=7.8, columnspacing=1.0, handletextpad=0.5)

fig.savefig("Fig13_Sensitivity_v7_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.10)
fig.savefig("Fig13_Sensitivity_v7_300dpi.pdf", bbox_inches="tight", pad_inches=0.10)
plt.close(fig)

print("ALL 8 UPGRADED v7 FIGURES SAVED AT 300 DPI!")
