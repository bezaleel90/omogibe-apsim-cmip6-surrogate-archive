# -*- coding: utf-8 -*-
"""
Build Final Submission-Ready Companion Paper 2 Version 4:
  - Paper2_Manuscript_v4_Validated.{docx, pdf, tex}
  - Paper2_Supplementary_v4_Validated.{docx, pdf}
  - Paper2_Eben_RunConfirmation_Package_v4.zip

Upgrades from v3 (4 ML families) to 5 genuinely distinct ML model families (HGB, RF, ET, SVR, MLP)
plus 2 ensembles (Ens-5, HGB+ET), synchronized with Paper 1 v8 (16,074 unique runs) and embedding
https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive.
"""
import os, subprocess, zipfile
import pandas as pd
import numpy as np
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import qn, nsdecls

# Reuse clean rendering helpers and CSS directly from build_paper2_v3_final (import-free read of constants/helpers)
import build_paper2_v3_final as v3mod

OUT_DIR = r"Paper2_Revision_Outputs"
V4_DIR  = os.path.join(OUT_DIR, "v4_5Models")
V3_P2   = os.path.join(OUT_DIR, "v3_ReReview")
FIG_DIR = os.path.abspath(os.path.join(OUT_DIR, "Figures_300dpi"))
GITHUB  = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"

# Load v4 5-Model Canonical CSVs
b5     = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_MultiMetric_Benchmark_4320.csv"))
ci5    = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_ClusterBootstrap95CI.csv"))
pdiff5 = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_PairedDiff_Bootstrap95CI.csv"))
chg5   = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_HoldOut_ChangeSignal_4320.csv"))

# Load shared verified CSVs from Paper2_Revision_Outputs
q1_sub   = pd.read_csv(os.path.join(OUT_DIR, "Q1_Subgroup_Performance_4320_LOPO.csv"))
q1_ha    = pd.read_csv(os.path.join(OUT_DIR, "Q1_RasterConsistent_Threshold_Hectares.csv"))
q1_ks    = pd.read_csv(os.path.join(OUT_DIR, "Q1_CovariateShift_and_Reconstruction.csv"))
v3_t1    = pd.read_csv(os.path.join(V3_P2, "P2_T1_Table7_7Step_Decomposition_v3.csv"))
v3_t2    = pd.read_csv(os.path.join(V3_P2, "P2_T2_PerGCM_AnnualShortfall_and_SDCV_v3.csv"))
v3_t2b   = pd.read_csv(os.path.join(V3_P2, "P2_T2b_Surrogate_on_SingleGCM_Audit_v3.csv"))
a2_prof  = pd.read_csv(os.path.join(OUT_DIR, "Analysis2_Lowland_20Profiles_Sorghum_early.csv")).sort_values("elevation_m")
a4_p60   = pd.read_csv(os.path.join(OUT_DIR, "Analysis4_PerProfile_60Site_LOPO_Summary.csv"))
a5_abl   = pd.read_csv(os.path.join(OUT_DIR, "Analysis5_Ablation_Matrix_V5_and_4320.csv"))
imp_df   = pd.read_csv(os.path.join(OUT_DIR, "WithinCrop_APSIMOnly_GroupedPermutationImportance.csv"))
t7_df    = pd.read_csv(os.path.join(OUT_DIR, "Table7_Fixed_Unpooled_and_Pooled_4320.csv"))
t8_df    = pd.read_csv(os.path.join(OUT_DIR, "Cultivar_Basin_Summary_4320_AOA_FixedTable8.csv"))
t9_df    = pd.read_csv(os.path.join(OUT_DIR, "MapSPAM2020_Zonal_Summary_4320_AOA_AllCultivars.csv"))

short_m5 = {
    "Histogram Gradient Boosting (HGB)": "HGB (Boosted Trees)",
    "Random Forest (RF)": "RF (Bagged Trees)",
    "Extremely Randomized Trees (ET)": "ET (Extra-Trees)",
    "RBF-Kernel Support Vector Regression (SVR)": "SVR (RBF Kernel)",
    "Multi-Layer Perceptron Neural Net (MLP)": "MLP (Neural Net)",
    "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)": "Ens-5 (5-Family Ens.)",
    "Tree-Boosted Ensemble (HGB+ET)": "HGB+ET (Tree Ens.)",
}

# Table 1 (aligned with Paper 1 v8 16,074-run ledger)
t1_hdr = v3mod.t1_hdr; t1_aln = v3mod.t1_aln
t1_rows = [list(r) for r in v3mod.t1_rows]
t1_rows[5][2] = (
    "Balanced primary factorial (60 × 6 × 3 × 4 = 4,320 thirty-year daily runs; 2,160 maize, 2,160 sorghum; "
    "129,600 annual harvests; zero missing runs), shared with the 16,074-run companion sensitivity archive "
    "(Tema et al., in review) and audited here alongside its 4,320 full 30-year individual-GCM runs."
)

# Table 2 (UPGRADED TO 5 ML MODEL FAMILIES + 2 ENSEMBLES across 5-Block CV [with 95% CIs], LOPO-CV [with 95% CIs], and Hold-Out!)
t2_hdr = ["Model Family & Split", "R² [95% CI]", "RMSE", "MAE", "Bias", "d", "KGE", "Freq R²", "ECE", "ROC", "PR", "F1", "MCC"]
t2_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t2_rows = []
ci_blk  = ci5[ci5.Validation == "5-Block Spatial-Block CV"].set_index("Model")
ci_lopo = ci5[ci5.Validation == "60-Profile LOPO-CV"].set_index("Model")

for sp_full, sp_tag, ci_tbl in [
    ("5-Block Spatial-Block CV",   "5-Block CV", ci_blk),
    ("60-Profile LOPO-CV",         "LOPO",       ci_lopo),
    ("12-Profile Unseen Hold-Out", "Hold-Out",   None),
]:
    for m_full, m_lbl in short_m5.items():
        r = b5[(b5.Model == m_full) & (b5.Validation == sp_full)].iloc[0]
        r2_s = f"{r.Yield_R2:.3f} {ci_tbl.loc[m_full, 'R2_CI95']}" if ci_tbl is not None else f"{r.Yield_R2:.3f}"
        t2_rows.append([
            f"{m_lbl} [{sp_tag}]", r2_s,
            f"{r.Yield_RMSE:.0f}", f"{r.Yield_MAE:.0f}", f"{r.Yield_Bias:+.0f}",
            f"{r.Willmott_d:.3f}", f"{r.KGE:.3f}", f"{r.Freq_R2:.3f}", f"{r.Freq_ECE:.3f}",
            f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}", f"{r.F1:.3f}", f"{r.MCC:.3f}",
        ])

