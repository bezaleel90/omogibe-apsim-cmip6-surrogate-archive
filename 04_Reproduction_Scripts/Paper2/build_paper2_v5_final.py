# -*- coding: utf-8 -*-
"""
Build Final Submission-Ready Companion Paper 2 Version 5:
  - Paper2_Manuscript_v5_Validated.{docx, pdf, tex}
  - Paper2_Supplementary_v5_Validated.{docx, pdf}
  - Paper2_Eben_RunConfirmation_Package_v5.zip

Major v5 Scientific & Visual Upgrades:
  1. Synchronized 100% with Companion Paper 1 v10 (16,974 unique APSIM NextGen runs / 522,180 site-years;
     sowing-date adaptation title; uncalibrated model & 20-yr SOM spin-up bounds).
  2. Retrained all 5 ML model families (HGB, RF, ET, SVR, MLP) + Ens-5 + HGB+ET directly on Paper 1 v10's
     Primary 4,320-Run Individual-GCM Transient-CO2 Matched-30N Archive (Hist 369, SSP2-4.5 575, SSP5-8.5 936;
     Maize 30 N & Sorghum 30 N) transferring Paper 1's key physical features (CO2_ppm, WetDay_Freq_pct,
     Max5Day_Rain_mm, DryDays_yr, PAWC_mm, Active_SON_2m_kgha) from all 1,080 individual-GCM .met files!
  3. Adds 6-Fold Leave-One-GCM-Out (LOGO-CV) unseen climate-model generalization benchmark (SVR R²=0.950,
     Ens-5 R²=0.948 [0.913-0.963 across all 6 GCMs]), Paper 1 v10 primary headline reconciliation (including
     Midland sowing gain +18.1% vs +13.8%/+15.3% and Highland 2,400 m sorghum split), and Feature-Transfer Ablation
     (new Table 6b + Supplementary Tables S9-S11).
  4. Embeds all 13 visually verified 300-DPI Q1 figures with ZERO legend overlaps and unified colorblind-safe styling.
"""
import os, zipfile
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

import build_paper2_v3_final as v3mod
import build_paper2_v4_final as v4mod

OUT_DIR = r"Paper2_Revision_Outputs"
V4_DIR  = os.path.join(OUT_DIR, "v4_5Models")
V5_DIR  = os.path.join(OUT_DIR, "v5_Paper1Transfer")
V3_P2   = os.path.join(OUT_DIR, "v3_ReReview")
FIG_DIR = os.path.abspath(os.path.join(OUT_DIR, "Figures_300dpi"))
GITHUB  = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"

# Load v5 Paper 1 Transfer CSVs
p1_b5   = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_5Model_Benchmark_4320.csv"))
p1_logo = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_PerGCM_LOGO_Generalization.csv"))
p1_chg  = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_HoldOut_ChangeSignal_576pairs.csv"))
p1_rec  = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Paper1v10_PrimaryReconciliation.csv"))
p1_abl  = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Paper1_FeatureTransfer_Ablation.csv"))

short_m5 = v4mod.short_m5

MS_TITLE   = "Spatial upscaling and yield-shortfall risk zoning for rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin"
SUP_TITLE  = "Supplementary Material: Spatial upscaling and yield-shortfall risk zoning for rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin"
MS_AUTHORS = v4mod.MS_AUTHORS
MS_AFFILS  = v4mod.MS_AFFILS
MS_CORRESP = v4mod.MS_CORRESP

MS_ABSTRACT = (
    "We benchmark five distinct machine-learning families—Histogram Gradient Boosting (HGB), Random Forest (RF), "
    "Extremely Randomized Trees (ET), RBF-Kernel Support Vector Regression (SVR), and a regularized Multi-Layer Perceptron "
    "(MLP)—plus two ensembles (Ens-5, HGB+ET) across 18 metrics on two paired 4,320-run (129,600 site-year) APSIM NextGen "
    "archives across 60 Omo–Gibe Basin profiles from our 16,974-run companion study (Tema et al., in review): (i) the "
    "canonical six-cultivar factorial archive for multi-cultivar 250 m mapping and (ii) Paper 1's primary individual-GCM "
    "transient-CO₂ (369 → 575/936 ppm) matched-30 kg N ha⁻¹ archive enriched with six transferred physical predictors "
    "(CO₂, wet-day frequency, max 5-day rainfall, dry days, PAWC, and active soil organic N). On the canonical archive, "
    "SVR leads 5-block contiguous spatial-block CV (yield R² = 0.698, RMSE = 680 kg ha⁻¹, ROC-AUC = 0.902) and warm-tail "
    "hold-out ΔY amplitude (OLS slope = 0.804, 96.4% substantive sign agreement), whereas Ens-5 leads 60-profile LOPO-CV "
    "(R² = 0.911, RMSE = 370 kg ha⁻¹, ROC-AUC = 0.977, F1 = 0.785) and ΔY correlation (r = 0.942) beside HGB's sharpest "
    "calibration (ECE = 0.008); random CV inflates R² to 0.95–0.98 via leakage and 45 non-APSIM proxies degrade skill. "
    "Retraining directly on Paper 1's primary 6-GCM transient-CO₂ matched-30N archive reveals that climate-model "
    "generalization under 6-fold leave-one-GCM-out CV (SVR R² = 0.950, RMSE = 216 kg ha⁻¹, ROC = 0.996; Ens-5 R² = 0.948 "
    "[0.913–0.963 across all six GCMs]) far exceeds geographic sub-basin extrapolation (5-block CV HGB R² = 0.737, Ens-5 "
    "0.734, ROC = 0.976), while accurately reproducing Paper 1's fixed maize decline (−13.6% vs. −13.3% LOPO), Midland "
    "sowing gain (+18.1% vs. +13.8%/+15.3%), and 2,400 m Highland sorghum divergence. Transferring Paper 1's six physical "
    "features consistently improves tree-based HGB across all schemes (5-block R² 0.721 → 0.737) and boosts SVR on LOPO "
    "(0.785 → 0.828) and LOGO (0.935 → 0.950). Inside a 60-profile Area of Applicability (86.9% basin; >93.9% MapSPAM 2020 "
    "cropland), SSP5-8.5 risk zoning at τ = 0.30 flags 84 ha (0.04%) of adapted hybrid maize versus 10,647 ha (11.8%) of "
    "early sorghum, scoped strictly as conditional scenario risk from uncalibrated models."
)

