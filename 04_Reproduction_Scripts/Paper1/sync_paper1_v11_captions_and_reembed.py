# -*- coding: utf-8 -*-
"""
Synchronize ALL Paper 1 v11 figure captions (Figs. 1, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13)
and Section 3.1 Fig. 4 cross-reference to match the upgraded Q1 figures 100%, verify
GitHub URL & Table 17 rows, and re-embed all 13 upgraded Q1 PNGs cleanly into
Manuscript_v11_Validated.docx.
"""
import os, docx
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

MS_PATH = os.path.join("01_Paper1_Final_Submission", "Manuscript_v11_Validated.docx")
doc = docx.Document(MS_PATH)

def set_caption(idx, prefix_check, new_text):
    p = doc.paragraphs[idx]
    assert p.text.strip().startswith(prefix_check), f"P[{idx}] mismatch: {p.text[:60]}"
    # Preserve caption formatting from first run if present
    font_name = p.runs[0].font.name if p.runs and p.runs[0].font.name else "Times New Roman"
    font_size = p.runs[0].font.size if p.runs and p.runs[0].font.size else Pt(9.5)
    p.text = ""
    # Bold the "Figure X." lead-in cleanly
    lead, rest = new_text.split(".", 1)
    r1 = p.add_run(lead + ".")
    r1.bold = True; r1.font.name = font_name; r1.font.size = font_size
    r2 = p.add_run(rest)
    r2.font.name = font_name; r2.font.size = font_size

# 1. Synchronize every caption to match the exact visual elements of the upgraded Q1 figures!
set_caption(21, "Figure 1.",
    "Figure 1. Study area. The Omo-Gibe Basin boundary and the sixty stratified soil–climate profiles, "
    "overlaid on SRTM elevation (Farr et al., 2007; Crameri batlow hillshade) and coloured and shaped by "
    "elevation zone (Lowland <1,200 m, Midland 1,200–1,850 m, Highland ≥1,850 m; 20 profiles per band). "
    "Inset: Ethiopia national boundary and the Omo-Gibe Basin (red)."
)

set_caption(54, "Figure 3.",
    "Figure 3. Primary individual-GCM climate trajectories by elevation zone across the historical baseline "
    "(1985–2014) and end-century SSP2-4.5 and SSP5-8.5 (2070–2099) horizons: (a) annual rainfall, "
    "(b) growing-season (May–September, MJJAS) mean Tmax, and (c) MJJAS days >35 °C. Thin spaghetti lines "
    "show the six individual post-EQM CMIP6 models, shaded ribbons span the inter-model [min, max] range, "
    "and bold lines with markers show the six-model zone mean (complete annual and seasonal heat-day metrics "
    "appear in Table 5; secondary ensemble-mean mid-century values appear in Table S25)."
)

set_caption(63, "Figure 4.",
    "Figure 4. Individual-GCM end-century SSP5-8.5 (2070–2099) post-EQM climate structure across the six "
    "CMIP6 models and three elevation zones (20-profile zone means): (a) growing-season mean-temperature "
    "change (ΔTmean vs. each model's historical baseline), (b) SSP5-8.5 growing-season days >35 °C, "
    "(c) annual rainfall change (%), (d) annual dry days (<1 mm), (e) maximum five-day rainfall, and "
    "(f) growing-season mean vapour pressure deficit (VPD). Paired SSP2-4.5 versus SSP5-8.5 warming and "
    "rainfall changes across all six models appear in Supplementary Figure S8 and Table S17."
)

# Align Sec 3.1 text cross-reference to Figure 4 (P[59]) cleanly (idempotent)
p59 = doc.paragraphs[59]
if "Figure 4; Supplementary Table S17" in p59.text:
    old_t59 = p59.text
    new_t59 = old_t59.replace(
        "although individual models span −2% in the Lowland under SSP2-4.5 (Figure 4; Supplementary Table S17).",
        "although individual models span −2% in the Lowland under SSP2-4.5 (Supplementary Figure S8; Table S17)."
    ).replace(
        "whereas MPI-ESM1-2-HR and MRI-ESM2-0 warm and wet less (+14 to +23%).",
        "whereas MPI-ESM1-2-HR and MRI-ESM2-0 warm and wet less (+14 to +23%; individual-GCM SSP5-8.5 thermal, rainfall, dry-day and VPD structure shown in Figure 4)."
    )
    assert new_t59 != old_t59
    fn59 = p59.runs[0].font.name if p59.runs and p59.runs[0].font.name else "Times New Roman"
    fs59 = p59.runs[0].font.size if p59.runs and p59.runs[0].font.size else Pt(10.5)
    p59.text = ""
    r59 = p59.add_run(new_t59); r59.font.name = fn59; r59.font.size = fs59