# Table 5 (UPGRADED TO 5 ML FAMILIES + 2 ENSEMBLES Hold-Out Change Signal)
t5_hdr = v3mod.t5_hdr; t5_aln = v3mod.t5_aln
t5_rows = [[
    short_m5.get(r.Model, r.Model), int(r.n_pairs), f"{r.Mean_dY_APSIM:+.1f}", f"{r.Mean_dY_Surr:+.1f}",
    f"{r.OLS_Slope:.3f}", f"{r.Pearson_r:.3f}", f"{r.Corr_R2:.3f}", f"{r.RMSE_dY:.1f}",
    f"{r.Sign_Agree_pct:.1f}%", f"{r.Sign_Agree_ge100_pct:.1f}%",
] for _, r in chg5.iterrows()]

# Updated References (add Smola & Scholkopf 2004 for SVR + exact Paper 1 v8 title!)
REFS_V4 = []
for rf in v3mod.REFS_FULL:
    if rf.startswith("Tema, W. M., Guadie"):
        REFS_V4.append(
            "Tema, W. M., Guadie, A., Zerga, A., & Boucika, H. (in review). Climate-change impacts and adaptation "
            "of maize and sorghum across agro-ecological zones of the Omo-Gibe Basin, Ethiopia: an elevation-stratified "
            "APSIM NextGen sensitivity assessment."
        )
    else:
        REFS_V4.append(rf)
        if rf.startswith("Shahhosseini, M."):
            REFS_V4.append(
                "Smola, A. J., & Schölkopf, B. (2004). A tutorial on support vector regression. Statistics and Computing, "
                "14(3), 199–222. https://doi.org/10.1023/B:STCO.0000035301.49549.88"
            )

MS_TITLE   = v3mod.MS_TITLE
MS_AUTHORS = v3mod.MS_AUTHORS
MS_AFFILS  = v3mod.MS_AFFILS
MS_CORRESP = v3mod.MS_CORRESP

MS_ABSTRACT = (
    "We benchmark five genuinely distinct machine-learning families—Histogram Gradient Boosting (HGB), Random Forest (RF), "
    "Extremely Randomized Trees (ET), RBF-Kernel Support Vector Regression (SVR), and a regularized Multi-Layer Perceptron "
    "(MLP)—plus two ensembles (Ens-5, HGB+ET) across 18 metrics on a shared 4,320-run (129,600 site-year) APSIM NextGen "
    "archive across 60 Omo–Gibe Basin profiles, audited against 4,320 full 30-year individual-GCM runs (Tema et al., in review). "
    "Models directly predict 30-year mean dry grain yield and empirical annual shortfall probability (fraction of years "
    "<2,500 kg ha⁻¹) without post-hoc calibration. Under our primary spatial-extrapolation benchmark—5-block contiguous "
    "spatial-block CV—kernel SVR achieves the highest spatial-extrapolation yield R² (0.698, RMSE = 680 kg ha⁻¹, KGE = 0.772, "
    "ROC-AUC = 0.902), followed by Ens-5 (R² = 0.665, RMSE = 717 kg ha⁻¹, ROC-AUC = 0.898, strictly outperforming HGB's 0.866), "
    "HGB (0.644; nested-tuned 0.638), ET (0.619), RF (0.572), and MLP (0.485). On hold-out climate deltas (ΔY, n = 648 pairs), "
    "SVR preserves 95% of APSIM's mean warm-tail amplitude (OLS slope = 0.804, 96.4% sign agreement for |ΔY| ≥ 100 kg ha⁻¹) "
    "while Ens-5 attains the highest correlation (r = 0.942, RMSE_ΔY = 331 kg ha⁻¹). Under 60-profile leave-one-profile-out CV "
    "(LOPO-CV), Ens-5 (R² = 0.911, RMSE = 370 kg ha⁻¹, ROC-AUC = 0.977, F1 = 0.785) and HGB (R² = 0.910, RMSE = 371 kg ha⁻¹, "
    "ECE = 0.008) lead, whereas random CV inflates R² to 0.95–0.98 via site leakage and adding 45 non-APSIM covariates degrades "
    "transferability (LOPO R² 0.910 → 0.882). Inside a 60-profile Area of Applicability (86.9% basin area; >93.9% MapSPAM 2020 "
    "V2R0 cropland), SSP5-8.5 risk zoning at τ = 0.30 flags 84 ha (0.04%) of adapted hybrid maize at 2,500 kg ha⁻¹ (0–9,121 ha "
    "across 2,000–3,000 kg ha⁻¹) versus 10,647 ha (11.8%) of unfertilised early sorghum (1,496–47,057 ha; 5,303 ha at nested-CV "
    "τ = 0.44), 91% in Midland and Highland. Inheriting Paper 1's uncalibrated cultivars, ensemble-mean forcing, and constant "
    "~350 ppm CO₂, mapped outputs represent conditional scenario risk rather than forecasts."
)

MS_HIGHLIGHTS = [
    "Five ML families (HGB, RF, ET, SVR, MLP) and two ensembles are audited across 18 metrics on 4,320 APSIM runs and 4,320 single-GCM runs.",
    "Under 5-block spatial-block CV, kernel SVR leads yield extrapolation (R² = 0.698, RMSE = 680 kg ha⁻¹) and Ens-5 lifts ROC-AUC to 0.898.",
    "On unseen climate deltas (ΔY), SVR retains 95% of APSIM's mean loss amplitude (slope = 0.804) while Ens-5 achieves r = 0.942.",
    "Under 60-profile LOPO-CV, Ens-5 (R² = 0.911, ROC = 0.977) and HGB (R² = 0.910, ECE = 0.008) lead; 45 proxy covariates degrade skill.",
    "Inside the 60-profile AOA (>93.9% cropland), SSP5-8.5 flags 84 ha maize vs. 10,647 ha early sorghum at 2,500 kg ha⁻¹ / τ = 0.30.",
]