MS_HIGHLIGHTS = [
    "Five ML families (HGB, RF, ET, SVR, MLP) and Ens-5 are audited on canonical and Paper 1 primary 6-GCM transient-CO₂ 30N archives.",
    "Unseen-GCM generalization (LOGO-CV: SVR R² = 0.950, Ens-5 0.948) far exceeds geographic block extrapolation (R² = 0.698–0.737).",
    "Transferring Paper 1 physical features (CO₂, wet-day, max-5d rain, PAWC, active SON) lifts HGB across all splits and SVR on LOGO.",
    "Out-of-profile surrogates reproduce Paper 1's −13.6% maize loss, Midland sowing gain (+18.1% vs +13.8%), and 2,400 m sorghum split.",
    "Inside the 60-profile AOA (>93.9% cropland), SSP5-8.5 flags 84 ha maize vs. 10,647 ha early sorghum at 2,500 kg ha⁻¹ / τ = 0.30.",
]

# Build NEW Table 7 (Primary 6-GCM Transient-CO2 Matched-30N Transfer Benchmark — inserted right after canonical Table 6!)
t7_new_hdr = ["Model Family & Validation Split (Primary 6-GCM, 30 N, SSP CO₂)", "R²", "RMSE", "KGE", "Freq R²", "ECE", "ROC", "PR", "F1"]
t7_new_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R"]
t7_new_rows = []
for sp_full, sp_tag in [
    ("5-Block Spatial-Block CV",       "5-Block CV"),
    ("60-Profile LOPO-CV",             "LOPO-60"),
    ("6-GCM Leave-One-GCM-Out (LOGO)", "LOGO-6GCM"),
]:
    for m_full, m_lbl in short_m5.items():
        if m_full == "Tree-Boosted Ensemble (HGB+ET)": continue
        r = p1_b5[(p1_b5.Model == m_full) & (p1_b5.Validation == sp_full)].iloc[0]
        t7_new_rows.append([
            f"{m_lbl} [{sp_tag}]", f"{r.Yield_R2:.3f}", f"{r.Yield_RMSE:.1f}", f"{r.KGE:.3f}",
            f"{r.Freq_R2:.3f}", f"{r.Freq_ECE:.3f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}", f"{r.F1:.3f}",
        ])

# Update References with exact Paper 1 v10 title!
REFS_V5 = []
for rf in v4mod.REFS_V4:
    if rf.startswith("Tema, W. M., Guadie"):
        REFS_V5.append(
            "Tema, W. M., Guadie, A., Zerga, A., & Boucika, H. (in review). Elevation-dependent climate impacts and "
            "sowing-date adaptation of rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin."
        )
    else:
        REFS_V5.append(rf)