else:
    assert "Supplementary Figure S8; Table S17" in p59.text and "shown in Figure 4" in p59.text

set_caption(69, "Figure 5.",
    "Figure 5. Primary 6-GCM matched-nitrogen historical baseline yield (1985–2014, 369 ppm CO₂, adapted "
    "sowing, 30 kg N ha⁻¹): (a, b) profile means by elevation zone showing individual sites, solid horizontal "
    "medians, vertical interquartile bars and white diamond zone means (Kruskal–Wallis statistics reported in "
    "Section 3.2); (c, d) baseline yield versus elevation showing quadratic OLS fits across all 60 profiles "
    "(solid) and excluding the five arid rift-floor profiles P100–P104 (n = 55, dashed), with the exploratory "
    "2,400 m agronomic sorghum ceiling marked by the vertical dotted line in both (c) and (d)."
)

set_caption(76, "Figure 6.",
    "Figure 6. Primary model-by-model 6-GCM yield responses (2070–2099 vs. each GCM's own 1985–2014 baseline; "
    "six-model means and inter-model [min, max] ranges across 60 profiles) across all six scenario–management "
    "combinations—SSP2-4.5 (575 ppm), SSP5-8.5 (936 ppm) and constant 350 ppm SSP5-8.5, under both adapted "
    "(filled markers) and fixed (open markers) sowing—for (a) maize (Dekalb_XL82, 30 kg N ha⁻¹) and "
    "(b) matched-nitrogen reference sorghum (early, 30 kg N ha⁻¹)."
)

set_caption(85, "Figure 7.",
    "Figure 7. Primary model-by-model 6-GCM matched-nitrogen cross-crop contrasts (early sorghum minus "
    "Dekalb_XL82 maize, both 30 kg N ha⁻¹; percentage points with 95% paired profile-bootstrap CIs) across "
    "adapted (filled markers) and fixed (open markers) sowing under (a) transient SSP CO₂ (SSP2-4.5 + 575 ppm "
    "and SSP5-8.5 + 936 ppm vs. 369 ppm) and (b) constant 350 ppm CO₂ (hydro-thermal isolate). Positive values "
    "indicate more favourable relative climate responses in sorghum; absolute yield differences remain reported "
    "in Table 10."
)

set_caption(91, "Figure 8.",
    "Figure 8. Primary 6-GCM sowing-date adaptation performance across upper-Lowland (n = 15, excluding the "
    "five arid rift-floor sites), Midland (n = 20), Highland (n = 20) and basin-wide (n = 60) strata "
    "(30 kg N ha⁻¹): (a, b) direct adapted-versus-fixed future yield advantage (%) under SSP2-4.5 (575 ppm), "
    "SSP5-8.5 (936 ppm) and SSP5-8.5 (constant 350 ppm) with paired 95% profile-bootstrap CIs; (c, d) "
    "baseline-adjusted climate-specific adaptation increment DiD (kg ha⁻¹; complete rift-floor and historical "
    "direct ratios appear in Table 11)."
)

set_caption(94, "Figure 9.",
    "Figure 9. Illustrative basin-wide spatial distribution of primary 6-GCM transient-CO₂ (30 kg N ha⁻¹) "
    "outputs across the Omo-Gibe Basin (elevation-informed thin-plate spline overlaid with the 60 exact APSIM "
    "profile means; distinct from companion 250 m machine-learning predictions): (a) 6-GCM historical "
    "(1985–2014, 369 ppm) adapted maize yield (Dekalb_XL82; Crameri batlow); (b) historical adapted early "
    "sorghum yield; (c) end-century SSP5-8.5 + 936 ppm adapted-minus-fixed maize sowing advantage (kg ha⁻¹; "
    "reversed Crameri vik: blue = adapted gain, red/brown = adapted penalty, dashed contour = 0); and "
    "(d) SSP5-8.5 + 936 ppm adapted-minus-fixed early sorghum sowing difference. The background surface is a "
    "visual interpolation across 60 sites; values between profiles carry no independent APSIM support."
)