# Build MS_SECTIONS from v3mod.MS_SECTIONS with targeted 5-family upgrades & zero stale 4-model references
MS_SECTIONS_V4 = []
for sec_title, items in v3mod.MS_SECTIONS:
    new_items = []
    for kind, val in items:
        if kind == "h3":
            v = val.replace("Four distinct machine-learning", "Five distinct machine-learning") \
                   .replace("four ML algorithms", "five ML algorithms")
            new_items.append((kind, v))
        elif kind == "tbl":
            cap, hdr, rws, aln, ab, seps = val
            if cap.startswith("<b>Table 1.</b>"):
                new_items.append(("tbl", (cap, t1_hdr, t1_rows, t1_aln, ab, seps)))
            elif cap.startswith("<b>Table 2.</b>"):
                cap2 = (
                    "<b>Table 2.</b> Multi-family, multi-metric benchmark of five distinct ML model families (HGB, RF, ET, SVR, MLP) "
                    "and two ensembles (Ens-5, HGB+ET) trained strictly on the 20 pure-APSIM inputs, ordered by 5-block contiguous "
                    "geographic spatial-block CV (primary mapping benchmark, N = 4,320; 2,000-resample profile-cluster bootstrap 95% CIs), "
                    "60-profile LOPO-CV (N = 4,320), and 12-profile unseen hold-out validation (n = 864). Yield RMSE, MAE, and Bias "
                    "(APSIM − predicted) are in kg ha⁻¹; F1 and MCC are evaluated at τ = 0.30. Complete 18-metric results including "
                    "leaky random 8-fold CV appear in Supplementary Table S7."
                )
                new_items.append(("tbl", (cap2, t2_hdr, t2_rows, t2_aln, False, [7, 14])))
            elif cap.startswith("<b>Table 5.</b>"):
                cap5 = (
                    "<b>Table 5.</b> Five-family hold-out climate-change signal validation (ΔY = Y_future − Y_baseline for identical "
                    "profile, cultivar, and management; n = 648 unseen pairs across 12 hold-out profiles on the complete 4,320-run "
                    "archive). Mean ΔY and RMSE_ΔY are in kg ha⁻¹."
                )
                new_items.append(("tbl", (cap5, t5_hdr, t5_rows, t5_aln, False, [5])))
            else:
                new_items.append((kind, val))
        elif kind == "fig":
            fn, cap, mw = val
            if fn == "Fig2_Q1_4Model_Benchmark_and_Errors_300dpi.png":
                new_items.append(("fig", (
                    "Fig2_Q1_5Model_Benchmark_and_Errors_300dpi.png",
                    "<b>Fig. 2.</b> Five-family ML surrogate benchmark under 60-profile LOPO-CV (N = 4,320 pure-APSIM runs): "
                    "(a) multi-metric comparison of yield R², Kling–Gupta Efficiency (KGE), ROC-AUC, and PR-AUC across HGB, RF, "
                    "ET, SVR, MLP, and the 5-model ensemble (Ens-5); (b) yield RMSE and MAE bars overlaid with annual shortfall "
                    "Expected Calibration Error (ECE, right axis); and (c) out-of-profile HGB yield residuals (APSIM minus surrogate) "
                    "stratified by elevation zone.", mw)))
            elif fn == "Fig_Q1_MultiModel_ROC_PR_F1_Calibration_300dpi.png":
                new_items.append(("fig", (
                    "Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi.png",
                    "<b>Fig. 3.</b> Five-family classification, threshold sensitivity, and calibration diagnostics across HGB, RF, ET, "
                    "SVR, MLP, and Ens-5 on the 4,320-run archive: (a) ROC curves (60-profile LOPO and 12-profile hold-out AUCs); "
                    "(b) Precision–Recall curves marking the single operating threshold τ = 0.30; (c) Precision, Recall, F1, and MCC "
                    "across operating thresholds τ ∈ [0.05, 0.85]; and (d) out-of-profile reliability curves on the direct 30-year "
                    "annual shortfall frequency target without post-hoc calibration (ECE = 0.008–0.023).", mw)))
            elif fn == "Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_300dpi.png":
                new_items.append(("fig", (
                    "Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi.png",
                    "<b>Fig. 4.</b> Systematic spatial hold-out diagnostics across the Omo–Gibe Basin: (a) spatial distribution of "
                    "60-profile LOPO yield RMSE across the 48 CV profiles (circles) and 12 unseen hold-out profiles (red-bordered "
                    "diamonds), showing attenuation of spatial autocorrelation (raw APSIM Moran's I = +0.61, p = 0.001 → HGB LOPO "
                    "residual I = −0.05, p = 0.553; flat variogram 44,271–49,966); and (b) four-scheme spatial validation hierarchy "
                    "contrasting leaky random 8-fold CV, 60-profile LOPO-CV, 12-profile unseen hold-out, and 5-block contiguous "
                    "geographic spatial-block CV across all five ML families and Ens-5.", mw)))
            else:
                new_items.append((kind, val))
        elif kind == "ul" and any(bp.startswith("Histogram Gradient Boosting") for bp, _ in val):
            ul5 = [
                ("Histogram Gradient Boosting (HGB): ", val[0][1]),
                ("Random Forest (RF): ", val[1][1]),
                ("Extremely Randomized Trees (ET): ", val[2][1]),
                ("RBF-Kernel Support Vector Regression (SVR): ",
                 "Margin-regularized kernel regression with radial basis functions (Smola and Schölkopf, 2004; z-score standardized "
                 "predictors, C = 10.0 and ε = 0.10 t ha⁻¹ for yield; C = 2.0 and ε = 0.02 for shortfall probability; automatic "
                 "scaled kernel width γ). Smooth global kernel interpolation tests whether margin regularization improves broad "
                 "sub-basin spatial extrapolation and warm-tail ΔY preservation over piecewise-constant trees."),
                ("Multi-Layer Perceptron Neural Network (MLP): ", val[3][1]),
                ("Multi-Family Ensembles (Ens-5 and HGB+ET): ",
                 "An equal-weight five-family average combining boosting, bagging, extra-trees, kernel SVR, and neural predictions "
                 "(Ens-5 = [HGB + RF + ET + SVR + MLP]/5) and a two-family tree ensemble (HGB+ET = [HGB + ET]/2) to test whether "
                 "cross-family variance cancellation improves out-of-profile skill, spatial-block discrimination, and ΔY correlation."),
            ]
            new_items.append(("ul", ul5))
        elif kind == "p":
            txt = val
            # Targeted exact replacements for Section 1, 2.4, 3.1, 3.2, 3.4, 4.1, 4.2, 4.6, 5, and Data availability
            if txt.startswith("Shared-archive disclosure and distinct scientific contribution:"):
                txt = txt.replace("four algorithmic families", "five genuinely distinct algorithmic families (HGB, RF, ET, SVR, MLP)") \
                         .replace("4,320-run full 30-year individual-GCM archive produced in Tema et al. (in review)",
                                  "4,320-run constant-350-ppm individual-GCM archive from the 16,074-run companion sensitivity study (Tema et al., in review)")
            elif txt.startswith("To resolve these methodological and regional gaps simultaneously"):
                txt = txt.replace("four distinct machine-learning families (HGB, RF, ET, MLP)",
                                  "five genuinely distinct machine-learning families (HGB, RF, ET, SVR, MLP)") \
                         .replace("four model families", "five model families")
            elif txt.startswith("To systematicly evaluate whether algorithmic structure"):
                txt = txt.replace("To systematicly evaluate", "To systematically evaluate") \
                         .replace("four genuinely distinct", "five genuinely distinct")
            elif txt.startswith("Table 2 and Fig. 2 compare all four distinct"):
                txt = (
                    "Table 2 and Fig. 2 compare all five genuinely distinct machine-learning families (HGB, RF, ET, SVR, MLP) and "
                    "both multi-family ensembles (Ens-5 and HGB+ET) on identical 20-variable pure-APSIM inputs, leading with our "
                    "primary spatial-extrapolation benchmark—5-block contiguous geographic spatial-block CV (N = 4,320)—followed by "
                    "60-profile LOPO-CV (N = 4,320) and the 12-profile unseen hold-out split (n = 864; complete 18-metric results "
                    "including leaky random 8-fold CV appear in Supplementary Table S7). Under 5-block contiguous spatial-block CV, "
                    "withholding entire sub-basins forces environmental extrapolation and reveals a striking advantage for smooth "
                    "margin-regularized kernel regression: RBF-kernel SVR achieves the highest spatial-extrapolation yield accuracy "
                    "(R² = 0.698 [0.618, 0.788], RMSE = 680 kg ha⁻¹, Willmott d = 0.905, KGE = 0.772, ROC-AUC = 0.902), followed by "
                    "Ens-5 (R² = 0.665 [0.578, 0.756], RMSE = 717 kg ha⁻¹, ROC-AUC = 0.898, PR-AUC = 0.709, F1 = 0.636, MCC = 0.573), "
                    "HGB (R² = 0.644 [0.567, 0.709], RMSE = 739 kg ha⁻¹; nested 5-fold profile-grouped tuning yields R² = 0.638, "
                    "RMSE = 745 kg ha⁻¹), HGB+ET (0.638), ET (0.619, lowest Block-CV ECE = 0.027), RF (0.572, RMSE = 811 kg ha⁻¹), "
                    "and MLP (0.485, RMSE = 889 kg ha⁻¹, highest Block-CV PR-AUC = 0.720, F1 = 0.654, MCC = 0.596). Paired "
                    "2,000-resample profile-cluster bootstrap 95% CIs on 5-block CV differences (Supplementary Table S6) show that "
                    "SVR strictly outperforms MLP on yield R² (+0.214 [+0.064, +0.400]), HGB strictly outperforms RF (+0.073 "
                    "[+0.052, +0.093]), and Ens-5 strictly outperforms HGB on spatial-block ROC-AUC (+0.032 [+0.015, +0.055]), "
                    "while yield-R² intervals among SVR, Ens-5, HGB, and ET overlap zero (HGB − SVR = −0.054 [−0.156, +0.017]; "
                    "Ens-5 − HGB = +0.020 [−0.033, +0.088])."
                )
            elif txt.startswith("For within-basin site transferability under 60-profile LOPO-CV"):
                txt = (
                    "For within-basin site transferability under 60-profile LOPO-CV, all five families achieve high accuracy "
                    "(yield R² = 0.866–0.910; Willmott d = 0.962–0.976; ROC-AUC = 0.965–0.974), while combining all five "
                    "architectures in Ens-5 achieves the best overall LOPO yield and classification performance (R² = 0.911 "
                    "[0.866, 0.939], RMSE = 370 kg ha⁻¹, MAE = 255 kg ha⁻¹, Freq R² = 0.797, ROC-AUC = 0.977 [0.958, 0.989], "
                    "PR-AUC = 0.888, F1 = 0.785, MCC = 0.754). Among single models under LOPO-CV, HGB leads continuous yield "
                    "(R² = 0.910 [0.858, 0.941], RMSE = 371 kg ha⁻¹, bias +7 kg ha⁻¹, Willmott d = 0.976, lowest ECE = 0.008), "
                    "strictly outperforming RF (paired ΔR² = +0.045 [+0.021, +0.073]), ET (+0.029 [+0.001, +0.055]), and MLP "
                    "(+0.039 [+0.006, +0.070]) while remaining comparable to SVR (+0.035 [−0.008, +0.072]) and Ens-5 (Ens-5 − HGB "
                    "= +0.001 [−0.017, +0.022]; Fig. 2a–b). Out-of-profile HGB residuals remain centered near zero across all zones "
                    "(Lowland bias +17, SD 372; Midland +17, SD 294; Highland −13, SD 433 kg ha⁻¹; Fig. 2c)."
                )
            elif txt.startswith("On probabilistic shortfall discrimination under LOPO-CV"):
                txt = (
                    "On probabilistic shortfall discrimination under LOPO-CV, pairwise ROC-AUC differences among the five individual "
                    "families all overlap zero, whereas combining all five families in Ens-5 produces strictly positive ROC-AUC gains "
                    "over both HGB (Ens-5 − HGB = +0.007 [+0.001, +0.015]) and SVR (Ens-5 − SVR = +0.012 [+0.002, +0.027], plus "
                    "ΔR² = +0.036 [+0.009, +0.062]). Because HGB achieves the lowest out-of-profile annual shortfall ECE (0.008 "
                    "[0.007, 0.021] vs. 0.013–0.023), near-identical LOPO yield accuracy to Ens-5 (371 vs. 370 kg ha⁻¹), and native "
                    "single-model TreeSHAP/marginal XAI interpretability, HGB is retained for the continuous 250 m spatial maps while "
                    "the five-family and Ens-5 benchmarks explicitly bound algorithmic extrapolation uncertainty."
                )
            elif txt.startswith("Figure 3 inspects probabilistic discrimination"):
                txt = txt.replace("all four ML families and Ens-4", "all five ML families (HGB, RF, ET, SVR, MLP) and Ens-5") \
                         .replace("LOPO AUC = 0.967–0.977; 12-site hold-out AUC = 0.973–0.987",
                                  "LOPO AUC = 0.965–0.977; 12-site hold-out AUC = 0.974–0.989") \
                         .replace("hold-out PR-AUC = 0.928–0.963", "hold-out PR-AUC = 0.932–0.969") \
                         .replace("Ens-4 F1 = 0.780, MCC = 0.748", "Ens-5 F1 = 0.785, MCC = 0.754") \
                         .replace("0.016 for Ens-4, and 0.023 for ET", "0.017 for SVR, 0.018 for Ens-5, and 0.023 for ET")
            elif txt.startswith("Mapping out-of-profile LOPO RMSE across all 60 profiles"):
                txt = txt.replace("Ens-4 I = −0.072, p = 0.324", "Ens-5 I = −0.074, p = 0.297")
            elif txt.startswith("Contrasting all four tiers of the validation hierarchy"):
                txt = (
                    "Contrasting all four tiers of the validation hierarchy (Table 2; Fig. 4b) quantifies how strongly random "
                    "splitting overstates spatial generalization across every algorithm. Random 8-fold CV inflates yield R² to "
                    "0.947–0.978 (RMSE = 183–286 kg ha⁻¹ across the five families, peaking at R² = 0.978 and RMSE = 183 kg ha⁻¹ "
                    "for SVR; Supplementary Table S7), halving apparent error relative to 60-profile LOPO-CV (370–454 kg ha⁻¹) "
                    "and understating contiguous 5-block extrapolation error (680–889 kg ha⁻¹) by more than threefold."
                )
            elif txt.startswith("Validating pairwise climate-change responses"):
                txt = (
                    "Validating pairwise climate-change responses (ΔY = Y_future − Y_baseline for identical profile, cultivar, and "
                    "management across n = 648 unseen hold-out pairs on the complete 4,320-run archive; Table 5) uncovers a clear "
                    "structural divergence among the five machine-learning families. Every model achieves high directional "
                    "correlation with APSIM's simulated climate impact (Pearson r = 0.903–0.933; sign agreement = 88.6%–93.2%, "
                    "rising to 92.4%–96.4% for substantive shifts |ΔY_APSIM| ≥ 100 kg ha⁻¹), and the 5-model ensemble (Ens-5) "
                    "achieves the strongest overall ΔY correlation and lowest error (r = 0.942, R² = 0.888, RMSE_ΔY = 331.1 "
                    "kg ha⁻¹, 95.8% sign agreement for |ΔY| ≥ 100 kg ha⁻¹)."
                )
            elif txt.startswith("However, every model attenuates the mean amplitude"):
                txt = txt.replace(
                    "However, every model attenuates the mean amplitude of APSIM's end-century warm-tail losses (APSIM mean ΔY = −267.4 kg ha⁻¹ across hold-out pairs), with continuous ReLU neural activations in MLP preserving the largest share (mean ΔY = −203.4 kg ha⁻¹, OLS slope = 0.735), followed by HGB (slope = 0.733, mean ΔY = −157.6 kg ha⁻¹, RMSE_ΔY = 353 kg ha⁻¹), RF (slope = 0.672), and ET (slope = 0.605; Table 5; Fig. 6a).",
                    "However, piecewise-constant tree ensembles attenuate APSIM's end-century warm-tail losses (APSIM mean ΔY = −267.4 kg ha⁻¹ across hold-out pairs: RF mean ΔY = −77.9 kg ha⁻¹ [slope = 0.672], ET −146.3 [0.605], HGB −157.6 [0.733]), whereas smooth continuous architectures retain far more climate-delta amplitude—led by RBF-kernel SVR (mean ΔY = −254.4 kg ha⁻¹ [95% of APSIM amplitude], highest OLS slope = 0.804, lowest single-model RMSE_ΔY = 345.2 kg ha⁻¹, and highest substantive sign agreement of 96.4%) followed by MLP (−203.4 kg ha⁻¹, slope = 0.735; Table 5; Fig. 6a)."
                )
            elif txt.startswith("Benchmarking four genuinely distinct model families"):
                txt = (
                    "Benchmarking five genuinely distinct model families on identical pure-APSIM inputs reveals why single-metric "
                    "or single-architecture emulation can overlook essential physical properties of crop-model surrogates. Histogram "
                    "Gradient Boosting (HGB) achieves the sharpest out-of-profile probability calibration (LOPO ECE = 0.008) and "
                    "lowest single-model LOPO yield RMSE (371 kg ha⁻¹) because sequential residual trees capture abrupt threshold "
                    "interactions among cultivar identity, soil bulk density, radiation, and temperature. Parallel tree ensembles "
                    "(RF and ET) deliver strong discrimination (ROC-AUC = 0.967–0.973) and high directional sign agreement on "
                    "climate deltas (94.6%–95.3%), yet average across piecewise-constant leaves that compress extreme warm-tail "
                    "yield losses (RF mean ΔY = −78 kg ha⁻¹ vs. −267 kg ha⁻¹ in APSIM; ET slope = 0.605)."
                )
            elif txt.startswith("In contrast, the regularized Multi-Layer Perceptron"):
                txt = (
                    "In contrast, smooth continuous learners show markedly stronger extrapolation fidelity. RBF-kernel Support "
                    "Vector Regression (SVR) achieves the highest 5-block contiguous spatial-block CV yield accuracy across all "
                    "models (R² = 0.698, RMSE = 680 kg ha⁻¹, KGE = 0.772, ROC-AUC = 0.902) and preserves 95% of APSIM's mean "
                    "warm-tail climate-change amplitude (mean ΔY = −254 kg ha⁻¹, OLS slope = 0.804, 96.4% sign agreement for "
                    "|ΔY| ≥ 100 kg ha⁻¹) because margin-regularized radial basis functions interpolate smoothly across broad "
                    "sub-basin gradients without piecewise-constant leaf clipping. The regularized MLP likewise excels in shortfall "
                    "ranking (LOPO PR-AUC = 0.888, F1 = 0.782; Block-CV PR-AUC = 0.720) and preserves 76% of ΔY amplitude (slope = "
                    "0.735), though with wider spatial-block yield scatter (R² = 0.485). Combining all five architectures in Ens-5 "
                    "captures complementary bias–variance strengths, delivering the highest LOPO yield R² (0.911, RMSE = 370 kg ha⁻¹), "
                    "highest shortfall discrimination (LOPO ROC-AUC = 0.977, F1 = 0.785, MCC = 0.754; Block-CV ROC-AUC = 0.898), "
                    "and strongest climate-delta correlation (r = 0.942, R² = 0.888, RMSE_ΔY = 331 kg ha⁻¹). These results align "
                    "with multi-model emulator suites such as CROMES (Folberth et al., 2025) and show that pairing kernel/neural "
                    "models with boosted trees improves both geographic extrapolation and climate-delta fidelity."
                )
            elif txt.startswith("Our 3 × 4 ablation and four-family"):
                txt = txt.replace("four-family", "five-family")
            elif txt.startswith("Auditing four machine-learning families"):
                txt = (
                    "Auditing five genuinely distinct machine-learning families (HGB, RF, ET, SVR, MLP) and two ensembles (Ens-5, "
                    "HGB+ET) across 18 evaluation metrics on the shared 4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen "
                    "archive—reconciled against 4,320 full 30-year individual-GCM runs—shows that contiguous spatial-block "
                    "validation, algorithmic diversity, predictor parsimony, direct annual shortfall modeling, and explicit "
                    "applicability boundaries are essential for credible regional crop-model upscaling. Under our primary "
                    "spatial-extrapolation benchmark (5-block contiguous spatial-block CV), RBF-kernel SVR leads yield "
                    "extrapolation (R² = 0.698, RMSE = 680 kg ha⁻¹, KGE = 0.772, ROC-AUC = 0.902), followed by Ens-5 (R² = 0.665, "
                    "ROC-AUC = 0.898, strictly outperforming HGB's 0.866), HGB (0.644; nested-tuned 0.638), ET (0.619), RF (0.572), "
                    "and MLP (0.485), whereas random 8-fold CV inflates yield R² to 0.95–0.98 via site leakage and adding 45 "
                    "non-APSIM covariates degrades generalization across every non-leaky scheme. On unseen hold-out climate deltas "
                    "(ΔY), SVR preserves 95% of APSIM's warm-tail loss amplitude (OLS slope = 0.804, 96.4% substantive sign "
                    "agreement) while Ens-5 delivers the strongest overall ΔY correlation (r = 0.942, RMSE_ΔY = 331 kg ha⁻¹) and "
                    "highest 60-profile LOPO-CV performance (R² = 0.911, RMSE = 370 kg ha⁻¹, ROC-AUC = 0.977, F1 = 0.785), beside "
                    "HGB's lowest calibration error (ECE = 0.008). Because a 7-step decomposition reveals measurable profile-to-map "
                    "gaps from spatial support, model attenuation, and predictor reconstruction (Midland maize, Highland maize, and "
                    "Highland sorghum), mapped outputs present yield levels and conditional shortfall risk only while Table 6 "
                    "anchors climate-change percentages on APSIM profiles. Inside the 60-profile AOA (86.9% basin area; >93.9% "
                    "MapSPAM 2020 V2R0 cereal cropland), SSP5-8.5 risk zoning at τ = 0.30 flags 84 ha (0.04%) of adapted hybrid "
                    "maize at 2,500 kg ha⁻¹ (0–9,121 ha across 2,000–3,000 kg ha⁻¹; 0 ha at nested-CV τ = 0.44) versus 10,647 ha "
                    "(11.8%) of unfertilised early sorghum (1,496–47,057 ha; 5,303 ha at τ = 0.44), with 91% of flagged sorghum in "
                    "Midland (4,596 ha) and Highland (5,065 ha). Because simulated yields exceed administrative statistics and "
                    "single-GCM forcing elevates profile shortfall by +8.6 to +10.3 pp, all spatial risk zones represent "
                    "conditional scenario risk rather than operational forecasts."
                )
            elif txt.startswith("The complete 4,320-run APSIM NextGen summary archive"):
                txt = (
                    "The complete 4,320-run APSIM NextGen summary archive, five-family 60-profile leave-one-profile-out and "
                    "5-block spatial-block CV predictions, 18-metric benchmark and ablation tables, 19-stratum subgroup diagnostics, "
                    "and standalone Python reproduction scripts are publicly archived at " + GITHUB + " alongside the companion "
                    "16,074-run sensitivity assessment (Tema et al., in review), with a persistent Zenodo DOI to be minted upon "
                    "manuscript acceptance."
                )
            new_items.append(("p", txt))
        else:
            new_items.append((kind, val))
    MS_SECTIONS_V4.append((sec_title, new_items))

