# -*- coding: utf-8 -*-
"""
Surgically re-embed ALL 13 upgraded Q1 Main Figures into Manuscript_v11_Validated.docx
and ALL 10 upgraded Q1 Supplementary Figures into Supplementary_Material_v11_Validated.docx.
Zero edits to audited prose or tables; replaces only the image paragraphs at crisp print widths.
"""
import os, docx
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

def replace_para_image(doc, idx, img_path, width_in):
    assert os.path.exists(img_path), f"Missing image: {img_path}"
    p = doc.paragraphs[idx]
    assert "graphicData" in p._element.xml, f"P[{idx}] does not contain an image!"
    p.text = ""
    for child in list(p._element):
        if child.tag.endswith("}r"):
            p._element.remove(child)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(img_path, width=Inches(width_in))

# 1. Paper 1 Main Manuscript (13 figures)
ms_path = "Manuscript_v11_Validated.docx"
ms_doc = docx.Document(ms_path)
main_map = [
    (20,  r"Paper1_Figures_Q1\Fig1_StudyArea_Q1.png",                 5.35),
    (41,  r"Paper1_Figures_Q1\Fig2_Workflow_Q1.png",                  6.35),
    (53,  r"Paper1_Figures_Q1\Fig3_ClimateTrajectories_Q1.png",       6.35),
    (62,  r"Paper1_Figures_Q1\Fig4_IndividualGCM_Structure_Q1.png",   6.35),
    (68,  r"Paper1_Figures_Q1\Fig5_Baseline_Elevation_Q1.png",        6.25),
    (75,  r"Paper1_Figures_Q1\Fig6_Primary6GCM_Impacts_Q1.png",       6.35),
    (84,  r"Paper1_Figures_Q1\Fig7_CrossCrop_Contrasts_Q1.png",       6.35),
    (90,  r"Paper1_Figures_Q1\Fig8_Adaptation_Direct_vs_DiD_Q1.png",  6.25),
    (93,  r"Paper1_Figures_Q1\Fig9_SpatialSurface_Illustrative_Q1.png", 5.85),
    (101, r"Paper1_Figures_Q1\Fig10_Cultivar_Exploratory_Q1.png",     6.35),
    (114, r"Paper1_Figures_Q1\Fig11_EmpiricalEvaluation_Q1.png",      6.45),
    (124, r"Paper1_Figures_Q1\Fig12_VarianceDecomp_Q1.png",           6.35),
    (132, r"Paper1_Figures_Q1\Fig13_ProcessSensitivities_Q1.png",     6.45),
]
for idx, img_p, w_in in main_map:
    replace_para_image(ms_doc, idx, img_p, w_in)
ms_doc.save(ms_path)
print(f"Re-embedded all 13 Q1 Main Figures into {ms_path}")

# 2. Paper 1 Supplementary Material (10 figures)
sup_path = "Supplementary_Material_v11_Validated.docx"
sup_doc = docx.Document(sup_path)
supp_map = [
    (54, r"Paper1_Figures_Q1\Supp\FigS1_Maize_CultivarHeatmap_Q1.png",     6.35),
    (56, r"Paper1_Figures_Q1\Supp\FigS2_Sorghum_CultivarHeatmap_Q1.png",   6.35),
    (58, r"Paper1_Figures_Q1\Supp\FigS3_Baseline_MeanSD_Q1.png",           6.30),
    (60, r"Paper1_Figures_Q1\Supp\FigS4_All60Profiles_Ordered_Q1.png",     6.35),
    (62, r"Paper1_Figures_Q1\Supp\FigS5_Baseline_vs_Soil_Q1.png",          6.20),
    (64, r"Paper1_Figures_Q1\Supp\FigS6_PooledCultivar_Scenarios_Q1.png",  6.25),
    (66, r"Paper1_Figures_Q1\Supp\FigS7_AdaptationGain_Cultivars_Q1.png",  6.30),
    (71, r"Paper1_Figures_Q1\Supp\FigS8_IndividualGCM_Signals_Q1.png",     6.25),
    (83, r"Paper1_Figures_Q1\Supp\FigS9_ValidationZones_Map_Q1.png",       5.30),
    (90, r"Paper1_Figures_Q1\Supp\FigS10_MultiScale_Validation_Q1.png",    6.45),
]
for idx, img_p, w_in in supp_map:
    replace_para_image(sup_doc, idx, img_p, w_in)
sup_doc.save(sup_path)
print(f"Re-embedded all 10 Q1 Supplementary Figures into {sup_path}")