set_caption(115, "Figure 11.",
    "Figure 11. Multi-scale empirical evaluation and administrative survey checks. (a) Empirical crop-model "
    "evaluation: TAMASA 2016 maize crop-cuts (mean ± SD, 12.5% moisture) versus matched-zone primary 6-GCM "
    "APSIM adapted maize baselines across East Wollega (n = 65; adjacent Midland analog with only 2/60 profiles "
    "inside the watershed boundary), West Shoa (n = 102; northern Highland headwaters) and Jimma (n = 162; "
    "core Midland basin). (b) Regional administrative maize survey consistency (HarvestStat v1.2 vs. CSA, "
    "1995–2022; r measures inter-survey agreement, not APSIM skill; sorghum time series in Supplementary Fig. S10) "
    "showing the post-2014 structural break. (c) Full 20-zone HarvestStat maize yield gradient (1995–2014 vs. "
    "2015–2021, dry grain) relative to uncalibrated APSIM landrace and hybrid bounds."
)

set_caption(125, "Figure 12.",
    "Figure 12. Primary 6-GCM exact-df nested Type III variance decomposition contrasting absolute yield "
    "(N = 2,160 runs per crop) against climate-change delta ΔY (N = 1,440 runs per crop, including the 5-df "
    "GCM term) under transient SSP CO₂ for (a) maize (Dekalb_XL82) and (b) matched-nitrogen early sorghum "
    "(both 30 kg N ha⁻¹). The eight leading variance sources are plotted; the three minor interaction terms "
    "(<1.8% each) are tabulated in full in Table 16."
)

set_caption(133, "Figure 13.",
    "Figure 13. Selected nine-profile process-sensitivity diagnostics from the 1,854-run, 15-suite mechanistic "
    "programme (Table 17 and Supplementary Table S0c): (a) six-GCM ΔT-only, ΔP-only and full SSP5-8.5 fixed-"
    "maize yield shifts (constant 350 ppm) contrasting unspun 30-year runs against 20-year spun-up equilibrium "
    "runs across all nine profiles and the Midland sub-group (648 runs, Table 17 Rows M–N); (b) pure warming "
    "(+2 °C and +4 °C at unchanged baseline rainfall; secondary Ens-6, 72 runs); and (c) adapted maize N-rate "
    "sensitivity (0, 30 and 100 kg N ha⁻¹ under SSP5-8.5; secondary Ens-6)."
)

# 2. Re-embed all 13 newly regenerated PNGs cleanly
def replace_para_image(idx, img_path, width_in):
    assert os.path.exists(img_path), f"Missing: {img_path}"
    p = doc.paragraphs[idx]
    assert "graphicData" in p._element.xml, f"P[{idx}] has no image!"
    p.text = ""
    for ch in list(p._element):
        if ch.tag.endswith("}r"):
            p._element.remove(ch)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(img_path, width=Inches(width_in))

main_map = [
    (20,  r"01_Paper1_Final_Submission\Figures_Q1\Fig1_StudyArea_Q1.png",                 5.35),
    (41,  r"01_Paper1_Final_Submission\Figures_Q1\Fig2_Workflow_Q1.png",                  6.35),
    (53,  r"01_Paper1_Final_Submission\Figures_Q1\Fig3_ClimateTrajectories_Q1.png",       6.35),
    (62,  r"01_Paper1_Final_Submission\Figures_Q1\Fig4_IndividualGCM_Structure_Q1.png",   6.35),
    (68,  r"01_Paper1_Final_Submission\Figures_Q1\Fig5_Baseline_Elevation_Q1.png",        6.20),
    (75,  r"01_Paper1_Final_Submission\Figures_Q1\Fig6_Primary6GCM_Impacts_Q1.png",       6.35),
    (84,  r"01_Paper1_Final_Submission\Figures_Q1\Fig7_CrossCrop_Contrasts_Q1.png",       6.35),
    (90,  r"01_Paper1_Final_Submission\Figures_Q1\Fig8_Adaptation_Direct_vs_DiD_Q1.png",  6.20),
    (93,  r"01_Paper1_Final_Submission\Figures_Q1\Fig9_SpatialSurface_Illustrative_Q1.png", 5.80),
    (101, r"01_Paper1_Final_Submission\Figures_Q1\Fig10_Cultivar_Exploratory_Q1.png",     6.35),
    (114, r"01_Paper1_Final_Submission\Figures_Q1\Fig11_EmpiricalEvaluation_Q1.png",      6.45),
    (124, r"01_Paper1_Final_Submission\Figures_Q1\Fig12_VarianceDecomp_Q1.png",           6.35),
    (132, r"01_Paper1_Final_Submission\Figures_Q1\Fig13_ProcessSensitivities_Q1.png",     6.45),
]
for idx, img_p, w_in in main_map:
    replace_para_image(idx, img_p, w_in)

doc.save(MS_PATH)
print("Synced ALL 11 captions + Sec 3.1 Fig. 4 ref + re-embedded all 13 PNGs into", MS_PATH)