# Also fix bullet 2 of Limitations (4.6) to cite SVR slope 0.804 / Block-CV 0.698!
for idx_s, (st, items) in enumerate(MS_SECTIONS_V4):
    if st == "4 Discussion":
        for idx_i, (k, v) in enumerate(items):
            if k == "ul" and v[0][0].startswith("Inherited process-model"):
                v_new = list(v)
                v_new[1] = (
                    "Climate-delta attenuation and spatial-block extrapolation error: ",
                    "While smooth kernel SVR preserves 95% of APSIM's mean warm-tail ΔY amplitude (OLS slope = 0.804) and leads "
                    "5-block spatial-block CV (R² = 0.698, RMSE = 680 kg ha⁻¹), the HGB mapping surrogate attenuates warm-tail ΔY "
                    "by ~27% (slope = 0.733; Block-CV R² = 0.644, RMSE = 739 kg ha⁻¹) amid significant soil-texture KS shifts "
                    "between the 60 profiles and basin pixels. Scenario-minus-baseline ΔY projections should therefore draw from "
                    "profile-level APSIM ensembles rather than raster subtraction of surrogate maps."
                )
                items[idx_i] = ("ul", v_new)

# =========================================================================
# 1. RENDER PAPER 2 v4 MANUSCRIPT (.DOCX, .PDF, AND OVERLEAF .TEX)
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
    "<p class='keywords'><b>Keywords:</b> surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin</p>",
]

