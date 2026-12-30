"""
Paper 2 v9 — Targeted Upgrade of Figs. 5, 12, and 13 from v9 Rigorous Outputs
=============================================================================
Updates ONLY the three main figures whose underlying science upgraded in v9:
  - Fig. 5 (Fig1_P2_Ablation_and_LOPO_Validation_300dpi):
      Panel (a) upgraded to unconfounded SAME-MODEL-CLASS (HGB) 4x4 proxy ablation
      (4, 20, 25, 74 vars across Random-8, 5-Block, LOPO-60, Hold-Out-12).
  - Fig. 12 (Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi):
      Upgraded to PRIMARY 6-GCM TRANSIENT-CO2 MATCHED-30N Ens-5 full-basin maps
      (Maize 30N vs. Sorghum 30N, 6-GCM mean yield, 6-GCM mean shortfall prob,
      and 4-class Risk-AOA decision quadrants with hatched out-of-AOA zone).
  - Fig. 13 (Fig6_P2_MapSPAM_Cropland_Summary_300dpi):
      Upgraded to PRIMARY 6-GCM MATCHED-30N MapSPAM 2020 cropland exposure:
      (a) Risk-flagged hectares at tau=0.30 (6-GCM mean & [min, max] error bars)
          contrasted with the canonical Ens-6 / 0N reversal;
      (b) Threshold-independent relative yield-loss exposure (>=15% and >=25% loss).
"""
import os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap, BoundaryNorm, LogNorm

ROOT = r"c:\Users\HP\Desktop\publication\canada"
sys.path.insert(0, os.path.join(ROOT, r"03_Scripts\shared_viz"))
from viz_style import (
    apply_q1_style, CMAPS, panel_label, save_q1,
    ZONE_COLORS, W_DOUBLE, W_WIDE
)

apply_q1_style()
OUT_DIR = os.path.join(ROOT, r"04_Data_and_Archives\Paper2_Outputs")
V9_DIR  = os.path.join(OUT_DIR, "v9_Rigorous")
FIG_DIR = os.path.join(ROOT, r"02_Paper2_Final_Submission\Figures_Q1")

CMAP_BATLOW  = CMAPS["batlow"]
CMAP_LAJOLLA = CMAPS["lajolla"]
DOUBLE_COL   = W_DOUBLE
FULL_PAGE    = W_WIDE

# ==============================================================================
# FIG 5: UNCONFOUNDED SAME-MODEL (HGB) 4x4 ABLATION + LOPO HEXBIN + P103 PR
# ==============================================================================
a1 = pd.read_csv(os.path.join(V9_DIR, "P2_v9_SameModel_ProxyAblation.csv"))
a1_h = a1[a1.Model_Class == "HGB"]
lopo = pd.read_csv(os.path.join(OUT_DIR, "v4_5Models", "P2_v4_5Model_LOPO_AllPredictions_4320.csv"))
pr_df = pd.read_csv(os.path.join(OUT_DIR, "PR_Curve_4320_LOPO.csv"))

fig, axes = plt.subplots(1, 3, figsize=(DOUBLE_COL, 2.95), gridspec_kw={"width_ratios": [1.22, 1.12, 1.0]})

# Panel (a): Same-model HGB 4x4 ablation
ax = axes[0]
splits = [
    ("Random 8-fold CV (leaky)", "Rand-8\n(leaky)"),
    ("5-Block Spatial-Block CV", "5-Block\nspatial"),
    ("60-Profile LOPO-CV", "LOPO-60\n(out-site)"),
    ("12-Profile Unseen Hold-Out", "Hold-Out\n(12 sites)"),
]
fsets = [
    ("1. Design only (4 vars)", "Design (4)", "#94A3B8"),
    ("2. Pure-APSIM spatial (20 vars)", "APSIM (20)", "#0072B2"),
    ("3. Pure-APSIM + hydraulic (25 vars)", "APSIM+hyd (25)", "#009E73"),
    ("4. Full +RS/Topo/Aux (74 vars)", "+RS/Aux (74)", "#D55E00"),
]
x = np.arange(len(splits))
w = 0.19
for fi, (fk, flbl, col) in enumerate(fsets):
    vals = [float(a1_h[(a1_h.Feature_Set == fk) & (a1_h.Validation == sk)]["R2"].iloc[0]) for sk, _ in splits]
    bars = ax.bar(x + (fi - 1.5) * w, vals, width=w * 0.92, color=col, edgecolor="white", lw=0.4, label=flbl, zorder=3)
    if fi in (1, 3):
        for bi, (bar, v) in enumerate(zip(bars, vals)):
            dx = -0.04 if fi == 1 else 0.05
            ax.text(bar.get_x() + bar.get_width()/2 + dx, v + 0.018, f"{v:.2f}", ha="center", va="bottom",
                    fontsize=4.9, fontweight="bold" if fi == 1 else "normal", color="#111111")