# Build MS_SECTIONS_V5 cleanly from v4mod.MS_SECTIONS_V4 (updating Paper 1 16,974 runs, adding Primary 6-GCM Transfer & LOGO-CV section, updating Fig. 7 caption & Discussion/Conclusions!)
MS_SECTIONS_V5 = []
for sec_title, items in v4mod.MS_SECTIONS_V4:
    new_items = []
    for kind, val in items:
        if kind == "tbl":
            cap, hdr, rws, aln, ab, seps = val
            if cap.startswith("<b>Table 1.</b>"):
                rws_c = [list(r) for r in rws]
                rws_c[5][2] = (
                    "Two paired 4,320-run (129,600 site-year) APSIM NextGen benchmarks from the 16,974-run (522,180 site-year) "
                    "companion archive (Tema et al., in review): (i) canonical 6-cultivar × 3-management × 4-horizon archive "
                    "for multi-cultivar 250 m mapping and (ii) primary individual-GCM transient-CO₂ (369 → 575/936 ppm) "
                    "matched-30 kg N ha⁻¹ archive (60 profiles × 6 GCMs × 2 crops × 2 managements × 3 horizons), enriched with "
                    "six transferred physical predictors from all 1,080 single-GCM .met files and Paper 1's soil audit."
                )
                new_items.append(("tbl", (cap, hdr, rws_c, aln, ab, seps)))
            else:
                # Renumber Table 7 -> Table 8, Table 8 -> Table 9, Table 9 -> Table 10 so our new Primary 6-GCM table is Table 7!
                cap2 = cap.replace("<b>Table 9.</b>", "<b>Table 10.</b>").replace("<b>Table 8.</b>", "<b>Table 9.</b>").replace("<b>Table 7.</b>", "<b>Table 8.</b>")
                new_items.append(("tbl", (cap2, hdr, rws, aln, ab, seps)))
        elif kind == "fig":
            fn, cap, mw = val
            if fn == "Fig1_P2_StudyArea_OmoGibe_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 1.</b> Study area and spatial transfer domain of the Omo–Gibe Basin: (a) SRTM elevation "
                    "(Crameri batlow hillshade), Ethiopia locator inset, and the 60 stratified APSIM profiles colored "
                    "by their five contiguous geographic cross-validation blocks (diamonds mark the 12 unseen hold-out "
                    "profiles); and (b) CAST nearest-neighbor distance (NND) densities in standardized 16-predictor "
                    "space showing that random 8-fold CV collapses near zero (site leakage) whereas 5-block spatial CV "
                    "approaches the basin-wide 250 m prediction-to-sample distance distribution (vertical dash-dot line: "
                    "Meyer–Pebesma AOA threshold, DI = 2.22).", mw)))
            elif fn == "Fig2_Q1_5Model_Benchmark_and_Errors_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 2.</b> Five-family ML surrogate benchmark (HGB, RF, ET, SVR, MLP) and Ens-5 on the "
                    "4,320-run archive: (a) out-of-sample grain yield R² across 5-block spatial CV (with 95% profile-cluster "
                    "bootstrap CIs), 60-profile LOPO-CV (95% CIs), 12-profile hold-out, and primary 6-GCM LOGO-CV, "
                    "contrasted against the shaded leaky random 8-fold band (0.95–0.98); (b) LOPO-CV yield RMSE (bars "
                    "with 95% CIs) and annual shortfall calibration error (ECE, right axis); and (c) HGB out-of-profile "
                    "residuals stratified by elevation zone.", mw)))
            elif fn == "Fig5_Q1_APSIM_vs_Surrogate_Reconciliation_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 7.</b> Direct transfer and reconciliation of the companion primary 4,320-run individual-GCM "
                    "transient-CO₂ matched-30 kg N ha⁻¹ benchmark (24 pure-APSIM predictors): (a) horizontal dumbbell "
                    "comparison of SSP5-8.5 vs. Hist 369 yield shifts between APSIM Primary 6-GCM, out-of-profile LOPO "
                    "Ens-5, and unseen-GCM LOGO Ens-5 across fixed/adapted maize, Lowland sorghum, and the exploratory "
                    "2,400 m Highland sorghum boundary; (b) per-GCM leave-one-GCM-out (LOGO-CV) yield R² and Ens-5 "
                    "ROC-AUC across all six held-out CMIP6 models; and (c) physical feature-transfer ablation contrasting "
                    "the base 18 pure-APSIM predictors against the 24-predictor transferred set (+CO₂, wet-day frequency, "
                    "max 5-day rain, dry days, PAWC, active soil organic N).", mw)))
            elif fn == "Fig1_P2_Ablation_and_LOPO_Validation_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 5.</b> Predictor ablation, spatial leakage, and P103 sensitivity on the canonical 4,320-run "
                    "archive: (a) 3 × 3 ablation contrasting design factors only (4 vars), pure-APSIM HGB (20 vars), and the "
                    "70-variable auxiliary remote-sensing ensemble across random 8-fold, 60-profile LOPO, and 12-profile "
                    "hold-out splits; (b) 60-profile LOPO yield parity hexbin for HGB (R² = 0.910, RMSE = 371 kg ha⁻¹, "
                    "bias +7 kg ha⁻¹; log₁₀ density on Crameri batlow); and (c) full Precision–Recall curves across all "
                    "60 sites (PR-AUC = 0.868) versus 59 sites excluding arid rift-floor profile P103 (PR-AUC = 0.839).", mw)))
            elif fn == "Fig2_P2_ChangeSignal_and_Calibration_Diagnostics_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 6.</b> Climate-change signal attenuation, source of hold-out bias, and probability calibration: "
                    "(a) hold-out climate-change deltas (ΔY = Y_future − Y_baseline, n = 648 unseen pairs) comparing HGB "
                    "(slope = 0.733) and RBF-kernel SVR (slope = 0.804, preserving 95% of mean amplitude; Ens-5 r = 0.942); "
                    "(b) decomposition of archived hold-out bias into raw profile site-draw shift versus near-zero 48-profile "
                    "OOF error; and (c) reliability curves with predicted-probability bin-count distribution showing collapse "
                    "of calibration error from ECE = 0.076–0.086 to 0.008 via direct 30-year annual shortfall frequency modeling.", mw)))
            elif fn == "Fig3_P2_Lowland_Bimodality_and_AOA_Map_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 11.</b> Lowland sub-zone divergence and Meyer–Pebesma Area-of-Applicability (AOA) diagnostics: "
                    "(a) APSIM early sorghum yield trajectories across all 20 Lowland profiles showing arid rift-floor "
                    "wetting gains (<450 m) versus upper-Lowland declines (15 of 16 sites); (b) basin-wide Dissimilarity "
                    "Index (DI; Crameri lajolla) with diagonal hatching and dashed contour marking outside-AOA extrapolation "
                    "(DI > 2.22; 13.1% of basin); (c) training-domain Local Data Point Density (LPD) by elevation showing "
                    "sparse support at rift-floor site P100; and (d) kernel-smoothed sliding-window DI vs. site LOPO-RMSE "
                    "error-distance profile with 95% bootstrap confidence band.", mw)))
            elif fn == "Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi.png":
                new_items.append(("fig", (
                    fn,
                    "<b>Fig. 12.</b> Full-basin 250 m SSP5-8.5 end-century projections under adapted sowing for maize "
                    "(Dekalb_XL82; a–c) and sorghum (early; d–f): (a, d) simulated mean dry-grain yield (Crameri batlow); "
                    "(b, e) 30-year annual shortfall probability (Crameri lajolla; solid navy contour marks τ = 0.30); and "
                    "(c, f) four-class Risk–AOA decision quadrants distinguishing reliable low-risk, actionable high-risk "
                    "(Inside AOA, p ≥ 0.30), and uncertain outside-AOA extrapolation (diagonal hatching, DI > 2.22). "
                    "Spatially varying local XAI driver maps appear in Supplementary Fig. S3.", mw)))
            else:
                new_items.append((kind, val))
        elif kind == "p":
            txt = (val.replace("16,344-run", "16,974-run")
                      .replace("Table 9", "Table 10").replace("Table 8", "Table 9").replace("Table 7", "Table 8")
                      .replace("Sowing & N management", "Sowing-date management"))
            if txt.startswith("Shared-archive disclosure and distinct scientific contribution:"):
                txt += (
                    " To bridge the multi-cultivar ensemble-mean archive and individual-GCM projections, we directly "
                    "transfer the companion study's primary 4,320-run individual-GCM transient-CO₂ (369 → 575/936 ppm) "
                    "matched-30 kg N ha⁻¹ archive and six key physical features extracted from all 1,080 single-GCM "
                    ".met files and soil audit (CO₂, wet-day frequency, max 5-day rainfall, dry days, PAWC, and active "
                    "soil organic N), benchmarking all five ML families under 5-block spatial CV, 60-profile LOPO-CV, "
                    "and a 6-fold leave-one-GCM-out (LOGO-CV) unseen climate-model transferability test."
                )
            elif txt.startswith("Benchmarking five genuinely distinct model families"):
                txt += (
                    " Retraining all five families directly on the companion primary 4,320-run individual-GCM transient-CO₂ "
                    "matched-30N archive (Table 7; Fig. 7) adds two decisive insights. First, generalization to an entirely "
                    "unseen CMIP6 climate model under 6-fold LOGO-CV (SVR R² = 0.950, RMSE = 216 kg ha⁻¹, ROC = 0.996; Ens-5 "
                    "R² = 0.948 [0.913–0.963 across all six GCMs, including wet/warm ACCESS-CM2 at 0.963 and UKESM1-0-LL at "
                    "0.952]) vastly outperforms geographic extrapolation across unseen sub-basins (5-block spatial CV HGB R² = "
                    "0.737, Ens-5 0.734, SVR 0.632), proving that spatial edaphic/topographic transfer—not climate-model "
                    "interpolation—is the binding constraint in basin-scale crop emulation. Second, feature-transfer ablation "
                    "(Fig. 7c; Supplementary Table S11) reveals an architecture-specific response: tree-splitting HGB improves "
                    "monotonically when Paper 1's six physical features are added (5-block R² 0.721 → 0.737, LOPO 0.884 → "
                    "0.889, LOGO 0.930 → 0.934; canonical 5-block +PAWC/+ActiveSON 0.644 → 0.653), whereas isotropic RBF "
                    "SVR gains sharply on LOPO (0.785 → 0.828) and LOGO (0.935 → 0.950) yet prefers compact non-redundant "
                    "spatial inputs during geographic block extrapolation (0.698 → 0.632) because PAWC is near-uniform across "
                    "59 of 60 profiles (227–271 mm vs. 63 mm on P100)."
                )
            elif txt.startswith("Auditing five genuinely distinct machine-learning families"):
                txt = (
                    "Auditing five genuinely distinct machine-learning families (HGB, RF, ET, SVR, MLP) and two ensembles "
                    "(Ens-5, HGB+ET) across 18 evaluation metrics on both the canonical 4,320-run six-cultivar archive and "
                    "the companion primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive (from the "
                    "16,974-run companion study; Tema et al., in review) establishes five operational rules for regional "
                    "crop-model upscaling. First, contiguous 5-block spatial-block CV is essential to expose true mapping "
                    "error (canonical SVR R² = 0.698, RMSE = 680 kg ha⁻¹; primary 6-GCM HGB R² = 0.737, RMSE = 494 kg ha⁻¹, "
                    "Ens-5 ROC-AUC = 0.976), whereas random CV inflates R² to 0.95–0.98 via site leakage and adding 45 "
                    "non-APSIM proxies degrades generalization. Second, unseen climate-model generalization under 6-fold "
                    "LOGO-CV is remarkably strong (SVR R² = 0.950, RMSE = 216 kg ha⁻¹, ROC = 0.996; Ens-5 R² = 0.948 across "
                    "all six GCMs, 0.913–0.963), demonstrating that geographic soil/topographic extrapolation—not GCM "
                    "interpolation—is the primary emulator bottleneck. Third, transferring Paper 1's six key physical features "
                    "(CO₂, wet-day frequency, max 5-day rainfall, dry days, PAWC, active SON) improves boosted trees across "
                    "every split and boosts SVR on LOPO and LOGO-CV while enabling out-of-profile surrogates to reproduce "
                    "Paper 1's fixed maize decline (−13.6% vs. −13.3% LOPO / −14.1% LOGO), Midland sowing advantage (+18.1% "
                    "vs. +13.8%/+15.3%), and 2,400 m Highland sorghum divergence (+0.2% vs. −0.8% below vs. +29.8% vs. +19.8% "
                    "above 2,400 m). Fourth, direct modeling of 30-year annual shortfall frequency yields near-ideal "
                    "calibration without post-hoc tuning (HGB LOPO ECE = 0.007–0.008; Ens-5 ROC-AUC = 0.977–0.989). Fifth, "
                    "inside the 60-profile Area of Applicability (86.9% basin area; >93.9% MapSPAM 2020 V2R0 cropland), "
                    "SSP5-8.5 risk zoning at τ = 0.30 flags 84 ha (0.04%) of adapted hybrid maize at 2,500 kg ha⁻¹ (0–9,121 ha "
                    "across 2,000–3,000 kg ha⁻¹) versus 10,647 ha (11.8%) of unfertilised early sorghum (1,496–47,057 ha), "
                    "91% in Midland and Highland. Because Paper 1's cultivars are uncalibrated and 20-year SOM spin-up deepens "
                    "maize losses by 8.4–9.0 pp, all mapped outputs represent conditional scenario risk rather than forecasts."
                )
            elif txt.startswith("The complete 4,320-run APSIM NextGen summary archive"):
                txt = (
                    "The canonical 4,320-run six-cultivar archive, the companion primary 4,320-run individual-GCM "
                    "transient-CO₂ matched-30N feature/target archive, five-family LOPO/Block-CV/LOGO-CV predictions, "
                    "18-metric benchmark and feature-transfer ablation tables, and standalone Python reproduction scripts "
                    "are publicly archived at " + GITHUB + " alongside the 16,974-run companion study (Tema et al., in review; "
                    "unpublished manuscript texts withheld during peer review), with a persistent Zenodo DOI to be minted "
                    "upon publication."
                )
            new_items.append(("p", txt))
            # Right after Fig. 7 in Section 3, inject the dedicated Paper 1 v10 Primary 6-GCM Retraining & LOGO-CV subsection + Table 7!
        else:
            new_items.append((kind, val))

        if kind == "fig" and val[0] == "Fig5_Q1_APSIM_vs_Surrogate_Reconciliation_300dpi.png":
            new_items.append(("h3", "3.5b Retraining on Primary 6-GCM Transient-CO₂ Matched-30N Archive & Unseen-GCM (LOGO) Transfer"))
            new_items.append(("p", (
                "To verify that five-family emulation generalizes beyond the legacy ensemble-mean constant-350-ppm archive, "
                "all five ML families and both ensembles were retrained directly on the companion primary 4,320-run "
                "individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ benchmark (1,440 Hist 369 + 2,880 SSP2-4.5 575 / "
                "SSP5-8.5 936 runs; Maize 30 N and Sorghum 30 N; Fixed and Adapted) using 24 pure-APSIM predictors "
                "(2 design factors + 16 base climate/soil inputs + 6 physical features transferred from the 1,080 "
                "individual-GCM .met files and soil audit: CO₂_ppm, WetDay_Freq_pct, Max5Day_Rain_mm, DryDays_yr, PAWC_mm, "
                "and Active_SON_2m_kgha; Table 7; Fig. 7). Under 5-block geographic spatial-block CV, HGB leads continuous "
                "yield extrapolation (R² = 0.737, RMSE = 493.8 kg ha⁻¹, KGE = 0.808, ROC-AUC = 0.961), closely matched by "
                "Ens-5 (R² = 0.734, RMSE = 496.9 kg ha⁻¹, highest ROC-AUC = 0.976, PR-AUC = 0.769), RF (0.714), ET (0.693), "
                "SVR (0.632), and MLP (0.540, highest Block-CV F1 = 0.708 and lowest ECE = 0.019). Under 60-profile LOPO-CV, "
                "HGB (R² = 0.889, RMSE = 320.3 kg ha⁻¹, ECE = 0.007, ROC = 0.988) and Ens-5 (R² = 0.884, ROC = 0.989) lead. "
                "Crucially, holding out one entire CMIP6 climate model at a time (6-fold LOGO-CV; n = 720 runs per held-out "
                "GCM; Fig. 7b; Supplementary Table S9) yields remarkably high unseen-GCM fidelity—led by smooth kernel SVR "
                "(R² = 0.950, RMSE = 216.1 kg ha⁻¹, KGE = 0.970, Freq R² = 0.886, ROC = 0.996, PR = 0.952) and Ens-5 "
                "(R² = 0.948, RMSE = 219.9 kg ha⁻¹, spanning R² = 0.913 on EC-Earth3 to 0.952 on UKESM1-0-LL and 0.963 on "
                "ACCESS-CM2; ROC = 0.994–0.999 across all six GCMs). On unseen hold-out 6-GCM climate deltas (ΔY = Future − "
                "Hist 369, n = 576 pairs; Supplementary Table S10), Ens-5 achieves r = 0.883 (RMSE_ΔY = 289.2 kg ha⁻¹, "
                "94.1% substantive sign agreement, mean ΔY = −274.0 vs. −299.7 kg ha⁻¹ in APSIM) while SVR again preserves "
                "the highest OLS slope (0.724). Out-of-profile LOPO and LOGO Ens-5 surrogates accurately recover every "
                "companion primary headline signal (Fig. 7a; Supplementary Table S10): fixed maize basin loss under SSP2-4.5 "
                "(−8.5% APSIM vs. −7.7% LOPO / −8.2% LOGO) and SSP5-8.5 (−13.6% vs. −13.3% / −14.1%), Midland direct "
                "sowing-date advantage (+18.1% [+715 kg ha⁻¹] vs. +13.8% [+549] LOPO / +15.3% [+605] LOGO), Lowland "
                "matched-30N sorghum (−11.5% vs. −11.4% / −12.0%), and the 2,400 m Highland sorghum divergence (≤2,400 m: "
                "+0.2% vs. −0.8% / −0.1%; >2,400 m: +29.8% vs. +19.8% / +27.4%)."
            )))
            new_items.append(("tbl", (
                "<b>Table 7.</b> Five-family ML surrogate benchmark retrained directly on the companion primary 4,320-run "
                "individual-GCM transient-CO₂ (369 → 575/936 ppm) matched-30 kg N ha⁻¹ archive (24 pure-APSIM predictors "
                "including six transferred physical features) across 5-block contiguous spatial-block CV, 60-profile "
                "LOPO-CV, and 6-fold Leave-One-GCM-Out CV (LOGO-CV; unseen climate-model transferability). Per-GCM LOGO "
                "breakdowns, 576-pair ΔY checks, and feature-transfer ablations appear in Supplementary Tables S9–S11.",
                t7_new_hdr, t7_new_rows, t7_new_aln, False, [6, 12]
            )))
    MS_SECTIONS_V5.append((sec_title, new_items))