ms_doc = v3mod.setup_latex_docx()
v3mod.docx_title(ms_doc, MS_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
ms_doc.add_heading("Abstract", level=1)
v3mod.docx_p(ms_doc, MS_ABSTRACT)
ms_doc.add_heading("Highlights", level=2)
for h_i in MS_HIGHLIGHTS:
    v3mod.docx_bullet(ms_doc, None, h_i)
v3mod.docx_p(ms_doc, "surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin", bold_prefix="Keywords: ")

for sec_title, items in MS_SECTIONS_V4:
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
            v3mod.docx_booktabs_table(ms_doc, cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">"), hdr, rws, aln)
        elif kind == "fig":
            fn, cap, mw = val
            html_parts.append(v3mod.html_fig(fn, v3mod.fmt_math_html(cap), max_w=mw))
            w_in = 5.3 if mw == "76%" else (5.9 if mw == "91%" else 6.4)
            v3mod.docx_fig(ms_doc, fn, cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">"), width_in=w_in)

html_parts.append("<h2>References</h2>"); ms_doc.add_heading("References", level=1)
for rf in REFS_V4:
    html_parts.append(f"<p class='ref-item'>{rf}</p>")
    p_r = v3mod.docx_p(ms_doc, rf)
    p_r.paragraph_format.left_indent = Inches(0.32); p_r.paragraph_format.first_line_indent = Inches(-0.32); p_r.paragraph_format.space_after = Pt(4)
    for run in p_r.runs: run.font.size = Pt(9.4)