ax.set_xticks(x); ax.set_xticklabels([s[1] for s in splits], fontsize=6.4)
ax.set_ylim(0, 1.15); ax.set_ylabel("Same-model HGB yield $R^2$")
ax.set_title("Unconfounded HGB 4×4 ablation", fontsize=7.6, pad=26)
ax.grid(axis="y"); panel_label(ax, "a", x=-0.18, y=1.18)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.00), ncol=2, frameon=False, fontsize=5.6, columnspacing=0.8, handlelength=1.1)

# Panel (b): 60-Site LOPO Yield Parity Hexbin
ax = axes[1]
yt = lopo["Yield_kgha"].values / 1000.0
yp = lopo["PredY_HGB"].values / 1000.0
hb = ax.hexbin(yt, yp, gridsize=34, cmap=CMAP_BATLOW, mincnt=1, norm=LogNorm(vmin=1, vmax=120), linewidths=0.1)
ax.plot([0, 9.2], [0, 9.2], "--", color="#111111", lw=1.0, zorder=5)
ax.set_xlim(0, 9.2); ax.set_ylim(0, 9.2); ax.set_aspect("equal", adjustable="box")
ax.set_xlabel("APSIM simulated yield (t ha$^{-1}$)")
ax.set_ylabel("HGB LOPO yield (t ha$^{-1}$)")
ax.set_title("Out-of-profile yield parity", fontsize=7.6, pad=10)
ax.text(0.04, 0.95, "60-Site LOPO ($N=4,320$)\n$R^2=0.910$ [0.858, 0.941]\nRMSE = 371 kg ha$^{-1}$\nBias = +7 kg ha$^{-1}$",
        transform=ax.transAxes, va="top", fontsize=5.8,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E1", alpha=0.92))
cb = fig.colorbar(hb, ax=ax, fraction=0.046, pad=0.03)
cb.set_label("Run count (log$_{10}$)", fontsize=6.0); cb.ax.tick_params(labelsize=5.6)
ax.grid(True); panel_label(ax, "b", x=-0.22, y=1.10)

# Panel (c): PR Curves All 60 Sites vs Excl. P103 (computed directly from LOPO predictions)
ax = axes[2]
def calc_pr(yb, yp):
    order = np.argsort(-yp, kind="mergesort")
    ys = yb[order]
    tp = np.cumsum(ys)
    prec = tp / np.arange(1, len(ys) + 1)
    rec = tp / max(int(ys.sum()), 1)
    ap = float(np.sum(prec[ys == 1]) / max(int(ys.sum()), 1))
    return rec, prec, ap

yb_all = (lopo["Yield_kgha"].values < 2500.0).astype(int)
yp_all = np.clip(lopo["PredF_HGB"].values, 0.0, 1.0)
m_no103 = lopo["Profile_ID"].values != "P103"
r_all, p_all, ap_all = calc_pr(yb_all, yp_all)
r_no, p_no, ap_no = calc_pr(yb_all[m_no103], yp_all[m_no103])
ax.plot(r_all, p_all, color="#0072B2", lw=1.6, label=f"All 60 sites (PR = {ap_all:.3f})")
ax.plot(r_no,  p_no,  color="#D55E00", lw=1.4, ls="--", label=f"Excl. P103 (PR = {ap_no:.3f})")
ax.axhline(yb_all.mean(), color="#64748B", ls=":", lw=0.9, label=f"Prevalence ({100*yb_all.mean():.1f}%)")
# Exact tau=0.30 operating point
pred30 = (yp_all >= 0.30).astype(int)
p30 = (yb_all & pred30).sum() / max(pred30.sum(), 1)
r30 = (yb_all & pred30).sum() / max(yb_all.sum(), 1)
ax.scatter([r30], [p30], s=28, color="#C84B31", edgecolor="#111111", lw=0.6, zorder=6, label=f"$\\tau=0.30$: P={p30:.2f}, R={r30:.2f}")
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.02)
ax.set_xlabel("Recall (yield < 2,500 kg ha$^{-1}$)"); ax.set_ylabel("Precision")
ax.set_title("Shortfall PR & P103 leverage", fontsize=7.6, pad=10)
ax.legend(loc="lower left", fontsize=5.5, frameon=True, facecolor="white", edgecolor="#CBD5E1")
ax.grid(True); panel_label(ax, "c", x=-0.22, y=1.10)