# =========================================================================
# 1. RENDER PAPER 2 v5 MANUSCRIPT (.DOCX, .PDF, AND OVERLEAF .TEX)
# =========================================================================
html_parts = [
    f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{v3mod.LATEX_CSS}</style></head><body>",
    "<div class='title-block'>",
    f"<h1>{MS_TITLE}</h1>",
    f"<p class='authors'>{MS_AUTHORS}</p>",
    "".join(f"<p class='affil'>{a}</p>" for a in MS_AFFILS),
    f"<p class='corresp'>{MS_CORRESP}</p>",
    "</div>",
    "<div class='abstract-box'><p class='abstract-title'>Abstract</p>",
    f"<p class='noindent'>{MS_ABSTRACT}</p></div>",
    "<p class='abstract-title'>Highlights</p><ul class='highlights'>",
    "".join(f"<li>{h}</li>" for h in MS_HIGHLIGHTS),
    "</ul>",
    "<p class='keywords'><b>Keywords:</b> surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; leave-one-GCM-out validation; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin</p>",
]

ms_doc = v3mod.setup_latex_docx()
v3mod.docx_title(ms_doc, MS_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
ms_doc.add_heading("Abstract", level=1)
v3mod.docx_p(ms_doc, MS_ABSTRACT)
ms_doc.add_heading("Highlights", level=2)
for h_i in MS_HIGHLIGHTS: v3mod.docx_bullet(ms_doc, None, h_i)
v3mod.docx_p(ms_doc, "surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; leave-one-GCM-out validation; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin", bold_prefix="Keywords: ")

for sec_title, items in MS_SECTIONS_V5:
    html_parts.append(f"<h2>{sec_title}</h2>")
    ms_doc.add_heading(sec_title, level=1)
    for kind, val in items:
        if kind == "h3":
            html_parts.append(f"<h3>{val}</h3>"); ms_doc.add_heading(val, level=2)
        elif kind == "p":
            html_parts.append(f"<p>{v3mod.fmt_math_html(val)}</p>"); v3mod.docx_p(ms_doc, val)
        elif kind == "eq":
            eq_html, eq_num, eq_plain = val
            html_parts.append(f"<div class='eq-row'><div class='eq-body'>{eq_html}</div><div class='eq-num'>{eq_num}</div></div>")
            v3mod.docx_p(ms_doc, eq_plain, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif kind == "ul":
            html_parts.append("<ul class='bullets'>" + "".join(f"<li><b>{bp}</b>{v3mod.fmt_math_html(tx)}</li>" for bp, tx in val) + "</ul>")
            for bp, tx in val: v3mod.docx_bullet(ms_doc, bp, tx)
        elif kind == "tbl":
            cap, hdr, rws, aln, ab, seps = val
            html_parts.append(v3mod.html_table(v3mod.fmt_math_html(cap), [v3mod.fmt_math_html(h) for h in hdr], rws, aln, allow_break=ab, sep_rows=seps))
            v3mod.docx_booktabs_table(ms_doc, cap.replace("<b>","").replace("</b>","").replace("&lt;","<").replace("&gt;",">"), hdr, rws, aln)
        elif kind == "fig":
            fn, cap, mw = val
            html_parts.append(v3mod.html_fig(fn, v3mod.fmt_math_html(cap), max_w=mw))
            w_in = 5.3 if mw == "76%" else (5.9 if mw == "91%" else 6.4)
            v3mod.docx_fig(ms_doc, fn, cap.replace("<b>","").replace("</b>","").replace("&lt;","<").replace("&gt;",">"), width_in=w_in)

html_parts.append("<h2>References</h2>"); ms_doc.add_heading("References", level=1)
for rf in REFS_V5:
    html_parts.append(f"<p class='ref-item'>{rf}</p>")
    p_r = v3mod.docx_p(ms_doc, rf)
    p_r.paragraph_format.left_indent = Inches(0.32); p_r.paragraph_format.first_line_indent = Inches(-0.32); p_r.paragraph_format.space_after = Pt(4)
    for run in p_r.runs: run.font.size = Pt(9.4)
html_parts.append("</body></html>")

ms_doc.save("Paper2_Manuscript_v5_Validated.docx")
v3mod.render_pdf_chrome("\n".join(html_parts), os.path.join(OUT_DIR, "_ms_p2_v5_render.html"), "Paper2_Manuscript_v5_Validated.pdf")

# Overleaf-ready .tex
tex_lines = [
    r"\documentclass[11pt,a4paper]{article}", r"\usepackage[utf8]{inputenc}", r"\usepackage[T1]{fontenc}",
    r"\usepackage{mathptmx}", r"\usepackage[margin=23mm]{geometry}", r"\usepackage{amsmath,amssymb}",
    r"\usepackage{graphicx}", r"\usepackage{booktabs}", r"\usepackage{microtype}",
    r"\usepackage[hidelinks]{hyperref}", r"\usepackage{setspace}", r"\onehalfspacing", r"\begin{document}",
    r"\begin{center}", r"{\Large\bfseries " + v3mod.tex_esc(MS_TITLE) + r"\par}\vspace{8pt}",
    r"Wallelgn Melese Tema$^{1,*}$, Eben Afrifa-Yamoah$^{2}$\par\vspace{5pt}",
    r"{\small $^1$ Pan African University Institute of Water and Energy Sciences (including Climate Change) (PAUWES), Abou Bekr Belka\"{i}d University of Tlemcen, B.P. 119, P\^{o}le Chetouane, 13000 Tlemcen, Algeria\par",
    r"$^2$ School of Science, Edith Cowan University, 270 Joondalup Drive, Joondalup, WA 6027, Australia\par",
    r"$^*$Corresponding author: \texttt{hanielcj1234@gmail.com}\par}\end{center}\vspace{6pt}",
    r"\begin{abstract}\noindent " + v3mod.tex_esc(MS_ABSTRACT) + r"\end{abstract}",
    r"\noindent\textbf{Keywords:} surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; leave-one-GCM-out validation; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo--Gibe Basin\par\vspace{6pt}",
]
for sec_title, items in MS_SECTIONS_V5:
    clean_sec = sec_title.split(" ", 1)[1] if sec_title[0].isdigit() else sec_title
    tex_lines.append(r"\section{" + v3mod.tex_esc(clean_sec) + r"}")
    for kind, val in items:
        if kind == "h3":
            sub_t = val.split(" ", 1)[1] if val[0].isdigit() else val
            tex_lines.append(r"\subsection{" + v3mod.tex_esc(sub_t) + r"}")
        elif kind == "p": tex_lines.append(v3mod.tex_esc(val) + "\n")
        elif kind == "eq": tex_lines.append(v3mod.TEX_EQS[val[1]])
        elif kind == "ul":
            tex_lines.append(r"\begin{itemize}")
            for bp, tx in val: tex_lines.append(r"\item \textbf{" + v3mod.tex_esc(bp) + r"} " + v3mod.tex_esc(tx))
            tex_lines.append(r"\end{itemize}")
        elif kind == "tbl":
            cap, hdr, rws, aln, _, _ = val
            col_spec = "".join("l" if a == "L" else "r" for a in aln)
            cap_clean = cap.replace("<b>","").replace("</b>","").replace("&lt;","<").replace("&gt;",">")
            tex_lines.append(r"\begin{table}[htbp]\centering\small\caption{" + v3mod.tex_esc(cap_clean) + r"}")
            tex_lines.append(r"\resizebox{\textwidth}{!}{\begin{tabular}{" + col_spec + r"}\toprule")
            tex_lines.append(" & ".join(r"\textbf{" + v3mod.tex_esc(h) + r"}" for h in hdr) + r" \\ \midrule")
            for rw in rws: tex_lines.append(" & ".join(v3mod.tex_esc(str(x)) for x in rw) + r" \\")
            tex_lines.append(r"\bottomrule\end{tabular}}\end{table}")
        elif kind == "fig":
            fn, cap, _ = val
            cap_clean = cap.replace("<b>","").replace("</b>","").replace("&lt;","<").replace("&gt;",">")
            tex_lines.append(r"\begin{figure}[htbp]\centering\includegraphics[width=0.95\textwidth]{Paper2_Revision_Outputs/Figures_300dpi/" + fn + r"}\caption{" + v3mod.tex_esc(cap_clean) + r"}\end{figure}")
tex_lines.append(r"\begin{thebibliography}{99}")
for idx_r, rf in enumerate(REFS_V5, 1): tex_lines.append(r"\bibitem{ref" + str(idx_r) + r"} " + v3mod.tex_esc(rf))
tex_lines.append(r"\end{thebibliography}\end{document}")
with open("Paper2_Manuscript_v5_Validated.tex", "w", encoding="utf-8") as f: f.write("\n".join(tex_lines))
print("Saved Paper2_Manuscript_v5_Validated.tex")

# =========================================================================
# 2. BUILD PAPER 2 v5 SUPPLEMENTARY MATERIAL (S1-S8 + NEW S9, S10, S11!)
# =========================================================================
s9_hdr = ["Held-Out GCM", "Model", "n", "Yield R²", "RMSE", "Bias", "Freq R²", "ECE", "ROC-AUC"]
s9_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
s9_rows = [[r.HeldOut_GCM, r.Model, int(r.n), f"{r.Yield_R2:.3f}", f"{r.Yield_RMSE:.1f}", f"{r.Yield_Bias:+.1f}", f"{r.Freq_R2:.3f}", f"{r.Freq_ECE:.3f}", f"{r.ROC_AUC:.3f}"] for _, r in p1_logo.iterrows()]

s10_hdr = ["Benchmark Stratum (Primary 6-GCM, 30 N, SSP CO₂)", "APSIM ROM (%)", "LOPO Ens-5 (%)", "LOGO Ens-5 (%)", "APSIM pShort (%)", "LOPO pShort (%)"]
s10_aln = ["L", "R", "R", "R", "R", "R"]
s10_rows = [[r.Benchmark_Stratum, f"{r.APSIM_Primary_ROM:+.1f}", f"{r.LOPO_Ens5_ROM:+.1f}", f"{r.LOGO_Ens5_ROM:+.1f}", f"{r.APSIM_pShort_pct:.1f}", f"{r.LOPO_Ens5_pShort_pct:.1f}"] for _, r in p1_rec.iterrows()]

s11_hdr = ["Archive", "Feature Set", "Model", "5-Block R²", "5-Block RMSE", "LOPO R²", "LOPO RMSE", "LOGO R²", "LOGO RMSE"]
s11_aln = ["L", "L", "L", "R", "R", "R", "R", "R", "R"]
s11_rows = [[r.Archive, str(r.Feature_Set).replace("Paper 1 v10", "Companion"), r.Model, f"{r.BlockCV_R2:.3f}", f"{r.BlockCV_RMSE:.1f}", f"{r.LOPO_R2:.3f}", f"{r.LOPO_RMSE:.1f}",
             "—" if pd.isna(r.LOGO_R2) else f"{r.LOGO_R2:.3f}", "—" if pd.isna(r.LOGO_RMSE) else f"{r.LOGO_RMSE:.1f}"] for _, r in p1_abl.iterrows()]

sup_html = [
    f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{v3mod.LATEX_CSS}</style></head><body>",
    "<div class='title-block'>", f"<h1>{SUP_TITLE}</h1>", f"<p class='authors'>{MS_AUTHORS}</p>",
    "".join(f"<p class='affil'>{a}</p>" for a in MS_AFFILS), f"<p class='corresp'>{MS_CORRESP}</p></div>",
    "<h2>S1 Predictor Specification and Pruning Summary</h2>",
    v3mod.html_table("<b>Table S1.</b> Predictor groups evaluated in the 3×4 ablation study and final pure-APSIM spatial mapping specification.", v3mod.s1_hdr, v3mod.s1_rows, v3mod.s1_aln, False),
    "<div class='page-break'></div><h2>S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections</h2>",
    v3mod.html_fig("FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "<b>Fig. S1.</b> Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns). Dashed contours mark the 60-profile Meyer–Pebesma Area-of-Applicability boundary (DI = 2.22).", max_w="100%", max_h="192mm"),
    "<div class='page-break'></div>",
    v3mod.html_fig("FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "<b>Fig. S2.</b> Full-basin annual yield-shortfall probability (30-year empirical fraction of years &lt; 2,500 kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns; Crameri lajolla). Solid navy contours mark the τ = 0.30 risk-zoning threshold; diagonal hatching and dashed outlines mark outside-AOA extrapolation (DI &gt; 2.22).", max_w="100%", max_h="206mm"),
    "<div class='page-break'></div>",
    v3mod.html_fig("FigS3_P2_SpatialLocalXAI_250m_300dpi.png", "<b>Fig. S3.</b> Spatially varying 250 m local XAI attributions (marginal shortfall-probability shifts Δp under SSP5-8.5 adapted sorghum, early cultivar) across the four primary biophysical drivers: (a) elevation (ϕ_Elev), (b) growing-season minimum temperature (ϕ_Tmin), (c) March–May onset rainfall (ϕ_Rain), and (d) root-zone soil bulk density (ϕ_BD) on a shared zero-centered Crameri vik scale (dashed contour = 0), plus (e) categorical dominant local driver (argmax |ϕ_j|). Diagonal hatching marks pixels outside the 60-profile AOA (DI &gt; 2.22).", max_w="100%", max_h="195mm"),
    "<div class='page-break'></div><h2>S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics</h2>",
    v3mod.html_table("<b>Table S2.</b> Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (72 runs per profile; N = 4,320).", v3mod.s2_hdr, v3mod.s2_rows, v3mod.s2_aln, True),
    "<h2>S4 Unpooled vs. Pooled Reconciliation &amp; Lowland Elevation Split</h2>",
    v3mod.html_table("<b>Table S3.</b> Unpooled single-cultivar (n = 20 profiles/zone) vs. pooled three-cultivar (n = 60 runs/zone) APSIM and LOPO surrogate reconciliation.", v3mod.s3_hdr, v3mod.s3_rows, v3mod.s3_aln, False),
    v3mod.html_table("<b>Table S4.</b> APSIM NextGen simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles (&lt;1,200 m) ordered by elevation.", v3mod.s4_hdr, v3mod.s4_rows, v3mod.s4_aln, True),
    "<h2>S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary &amp; Covariate-Shift / Paired Bootstrap / Per-GCM Audit</h2>",
    v3mod.html_table("<b>Table S5.</b> MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars (Inside AOA vs. All Pixels).", v3mod.s5_hdr, v3mod.s5_rows, v3mod.s5_aln, True),
    v3mod.html_table("<b>Table S6.</b> Point-to-raster predictor reconstruction accuracy, two-sample KS covariate-shift audit, five-family paired profile-cluster bootstrap 95% CIs (Block-CV &amp; LOPO), and 4,320-run individual-GCM vs. Ens-6 shortfall check.", v4mod.s6_hdr, v4mod.s6_rows, v4mod.s6_aln, True),
    "<h2>S6 Complete Five-Family Multi-Metric Benchmark Across All Four Validation Schemes &amp; Hold-Out Site-Draw Audit</h2>",
    v3mod.html_table("<b>Table S7.</b> Complete 16-metric comparison of five distinct ML model families (HGB, RF, ET, SVR, MLP) and two ensembles (Ens-5, HGB+ET) across 5-Block Spatial-Block CV, 60-Profile LOPO-CV, 12-Profile Unseen Hold-Out, and Random 8-fold CV (leaky benchmark).", v4mod.s7_hdr, v4mod.s7_rows, v4mod.s7_aln, True, v4mod.s7_seps),
    v3mod.html_table("<b>Table S8.</b> Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out (70-var auxiliary vs. 20-var pure-APSIM), and 60-profile LOPO-CV performance with and without arid rift-floor profile P103.", v3mod.t6b_hdr, v3mod.t6b_rows, v3mod.t6b_aln, False, [3]),
    "<div class='page-break'></div><h2>S7 Primary 6-GCM Transient-CO₂ Matched-30N Transfer, Per-GCM LOGO-CV &amp; Feature-Transfer Ablation</h2>",
    v3mod.html_table("<b>Table S9.</b> Per-GCM Leave-One-GCM-Out (LOGO-CV) unseen climate-model generalization across all six held-out CMIP6 models (n = 720 runs per GCM; HGB, SVR, and Ens-5 on the companion primary 4,320-run transient-CO₂ matched-30N archive).", s9_hdr, s9_rows, s9_aln, True, [3,6,9,12,15]),
    v3mod.html_table("<b>Table S10.</b> Direct reconciliation of the companion primary 6-GCM transient-CO₂ matched-30N headline climate-change responses and annual shortfall frequencies against out-of-profile LOPO Ens-5 and unseen-GCM LOGO Ens-5 surrogates.", s10_hdr, s10_rows, s10_aln, False),
    v3mod.html_table("<b>Table S11.</b> Physical feature-transfer ablation quantifying the effect of transferring six process predictors (CO₂, wet-day frequency, max 5-day rain, dry days, PAWC, active soil organic N) on HGB and SVR across primary 6-GCM and canonical 6-cultivar archives.", s11_hdr, s11_rows, s11_aln, False, [4]),
    "</body></html>",
]
v3mod.render_pdf_chrome("\n".join(sup_html), os.path.join(OUT_DIR, "_sup_p2_v5_render.html"), "Paper2_Supplementary_v5_Validated.pdf")

sup_doc = v3mod.setup_latex_docx()
v3mod.docx_title(sup_doc, SUP_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
sup_doc.add_heading("S1 Predictor Specification and Pruning Summary", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S1. Predictor groups evaluated in the 3×4 ablation study and final pure-APSIM spatial mapping specification.", v3mod.s1_hdr, v3mod.s1_rows, v3mod.s1_aln)
sup_doc.add_heading("S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections", level=1)
v3mod.docx_fig(sup_doc, "FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "Fig. S1. Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars and four scenarios.", width_in=5.8)
v3mod.docx_fig(sup_doc, "FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "Fig. S2. Full-basin annual yield-shortfall probability (fraction of years < 2,500 kg ha⁻¹) under adapted management (Crameri lajolla; hatched = outside AOA).", width_in=5.8)
v3mod.docx_fig(sup_doc, "FigS3_P2_SpatialLocalXAI_250m_300dpi.png", "Fig. S3. Spatially varying 250 m local XAI attributions (ϕ_Elev, ϕ_Tmin, ϕ_Rain, ϕ_BD on zero-centered Crameri vik) and dominant local risk driver (Sorghum early, SSP5-8.5 adapted).", width_in=6.3)
sup_doc.add_heading("S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S2. Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (N = 4,320).", v3mod.s2_hdr, v3mod.s2_rows, v3mod.s2_aln)
sup_doc.add_heading("S4 Unpooled vs. Pooled Reconciliation and Lowland Elevation Split", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S3. Unpooled single-cultivar vs. pooled three-cultivar reconciliation.", v3mod.s3_hdr, v3mod.s3_rows, v3mod.s3_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S4. APSIM simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles ordered by elevation.", v3mod.s4_hdr, v3mod.s4_rows, v3mod.s4_aln)
sup_doc.add_heading("S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary, Paired Bootstrap CIs & Per-GCM Audit", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S5. MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars.", v3mod.s5_hdr, v3mod.s5_rows, v3mod.s5_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S6. Predictor reconstruction, KS covariate-shift audit, five-family paired bootstrap CIs, and per-GCM shortfall check.", v4mod.s6_hdr, v4mod.s6_rows, v4mod.s6_aln)
sup_doc.add_heading("S6 Complete Five-Family Multi-Metric Benchmark Across All Four Validation Schemes", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S7. Complete 16-metric comparison of HGB, RF, ET, SVR, MLP, Ens-5, and HGB+ET across all four validation schemes (N = 4,320).", v4mod.s7_hdr, v4mod.s7_rows, v4mod.s7_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S8. Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out, and 60-profile LOPO-CV performance with and without P103.", v3mod.t6b_hdr, v3mod.t6b_rows, v3mod.t6b_aln)
sup_doc.add_heading("S7 Primary 6-GCM Transient-CO₂ Matched-30N Transfer, LOGO-CV & Feature-Transfer Ablation", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S9. Per-GCM Leave-One-GCM-Out (LOGO-CV) generalization across all six held-out CMIP6 models (companion primary archive).", s9_hdr, s9_rows, s9_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S10. Direct reconciliation of companion primary 6-GCM transient-CO₂ matched-30N responses against LOPO and LOGO Ens-5 surrogates.", s10_hdr, s10_rows, s10_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S11. Physical feature-transfer ablation on primary 6-GCM and canonical 6-cultivar archives.", s11_hdr, s11_rows, s11_aln)
sup_doc.save("Paper2_Supplementary_v5_Validated.docx")

# 3. Build Paper2_Eben_RunConfirmation_Package_v5.zip
zip_path = "Paper2_Eben_RunConfirmation_Package_v5.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for fn in [
        "Paper2_Manuscript_v5_Validated.pdf", "Paper2_Manuscript_v5_Validated.docx", "Paper2_Manuscript_v5_Validated.tex",
        "Paper2_Supplementary_v5_Validated.pdf", "Paper2_Supplementary_v5_Validated.docx",
        "run_5models_q1_benchmark_p2_v4.py", "run_p2_v5_paper1_transfer_benchmark.py",
        "generate_paper2_v5_q1_figures.py", "build_paper2_v5_final.py",
    ]:
        if os.path.exists(fn): zf.write(fn, fn)
    for sub_d, arc_d in [(V5_DIR, "Data_CSVs_v5_Paper1Transfer"), (V4_DIR, "Data_CSVs_v4_5Models"), (V3_P2, "Data_CSVs_v3_ReReview")]:
        for fn in sorted(os.listdir(sub_d)):
            if fn.endswith(".csv"): zf.write(os.path.join(sub_d, fn), os.path.join(arc_d, fn))
    for fn in sorted(os.listdir(FIG_DIR)):
        if fn.endswith(".png") and ("5Model" in fn or "P2_" in fn or "ExplainableAI" in fn or "PartialDependence" in fn or "Reconciliation" in fn):
            zf.write(os.path.join(FIG_DIR, fn), os.path.join("Figures_300dpi", fn))
print(f"BUILT {zip_path} ({os.path.getsize(zip_path)/(1024*1024):.1f} MB) — PAPER 2 v5 COMPLETE!")