html_parts.append("</body></html>")

ms_doc.save("Paper2_Manuscript_v4_Validated.docx")
v3mod.render_pdf_chrome("\n".join(html_parts), os.path.join(OUT_DIR, "_ms_p2_v4_render.html"), "Paper2_Manuscript_v4_Validated.pdf")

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
    r"\noindent\textbf{Keywords:} surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo--Gibe Basin\par\vspace{6pt}",
]
for sec_title, items in MS_SECTIONS_V4:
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
            cap_clean = cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">")
            tex_lines.append(r"\begin{table}[htbp]\centering\small\caption{" + v3mod.tex_esc(cap_clean) + r"}")
            tex_lines.append(r"\resizebox{\textwidth}{!}{\begin{tabular}{" + col_spec + r"}\toprule")
            tex_lines.append(" & ".join(r"\textbf{" + v3mod.tex_esc(h) + r"}" for h in hdr) + r" \\ \midrule")
            for rw in rws: tex_lines.append(" & ".join(v3mod.tex_esc(str(x)) for x in rw) + r" \\")
            tex_lines.append(r"\bottomrule\end{tabular}}\end{table}")
        elif kind == "fig":
            fn, cap, _ = val
            cap_clean = cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">")
            tex_lines.append(r"\begin{figure}[htbp]\centering\includegraphics[width=0.95\textwidth]{Paper2_Revision_Outputs/Figures_300dpi/" + fn + r"}\caption{" + v3mod.tex_esc(cap_clean) + r"}\end{figure}")