fig.tight_layout(w_pad=1.3)
save_q1(fig, "Fig1_P2_Ablation_and_LOPO_Validation_300dpi", FIG_DIR)
print("  [v9-1/3] Updated Fig5 (Fig1_P2_Ablation_and_LOPO_Validation_300dpi)", flush=True)

# ==============================================================================
# FIG 12: PRIMARY 6-GCM TRANSIENT-CO2 MATCHED-30N ENS-5 FULL-BASIN MAPS
# ==============================================================================
g9 = np.load(os.path.join(V9_DIR, "Primary6GCM_250m_AOA_MapGrids_v9.npz"), allow_pickle=True)
aoa   = g9["aoa_grid"]
bounds = g9["bounds"]  # [left, bottom, right, top]
ext = [float(bounds[0]), float(bounds[2]), float(bounds[1]), float(bounds[3])]
valid = np.isfinite(aoa)
out_aoa = valid & (aoa < 0.5)

# Quadrant cmap: 0=Low Risk Inside AOA, 1=Actionable High Risk Inside AOA (p>=0.30), 2=Outside AOA Low, 3=Outside AOA High
quad_cmap = ListedColormap(["#D9F0E3", "#C84B31", "#CBD5E1", "#64748B"])
quad_norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], quad_cmap.N)