tex_lines.append(r"\begin{thebibliography}{99}")
for idx_r, rf in enumerate(REFS_V4, 1): tex_lines.append(r"\bibitem{ref" + str(idx_r) + r"} " + v3mod.tex_esc(rf))
tex_lines.append(r"\end{thebibliography}\end{document}")
with open("Paper2_Manuscript_v4_Validated.tex", "w", encoding="utf-8") as f: f.write("\n".join(tex_lines))
print("Saved Paper2_Manuscript_v4_Validated.tex")

# =========================================================================
# 2. BUILD PAPER 2 v4 SUPPLEMENTARY MATERIAL (UPGRADED TABLES S6 & S7 TO 5 FAMILIES!)
# =========================================================================
s6_hdr = ["Diagnostic Group", "Variable / Contrast", "Metric 1", "Metric 2", "Metric 3 / Note"]
s6_aln = ["L", "L", "R", "R", "L"]
s6_rows = []
for _, r in q1_ks.iterrows():
    s6_rows.append(["Covariate Shift & Recon.", r.Predictor, f"Recon r = {r.Recon_r:.3f}", f"KS D = {r.KS_D_TrainVsMap:.3f}", f"KS p = {r.KS_p:.4f}; RMSE = {r.Recon_RMSE:.2f}"])
for _, r in pdiff5[(pdiff5.Validation == "5-Block Spatial-Block CV") & (pdiff5.Metric.isin(["R2", "ROC_AUC"]))].iterrows():
    s6_rows.append(["Block-CV Paired CI (60 prof)", f"{r.Contrast} ({r.Metric})", f"Δ = {r.Point_Diff:+.3f}", r.CI95, "Excludes 0" if r.Excludes_Zero else "Includes 0"])
for _, r in pdiff5[(pdiff5.Validation == "60-Profile LOPO-CV") & (pdiff5.Metric.isin(["R2", "ROC_AUC"]))].iterrows():
    if r.Contrast in ("HGB - RF", "HGB - ET", "HGB - SVR", "HGB - MLP", "Ens-5 - HGB", "Ens-5 - SVR"):
        s6_rows.append(["LOPO Paired CI (60 prof)", f"{r.Contrast} ({r.Metric})", f"Δ = {r.Point_Diff:+.3f}", r.CI95, "Excludes 0" if r.Excludes_Zero else "Includes 0"])
for _, r in v3_t2[(v3_t2.Scenario=="ssp585_end") & (v3_t2.Management=="adapted") & (v3_t2.Zone=="Basin")].iterrows():
    s6_rows.append(["30-yr Per-GCM Shortfall", f"{r.Crop_N} (Basin SSP5-8.5)", f"Ens6 {r.Ens6_pShort_pct:.1f}% → 6-GCM {r.GCM_Mean_pShort_pct:.1f}%", f"SD {r.SD_Ratio:.2f} / CV {r.CV_Ratio:.2f}", f"Range {r.GCM_Range_pShort_pct} (+{r.Diff_pp:.1f} pp)"])
for _, r in v3_t2b.iterrows():
    s6_rows.append(["Surrogate on Single-GCMs", r.Subset, f"Y R² = {r.Yield_R2:.3f} (Bias {r.Yield_Bias_APSIMminusSurr:+.0f})", f"p R² = {r.pShort_R2:.3f}", f"p Bias = {r.pShort_Bias_APSIMminusSurr:+.3f}; ECE = {r.pShort_ECE:.3f}"])

s7_hdr = ["Model", "Validation", "R²", "RMSE", "MAE", "Bias", "d", "KGE", "Freq R²", "Freq RMSE", "ECE", "Brier", "ROC", "PR", "F1", "MCC"]
s7_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
s7_rows = []; s7_seps = []
for idx_b, r in b5.iterrows():
    if idx_b > 0 and idx_b % 4 == 0: s7_seps.append(idx_b)
    v_short = (r.Validation.replace("5-Block Spatial-Block CV", "Block-5")
               .replace("Random 8-fold CV (leaky)", "Rand-8 (leaky)")
               .replace("60-Profile LOPO-CV", "LOPO-60")
               .replace("12-Profile Unseen Hold-Out", "Hold-Out-12"))
    s7_rows.append([
        short_m5.get(r.Model, r.Model).split(" (")[0], v_short,
        f"{r.Yield_R2:.3f}", f"{r.Yield_RMSE:.0f}", f"{r.Yield_MAE:.0f}", f"{r.Yield_Bias:+.0f}",
        f"{r.Willmott_d:.3f}", f"{r.KGE:.3f}", f"{r.Freq_R2:.3f}", f"{r.Freq_RMSE:.3f}",
        f"{r.Freq_ECE:.3f}", f"{r.Brier_vs_Bin:.3f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}", f"{r.MCC:.3f}",
    ])

sup_html = [
    f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{v3mod.LATEX_CSS}</style></head><body>",
    "<div class='title-block'>", f"<h1>{v3mod.SUP_TITLE}</h1>", f"<p class='authors'>{MS_AUTHORS}</p>",
    "".join(f"<p class='affil'>{a}</p>" for a in MS_AFFILS), f"<p class='corresp'>{MS_CORRESP}</p></div>",
    "<h2>S1 Predictor Specification and Pruning Summary</h2>",
    v3mod.html_table("<b>Table S1.</b> Predictor groups evaluated in the 3×4 ablation study and final pure-APSIM spatial mapping specification.", v3mod.s1_hdr, v3mod.s1_rows, v3mod.s1_aln, False),
    "<div class='page-break'></div><h2>S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections</h2>",
    v3mod.html_fig("FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "<b>Fig. S1.</b> Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns). Dashed contours mark the 60-profile Meyer–Pebesma Area-of-Applicability boundary (DI = 2.22).", max_w="100%", max_h="192mm"),
    "<div class='page-break'></div>",
    v3mod.html_fig("FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "<b>Fig. S2.</b> Full-basin annual yield-shortfall probability (30-year empirical fraction of years &lt; 2,500 kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns). Solid navy contours mark the τ = 0.30 risk-zoning threshold; dashed outlines mark the AOA boundary (DI = 2.22).", max_w="100%", max_h="206mm"),
    "<div class='page-break'></div><h2>S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics</h2>",
    v3mod.html_table("<b>Table S2.</b> Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (72 runs per profile; N = 4,320).", v3mod.s2_hdr, v3mod.s2_rows, v3mod.s2_aln, True),
    "<h2>S4 Unpooled vs. Pooled Reconciliation &amp; Lowland Elevation Split</h2>",
    v3mod.html_table("<b>Table S3.</b> Unpooled single-cultivar (n = 20 profiles/zone) vs. pooled three-cultivar (n = 60 runs/zone) APSIM and LOPO surrogate reconciliation.", v3mod.s3_hdr, v3mod.s3_rows, v3mod.s3_aln, False),
    v3mod.html_table("<b>Table S4.</b> APSIM NextGen simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles (&lt;1,200 m) ordered by elevation.", v3mod.s4_hdr, v3mod.s4_rows, v3mod.s4_aln, True),
    "<h2>S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary &amp; Covariate-Shift / Paired Bootstrap / Per-GCM Audit</h2>",
    v3mod.html_table("<b>Table S5.</b> MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars (Inside AOA vs. All Pixels).", v3mod.s5_hdr, v3mod.s5_rows, v3mod.s5_aln, True),
    v3mod.html_table("<b>Table S6.</b> Point-to-raster predictor reconstruction accuracy, two-sample KS covariate-shift audit, five-family paired profile-cluster bootstrap 95% CIs (Block-CV &amp; LOPO), and 4,320-run individual-GCM vs. Ens-6 shortfall check.", s6_hdr, s6_rows, s6_aln, True),
    "<h2>S6 Complete Five-Family Multi-Metric Benchmark Across All Four Validation Schemes &amp; Hold-Out Site-Draw Audit</h2>",
    v3mod.html_table("<b>Table S7.</b> Complete 16-metric comparison of five distinct ML model families (HGB, RF, ET, SVR, MLP) and two ensembles (Ens-5, HGB+ET) across 5-Block Spatial-Block CV, 60-Profile LOPO-CV, 12-Profile Unseen Hold-Out, and Random 8-fold CV (leaky benchmark).", s7_hdr, s7_rows, s7_aln, True, s7_seps),
    v3mod.html_table("<b>Table S8.</b> Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out (70-var auxiliary vs. 20-var pure-APSIM), and 60-profile LOPO-CV performance with and without arid rift-floor profile P103.", v3mod.t6b_hdr, v3mod.t6b_rows, v3mod.t6b_aln, False, [3]),
    "</body></html>",
]
v3mod.render_pdf_chrome("\n".join(sup_html), os.path.join(OUT_DIR, "_sup_p2_v4_render.html"), "Paper2_Supplementary_v4_Validated.pdf")

sup_doc = v3mod.setup_latex_docx()
v3mod.docx_title(sup_doc, v3mod.SUP_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
sup_doc.add_heading("S1 Predictor Specification and Pruning Summary", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S1. Predictor groups evaluated in the 3×4 ablation study and final pure-APSIM spatial mapping specification.", v3mod.s1_hdr, v3mod.s1_rows, v3mod.s1_aln)
sup_doc.add_heading("S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections", level=1)
v3mod.docx_fig(sup_doc, "FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "Fig. S1. Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars and four scenarios.", width_in=5.8)
v3mod.docx_fig(sup_doc, "FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "Fig. S2. Full-basin annual yield-shortfall probability (fraction of years < 2,500 kg ha⁻¹) under adapted management.", width_in=5.8)
sup_doc.add_heading("S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S2. Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (N = 4,320).", v3mod.s2_hdr, v3mod.s2_rows, v3mod.s2_aln)
sup_doc.add_heading("S4 Unpooled vs. Pooled Reconciliation and Lowland Elevation Split", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S3. Unpooled single-cultivar vs. pooled three-cultivar reconciliation.", v3mod.s3_hdr, v3mod.s3_rows, v3mod.s3_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S4. APSIM simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles ordered by elevation.", v3mod.s4_hdr, v3mod.s4_rows, v3mod.s4_aln)
sup_doc.add_heading("S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary, Paired Bootstrap CIs & Per-GCM Audit", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S5. MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars.", v3mod.s5_hdr, v3mod.s5_rows, v3mod.s5_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S6. Predictor reconstruction, KS covariate-shift audit, five-family paired bootstrap CIs, and per-GCM shortfall check.", s6_hdr, s6_rows, s6_aln)
sup_doc.add_heading("S6 Complete Five-Family Multi-Metric Benchmark Across All Four Validation Schemes", level=1)
v3mod.docx_booktabs_table(sup_doc, "Table S7. Complete 16-metric comparison of HGB, RF, ET, SVR, MLP, Ens-5, and HGB+ET across all four validation schemes (N = 4,320).", s7_hdr, s7_rows, s7_aln)
v3mod.docx_booktabs_table(sup_doc, "Table S8. Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out, and 60-profile LOPO-CV performance with and without P103.", v3mod.t6b_hdr, v3mod.t6b_rows, v3mod.t6b_aln)
sup_doc.save("Paper2_Supplementary_v4_Validated.docx")

# 3. Build Paper2_Eben_RunConfirmation_Package_v4.zip
zip_path = "Paper2_Eben_RunConfirmation_Package_v4.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for fn in [
        "Paper2_Manuscript_v4_Validated.pdf", "Paper2_Manuscript_v4_Validated.docx", "Paper2_Manuscript_v4_Validated.tex",
        "Paper2_Supplementary_v4_Validated.pdf", "Paper2_Supplementary_v4_Validated.docx",
        "run_5models_q1_benchmark_p2_v4.py", "build_paper2_v4_final.py",
    ]:
        if os.path.exists(fn): zf.write(fn, fn)
    for fn in sorted(os.listdir(V4_DIR)):
        if fn.endswith(".csv"): zf.write(os.path.join(V4_DIR, fn), os.path.join("Data_CSVs_v4_5Models", fn))
    for fn in sorted(os.listdir(V3_P2)):
        if fn.endswith(".csv"): zf.write(os.path.join(V3_P2, fn), os.path.join("Data_CSVs_v3_ReReview", fn))
    for fn in sorted(os.listdir(FIG_DIR)):
        if fn.endswith(".png") and ("5Model" in fn or "P2_" in fn or "ExplainableAI" in fn or "PartialDependence" in fn or "Reconciliation" in fn):
            zf.write(os.path.join(FIG_DIR, fn), os.path.join("Figures_300dpi", fn))
print(f"BUILT {zip_path} ({os.path.getsize(zip_path)/(1024*1024):.1f} MB) — PAPER 2 v4 COMPLETE!")