fig, axes = plt.subplots(2, 3, figsize=(FULL_PAGE, 7.6), sharex=True, sharey=True)
rows_cfg = [
    ("Maize", "Maize (Dekalb_XL82, 30 N)", ["a", "b", "c"]),
    ("Sorghum", "Sorghum (early, 30 N)", ["d", "e", "f"]),
]
for ri, (cr, clbl, plbls) in enumerate(rows_cfg):
    y_m = g9[f"{cr}_30N_ssp585_end_Ens5_y_mean"] / 1000.0
    f_m = g9[f"{cr}_30N_ssp585_end_Ens5_f_mean"]
    # Risk-AOA 4-class quadrant
    q = np.full(aoa.shape, np.nan, dtype=float)
    q[valid & (aoa >= 0.5) & (f_m < 0.30)]  = 0
    q[valid & (aoa >= 0.5) & (f_m >= 0.30)] = 1
    q[valid & (aoa < 0.5)  & (f_m < 0.30)]  = 2
    q[valid & (aoa < 0.5)  & (f_m >= 0.30)] = 3

    # Col 0: 6-GCM Mean Yield (t/ha)
    ax = axes[ri, 0]
    im0 = ax.imshow(y_m, extent=ext, origin="upper", cmap=CMAP_BATLOW, vmin=1.5, vmax=5.8, interpolation="nearest")
    ax.contourf(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
                out_aoa.astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"])
    ax.contour(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
               out_aoa.astype(float), levels=[0.5], colors="#111111", linewidths=0.65, linestyles="--")
    ax.set_title(f"{clbl}\n6-GCM mean yield (t ha$^{{-1}}$)", fontsize=7.6, pad=5)
    panel_label(ax, plbls[0], x=-0.12, y=1.08)

    # Col 1: 6-GCM Mean Annual Shortfall Probability
    ax = axes[ri, 1]
    im1 = ax.imshow(f_m, extent=ext, origin="upper", cmap=CMAP_LAJOLLA, vmin=0.0, vmax=0.60, interpolation="nearest")
    ax.contour(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
               np.where(valid, f_m, np.nan), levels=[0.30], colors="#0F2C59", linewidths=0.9)
    ax.contourf(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
                out_aoa.astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"])
    ax.contour(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
               out_aoa.astype(float), levels=[0.5], colors="#111111", linewidths=0.65, linestyles="--")
    ax.set_title(f"{clbl}\n6-GCM shortfall prob. ($\\tau=0.30$)", fontsize=7.6, pad=5)
    panel_label(ax, plbls[1], x=-0.08, y=1.08)

    # Col 2: Risk-AOA Decision Quadrants
    ax = axes[ri, 2]
    ax.imshow(q, extent=ext, origin="upper", cmap=quad_cmap, norm=quad_norm, interpolation="nearest")
    ax.contourf(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
                out_aoa.astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"])
    ax.contour(np.linspace(ext[0], ext[1], aoa.shape[1]), np.linspace(ext[3], ext[2], aoa.shape[0]),
               out_aoa.astype(float), levels=[0.5], colors="#111111", linewidths=0.65, linestyles="--")
    ax.set_title(f"{clbl}\nRisk–AOA decision quadrants", fontsize=7.6, pad=5)
    panel_label(ax, plbls[2], x=-0.08, y=1.08)

    for ci in range(3):
        a = axes[ri, ci]
        a.set_xlim(ext[0], ext[1]); a.set_ylim(ext[2], ext[3])
        for sp in a.spines.values(): sp.set_visible(True); sp.set_linewidth(0.6)
        if ci == 0: a.set_ylabel("Latitude (°N)", fontsize=7.2)
        if ri == 1: a.set_xlabel("Longitude (°E)", fontsize=7.2)

fig.subplots_adjust(left=0.07, right=0.97, top=0.90, bottom=0.15, wspace=0.14, hspace=0.24)

# Clean horizontal colorbars & quadrant legend along bottom
cax0 = fig.add_axes([0.08, 0.055, 0.25, 0.018])
cb0 = fig.colorbar(im0, cax=cax0, orientation="horizontal")
cb0.set_label("6-GCM mean yield (t ha$^{-1}$)", fontsize=6.8); cb0.ax.tick_params(labelsize=6.2)

cax1 = fig.add_axes([0.38, 0.055, 0.25, 0.018])
cb1 = fig.colorbar(im1, cax=cax1, orientation="horizontal")
cb1.set_label("6-GCM shortfall probability (navy = $\\tau$ 0.30)", fontsize=6.8); cb1.ax.tick_params(labelsize=6.2)

q_handles = [
    mpatches.Patch(facecolor="#D9F0E3", edgecolor="#444", lw=0.5, label="Inside AOA: Low risk (<0.30)"),
    mpatches.Patch(facecolor="#C84B31", edgecolor="#444", lw=0.5, label="Inside AOA: High risk (≥0.30)"),
    mpatches.Patch(facecolor="#CBD5E1", edgecolor="#444", lw=0.5, hatch="////", label="Outside AOA (DI > 2.22)"),
]
fig.legend(handles=q_handles, loc="lower right", bbox_to_anchor=(0.97, 0.025), ncol=1, frameon=True,
           facecolor="white", edgecolor="#CBD5E1", fontsize=6.1)

save_q1(fig, "Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi", FIG_DIR)
print("  [v9-2/3] Updated Fig12 (Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi)", flush=True)

# ==============================================================================
# FIG 13: PRIMARY 6-GCM MATCHED-30N CROPLAND EXPOSURE (ABSOLUTE + RELATIVE LOSS)
# ==============================================================================
z9 = pd.read_csv(os.path.join(V9_DIR, "P2_v9_Primary6GCM_MapSPAM_AOA_Matched30N.csv"))
z585 = z9[z9.Scenario == "ssp585_end"]

fig, axes = plt.subplots(1, 2, figsize=(DOUBLE_COL, 3.15))

# Panel (a): Risk-flagged hectares at tau=0.30 (6-GCM mean & [min, max] range) by Zone + Basin
ax = axes[0]
zones = ["Lowland", "Midland", "Highland", "Basin"]
xz = np.arange(len(zones))
w = 0.34
for ci, (cr, col, lbl) in enumerate([
    ("Maize (30 N)", "#0072B2", "Maize (30 N, 6-GCM Ens-5)"),
    ("Sorghum (30 N)", "#D55E00", "Sorghum (30 N, 6-GCM Ens-5)"),
]):
    means, lo_e, hi_e, pcts = [], [], [], []
    for zn in zones:
        s = z585[(z585.Crop == cr) & (z585.Zone == zn)]
        m = float(s.Flagged_tau30_ha.mean()) / 1000.0
        mn = float(s.Flagged_tau30_ha.min()) / 1000.0
        mx = float(s.Flagged_tau30_ha.max()) / 1000.0
        means.append(m); lo_e.append(max(0.0, m - mn)); hi_e.append(max(0.0, mx - m))
        pcts.append(float(s.Flagged_tau30_pct.mean()))
    xpos = xz + (ci - 0.5) * w
    bars = ax.bar(xpos, means, width=w * 0.90, color=col, alpha=0.88, edgecolor="white", label=lbl, zorder=3)
    ax.errorbar(xpos, means, yerr=[lo_e, hi_e], fmt="none", ecolor="#111111", lw=0.95, capsize=2.4, zorder=4)
    for bar, m, hi, pc in zip(bars, means, hi_e, pcts):
        top = m + hi + 1.1
        ax.text(bar.get_x() + bar.get_width()/2, top, f"{m:.1f}k\n({pc:.1f}%)", ha="center", va="bottom",
                fontsize=5.4, fontweight="bold" if ci == 0 else "normal", color="#111111")
ax.set_xticks(xz); ax.set_xticklabels(zones, fontsize=7.0)
ax.set_ylim(0, 48.0); ax.set_ylabel("Risk-flagged AOA cropland (×1,000 ha)")
ax.set_title("Primary 6-GCM matched-30N risk ($\\tau=0.30$)", fontsize=7.6, pad=18)
ax.grid(axis="y"); panel_label(ax, "a", x=-0.16, y=1.12)
ax.legend(loc="upper left", fontsize=5.8, frameon=True, facecolor="white", edgecolor="#CBD5E1")
ax.text(0.03, 0.72, "Canonical Ens-6 contrast:\nMaize (30N): 0.08k ha (0.04%)\nSorghum (0N): 10.6k ha (11.8%)",
        transform=ax.transAxes, fontsize=5.4, va="top",
        bbox=dict(boxstyle="round,pad=0.20", facecolor="#FFFBEB", edgecolor="#E09F3E", lw=0.7))

# Panel (b): Threshold-independent relative yield-loss exposure (>=15% and >=25% below Hist 369)
ax = axes[1]
w2 = 0.19
specs_b = [
    ("Maize (30 N)", "RelLoss_ge15pct_pct", "#0072B2", 0.90, "Maize ≥15% loss"),
    ("Maize (30 N)", "RelLoss_ge25pct_pct", "#56B4E9", 0.90, "Maize ≥25% loss"),
    ("Sorghum (30 N)", "RelLoss_ge15pct_pct", "#D55E00", 0.90, "Sorghum ≥15% loss"),
    ("Sorghum (30 N)", "RelLoss_ge25pct_pct", "#E69F00", 0.90, "Sorghum ≥25% loss"),
]
for si, (cr, col_n, col, alp, lbl) in enumerate(specs_b):
    vals = [float(z585[(z585.Crop == cr) & (z585.Zone == zn)][col_n].mean()) for zn in zones]
    xpos = xz + (si - 1.5) * w2
    bars = ax.bar(xpos, vals, width=w2 * 0.90, color=col, alpha=alp, edgecolor="white", label=lbl, zorder=3)
    for bar, v in zip(bars, vals):
        if v >= 2.5:
            ax.text(bar.get_x() + bar.get_width()/2, v + 1.4, f"{v:.0f}%", ha="center", va="bottom", fontsize=5.2, color="#111111")
ax.set_xticks(xz); ax.set_xticklabels(zones, fontsize=7.0)
ax.set_ylim(0, 86.0); ax.set_ylabel("AOA cropland experiencing yield loss (%)")
ax.set_title("Bias-immune relative yield-loss exposure", fontsize=7.6, pad=18)
ax.grid(axis="y"); panel_label(ax, "b", x=-0.16, y=1.12)
ax.legend(loc="upper right", ncol=2, fontsize=5.5, frameon=True, facecolor="white", edgecolor="#CBD5E1", columnspacing=0.6)

fig.tight_layout(w_pad=1.5)
save_q1(fig, "Fig6_P2_MapSPAM_Cropland_Summary_300dpi", FIG_DIR)
print("  [v9-3/3] Updated Fig13 (Fig6_P2_MapSPAM_Cropland_Summary_300dpi)", flush=True)
print("ALL 3 PAPER 2 v9 UPGRADED FIGURES SAVED!", flush=True)
