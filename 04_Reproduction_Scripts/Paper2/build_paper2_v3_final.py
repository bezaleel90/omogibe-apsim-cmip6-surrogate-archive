import os, subprocess, zipfile
import pandas as pd
import numpy as np
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import qn, nsdecls

OUT_DIR = r"Paper2_Revision_Outputs"
FIG_DIR = os.path.abspath(os.path.join(OUT_DIR, "Figures_300dpi"))
CHROME  = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# =========================================================================
# LOAD ALL CANONICAL VERIFIED CSVs (SINGLE SOURCE OF TRUTH)
# =========================================================================
q1_bench = pd.read_csv(os.path.join(OUT_DIR, "Q1_4Model_MultiMetric_Benchmark_4320.csv"))
q1_ci    = pd.read_csv(os.path.join(OUT_DIR, "Q1_4Model_LOPO_ClusterBootstrap95CI.csv"))
q1_chg   = pd.read_csv(os.path.join(OUT_DIR, "Q1_4Model_HoldOut_ChangeSignal_4320.csv"))
q1_sub   = pd.read_csv(os.path.join(OUT_DIR, "Q1_Subgroup_Performance_4320_LOPO.csv"))
q1_sb    = pd.read_csv(os.path.join(OUT_DIR, "Q1_Round2_SpatialBlockCV_and_MoranI.csv"))
q1_ha    = pd.read_csv(os.path.join(OUT_DIR, "Q1_RasterConsistent_Threshold_Hectares.csv"))
q1_ks    = pd.read_csv(os.path.join(OUT_DIR, "Q1_CovariateShift_and_Reconstruction.csv"))
q1_pdiff = pd.read_csv(os.path.join(OUT_DIR, "Q1_Paired_Model_Diff_Bootstrap95CI.csv"))
q1_vario = pd.read_csv(os.path.join(OUT_DIR, "Q1_Empirical_Variogram_60Sites.csv"))
# NEW v3 canonical outputs (P2-T1, P2-T2, P2-T4, P1-T5 full 30-yr 6-GCM!)
V3_P2    = os.path.join(OUT_DIR, "v3_ReReview")
v3_t1    = pd.read_csv(os.path.join(V3_P2, "P2_T1_Table7_7Step_Decomposition_v3.csv"))
v3_t2    = pd.read_csv(os.path.join(V3_P2, "P2_T2_PerGCM_AnnualShortfall_and_SDCV_v3.csv"))
v3_t2b   = pd.read_csv(os.path.join(V3_P2, "P2_T2b_Surrogate_on_SingleGCM_Audit_v3.csv"))
v3_t4b   = pd.read_csv(os.path.join(V3_P2, "P2_T4_BlockCV_PairedBootstrap95CI_v3.csv"))
v3_t4t   = pd.read_csv(os.path.join(V3_P2, "P2_T4_BlockCV_TauSweep_F1_MCC_v3.csv"))

a1_sum  = pd.read_csv(os.path.join(OUT_DIR, "Analysis1_ChangeSignal_Summary.csv"))
a2_prof = pd.read_csv(os.path.join(OUT_DIR, "Analysis2_Lowland_20Profiles_Sorghum_early.csv")).sort_values("elevation_m")
a3_met  = pd.read_csv(os.path.join(OUT_DIR, "Analysis3_OOF_vs_HoldOut_Metrics.csv"))
a4_boot = pd.read_csv(os.path.join(OUT_DIR, "Analysis4_Robust_LOPO_and_P103_Bootstrap.csv"))
a4_p60  = pd.read_csv(os.path.join(OUT_DIR, "Analysis4_PerProfile_60Site_LOPO_Summary.csv"))
a5_abl  = pd.read_csv(os.path.join(OUT_DIR, "Analysis5_Ablation_Matrix_V5_and_4320.csv"))
a6_bins = pd.read_csv(os.path.join(OUT_DIR, "Analysis6_Reliability_Curve_Bins.csv"))
imp_df  = pd.read_csv(os.path.join(OUT_DIR, "WithinCrop_APSIMOnly_GroupedPermutationImportance.csv"))
t7_df   = pd.read_csv(os.path.join(OUT_DIR, "Table7_Fixed_Unpooled_and_Pooled_4320.csv"))
t8_df   = pd.read_csv(os.path.join(OUT_DIR, "Cultivar_Basin_Summary_4320_AOA_FixedTable8.csv"))
t9_df   = pd.read_csv(os.path.join(OUT_DIR, "MapSPAM2020_Zonal_Summary_4320_AOA_AllCultivars.csv"))

def file_uri(fname):
    return "file:///" + os.path.join(FIG_DIR, fname).replace("\\", "/")

# =========================================================================
# LATEX-ARTICLE CSS TEMPLATE FOR CHROME HEADLESS -> CLEAN JUSTIFIED Q1 PDF
# =========================================================================
LATEX_CSS = """
@page {
  size: A4 portrait;
  margin: 25mm 24mm 25mm 24mm;
  @bottom-center {
    content: counter(page);
    font-family: "Times New Roman", "Liberation Serif", Georgia, serif;
    font-size: 10pt;
    color: #222;
  }
}
* { box-sizing: border-box; }
body {
  font-family: "Times New Roman", "Liberation Serif", Georgia, serif;
  font-size: 11.1pt;
  line-height: 1.56;
  color: #111111;
  margin: 0;
  padding: 0;
}
.title-block {
  text-align: center;
  margin-bottom: 16pt;
}
.title-block h1 {
  font-size: 15.5pt;
  line-height: 1.28;
  font-weight: bold;
  margin: 0 0 10pt 0;
  color: #000000;
  text-align: center;
}
.authors {
  font-size: 11pt;
  margin: 0 0 6pt 0;
  text-align: center;
}
.affil {
  font-size: 9.3pt;
  line-height: 1.32;
  color: #222222;
  margin: 0 0 3pt 0;
  text-align: center;
}
.corresp {
  font-size: 9.3pt;
  color: #222222;
  margin: 3pt 0 0 0;
  text-align: center;
}
h2 {
  font-size: 12.2pt;
  font-weight: bold;
  margin: 15pt 0 5.5pt 0;
  color: #000000;
  page-break-after: avoid;
  break-after: avoid;
}
h3 {
  font-size: 10.8pt;
  font-weight: bold;
  margin: 11.5pt 0 4pt 0;
  color: #111111;
  page-break-after: avoid;
  break-after: avoid;
}
p {
  text-align: justify;
  text-justify: inter-word;
  hyphens: auto;
  margin: 0 0 7.2pt 0;
  orphans: 3;
  widows: 3;
}
p.noindent { text-indent: 0; }
.abstract-box {
  margin: 8pt 0 10pt 0;
}
.abstract-title {
  font-weight: bold;
  font-size: 11pt;
  margin: 0 0 4pt 0;
  text-align: left;
}
ul.highlights, ul.bullets {
  margin: 4pt 0 9pt 18pt;
  padding: 0;
}
ul.highlights li, ul.bullets li {
  text-align: justify;
  hyphens: auto;
  margin-bottom: 3.5pt;
}
.keywords {
  font-size: 10pt;
  margin: 6pt 0 12pt 0;
  text-align: justify;
}
.eq-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 9pt 0 9pt 0;
  page-break-inside: avoid;
  break-inside: avoid;
}
.eq-body {
  flex: 1;
  text-align: center;
  font-family: "Cambria Math", "Times New Roman", serif;
  font-size: 10.5pt;
}
.eq-num {
  width: 34pt;
  text-align: right;
  font-size: 10.3pt;
}
.frac {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  vertical-align: middle;
  margin: 0 2pt;
  font-size: 9.6pt;
  line-height: 1.1;
}
.frac .num { border-bottom: 0.75pt solid #111; padding: 0 3pt 1pt 3pt; }
.frac .den { padding: 1pt 3pt 0 3pt; }
.fig-wrap {
  margin: 11pt 0 12pt 0;
  text-align: center;
  page-break-inside: avoid;
  break-inside: avoid;
}
.fig-wrap img {
  max-width: 100%;
  height: auto;
  display: block;
  margin: 0 auto 5pt auto;
}
.fig-cap {
  font-size: 9.4pt;
  line-height: 1.32;
  text-align: justify;
  hyphens: auto;
  margin: 0;
  color: #111111;
}
.tbl-wrap {
  margin: 11pt 0 12pt 0;
  page-break-inside: avoid;
  break-inside: avoid;
}
.tbl-wrap.allow-break {
  page-break-inside: auto;
  break-inside: auto;
}
.tbl-cap {
  font-size: 9.4pt;
  line-height: 1.32;
  text-align: justify;
  margin: 0 0 4.5pt 0;
  page-break-after: avoid;
  break-after: avoid;
}
table.booktabs {
  width: 100%;
  border-collapse: collapse;
  font-size: 8.1pt;
  line-height: 1.22;
  border-top: 1.25pt solid #000000;
  border-bottom: 1.25pt solid #000000;
}
table.booktabs thead { display: table-header-group; }
table.booktabs thead th {
  font-weight: bold;
  padding: 4pt 3.2pt 3.5pt 3.2pt;
  border-bottom: 0.75pt solid #000000;
  vertical-align: bottom;
  background: transparent;
}
table.booktabs tbody td {
  padding: 2.7pt 3.2pt;
  vertical-align: top;
  border: none;
}
table.booktabs tbody tr { page-break-inside: avoid; break-inside: avoid; }
table.booktabs tbody tr.grp-sep td { border-top: 0.5pt solid #999999; padding-top: 3.5pt; }
table.booktabs th.L, table.booktabs td.L { text-align: left; }
table.booktabs th.R, table.booktabs td.R { text-align: right; white-space: nowrap; }
.ref-item {
  font-size: 9.4pt;
  line-height: 1.34;
  text-align: justify;
  padding-left: 20pt;
  text-indent: -20pt;
  margin: 0 0 4pt 0;
}
.page-break { page-break-before: always; break-before: page; }
"""

def html_table(caption, headers, rows, aligns, allow_break=False, sep_rows=None):
    cls = "tbl-wrap allow-break" if allow_break else "tbl-wrap"
    sep_set = set(sep_rows or [])
    ths = "".join(f'<th class="{a}">{h}</th>' for h, a in zip(headers, aligns))
    trs = []
    for idx_r, r in enumerate(rows):
        tr_cls = ' class="grp-sep"' if idx_r in sep_set else ""
        tds = "".join(f'<td class="{a}">{v}</td>' for v, a in zip(r, aligns))
        trs.append(f"<tr{tr_cls}>{tds}</tr>")
    return f"""
<div class="{cls}">
  <p class="tbl-cap">{caption}</p>
  <table class="booktabs">
    <thead><tr>{ths}</tr></thead>
    <tbody>{''.join(trs)}</tbody>
  </table>
</div>
"""

def html_fig(fname, caption, max_w="100%", max_h=None):
    st_extra = f"max-width:{max_w};" + (f"max-height:{max_h};width:auto;" if max_h else "")
    return f"""
<div class="fig-wrap">
  <img src="{file_uri(fname)}" style="{st_extra}" />
  <p class="fig-cap">{caption}</p>
</div>
"""

def render_pdf_chrome(html_str, html_path, pdf_path):
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_str)
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={os.path.abspath(pdf_path)}",
        "file:///" + os.path.abspath(html_path).replace("\\", "/"),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if res.returncode != 0 or not os.path.exists(pdf_path):
        raise RuntimeError(f"Chrome PDF failed for {pdf_path}: {res.stderr}")
    print(f"Compiled clean LaTeX-style PDF: {pdf_path} ({os.path.getsize(pdf_path)/1024:.0f} KB)")

# =========================================================================
# WORD DOCX HELPER (JUSTIFIED TIMES NEW ROMAN + BOOKTABS + PAGE NUMBERS)
# =========================================================================
def setup_latex_docx():
    doc = docx.Document()
    for s in doc.sections:
        s.top_margin = Inches(0.92)
        s.bottom_margin = Inches(0.95)
        s.left_margin = Inches(0.88)
        s.right_margin = Inches(0.88)
        ft = s.footer
        fp = ft.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = fp.add_run()
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10)
        fld_b = OxmlElement("w:fldChar"); fld_b.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
        fld_s = OxmlElement("w:fldChar"); fld_s.set(qn("w:fldCharType"), "separate")
        fld_e = OxmlElement("w:fldChar"); fld_e.set(qn("w:fldCharType"), "end")
        r1._r.append(fld_b); r1._r.append(instr); r1._r.append(fld_s); r1._r.append(fld_e)

    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(10.5)
    st.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    st.paragraph_format.line_spacing = 1.25
    st.paragraph_format.space_after = Pt(6)
    for lvl, sz in [(1, 12.2), (2, 10.8)]:
        h = doc.styles[f"Heading {lvl}"]
        h.font.name = "Times New Roman"
        h.font.size = Pt(sz)
        h.font.bold = True
        h.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.space_before = Pt(12 if lvl == 1 else 9)
        h.paragraph_format.space_after = Pt(4)
    return doc

def docx_title(doc, title, authors, affils, corresp):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(title); r.bold = True; r.font.size = Pt(15); r.font.name = "Times New Roman"
    pa = doc.add_paragraph()
    pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pa.paragraph_format.space_after = Pt(5)
    ra = pa.add_run(authors); ra.font.size = Pt(11); ra.font.name = "Times New Roman"
    for af in affils:
        pf = doc.add_paragraph()
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.paragraph_format.space_after = Pt(2)
        rf = pf.add_run(af); rf.font.size = Pt(9.2); rf.font.name = "Times New Roman"
    if corresp:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_after = Pt(10)
        rc = pc.add_run(corresp); rc.font.size = Pt(9.2); rc.font.name = "Times New Roman"

def docx_p(doc, txt, bold_prefix=None, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    if bold_prefix:
        rb = p.add_run(bold_prefix); rb.bold = True; rb.font.name = "Times New Roman"
    r = p.add_run(txt); r.font.name = "Times New Roman"
    if italic:
        r.italic = True
    return p

def docx_bullet(doc, bold_prefix, txt):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix); rb.bold = True; rb.font.name = "Times New Roman"
    r = p.add_run(txt); r.font.name = "Times New Roman"
    return p

def docx_booktabs_table(doc, caption, headers, rows, aligns):
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pc.paragraph_format.keep_with_next = True
    pc.paragraph_format.space_before = Pt(8)
    pc.paragraph_format.space_after = Pt(3)
    rc = pc.add_run(caption); rc.font.size = Pt(9.4); rc.font.name = "Times New Roman"

    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="none"/><w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))
    tr0 = tbl.rows[0]
    tr0._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    tr0._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    for j, h_t in enumerate(headers):
        c = tr0.cells[j]; c.text = ""
        c._tc.get_or_add_tcPr().append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders>'
        ))
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if aligns[j] == "L" else WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
        r = p.add_run(str(h_t)); r.bold = True; r.font.size = Pt(8.1); r.font.name = "Times New Roman"

    for row_vals in rows:
        tr = tbl.add_row()
        tr._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, v in enumerate(row_vals):
            c = tr.cells[j]; c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if aligns[j] == "L" else WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(1.5); p.paragraph_format.space_after = Pt(1.5)
            r = p.add_run(str(v)); r.font.size = Pt(7.9); r.font.name = "Times New Roman"
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

def docx_fig(doc, fname, caption, width_in=6.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(os.path.join(FIG_DIR, fname), width=Inches(width_in))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pc.paragraph_format.space_after = Pt(9)
    rc = pc.add_run(caption); rc.font.size = Pt(9.2); rc.font.name = "Times New Roman"

# =========================================================================
# PROGRAMMATICALLY BUILD ALL 9 MAIN-TEXT TABLES FROM CANONICAL CSVs
# =========================================================================

# Table 1: Factorial Experimental Design & Climate/Soil/CO2 Specification
t1_hdr = ["Factorial Dimension", "Levels", "Specification and Forcing Details"]
t1_aln = ["L", "R", "L"]
t1_rows = [
    ["Soil–climate profiles", "60", "Spatially stratified across Lowland (<1,200 m; P100–P119, n = 20), Midland (1,200–1,850 m; P120–P139, n = 20), and Highland (≥1,850 m; P140–P159, n = 20); SoilGrids v2.0 (1 km, 0–200 cm 4-horizon profile) with Saxton–Rawls hydraulic limits."],
    ["Crops and cultivars", "6", "Maize (3): commercial hybrids Dekalb_XL82 and GH_5009, open-pollinated local check malawi_local. Sorghum (3): hybrid Buster, short-duration early, and intermediate-duration medium."],
    ["Management regimes", "3", "Default diagnostic baseline; fixed sowing on day of year (DOY) 135 (15 May); adapted rainfall- and soil-moisture-triggered sowing (identical 15 March–15 June window for both crops, 7-day rain ≥25 mm and ESW ≥30 mm, mean Midland DOY 83–86; MustSow = no). Identical urea application (15 + 15 = 30 kg N ha⁻¹) in both maize regimes; unfertilised (0 kg N ha⁻¹ effective) in the primary sorghum archive due to a non-coupled fertiliser manager template fault (coupled 30 kg N ha⁻¹ sorghum sensitivity audited in Tema et al., in review); adapted and fixed differ strictly in sowing date. Continuous 30-year soil water and N carry-over (no annual 1 January reset)."],
    ["Climate windows (30 yr)", "4", "Historical baseline (1985–2014: CHIRPS v2.0 rainfall, CHIRTS-daily Tmax, ERA5-Land Tmin, Hargreaves solar radiation held near-constant at 18.7–20.1 MJ m⁻² d⁻¹, NASA POWER-referenced vapour pressure; zero Tmax < Tmin inversions across all 240 files) and six-GCM NASA NEX-GDDP-CMIP6 quantile-mapped daily ensembles (inflating wet-day frequency to 64%–76% vs. 24%–35% in single GCMs) for SSP5-8.5 mid-century (2030–2059), SSP2-4.5 end-century (2070–2099), and SSP5-8.5 end-century (2070–2099), audited against 4,320 full 30-year individual-GCM runs (60 profiles × 6 GCMs × 2 end-century periods × 2 managements × {Maize 30 N, Sorghum 0 N, Sorghum 30 N})."],
    ["Atmospheric [CO₂]", "1", "Held at APSIM NextGen's constant ambient default (~350 ppm; build 2026.11.8146.0) across all horizons so projected climate contrasts isolate thermal and hydrological forcing without elevated-CO₂ assumptions."],
    ["Total simulation archive", "4,320", "Balanced primary factorial (60 × 6 × 3 × 4 = 4,320 thirty-year daily runs; 2,160 maize, 2,160 sorghum; 129,600 annual harvests; zero missing runs), audited alongside 4,320 full 30-year individual-GCM runs from the companion study (Tema et al., in review)."],
]

# Table 2: 4 Distinct ML Model Families + 2 Ensembles Multi-Metric Benchmark (LOPO-CV + Hold-Out)
short_model = {
    "Histogram Gradient Boosting (HGB)": "HGB (Boosted Trees)",
    "Random Forest (RF)": "RF (Bagged Trees)",
    "Extremely Randomized Trees (ET)": "ET (Extra-Trees)",
    "Multi-Layer Perceptron Neural Net (MLP)": "MLP (Neural Net)",
    "4-Model Multi-Family Ensemble (HGB+RF+ET+MLP)": "Ens-4 (HGB+RF+ET+MLP)",
    "Tree-Boosted Ensemble (HGB+ET)": "HGB+ET (Tree Ens.)",
}
ci_map = {r.Model: r for _, r in q1_ci.iterrows()}
t2_hdr = ["Model Family & Split", "R² [95% CI]", "RMSE", "MAE", "Bias", "d", "KGE", "Freq R²", "ECE", "ROC", "PR", "F1", "MCC"]
t2_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t2_rows = []
# Panel A (PRIMARY MAPPING BENCHMARK): 5-Block Contiguous Geographic Spatial-Block CV (n = 4,320)
sb_name_map = {
    "HGB": "HGB (Boosted Trees)", "RF": "RF (Bagged Trees)", "ET": "ET (Extra-Trees)",
    "MLP": "MLP (Neural Net)", "Ens-4": "Ens-4 (HGB+RF+ET+MLP)",
}
for _, r in q1_sb.iterrows():
    t2_rows.append([
        f"{sb_name_map[r.Model]} [5-Block CV]",
        f"{r.Yield_R2:.3f}",
        f"{r.Yield_RMSE:.0f}",
        f"{r.Yield_MAE:.0f}",
        f"{r.Yield_Bias:+.0f}",
        f"{r.Willmott_d:.3f}",
        f"{r.KGE:.3f}",
        f"{r.Freq_R2:.3f}",
        f"{r.Freq_ECE:.3f}",
        f"{r.ROC_AUC:.3f}",
        f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}",
        f"{r.MCC:.3f}",
    ])
# Panel B: 60-Profile LOPO-CV (n = 4,320)
for m_full, m_lbl in short_model.items():
    r = q1_bench[(q1_bench.Model == m_full) & (q1_bench.Validation == "60-Profile LOPO-CV")].iloc[0]
    rc = ci_map[m_full]
    t2_rows.append([
        f"{m_lbl} [LOPO]",
        f"{r.Yield_R2:.3f} {rc.R2_CI95}",
        f"{r.Yield_RMSE:.0f}",
        f"{r.Yield_MAE:.0f}",
        f"{r.Yield_Bias:+.0f}",
        f"{r.Willmott_d:.3f}",
        f"{r.KGE:.3f}",
        f"{r.Freq_R2:.3f}",
        f"{r.Freq_ECE:.3f}",
        f"{r.ROC_AUC:.3f}",
        f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}",
        f"{r.MCC:.3f}",
    ])
# Panel C: 12-Profile Unseen Hold-Out (n = 864)
for m_full, m_lbl in short_model.items():
    r = q1_bench[(q1_bench.Model == m_full) & (q1_bench.Validation == "12-Profile Unseen Hold-Out")].iloc[0]
    t2_rows.append([
        f"{m_lbl} [Hold-Out]",
        f"{r.Yield_R2:.3f}",
        f"{r.Yield_RMSE:.0f}",
        f"{r.Yield_MAE:.0f}",
        f"{r.Yield_Bias:+.0f}",
        f"{r.Willmott_d:.3f}",
        f"{r.KGE:.3f}",
        f"{r.Freq_R2:.3f}",
        f"{r.Freq_ECE:.3f}",
        f"{r.ROC_AUC:.3f}",
        f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}",
        f"{r.MCC:.3f}",
    ])

# Table 3: 3x4 Baseline, Predictor Ablation, & Spatial Leakage Matrix
a5_4320 = a5_abl[a5_abl.Archive == "Complete_4320"]
t3_hdr = ["Model Specification", "Validation Scheme", "n runs", "R²", "RMSE", "Bias", "ROC-AUC", "PR-AUC", "Brier"]
t3_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
t3_rows = [[r.Model.replace("3. Multi-model ensemble, all 70 features (+RS/Topo)", "3. Full 70-var ensemble (+RS/Topo)"), r.Validation, f"{int(r.n_runs):,}", f"{r.R2:.3f}", f"{r.RMSE:.0f}", f"{r.Bias:+.0f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}", f"{r.Brier:.3f}"] for _, r in a5_4320.iterrows()]

# Table 4: Complete 19-Stratum Subgroup Performance (60-Profile LOPO-CV, Pure-APSIM HGB)
t4_hdr = ["Dimension", "Stratum", "n", "Ann. Fail %", "R²", "RMSE", "MAE", "Bias", "d", "ECE", "ROC", "PR", "F1", "MCC"]
t4_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t4_rows = []
t4_seps = []
prev_g = None
for idx_s, r in q1_sub.iterrows():
    if prev_g is not None and r.Group != prev_g:
        t4_seps.append(len(t4_rows))
    prev_g = r.Group
    st_lbl = r.Stratum.replace("ssp245_end", "SSP2-4.5 end").replace("ssp585_mid", "SSP5-8.5 mid").replace("ssp585_end", "SSP5-8.5 end").replace("baseline", "Baseline (1985–2014)").replace("adapted", "Adapted sowing (rain-triggered)").replace("default", "Default practice").replace("fixed", "Fixed sowing (DOY 135)")
    t4_rows.append([
        r.Group, st_lbl, f"{int(r.n):,}", f"{r.AnnShortfall_pct:.1f}%",
        f"{r.R2:.3f}", f"{r.RMSE:.0f}", f"{r.MAE:.0f}", f"{r.Bias:+.0f}",
        f"{r.Willmott_d:.3f}", f"{r.Freq_ECE:.3f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}", f"{r.MCC:.3f}",
    ])

# Table 5: Four-Model Hold-Out Climate-Change Signal (Delta-Y, n = 648 pairs on 4,320)
t5_hdr = ["Model Family", "Pairs (n)", "APSIM ΔY", "Surr. ΔY", "OLS Slope", "Pearson r", "Corr. R²", "RMSE_ΔY", "Sign Agree", "Sign (|ΔY| ≥ 100)"]
t5_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t5_rows = [[
    short_model.get(r.Model, r.Model), int(r.n_pairs), f"{r.Mean_dY_APSIM:+.1f}", f"{r.Mean_dY_Surr:+.1f}",
    f"{r.OLS_Slope:.3f}", f"{r.Pearson_r:.3f}", f"{r.Corr_R2:.3f}", f"{r.RMSE_dY:.1f}",
    f"{r.Sign_Agree_pct:.1f}%", f"{r.Sign_Agree_ge100_pct:.1f}%",
] for _, r in q1_chg.iterrows()]

# Table 6: OOF vs. Hold-Out Bias Decomposition & P103 Sensitivity (Clean 4,320 + Site-Draw Audit)
t6b_hdr = ["Evaluation Split & Specification", "Sites", "Runs", "Fail %", "Yield R² [95% CI]", "RMSE", "Bias", "ROC", "PR", "Prec / Rec"]
t6b_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t6b_rows = [
    ["48-Profile OOF (Pure-APSIM HGB, training partition)", "48", "3,456", "12.9%", "0.886", "420", "−23", "0.95", "0.80", "0.74 / 0.73"],
    ["12-Profile Hold-Out (70-var + auxiliary covariates)", "12", "864", "22.8%", "0.856", "473", "−268", "0.96", "0.87", "0.80 / 0.76"],
    ["12-Profile Hold-Out (Pure-APSIM HGB, 20-var spatial)", "12", "864", "22.8%", "0.914", "364", "−150", "0.98", "0.93", "0.89 / 0.85"],
    ["60-Profile LOPO-CV (Complete 4,320, 25-var APSIM)", "60", "4,320", "14.6%", "0.904 [0.850, 0.937]", "383", "+5", "0.96", "0.81", "0.73 / 0.81"],
    ["59-Profile LOPO-CV (Complete 4,320, excl. P103)", "59", "4,248", "13.2%", "0.895 [0.837, 0.932]", "384", "+7", "0.95", "0.75", "0.70 / 0.79"],
    ["60-Profile LOPO-CV (Complete 4,320, 20-var spatial)", "60", "4,320", "14.6%", "0.910 [0.858, 0.941]", "371", "+7", "0.97", "0.87", "0.67 / 0.90"],
]

# Table 6 (P2-T1): Full 7-Step Profile-to-Map Gap Decomposition across ALL 6 Reference Strata (replaces old Table 7; hold-out Table 6 moved to Supplement Table S8 per P2-T6b!)
t6_hdr = ["Crop (Cultivar)", "Zone", "(1) APSIM Ens-6", "(2) APSIM 6-GCM [Range]", "(3) LOPO Prof20", "(4) Surr. Ras@P20", "(5) Unw. Ras AOA", "(6) SPAM Ras AOA", "(7) APSIM SPAM-Wt"]
t6_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
t6_rows = []
for _, r in v3_t1.iterrows():
    cl = f"{r.Crop} ({r.Cultivar})"
    s6 = "0.0%" if abs(r.S6_Surr_SPAMRas_AOA) < 0.05 else f"{r.S6_Surr_SPAMRas_AOA:+.1f}%"
    t6_rows.append([
        cl, r.Zone,
        f"{r.S1_APSIM_Ens6:+.1f}%",
        r.S2_APSIM_6GCM,
        f"{r.S3_LOPO_Prof20:+.1f}%",
        f"{r.S4_Surr_RasAtProf20:+.1f}%",
        f"{r.S5_Surr_UnwRas_AOA:+.1f}%",
        s6,
        f"{r.S7a_APSIM_SPAMWt:+.1f}%",
    ])

# Table 7: Top-10 Within-Crop Grouped Out-of-Fold Permutation Importance (Plain Names!)
plain_names = {
    "Cultivar_Name": "Cultivar identity",
    "Soil_Mean_BD": "Root-zone bulk density (0–200 cm)",
    "GS_Radn_Mean_MJ": "Growing-season solar radiation",
    "elevation_m": "Site elevation",
    "Management": "Sowing management rule (adapted vs. fixed)",
    "Onset_Rain_MAM_mm": "March–May onset rainfall",
    "Soil_Mean_Sand_pct": "Root-zone sand fraction",
    "GS_Rain_MJJAS_mm": "May–September seasonal rainfall",
    "Annual_Rain_mm": "Annual total rainfall",
    "Soil_Mean_pH": "Root-zone soil pH",
    "GS_Tmin_Mean_C": "Growing-season minimum temperature",
    "Soil_Mean_OC_pct": "Root-zone organic carbon",
    "GS_Tmean_C": "Growing-season mean temperature",
    "Soil_Mean_KS": "Saturated hydraulic conductivity",
}
t7_hdr = ["Rank", "Maize Predictor (n = 2,160)", "Maize ΔRMSE ± SD (kg ha⁻¹)", "Sorghum Predictor (n = 2,160)", "Sorghum ΔRMSE ± SD (kg ha⁻¹)"]
t7_aln = ["R", "L", "R", "L", "R"]
t7_rows = []
for i in range(10):
    rm = imp_df[imp_df.Crop == "Maize"].iloc[i]
    rs = imp_df[imp_df.Crop == "Sorghum"].iloc[i]
    t7_rows.append([i + 1, plain_names.get(rm.Predictor, rm.Predictor), f"{rm.Delta_RMSE_kgha:.0f} ± {rm.Fold_SD_kgha:.0f}", plain_names.get(rs.Predictor, rs.Predictor), f"{rs.Delta_RMSE_kgha:.0f} ± {rs.Fold_SD_kgha:.0f}"])

# Table 8 (was Table 9): MapSPAM 2020 Cropland-Weighted Yield LEVELS & Shortfall Risk Inside AOA (per P2-T1d: mapped % changes NOT reported as primary climate-change results; Table 6 holds change!)
t9_in = t9_df[(t9_df.Domain == "Inside AOA") & (t9_df.Cultivar.isin(["Dekalb_XL82", "early"])) & (~t9_df.Zone.str.contains("Lowland:"))]
t8_hdr = ["Crop", "Cultivar", "Elevation Zone", "AOA Area (ha)", "Base Yield", "SSP5-8.5 Yield", "Mean Shortfall %", "Cropland p ≥ 0.30"]
t8_aln = ["L", "L", "L", "R", "R", "R", "R", "R"]
t8_rows = [[r.Crop, r.Cultivar, r.Zone, f"{r.Cropland_ha:,.0f}", f"{r.CropWt_Base_kgha:,.0f}", f"{r.CropWt_SSP585_kgha:,.0f}", f"{r.CropWt_MeanShortfallProb_Base_pct:.1f}% → {r.CropWt_MeanShortfallProb_SSP585_pct:.1f}%", f"{r.CropWt_RiskArea_ge30_Base_pct:.1f}% → {r.CropWt_RiskArea_ge30_SSP585_pct:.1f}%"] for _, r in t9_in.iterrows()]

# Table 9 (was Table 10): Six-Cultivar Basin-Wide Cropland Sensitivity Inside AOA (levels & shortfall risk)
t8_in = t8_df[t8_df.Domain == "Inside AOA"]
t9_hdr = ["Crop", "Cultivar", "AOA Area (ha)", "Baseline", "SSP2-4.5 End", "SSP5-8.5 Mid", "SSP5-8.5 End", "Mean Shortfall %", "Risk Area p ≥ 0.30"]
t9_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
t9_rows = [[r.Crop, r.Cultivar, f"{r.Cropland_ha:,.0f}", f"{r.CropWt_Base:,.0f}", f"{r.CropWt_SSP245_end:,.0f}", f"{r.CropWt_SSP585_mid:,.0f}", f"{r.CropWt_SSP585_end:,.0f}", f"{r.CropWt_MeanAnnShortfall_Base_pct:.1f}% → {r.CropWt_MeanAnnShortfall_SSP585_pct:.1f}%", f"{r.CropWt_RiskArea_ge30pct_Base_pct:.1f}% → {r.CropWt_RiskArea_ge30pct_SSP585_pct:.1f}%"] for _, r in t8_in.iterrows()]

# Table 10: Raster-Consistent Hectare & Percentage Threshold Sensitivity (100.0% IDENTICAL TO TABLE 9 AT 2,500 / tau=0.30!)
t11_hdr = ["Crop (Cultivar)", "Threshold (kg ha⁻¹)", "Cutoff τ", "Lowland ha (%)", "Midland ha (%)", "Highland ha (%)", "Basin AOA ha (%)"]
t11_aln = ["L", "R", "R", "R", "R", "R", "R"]
t11_rows = []
t11_seps = []
ha_ssp = q1_ha[q1_ha.Scenario == "ssp585_end"]
for cr, clbl, tot_cr in [("Maize", "Maize (Dekalb_XL82)", 198955.0), ("Sorghum", "Sorghum (early)", 90483.0)]:
    if t11_rows:
        t11_seps.append(len(t11_rows))
    for thr in [2000, 2500, 3000]:
        for tau in [0.20, 0.30, 0.40, 0.44]:
            if thr in [2000, 3000] and tau in [0.20, 0.40]:
                continue  # keep main table compact while showing full 0.20/0.30/0.40/0.44 at 2,500 and both 0.30 & 0.44 at 2,000/3,000
            sub = ha_ssp[(ha_ssp.Crop == cr) & (ha_ssp.Threshold_kgha == thr) & (ha_ssp.Tau == tau)].set_index("Zone")
            lo_h, lo_p = sub.loc["Lowland", "Flagged_ha"], sub.loc["Lowland", "Flagged_pct"]
            mi_h, mi_p = sub.loc["Midland", "Flagged_ha"], sub.loc["Midland", "Flagged_pct"]
            hi_h, hi_p = sub.loc["Highland", "Flagged_ha"], sub.loc["Highland", "Flagged_pct"]
            bt_h = lo_h + mi_h + hi_h
            bt_p = 100.0 * bt_h / tot_cr
            tau_lbl = f"{tau:.2f}*" if tau == 0.44 else (f"{tau:.2f}†" if (thr == 2500 and tau == 0.30) else f"{tau:.2f}")
            t11_rows.append([
                clbl, f"{thr:,}", tau_lbl,
                f"{lo_h:,.0f} ({lo_p:.1f}%)",
                f"{mi_h:,.0f} ({mi_p:.1f}%)",
                f"{hi_h:,.0f} ({hi_p:.1f}%)",
                f"{bt_h:,.0f} ({bt_p:.1f}%)",
            ])

# =========================================================================
# PEER-REVIEWED Q1 REFERENCES (32 COMPLETE CITATIONS WITH DOIs)
# =========================================================================
REFS_FULL = [
    "Abdisa, T. B., Diga, G. M., & Tolessa, A. R. (2022). Impact of climate variability on rain-fed maize and sorghum yield among smallholder farmers. Cogent Food & Agriculture, 8(1), 2057656. https://doi.org/10.1080/23311932.2022.2057656",
    "Abera, K., Crespo, O., Seid, J., & Mequanint, F. (2018). Simulating the impact of climate change on maize production in Ethiopia, East Africa. Environmental Systems Research, 7, 4. https://doi.org/10.1186/s40068-018-0107-z",
    "Abera, K., Gayler, S., Piepho, H.-P., & Streck, T. (2025). Spatiotemporal climatic signals in cereal yield variability and trends in Ethiopia. Scientific Reports, 15. https://doi.org/10.1038/s41598-025-23452-7",
    "Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998). Crop evapotranspiration: Guidelines for computing crop water requirements. FAO Irrigation and Drainage Paper 56, Food and Agriculture Organization of the United Nations, Rome.",
    "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324",
    "Chicco, D., & Jurman, G. (2020). The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation. BMC Genomics, 21, 6. https://doi.org/10.1186/s12864-019-6413-7",
    "de Bruin, S., Brus, D. J., Heuvelink, G. B. M., van Ebbenhorst Tengbergen, T., & Wadoux, A. M. J.-C. (2022). Dealing with clustered samples for assessing map accuracy by cross-validation. Ecological Informatics, 69, 101665. https://doi.org/10.1016/j.ecoinf.2022.101665",
    "Farr, T. G., Rosen, P. A., Caro, E., Crippen, R., Duren, R., Hensley, S., et al. (2007). The Shuttle Radar Topography Mission. Reviews of Geophysics, 45, RG2004. https://doi.org/10.1029/2005RG000183",
    "Folberth, C., Baklanov, A., Khabarov, N., Oberleitner, T., Balkovič, J., & Skalský, R. (2025). CROMES v1.0: A flexible CROp Model Emulator Suite for climate impact assessment. Geoscientific Model Development, 18(17), 5759–5779. https://doi.org/10.5194/gmd-18-5759-2025",
    "Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. Annals of Statistics, 29(5), 1189–1232. https://doi.org/10.1214/aos/1013203451",
    "Funk, C., Peterson, P., Landsfeld, M., Pedreros, D., Verdin, J., Shukla, S., et al. (2015). The climate hazards infrared precipitation with stations—a new environmental record for monitoring extremes. Scientific Data, 2, 150066. https://doi.org/10.1038/sdata.2015.66",
    "Funk, C., Peterson, P., Peterson, S., Shukla, S., Davenport, F., Michaelsen, J., et al. (2019). A high-resolution 1983–2016 Tmax climate data record based on infrared temperatures and stations by the Climate Hazard Center. Journal of Climate, 32(17), 5639–5658. https://doi.org/10.1175/JCLI-D-18-0698.1",
    "Geurts, P., Ernst, D., & Wehenkel, L. (2006). Extremely randomized trees. Machine Learning, 63(1), 3–42. https://doi.org/10.1007/s10994-006-6226-1",
    "Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On calibration of modern neural networks. Proceedings of the 34th International Conference on Machine Learning (PMLR), 70, 1321–1330.",
    "Gupta, H. V., Kling, H., Yilmaz, K. K., & Martinez, G. F. (2009). Decomposition of the mean squared error and NSE performance criteria: Implications for improving hydrological modelling. Journal of Hydrology, 377(1–2), 80–91. https://doi.org/10.1016/j.jhydrol.2009.08.003",
    "Hengl, T., Mendes de Jesus, J., Heuvelink, G. B. M., Ruiperez Gonzalez, M., Kilibarda, M., Blagotić, A., et al. (2017). SoilGrids250m: Global gridded soil information based on machine learning. PLoS ONE, 12(2), e0169748. https://doi.org/10.1371/journal.pone.0169748",
    "Holzworth, D., Huth, N. I., Fainges, J., Brown, H., Zurcher, E., Cichota, R., et al. (2018). APSIM Next Generation: Overcoming challenges in modernising a farming systems model. Environmental Modelling & Software, 103, 43–51. https://doi.org/10.1016/j.envsoft.2018.02.002",
    "International Food Policy Research Institute (IFPRI). (2024). Global Spatially-Disaggregated Crop Production Statistics Data for 2020, Version 2.0 (MapSPAM 2020 V2R0). Harvard Dataverse. https://doi.org/10.7910/DVN/SWPENT",
    "Karasiak, N., Dejoux, J.-F., Monteil, C., & Sheeren, D. (2022). Spatial dependence between training and test sets: Another pitfall of classification accuracy assessment in remote sensing. Machine Learning, 111, 2715–2740. https://doi.org/10.1007/s10994-021-05972-1",
    "Kassaye, A. Y., Shao, G., Wang, X., Shifaw, E., & Wu, S. (2021). Impact of climate change on the staple food crops yield in Ethiopia: Implications for food security. Theoretical and Applied Climatology, 145, 327–343. https://doi.org/10.1007/s00704-021-03635-8",
    "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems, 30, 3146–3154.",
    "Kingma, D. P., & Ba, J. (2015). Adam: A method for stochastic optimization. International Conference on Learning Representations (ICLR 2015).",
    "Meyer, H., Reudenbach, C., Wöllauer, S., & Nauss, T. (2019). Importance of spatial predictor variable selection in machine learning applications – Moving from data reproduction to spatial prediction. Ecological Modelling, 411, 108815. https://doi.org/10.1016/j.ecolmodel.2019.108815",
    "Meyer, H., & Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. Methods in Ecology and Evolution, 12(9), 1620–1633. https://doi.org/10.1111/2041-210X.13650",
    "Mohammed, A., & Misganaw, A. (2022). Modeling future climate change impacts on sorghum (Sorghum bicolor) production with best management options in Amhara Region, Ethiopia. CABI Agriculture and Bioscience, 3, 22. https://doi.org/10.1186/s43170-022-00092-9",
    "Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., Albergel, C., Arduini, G., Balsamo, G., et al. (2021). ERA5-Land: A state-of-the-art global reanalysis dataset for land applications. Earth System Science Data, 13, 4349–4383. https://doi.org/10.5194/essd-13-4349-2021",
    "Poggio, L., de Sousa, L. M., Batjes, N. H., Heuvelink, G. B. M., Kempen, B., Ribeiro, E., & Rossiter, D. (2021). SoilGrids 2.0: Producing soil information for the globe with quantified spatial uncertainty. SOIL, 7(1), 217–240. https://doi.org/10.5194/soil-7-217-2021",
    "Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929. https://doi.org/10.1111/ecog.02881",
    "Saxton, K. E., & Rawls, W. J. (2006). Soil water characteristic estimates by texture and organic matter for hydrologic solutions. Soil Science Society of America Journal, 70(5), 1569–1578. https://doi.org/10.2136/sssaj2005.0117",
    "Schratz, P., Muenchow, J., Iturritxa, E., Richter, J., & Brenning, A. (2019). Hyperparameter tuning and performance assessment of statistical and machine-learning algorithms using spatial data. Ecological Modelling, 406, 109–120. https://doi.org/10.1016/j.ecolmodel.2019.06.002",
    "Shahhosseini, M., Hu, G., Huber, I., & Archontoulis, S. V. (2021). Coupling machine learning and crop modeling improves crop yield prediction in the US Corn Belt. Scientific Reports, 11, 1606. https://doi.org/10.1038/s41598-020-80820-1",
    "Tema, W. M., Guadie, A., Zerga, A., & Boucika, H. (in review). Climate-change impacts and adaptation of maize and sorghum across agro-ecological zones of the Omo-Gibe Basin, Ethiopia: a spatially explicit APSIM NextGen assessment.",
    "Thomas, T. S., Dorosh, P. A., & Robertson, R. D. (2019). Climate change impacts on crop yields in Ethiopia. ESSP Working Paper 130. International Food Policy Research Institute.",
    "Thrasher, B., Wang, W., Michaelis, A., Melton, F., Lee, T., & Nemani, R. (2022). NASA Global Daily Downscaled Projections, CMIP6. Scientific Data, 9, 262. https://doi.org/10.1038/s41597-022-01393-4",
    "Wadoux, A. M. J.-C., Heuvelink, G. B. M., de Bruin, S., & Brus, D. J. (2021). Spatial cross-validation is not the right way to evaluate map accuracy. Ecological Modelling, 457, 109692. https://doi.org/10.1016/j.ecolmodel.2021.109692",
    "Wakjira, M. T., Peleg, N., Six, J., & Molnar, P. (2025). Green water availability and water-limited crop yields under a changing climate in Ethiopia. Hydrology and Earth System Sciences, 29, 863–886. https://doi.org/10.5194/hess-29-863-2025",
    "Willmott, C. J. (1981). On the validation of models. Physical Geography, 2(2), 184–194. https://doi.org/10.1080/02723646.1981.10642213",
    "Xiao, L., Wang, G., Zhou, H., Jin, X., & Luo, Z. (2022). Coupling agricultural system models with machine learning to facilitate regional predictions of management practices and crop production. Environmental Research Letters, 17, 114027. https://doi.org/10.1088/1748-9326/ac9c71",
]

# =========================================================================
# 20-PAGE Q1 PAPER 2 MANUSCRIPT CONTENT (100% CONSISTENT WITH ALL AUDITS)
# =========================================================================
MS_TITLE = "Spatial Upscaling and Yield-Shortfall Risk Zoning of Process-Based Maize and Sorghum Simulations Across the Omo–Gibe Basin, Ethiopia"
MS_AUTHORS = "Wallelgn Melese Tema¹*, Eben Afrifa-Yamoah²"
MS_AFFILS = [
    "¹ Pan African University Institute of Water and Energy Sciences (including Climate Change) (PAUWES), Abou Bekr Belkaïd University of Tlemcen, B.P. 119, Pôle Chetouane, 13000 Tlemcen, Algeria",
    "² School of Science, Edith Cowan University, 270 Joondalup Drive, Joondalup, WA 6027, Australia",
]
MS_CORRESP = "*Corresponding author: hanielcj1234@gmail.com"

MS_ABSTRACT = (
    "We benchmark four machine-learning families—Histogram Gradient Boosting (HGB), Random Forest (RF), Extremely Randomized Trees (ET), and a regularized Multi-Layer Perceptron (MLP)—plus two ensembles (Ens-4, HGB+ET) across 18 metrics on a shared 4,320-run (129,600 site-year) APSIM NextGen archive across 60 Omo–Gibe Basin profiles, audited against 4,320 full 30-year individual-GCM runs (Tema et al., in review). "
    "Models directly predict 30-year mean dry grain yield and empirical annual shortfall probability (fraction of years <2,500 kg ha⁻¹) without post-hoc calibration. "
    "Under our primary spatial-extrapolation benchmark—5-block contiguous spatial-block CV—HGB (R² = 0.644, RMSE = 739 kg ha⁻¹; nested-tuned 0.638), Ens-4 (0.632), and ET (0.619) are comparable (paired cluster 95% CIs include zero), each outperforming RF (0.572) and MLP (0.485). "
    "Under 60-profile leave-one-profile-out CV (LOPO-CV), HGB reaches R² = 0.910 (RMSE = 371 kg ha⁻¹, ECE = 0.008), whereas random CV inflates R² to 0.95–0.98 via site leakage and adding 45 non-APSIM covariates degrades generalization (LOPO R² 0.910 → 0.882). "
    "Inside a 60-profile Area of Applicability (86.9% basin area; >93.9% MapSPAM 2020 V2R0 cropland), SSP5-8.5 risk zoning at τ = 0.30 flags 84 ha (0.04%) of adapted hybrid maize at 2,500 kg ha⁻¹ (0 ha at 2,000; 9,121 ha at 3,000) versus 10,647 ha (11.8%) of unfertilised early sorghum (1,496 ha at 2,000; 47,057 ha [52.0%] at 3,000; 5,303 ha at nested-CV τ = 0.44), 91% in Midland and Highland. "
    "Inheriting Paper 1's uncalibrated cultivars (exceeding administrative yields), ensemble-mean forcing, and constant ~350 ppm CO₂, mapped risk represents conditional scenario risk rather than forecasts."
)

MS_HIGHLIGHTS = [
    "Four ML families (HGB, RF, ET, MLP) and two ensembles are evaluated across 18 metrics on 4,320 APSIM NextGen runs (129,600 site-years) and 4,320 full 30-year single-GCM runs.",
    "Under 5-block spatial-block CV (primary mapping benchmark), HGB (R² = 0.644), Ens-4 (0.632), and ET (0.619) are comparable (paired CIs overlap zero) and outperform RF (0.572) and MLP (0.485); random CV inflates R² to 0.95–0.98.",
    "Adding 45 non-APSIM remote-sensing, land-cover, and neighbour covariates degrades out-of-profile transferability (LOPO R² 0.910 → 0.882; hold-out 0.907 → 0.856).",
    "Direct 30-year annual shortfall regression (<2,500 kg ha⁻¹) achieves LOPO ECE = 0.008 without post-hoc calibration; single-GCM forcing raises profile-level shortfall frequency by +8.6 pp (maize) and +10.3 pp (sorghum).",
    "Inside the 60-profile AOA (86.9% basin; >93.9% cropland), flagged SSP5-8.5 cropland spans 0–9,121 ha (maize; 84 ha at 2,500 kg ha⁻¹) and 1,496–47,057 ha (sorghum; 10,647 ha at 2,500 kg ha⁻¹) across 2,000–3,000 kg ha⁻¹ benchmarks.",
]

MS_SECTIONS = [
    ("1 Introduction", [
        ("p", "Rainfed maize (Zea mays L.) and sorghum (Sorghum bicolor (L.) Moench) form the backbone of smallholder caloric security and rural livelihoods across southwestern Ethiopia. Within the Omo–Gibe Basin, rapid elevation transitions from <400 m on the semi-arid lower-Omo rift floor to >3,000 m in the cool northern highlands compress sharply contrasting thermal, radiative, moisture, and edaphic regimes across short geographic distances. Process-based cropping-systems models such as APSIM NextGen (Holzworth et al., 2018) mechanistically simulate daily phenological development, canopy radiation interception, root-zone water uptake, nitrogen mineralization, and atmospheric CO₂ interactions across these agro-ecological gradients. In our companion spatially explicit APSIM NextGen assessment across 60 stratified soil–climate profiles in the Omo–Gibe Basin (Tema et al., in review), 4,320 primary ensemble-mean runs plus 4,320 full 30-year individual-GCM runs validated against multi-scale empirical crop-cut and administrative datasets showed that end-century warming shortens cereal growing seasons by 22%–28% under SSP5-8.5, while pure rainfall-triggered sowing delivers consistent Midland maize buffering alongside pronounced inter-GCM spread."),
        ("p", "Shared-archive disclosure and distinct scientific contribution: This companion study shares the 4,320-run primary factorial archive and the 4,320-run full 30-year individual-GCM archive produced in Tema et al. (in review), which evaluated point-scale biophysical impacts, empirical validation, and process mechanisms across the 60 profiles. Nothing from the point-scale agronomic impact assessment is duplicated as a primary result here; instead, this paper addresses a distinct surrogate-modelling and spatial-upscaling problem: (i) multi-family machine-learning emulation across four algorithmic families and 18 metrics; (ii) spatial-validation auditing (5-block contiguous spatial-block CV with paired cluster-bootstrap CIs, 60-profile LOPO-CV, empirical variograms, and 3 × 4 proxy ablation); (iii) direct 30-year annual yield-shortfall probability modeling, climate-delta preservation auditing, and a 7-step profile-to-map gap decomposition; (iv) unified 60-profile Explainable AI diagnostics; and (v) continuous 250 m full-basin yield-level and conditional shortfall-risk mapping bounded by a Meyer–Pebesma Area of Applicability and reconciled in absolute hectares on MapSPAM 2020 cropland."),
        ("p", "Across East Africa, regional crop-impact projections exhibit wide divergence reflecting differences in spatial scale, process representation, and agronomic baselines. Site-specific DSSAT evaluations across Ethiopian stations project maize yield losses of 24%–43% at warmer rift-valley sites alongside modest gains at cool highland stations (Abera et al., 2018), whereas national statistical, econometric, and water-balance assessments span −18% to +18% depending on rainfall pathways and cultivar duration (Thomas et al., 2019; Kassaye et al., 2021; Abdisa et al., 2022; Mohammed and Misganaw, 2022; Abera et al., 2025; Wakjira et al., 2025). Translating point-based APSIM simulations into spatially continuous agricultural risk information faces two structural bottlenecks. First, running multi-decade daily soil–crop simulations across >10⁶ grid cells at 250 m resolution remains computationally prohibitive for multi-cultivar, multi-management ensembles. Second, reporting only 30-year mean yield changes obscures interannual harvest shortfall risk: semi-arid agro-ecosystems can retain mean yields near or above subsistence benchmarks while crossing critical crop-failure thresholds in three or more years out of ten."),
        ("p", "Statistical and machine-learning surrogates (emulators) offer an attractive bridge between mechanistic crop simulations and continuous landscape mapping (Shahhosseini et al., 2021; Xiao et al., 2022; Folberth et al., 2025). However, four recurring methodological weaknesses frequently compromise the scientific credibility of gridded crop-model emulators in the applied literature. First, evaluating multi-scenario simulation archives via random cross-validation distributes factorial runs from identical locations across training and test partitions, enabling flexible algorithms to memorize static soil and elevation signatures and severely overstate spatial transferability (Roberts et al., 2017; Schratz et al., 2019; Karasiak et al., 2022). Second, empirical comparisons rarely contrast genuinely distinct model families—such as sequential gradient-boosted trees (Friedman, 2001; Ke et al., 2017), parallel bagged random forests (Breiman, 2001), randomized split trees (Geurts et al., 2006), and continuous neural networks (Kingma and Ba, 2015)—across regression accuracy, hydrological agreement, probabilistic calibration, imbalanced classification, and pairwise climate-change signal preservation simultaneously. Third, augmenting crop-model surrogates with auxiliary satellite greenness, land-cover, or spatial-neighbour features that the process model never observes introduces spurious spatial proxies that degrade unseen-site generalization and extrapolate unpredictably outside the training predictor envelope unless bounded by a formal Area of Applicability (Meyer et al., 2019; Meyer and Pebesma, 2021; Wadoux et al., 2021; de Bruin et al., 2022). Fourth, defining crop failure as a hard binary indicator on 30-year mean yield discards annual harvest variance and makes post-hoc probability calibration brittle whenever validation subsets differ in base risk rate (Guo et al., 2017)."),
        ("p", "To resolve these methodological and regional gaps simultaneously, this study conducts a comprehensive multi-family benchmark and spatial upscaling audit across the complete 4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen archive with five explicit objectives: (1) to benchmark four distinct machine-learning families (HGB, RF, ET, MLP) and two multi-family ensembles across 18 regression, agreement, calibration, and classification metrics under random CV, 60-profile leave-one-profile-out CV (LOPO-CV), and unseen 12-profile hold-out validation; (2) to establish spatial leakage and test predictor parsimony through a formal 3 × 4 ablation comparing design-factor, pure-APSIM-input, and 70-variable auxiliary-covariate models; (3) to replace binary mean-yield thresholding with a direct 30-year empirical annual yield-shortfall probability target and audit climate-change delta (ΔY) preservation across all four model families; (4) to evaluate subgroup transferability across all 19 crop, elevation-zone, cultivar, management, and climate strata alongside within-crop predictor attributions, nonlinear partial-dependence curves, and a direct APSIM mechanism verification; and (5) to generate continuous full-basin 250 m yield and yield-shortfall risk-zoning maps delineated by a 60-profile Meyer–Pebesma Area of Applicability boundary and summarized across MapSPAM 2020 physical cropland for all six simulated cultivars."),
        ("fig", ("Fig1_P2_StudyArea_OmoGibe_300dpi.png", "<b>Fig. 1.</b> The Omo–Gibe Basin in southwestern Ethiopia (with Ethiopia regional inset), illustrating SRTM elevation gradients, administrative woreda boundaries, and the 60 spatially stratified APSIM NextGen soil–climate simulation profiles evenly allocated across Lowland (&lt;1,200 m, n = 20), Midland (1,200–1,850 m, n = 20), and Highland (≥1,850 m, n = 20) agro-ecological zones.", "76%")),
    ]),
    ("2 Materials and methods", [
        ("h3", "2.1 Study area and complete 4,320-run factorial simulation archive"),
        ("p", "The Omo–Gibe Basin spans approximately 79,000 km² in southwestern Ethiopia (basin extent 4.4°–9.4° N, 35.3°–38.4° E), draining southward from humid volcanic highlands (>3,000 m; simulated profile elevations 365–3,428 m a.s.l. from SRTM; Farr et al., 2007) through intensively cultivated sub-humid midland plateaus into the hot, semi-arid lower-Omo rift valley bordering Lake Turkana (Fig. 1). Consistent with our companion process-based study, 60 spatially stratified soil–climate profiles (P100–P159; 20 profiles per agro-ecological zone) represent the basin's primary environmental strata: Lowland (<1,200 m; P100–P119), Midland (1,200–1,850 m; P120–P139), and Highland (≥1,850 m; P140–P159)."),
        ("p", "Each simulation run comprises a continuous 30-year daily APSIM NextGen simulation (build 2026.11.8146.0; Holzworth et al., 2018) for a unique factorial combination of profile (60 sites), crop and cultivar (six cultivars: maize hybrids Dekalb_XL82 and GH_5009, open-pollinated local maize check malawi_local, hybrid sorghum Buster, short-duration sorghum early, and intermediate-duration sorghum medium; planting density 3.8 plants m⁻² maize and 4.2 plants m⁻² sorghum, 0.75 m row spacing, 0.05 m sowing depth; sorghum RUE = 1.10 g MJ⁻¹), management regime (three levels: diagnostic default baseline; fixed sowing on 15 May [DOY 135]; and adapted rainfall-triggered sowing—7-day cumulative rain ≥25 mm and extractable soil water ≥30 mm within an identical 15 March–15 June window for both crops, mean Midland sowing DOY 83–86—with identical 30 kg N ha⁻¹ urea [15 + 15] in both maize regimes and unfertilised 0 kg N ha⁻¹ effective sorghum in the primary archive due to a non-coupled fertiliser manager template fault, isolating pure sowing-date adaptation within each crop), and climate window (four 30-year periods). Soil water and mineral nitrogen ran continuously across each 30-year period without annual 1 January resets. The primary archive comprises a balanced 4,320-run factorial (2,160 maize, 2,160 sorghum; 129,600 annual harvests; Table 1), audited alongside 4,320 full 30-year individual-GCM runs (60 profiles × 6 GCMs × 2 end-century periods × 2 managements × {Maize 30 N, Sorghum 0 N, Sorghum 30 N}) from Tema et al. (in review) to quantify how daily six-model ensemble averaging affects interannual variance and annual shortfall frequency."),
        ("tbl", ("<b>Table 1.</b> Factorial experimental design and climate, soil, and atmospheric [CO₂] forcing specification of the complete 4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen archive.", t1_hdr, t1_rows, t1_aln, False, None)),
        ("h3", "2.2 Climate forcing, statistical downscaling, atmospheric [CO₂], and gridded predictors"),
        ("p", "Daily historical baseline meteorological forcing (1985–2014; 30 years) was compiled on a regular 0.05° (~5.5 km; 100 × 64 grid) covering the entire basin from CHIRPS v2.0 daily precipitation (Funk et al., 2015), CHIRTS-daily maximum air temperature (Funk et al., 2019), ERA5-Land daily minimum air temperature (Muñoz-Sabater et al., 2021), Hargreaves temperature-range daily solar radiation (held near-constant across horizons at 18.7–20.1 MJ m⁻² d⁻¹; zero Tmax < Tmin inversions verified across all 240 files), and NASA POWER-referenced vapour pressure rising with warming. Future climate projections span three 30-year windows—SSP5-8.5 mid-century (2030–2059), SSP2-4.5 end-century (2070–2099), and SSP5-8.5 end-century (2070–2099)—assembled from six general circulation models in the NASA NEX-GDDP-CMIP6 archive (ACCESS-CM2, CMCC-ESM2, EC-Earth3, MPI-ESM1-2-HR, MRI-ESM2-0, and UKESM1-0-LL; Thrasher et al., 2022). Daily GCM outputs were bias-corrected against the 1985–2014 historical baseline using empirical quantile mapping and averaged across the six models per profile-horizon. Within APSIM NextGen, atmospheric [CO₂] was held at the model's constant ambient default (~350 ppm) across all horizons so that climate-change responses isolate thermal and rainfall forcing conservatively without assumed elevated-CO₂ C₄ transpiration offsets."),
        ("p", "Four-horizon root-zone soil profiles (0–20, 20–50, 60–100, and 100–200 cm) were extracted from SoilGrids v2.0 (1 km resolution; Poggio et al., 2021), supplying bulk density, organic carbon, pH, clay, and sand fractions from which hydraulic limits (15-bar lower limit, drained upper limit, saturation, saturated hydraulic conductivity, and total plant-available water capacity) were computed via Saxton and Rawls (2006) pedotransfer equations. To build continuous full-basin predictor grids across all 1,280,284 valid 250 m pixels inside the Omo–Gibe Basin mask, the exact 30-year seasonal climate summaries (annual rainfall, March–May onset rainfall, May–September growing-season rainfall, growing-season mean Tmax, Tmin, Tmean, hot days >32 °C, extreme heat days >35 °C, and FAO-56 Tetens vapour-pressure deficit; Allen et al., 1998) were calculated directly from the daily 0.05° historical and six-GCM ensemble NetCDF cubes, bicubically resampled to the 250 m soil/SRTM grid, and thermally adjusted using an environmental lapse rate of −6.0 °C km⁻¹ relative to the coarse climate grid elevation to resolve fine topographic gradients."),
        ("h3", "2.3 Target formulation: mean grain yield and 30-year annual shortfall probability"),
        ("p", "Two physically interpretable continuous targets were computed for each of the 4,320 simulation runs on a 0% dry-grain basis. First, mean grain yield (Y_i, kg ha⁻¹) is the 30-year arithmetic mean of annual harvest yields. Second, rather than binarizing 30-year mean yield into a discontinuous step indicator (which discards interannual variance and makes post-hoc probability calibration brittle under base-rate shifts), we define the empirical annual yield-shortfall probability directly from the 30 annual harvests archived for every run i:"),
        ("eq", ("<i>p</i><sub>shortfall,<i>i</i></sub> = <span class='frac'><span class='num'>1</span><span class='den'>30</span></span> &sum;<sub><i>t</i>=1</sub><sup>30</sup> &#x1D540;(<i>Y</i><sub><i>i,t</i></sub> &lt; 2,500 kg ha<sup>&minus;1</sup>)", "(1)", "p_shortfall,i = (1/30) Σ_{t=1..30} I(Y_{i,t} < 2,500 kg ha⁻¹)   (1)")),
        ("p", "The 2,500 kg ha⁻¹ dry-grain benchmark (~2,857 kg ha⁻¹ at 12.5% commercial grain storage moisture) complements the severe biophysical crop-failure floor (≤500 kg ha⁻¹) examined in Tema et al. (in review) by targeting an agronomic viability and input-recovery threshold in southwestern Ethiopia. Because Tema et al. (in review) established that simulated absolute yields exceed empirical HarvestStat/CSA regional averages (~2,030–2,150 kg ha⁻¹ maize and ~1,380–1,500 kg ha⁻¹ sorghum in 1995–2014) by substantial cultivar-dependent margins, all spatial shortfall outputs represent conditional scenario risk within the APSIM modeling envelope rather than operational yield forecasts. To prevent arbitrary threshold dependence, we evaluate raster-consistent shortfall sensitivity across three yield thresholds (2,000, 2,500, and 3,000 kg ha⁻¹) and four probability cutoffs (τ = 0.20, 0.30, 0.40, and the nested-CV optimum τ = 0.44), reporting both percentage shares and absolute MapSPAM 2020 hectares across all six simulated cultivars."),
        ("h3", "2.4 Four distinct machine-learning model families and multi-family ensembles"),
        ("p", "To systematicly evaluate whether algorithmic structure affects out-of-profile yield accuracy, probability reliability, and climate-change signal preservation, we benchmarked four genuinely distinct supervised learning families alongside two multi-family ensembles on the identical 20-variable pure-APSIM spatial predictor set (4 categorical design factors one-hot encoded plus 16 continuous elevation, seasonal climate, and root-zone soil properties):"),
        ("ul", [
            ("Histogram Gradient Boosting (HGB): ", "Additive stage-wise regression trees using histogram-binned split finding (Friedman, 2001; Ke et al., 2017; learning rate = 0.05, 150 boosting iterations, 64 histogram bins, maximum 23 leaves per tree, minimum 15 observations per leaf, native categorical splits). Sequential residual fitting captures sharp nonlinear interactions among temperature, radiation, cultivar, and management."),
            ("Random Forest (RF): ", "Parallel bootstrap-aggregated ensemble of 100 regression trees (Breiman, 2001; maximum depth 16, minimum 4 samples per leaf, 70% feature subsampling per split) reducing prediction variance through independent bootstrap averaging."),
            ("Extremely Randomized Trees (ET): ", "Ensemble of 100 trees (Geurts et al., 2006; maximum depth 18, minimum 3 samples per leaf, 75% feature subsampling) selecting split thresholds uniformly at random across candidate predictors, yielding smoother piecewise-constant response approximations than deterministic greedy splits."),
            ("Multi-Layer Perceptron Neural Network (MLP): ", "Feed-forward continuous neural network with two hidden layers of 96 and 48 rectified linear units (ReLU), z-score standardized predictors, L2 weight decay (α = 0.05), and Adam stochastic optimization (Kingma and Ba, 2015; initial learning rate 0.005, early stopping on a 10% internal validation split with 12-epoch patience, maximum 160 epochs). Unlike piecewise-constant tree ensembles, continuous smooth activations allow linear extrapolation along extreme warming gradients."),
            ("Multi-Family Ensembles (Ens-4 and HGB+ET): ", "An equal-weight four-family average combining boosting, bagging, extra-trees, and neural predictions (Ens-4 = [HGB + RF + ET + MLP]/4) and a two-family tree ensemble (HGB+ET = [HGB + ET]/2) to test whether cross-family variance cancellation improves out-of-profile skill and ΔY correlation."),
        ]),
        ("p", "For each model family, separate regressors were trained for 30-year mean yield (Y) and direct 30-year annual shortfall probability (p_shortfall, clipped to [0, 1]). Primary hyperparameters were fixed a priori using conservative regularization (bounded tree depth/leaf limits, minimum leaf sizes of 3–15 runs, L2 weight decay in MLP) to prevent fold-specific tuning leakage; to test sensitivity to tuning, we additionally executed nested 5-fold profile-grouped hyperparameter tuning for HGB inside the 5-block spatial-block CV loop and nested-CV selection of the operating threshold τ (yielding τ = 0.44 vs. LOPO F1-optimal τ = 0.30, both reported in Table 9)."),
        ("h3", "2.5 Validation hierarchy, 3×4 predictor ablation, paired bootstrap, and spatial diagnostics"),
        ("p", "Because each of the 60 profiles generates 72 factorial runs sharing identical static soil and topographic attributes, valid spatial evaluation requires grouping all 72 runs of a profile into the same fold. We evaluate a complete four-tier spatial validation hierarchy across all 4,320 runs: (i) 5-block contiguous geographic spatial-block CV (partitioning the 60 profiles into five contiguous sub-basins via k-means on latitude and longitude so entire sub-regions are withheld simultaneously—adopted as our primary mapping extrapolation benchmark because continuous 250 m mapping requires spatial extrapolation across unsampled terrain); (ii) 60-profile leave-one-profile-out CV (LOPO-CV, quantifying within-basin site transferability); (iii) a fixed-seed zone-stratified 12-profile hold-out split (four per zone: P103, P109, P112, P113 in Lowland; P122, P125, P134, P138 in Midland; P142, P144, P150, P159 in Highland; n = 864 runs, where arid rift-floor site P103 alone accounts for 37% of hold-out shortfalls); and (iv) random 8-fold CV across runs (leaky reference benchmark). To test residual geographic structure, we computed both Global Moran's I (6-nearest-neighbour inverse-distance weights, 999 permutations, noting low statistical power at n = 60 profiles) and empirical omnidirectional semivariograms (0–350 km lag bins) on raw profile mean yields and 60-profile LOPO residuals."),
        ("p", "To evaluate spatial leakage and feature parsimony directly, we conducted a 3 × 4 ablation comparing: (Model 1) design factors only (4 variables); (Model 2) a single pure-APSIM boosted tree (25 APSIM variables including Saxton–Rawls hydraulic transforms, and the non-redundant 20-variable spatial set); and (Model 3) a 70-variable multi-model ensemble augmented with Sentinel-2 NDVI/NDWI, ESA WorldCover land-cover/crop fractions, JRC water occurrence, topographic wetness/aspect derivatives, elevation-detrended climate residuals, and training-fold nearest-neighbour features (all fitted strictly inside training folds). Uncertainty was quantified via 2,000-resample profile-cluster bootstraps resampling the 60 profiles with replacement; formal model comparisons use paired profile-cluster bootstrap 95% CIs on the metric difference (Model A − Model B) so superiority is claimed only when the paired CI excludes zero. To audit predictor shift between the 60 point profiles and the continuous basin raster, we evaluated 60-profile raster reconstruction accuracy (Pearson r, RMSE), per-variable two-sample Kolmogorov–Smirnov (KS) tests (60 profiles vs. 5,000 basin pixels), and an auxiliary adversarial validation classifier (noting low joint-test power at n = 60)."),
        ("h3", "2.6 Multi-metric evaluation suite"),
        ("p", "Model skill was evaluated simultaneously across 18 metrics spanning five diagnostic families. For continuous grain yield (Y_i vs. Ŷ_i across N runs), we computed the coefficient of determination (R²), root-mean-square error (RMSE), mean absolute error (MAE), mean bias (mean of Y_i − Ŷ_i, so negative values indicate surrogate over-prediction), Willmott's index of agreement (d; Willmott, 1981), and the Kling–Gupta Efficiency (KGE; Gupta et al., 2009):"),
        ("eq", ("<i>d</i> = 1 &minus; <span class='frac'><span class='num'>&sum;<sub><i>i</i>=1</sub><sup><i>N</i></sup> (<i>Y<sub>i</sub></i> &minus; <i>&Ycirc;<sub>i</sub></i>)<sup>2</sup></span><span class='den'>&sum;<sub><i>i</i>=1</sub><sup><i>N</i></sup> (|<i>&Ycirc;<sub>i</sub></i> &minus; <i>Y&#772;</i>| + |<i>Y<sub>i</sub></i> &minus; <i>Y&#772;</i>|)<sup>2</sup></span></span>", "(2)", "d = 1 − Σ(Y_i − Ŷ_i)² / Σ(|Ŷ_i − Ȳ| + |Y_i − Ȳ|)²   (2)")),
        ("eq", ("KGE = 1 &minus; &radic;[(<i>r</i> &minus; 1)<sup>2</sup> + (<i>&sigma;<sub>&Ycirc;</sub></i>/<i>&sigma;<sub>Y</sub></i> &minus; 1)<sup>2</sup> + (<i>&mu;<sub>&Ycirc;</sub></i>/<i>&mu;<sub>Y</sub></i> &minus; 1)<sup>2</sup>]", "(3)", "KGE = 1 − sqrt[(r − 1)² + (σ_Ŷ/σ_Y − 1)² + (μ_Ŷ/μ_Y − 1)²]   (3)")),
        ("p", "where r is the Pearson correlation, σ denotes standard deviation, and μ denotes mean yield. For annual shortfall probability (p_i vs. p̂_i), we evaluated continuous frequency accuracy (Freq R², Freq RMSE, Freq MAE) and M-bin Expected Calibration Error (ECE; Guo et al., 2017) across six probability intervals ([0, 0.1), [0.1, 0.2), [0.2, 0.3), [0.3, 0.5), [0.5, 0.7), [0.7, 1.0]):"),
        ("eq", ("ECE = &sum;<sub><i>m</i>=1</sub><sup><i>M</i></sup> <span class='frac'><span class='num'><i>n<sub>m</sub></i></span><span class='den'><i>N</i></span></span> |<i>p&#772;</i><sub>obs,<i>m</i></sub> &minus; <i>p&#772;</i><sub>pred,<i>m</i></sub>|", "(4)", "ECE = Σ_{m=1..M} (n_m / N) |p̄_obs,m − p̄_pred,m|   (4)")),
        ("p", "Against the binary benchmark I(Y_i < 2,500 kg ha⁻¹), we additionally report Brier score, area under the receiver-operating-characteristic curve (ROC-AUC), area under the precision–recall curve (PR-AUC), and at the single operating threshold τ = 0.30, precision, recall, F1 score, and the Matthews Correlation Coefficient (MCC; Chicco and Jurman, 2020), which remains balanced under low-prevalence risk classes:"),
        ("eq", ("MCC = <span class='frac'><span class='num'>TP&middot;TN &minus; FP&middot;FN</span><span class='den'>&radic;[(TP+FP)(TP+FN)(TN+FP)(TN+FN)]</span></span>", "(5)", "MCC = (TP·TN − FP·FN) / sqrt[(TP+FP)(TP+FN)(TN+FP)(TN+FN)]   (5)")),
        ("p", "Finally, to audit climate-change responsiveness directly, we computed pairwise scenario-minus-baseline yield deltas (ΔY = Y_future − Y_baseline for identical profile, cultivar, and management across n = 648 unseen hold-out pairs on the complete 4,320-run archive), quantifying Pearson r, R², OLS slope of ΔY_Surrogate on ΔY_APSIM, RMSE_ΔY, and directional sign agreement overall and for substantive shifts (|ΔY_APSIM| ≥ 100 kg ha⁻¹)."),
        ("h3", "2.7 Attribution, partial dependence, direct APSIM verification, and Area of Applicability"),
        ("p", "To avoid conflicting rankings from dual explainers or inter-species mean offsets, all explainable AI (XAI) diagnostics were derived strictly from the single pure-APSIM HGB model across all 60 profiles rather than from small hold-out subsets or conflicting algorithms. We combined four complementary lenses: (i) 10-fold profile-grouped out-of-fold permutation importance separately within maize (n = 2,160) and within sorghum (n = 2,160); (ii) global signed conditional marginal attribution (φ_ij = f(x_i) − E_{bg}[f(x_{i,−j}, x_{bg,j})]) across a balanced 1,440-run sample spanning all 60 sites; (iii) 1D nonlinear partial-dependence curves (with 25th–75th percentile bands) and 2D environmental interaction surfaces (growing-season Tmin × March–May onset rainfall for sorghum; Tmin × solar radiation for maize); and (iv) local site-level additive decompositions at three contrasting unseen hold-out profiles (P103 Lowland, P125 Midland, P150 Highland) using the 48-profile hold-out model. Because surrogate attributions describe statistical variance partitioning across 60 sites rather than mechanistic crop physiology, the core management hypothesis—how the adapted-minus-fixed sowing advantage varies with March–May onset rainfall—was verified directly on the APSIM NextGen outputs across all 60 profiles."),
        ("p", "For continuous 250 m full-basin mapping (1,280,284 pixels), the 20-variable pure-APSIM HGB yield and annual shortfall-probability models were refitted on all 60 profiles (4,320 runs). Following Meyer and Pebesma (2021), we standardized the 16 continuous environmental predictors by training mean and standard deviation, weighted each variable j by its normalized out-of-profile permutation importance w_j, and computed the Dissimilarity Index (DI) for every pixel x relative to its nearest simulated profile k ∈ {1, …, 60}:"),
        ("eq", ("DI(<b>x</b>) = <span class='frac'><span class='num'>min<sub><i>k</i>=1..60</sub> &radic;[ &sum;<sub><i>j</i>=1</sub><sup>16</sup> <i>w<sub>j</sub></i> (<i>z<sub>x,j</sub></i> &minus; <i>z<sub>k,j</sub></i>)<sup>2</sup> ]</span><span class='den'><i>d&#772;</i><sub>LOO</sub></span></span>", "(6)", "DI(x) = min_{k=1..60} sqrt[ Σ_j w_j (z_{x,j} − z_{k,j})² ] / d̄_LOO   (6)")),
        ("p", "where d̄_LOO is the mean leave-one-out nearest-neighbour distance among the 60 training profiles. Pixels exceeding the Tukey upper fence (Q75 + 1.5 × IQR) of the 60 profiles' leave-one-out DI distribution (DI > 2.22) lie outside the Area of Applicability (AOA). Full-basin maps display continuous coverage across the entire basin with diagonal hatching and dashed outlines marking the out-of-AOA zone, while primary MapSPAM 2020 V2R0 (IFPRI, 2024) physical cropland-weighted zonal averages are computed strictly inside the AOA (unmasked full-basin statistics appear in Supplementary Table S5)."),
    ]),
    ("3 Results", [
        ("h3", "3.1 Multi-family benchmark across four ML algorithms and 18 evaluation metrics"),
        ("p", "Table 2 and Fig. 2 compare all four distinct machine-learning families (HGB, RF, ET, MLP) and both multi-family ensembles (Ens-4 and HGB+ET) on identical 20-variable pure-APSIM inputs, leading with our primary spatial-extrapolation benchmark—5-block contiguous geographic spatial-block CV (N = 4,320)—followed by 60-profile LOPO-CV (N = 4,320) and the 12-profile unseen hold-out split (n = 864; complete 18-metric results including leaky random 8-fold CV appear in Supplementary Table S7). Under 5-block contiguous spatial-block CV, withholding entire sub-basins forces environmental extrapolation and yields R² = 0.644 for HGB (RMSE = 739 kg ha⁻¹, KGE = 0.722), 0.632 for Ens-4 (RMSE = 751 kg ha⁻¹), 0.619 for ET (765 kg ha⁻¹), 0.572 for RF (811 kg ha⁻¹), and 0.485 for MLP (889 kg ha⁻¹; Table 2). Nested 5-fold profile-grouped hyperparameter tuning of HGB inside the exact same five spatial blocks yields R² = 0.638 (RMSE = 745 kg ha⁻¹; ΔR² = −0.006), showing that fixed conservative hyperparameters are not outperformed by inner-loop tuning. Crucially, 2,000-resample paired profile-cluster bootstrap 95% CIs on 5-block CV differences (primary inference unit, preserving within-profile factorial dependence across all 60 profiles; Supplementary Table S6 also reports coarse 5-block-cluster CIs) show that HGB, Ens-4, and ET are statistically comparable on spatial-block yield accuracy (HGB − Ens-4 ΔR² = +0.030 [−0.019, +0.070], ΔRMSE = −31 [−75, +18] kg ha⁻¹; HGB − ET ΔR² = +0.025 [−0.003, +0.049], ΔRMSE = −26 [−49, +3]), whereas HGB outperforms RF (ΔR² = +0.073 [+0.052, +0.093], ΔRMSE = −72 [−95, −48]; also excluding zero under 5-block-cluster resampling) and MLP (ΔR² = +0.152 [+0.008, +0.278], ΔRMSE = −144 [−263, −7]). Even under contiguous sub-basin hold-out, shortfall discrimination and calibration remain strong across all families (ROC-AUC = 0.860–0.889, ECE = 0.031–0.046; MLP leading with ROC-AUC = 0.889, PR-AUC = 0.720, F1 = 0.654, MCC = 0.596)."),
        ("p", "For within-basin site transferability under 60-profile LOPO-CV, every model family achieves high accuracy (yield R² = 0.866–0.910; Willmott d = 0.962–0.976; ROC-AUC = 0.967–0.977), with paired 2,000-resample profile-cluster bootstrap tests clarifying which differences are statistically distinct. On continuous grain yield, HGB reaches R² = 0.910 [0.858, 0.941], RMSE = 371 kg ha⁻¹ [316, 432], MAE = 266 kg ha⁻¹, near-zero bias (+7 kg ha⁻¹), and Willmott d = 0.976, outperforming RF (paired ΔR² = +0.045 [+0.021, +0.073], ΔRMSE = −82 kg ha⁻¹ [−132, −40]), ET (ΔR² = +0.028 [+0.002, +0.053], ΔRMSE = −55 [−121, −3]), and MLP (ΔR² = +0.038 [+0.006, +0.071], ΔRMSE = −72 [−141, −11]; all paired 95% CIs exclude zero). By contrast, Ens-4 and HGB are statistically indistinguishable on yield (Ens-4 − HGB ΔR² = −0.002 [−0.017, +0.013], ΔRMSE = +6 [−21, +39]; Fig. 2a–b). Out-of-profile HGB residuals remain centered near zero across all elevation zones (Lowland bias +17, SD 372; Midland +17, SD 295; Highland −13, SD 433 kg ha⁻¹; Fig. 2c)."),
        ("p", "On probabilistic shortfall discrimination under LOPO-CV, pairwise ROC-AUC differences among the four individual families all overlap zero (HGB vs. RF +0.003 [−0.005, +0.012]; HGB vs. ET −0.003 [−0.012, +0.004]; HGB vs. MLP −0.004 [−0.015, +0.005]), whereas combining all four families in Ens-4 yields a small but strictly positive ROC-AUC gain over HGB (Ens-4 − HGB = +0.007 [+0.001, +0.014]; LOPO ROC-AUC = 0.977 [0.960, 0.989], Freq R² = 0.796, tied-highest PR-AUC = 0.888 alongside MLP's 0.888, F1 = 0.782, MCC = 0.750). Because HGB delivers the highest 5-block spatial-block CV yield R² (0.644), lowest LOPO yield RMSE (371 kg ha⁻¹), and lowest out-of-profile annual shortfall ECE (0.008 [0.007, 0.021] vs. 0.013–0.023), HGB is deployed for continuous 250 m mapping while multi-family ranges contextualize algorithmic uncertainty."),
        ("tbl", ("<b>Table 2.</b> Multi-family, multi-metric benchmark of four distinct ML model families (HGB, RF, ET, MLP) and two ensembles (Ens-4, HGB+ET) trained strictly on the 20 pure-APSIM inputs, ordered by 5-block contiguous geographic spatial-block CV (primary mapping benchmark, N = 4,320), 60-profile LOPO-CV (N = 4,320; 2,000-resample profile-cluster bootstrap 95% CIs), and 12-profile unseen hold-out validation (n = 864). Yield RMSE, MAE, and Bias (APSIM − predicted) are in kg ha⁻¹; F1 and MCC are evaluated at τ = 0.30. Complete 18-metric results including leaky random 8-fold CV appear in Supplementary Table S7.", t2_hdr, t2_rows, t2_aln, False, [5, 11])),
        ("fig", ("Fig2_Q1_4Model_Benchmark_and_Errors_300dpi.png", "<b>Fig. 2.</b> Four-family ML surrogate benchmark under 60-profile LOPO-CV (N = 4,320 pure-APSIM runs): (a) multi-metric comparison of yield R², Kling–Gupta Efficiency (KGE), ROC-AUC, and PR-AUC across HGB, RF, ET, MLP, and the 4-model ensemble (Ens-4); (b) yield RMSE and MAE bars overlaid with annual shortfall Expected Calibration Error (ECE, right axis); and (c) out-of-profile HGB yield residuals (APSIM minus surrogate) stratified by elevation zone.", "100%")),
        ("p", "Figure 3 inspects probabilistic discrimination, operating-threshold trade-offs, and calibration reliability jointly across all four ML families and Ens-4. Both ROC curves (LOPO AUC = 0.967–0.977; 12-site hold-out AUC = 0.973–0.987; Fig. 3a) and precision–recall curves (LOPO PR-AUC = 0.841–0.888; hold-out PR-AUC = 0.928–0.963; Fig. 3b) confirm consistently high shortfall ranking across all algorithms. Reconciling operating cutoffs across validation schemes (Fig. 3c; Supplementary Table S6) clarifies the choice between τ = 0.30 (LOPO F1-optimal: HGB F1 = 0.764; Ens-4 F1 = 0.780, MCC = 0.748) and τ = 0.44 (nested-CV optimal): under our primary 5-block spatial-block CV benchmark, HGB achieves higher F1 and recall at τ = 0.30 (F1 = 0.593, MCC = 0.520, Recall = 0.641, Precision = 0.552; peak Block-CV F1 = 0.600 at τ = 0.34) than at τ = 0.44 (F1 = 0.575, MCC = 0.521, Recall = 0.502, Precision = 0.671). Maps therefore display the τ = 0.30 contour for higher risk-detection recall while Table 10 reports both τ = 0.30 and τ = 0.44 consistently. Multi-model reliability curves (Fig. 3d) confirm that defining shortfall directly as the 30-year empirical annual fraction (Eq. 1) produces well-calibrated probabilities across every algorithm without post-hoc isotonic tuning (LOPO ECE = 0.008 for HGB, 0.013 for MLP, 0.015 for RF, 0.016 for Ens-4, and 0.023 for ET)."),
        ("fig", ("Fig_Q1_MultiModel_ROC_PR_F1_Calibration_300dpi.png", "<b>Fig. 3.</b> Multi-model classification, threshold sensitivity, and calibration diagnostics across all four ML families (HGB, RF, ET, MLP) and Ens-4 on the 4,320-run archive: (a) ROC curves (60-profile LOPO and 12-profile hold-out AUCs); (b) Precision–Recall curves marking the F1-optimal threshold τ = 0.30; (c) Precision, Recall, F1, and MCC across operating thresholds τ ∈ [0.05, 0.85]; and (d) out-of-profile reliability curves on the direct 30-year annual shortfall frequency target without post-hoc calibration (ECE = 0.008–0.023).", "96%")),
        ("h3", "3.2 Spatial leakage audit, residual spatial structure, 3×4 ablation, and P103 sensitivity"),
        ("p", "Contrasting all four tiers of the validation hierarchy (Table 2; Fig. 4b) quantifies how strongly random splitting overstates spatial generalization. Random 8-fold CV inflates yield R² to 0.947–0.974 (RMSE = 200–286 kg ha⁻¹; 0.975 and 195 kg ha⁻¹ for HGB+ET; Supplementary Table S7), halving apparent prediction error relative to 60-profile LOPO-CV (371–454 kg ha⁻¹) and understating contiguous 5-block extrapolation error (739–889 kg ha⁻¹) by more than threefold."),
        ("p", "Mapping out-of-profile LOPO RMSE across all 60 profiles inside the Omo–Gibe Basin (Fig. 4a) confirms uniform generalization without localized regional error clusters. Empirical omnidirectional variograms (Supplementary Table S6) show that raw APSIM profile-mean semivariance climbs 8.5-fold with geographic distance—from 163,084 (kg ha⁻¹)² at 0–50 km to 1,389,550 (kg ha⁻¹)² at 250–350 km (Global Moran's I = +0.605, p = 0.001)—whereas HGB LOPO residual semivariance stays essentially flat across distance (44,271–49,966 (kg ha⁻¹)² from 0 to 250 km; Moran's I = −0.047, p = 0.553; Ens-4 I = −0.072, p = 0.324). While Moran's I has limited statistical power at n = 60 profiles, the flat empirical variogram confirms that the 20 pure-APSIM physical predictors absorb the dominant broad-scale geographic yield gradient without spatial coordinates or neighbour lags."),
        ("fig", ("Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_300dpi.png", "<b>Fig. 4.</b> Systematic spatial hold-out diagnostics across the Omo–Gibe Basin: (a) spatial distribution of 60-profile LOPO yield RMSE across the 48 CV profiles (circles) and 12 unseen hold-out profiles (red-bordered diamonds), showing attenuation of spatial autocorrelation (raw APSIM Moran's I = +0.61, p = 0.001 → HGB LOPO residual I = −0.05, p = 0.553; flat variogram 44,271–49,966); and (b) four-scheme spatial validation hierarchy contrasting leaky random 8-fold CV, 60-profile LOPO-CV, 5-block contiguous geographic spatial-block CV, and 12-profile unseen hold-out across all four ML families and Ens-4.", "98%")),
        ("p", "Table 3 and Fig. 5a summarize the formal 3 × 4 predictor ablation on the complete 4,320-run archive. Experimental design factors alone explain only 32% of yield variance (grouped RMSE = 1,024 kg ha⁻¹), confirming that spatial climate and soil gradients dominate production heterogeneity. Adding pure APSIM site inputs raises LOPO-CV R² to 0.904 (RMSE = 383 kg ha⁻¹) with all 25 APSIM inputs and to 0.910 (RMSE = 371 kg ha⁻¹) when collinear Saxton–Rawls hydraulic transforms (|r| > 0.95 with clay/sand/OC/BD) are omitted. Conversely, expanding to the 70-feature multi-model ensemble containing Sentinel-2 vegetation indices, land-cover fractions, topographic derivatives, and training-fold spatial-neighbour layers degrades performance under every non-leaky validation scheme: LOPO-CV R² drops from 0.904–0.910 to 0.882 (RMSE rising to 425 kg ha⁻¹), and 12-profile unseen hold-out R² falls from 0.907 to 0.856 (RMSE rising from 379 to 473 kg ha⁻¹). Because the target is process-simulator output and APSIM never observes satellite greenness or land-cover covariates, auxiliary layers add only overfitted spatial proxy noise."),
        ("p", "Figure 5b–c audits profile-level robustness and sensitivity to arid rift-floor profile P103 (384 m elevation). Under full 60-profile LOPO-CV across all 4,320 runs, removing P103 (59 profiles, n = 4,248 runs) leaves performance virtually unchanged (R² = 0.895 [0.837, 0.932] vs. 0.904 [0.850, 0.937]; RMSE = 384 vs. 383 kg ha⁻¹; ROC-AUC = 0.95 vs. 0.96; recall = 0.79 vs. 0.81; Fig. 5c; full 48-profile OOF, 12-profile hold-out, and P103 decomposition appears in Supplementary Table S8), demonstrating that basin-wide skill does not rest on any single extreme location."),
        ("tbl", ("<b>Table 3.</b> Baseline and predictor ablation matrix comparing design factors only, a single pure-APSIM gradient-boosted tree, and a 70-variable multi-model ensemble (+remote sensing, land cover, terrain, and neighbour covariates) across four validation schemes on the complete 4,320-run archive.", t3_hdr, t3_rows, t3_aln, False, [4, 8])),
        ("fig", ("Fig1_P2_Ablation_and_LOPO_Validation_300dpi.png", "<b>Fig. 5.</b> (a) Three-model predictor ablation showing random-CV spatial leakage versus out-of-profile transferability on the 4,320-run archive. (b) Out-of-profile surrogate versus APSIM NextGen grain yield across all 4,320 runs colored by elevation zone (25-variable pure-APSIM LOPO model from Table 3, R² = 0.904, RMSE = 383 kg ha⁻¹; the non-redundant 20-variable spatial model reaches R² = 0.910, RMSE = 371 kg ha⁻¹ in Table 2). (c) Full precision–recall curve for yield shortfall (&lt;2,500 kg ha⁻¹) across all 60 profiles and excluding rift-floor profile P103, marking the single operating threshold τ = 0.30.", "100%")),
        ("h3", "3.3 Subgroup generalization across crops, elevation zones, cultivars, management, and climate windows"),
        ("p", "Aggregate accuracy can mask systematic weaknesses within specific agro-ecological or management strata; Table 4 therefore disaggregates 60-profile LOPO-CV performance of the pure-APSIM HGB surrogate across all 19 factorial strata (two crops, three elevation zones, six cultivars, three management rules, and four climate scenarios). Out-of-profile transferability is consistently strong across both species, with higher R² and slightly higher absolute RMSE in maize (R² = 0.921, RMSE = 403 kg ha⁻¹, ECE = 0.004, F1 = 0.810, MCC = 0.776) than in lower-yielding sorghum (R² = 0.876, RMSE = 337 kg ha⁻¹, ECE = 0.014, recall = 0.947)."),
        ("p", "Across elevation zones, out-of-profile skill peaks in Lowland (R² = 0.936, RMSE = 373 kg ha⁻¹, PR-AUC = 0.936, recall = 0.969, F1 = 0.830) and Midland (R² = 0.923, lowest RMSE = 295 kg ha⁻¹, ROC-AUC = 0.987), where moisture and temperature gradients follow smooth physiographic controls. Highland profiles exhibit slightly wider residual scatter (R² = 0.797, RMSE = 433 kg ha⁻¹, ROC-AUC = 0.925, PR-AUC = 0.613), reflecting steeper local soil bulk-density and cool-temperature variance across volcanic upland plateaus. Across individual cultivars, out-of-profile ROC-AUC ranges from 0.942 (malawi_local) to 0.994 (Dekalb_XL82), with low calibration error (ECE = 0.009–0.019) in every cultivar. Crucially, across climate windows, out-of-profile skill remains high under severe end-century SSP5-8.5 forcing (R² = 0.870, RMSE = 415 kg ha⁻¹, near-zero bias +8 kg ha⁻¹, ECE = 0.015, ROC-AUC = 0.950, recall = 0.916)."),
        ("tbl", ("<b>Table 4.</b> Disaggregated 60-profile LOPO-CV performance of the pure-APSIM HGB surrogate across all 19 crop, elevation-zone, cultivar, management, and climate-scenario strata (N = 4,320 runs). Annual Fail % denotes the empirical mean 30-year annual shortfall frequency (&lt;2,500 kg ha⁻¹).", t4_hdr, t4_rows, t4_aln, False, t4_seps)),
        ("h3", "3.4 Climate-change signal validation, profile-to-map reconciliation, and probability reliability"),
        ("p", "Validating pairwise climate-change responses (ΔY = Y_future − Y_baseline for identical profile, cultivar, and management across n = 648 unseen hold-out pairs on the complete 4,320-run archive; Table 5) uncovers an instructive structural difference among machine-learning families. All four families achieve high directional correlation with APSIM's simulated climate impact (Pearson r = 0.903–0.933; sign agreement = 88.6%–93.2%, rising to 92.4%–95.3% for substantive shifts |ΔY_APSIM| ≥ 100 kg ha⁻¹), and the 4-model ensemble achieves the strongest overall ΔY correlation (r = 0.941, R² = 0.885, lowest RMSE_ΔY = 350 kg ha⁻¹, 95.0% sign agreement for |ΔY| ≥ 100 kg ha⁻¹)."),
        ("p", "However, every model attenuates the mean amplitude of APSIM's end-century warm-tail losses (APSIM mean ΔY = −267.4 kg ha⁻¹ across hold-out pairs), with continuous ReLU neural activations in MLP preserving the largest share (mean ΔY = −203.4 kg ha⁻¹, OLS slope = 0.735), followed by HGB (slope = 0.733, mean ΔY = −157.6 kg ha⁻¹, RMSE_ΔY = 353 kg ha⁻¹), RF (slope = 0.672), and ET (slope = 0.605; Table 5; Fig. 6a). Table 6 and Fig. 7 execute a formal 7-step profile-to-map gap decomposition across all six reference strata (SSP5-8.5 adapted management): (1) APSIM Ens-6 profile mean → (3) LOPO surrogate at the 20 profiles → (4) surrogate on raster-rebuilt predictors at the 20 profiles → (5) unweighted raster inside AOA → (6) SPAM-weighted raster inside AOA, benchmarked beside (2) full 30-year 6-GCM APSIM and (7) SPAM nearest-profile weighted APSIM. Large sign or magnitude divergences appear in three strata: Midland maize (+3.3% APSIM Ens-6 and −10.5% 6-GCM vs. −7.6% mapped; −10.9 pp gap vs. Ens-6), Highland maize (−5.9% Ens-6 and −17.6% 6-GCM vs. 0.0% mapped; +6.0 pp gap), and Highland sorghum (+6.4% Ens-6 and −2.3% 6-GCM vs. −3.3% mapped; −9.6 pp gap). Crucially, the decomposition refutes SPAM cropland weighting as the primary cause of these three divergences—SPAM weighting (step 6 minus step 5) adds only +1.4 pp in Midland maize, +0.5 pp in Highland maize, and −0.2 pp in Highland sorghum, and SPAM-weighted APSIM profiles (step 7) stay close to unweighted APSIM in the Highlands (−5.8% maize, +6.1% sorghum). Instead, each gap has a distinct, measurable source: Midland maize is driven by spatial support between the 20 profiles and all AOA pixels (−8.2 pp, step 5 − 4) plus model attenuation (−4.7 pp, step 3 − 1); Highland maize is driven by predictor reconstruction error (+3.1 pp, step 4 − 3) plus spatial support (+1.8 pp); and Highland sorghum is driven by model attenuation (−5.9 pp, step 3 − 1) plus predictor reconstruction (−2.8 pp, step 4 − 3). In the Lowland, spatial support (−6.9 pp maize, −5.7 pp sorghum) dominates because the AOA mask excludes the 5 wetting-responsive <500 m rift-floor pixels, bringing mapped AOA shifts (−19.4% maize, −12.5% sorghum) into alignment with SPAM-weighted APSIM (−21.9% and −18.7%) and full 30-year 6-GCM APSIM (−24.6% and −21.9%). Because mapped zonal percentages cannot be reconciled with APSIM across all strata, mapped percentage changes are NOT reported as primary climate-change results; the continuous maps present yield levels and conditional shortfall probability only, with Table 6's profile-level APSIM rows serving as the authoritative reference for yield change."),
        ("p", "Regarding hold-out site-draw bias (detailed in Supplementary Table S8; Fig. 6b), the 12 held-out sites average 431 kg ha⁻¹ lower simulated yield than the 48 training sites (48-profile OOF bias = −23 kg ha⁻¹ vs. 12-profile pure-APSIM hold-out bias = −150 kg ha⁻¹, reduced from −268 kg ha⁻¹ after proxy pruning), whereas full 60-profile LOPO-CV eliminates site-draw bias (+5 to +7 kg ha⁻¹). Reliability auditing (Fig. 6c) confirms that predicting the 30-year empirical annual shortfall probability directly across all 129,600 site-years eliminates binary calibration breakdown without post-hoc tuning (LOPO ECE = 0.008; observed 0.178 vs. predicted 0.177; observed-to-predicted ratios 0.93×–1.03× across every bin)."),
        ("tbl", ("<b>Table 5.</b> Four-model hold-out climate-change signal validation (ΔY = Y_future − Y_baseline for identical profile, cultivar, and management; n = 648 unseen pairs across 12 hold-out profiles on the complete 4,320-run archive). Mean ΔY and RMSE_ΔY are in kg ha⁻¹.", t5_hdr, t5_rows, t5_aln, False, [4])),
        ("fig", ("Fig2_P2_ChangeSignal_and_Calibration_Diagnostics_300dpi.png", "<b>Fig. 6.</b> (a) Hold-out climate-change signal validation (ΔY = Future − Baseline across n = 648 unseen pairs on the complete 4,320-run archive, pure-APSIM HGB, matching Table 5: r = 0.922, OLS slope = 0.733, sign agreement = 90.0%). (b) Decomposition of 12-profile hold-out yield bias into the −431 kg ha⁻¹ raw site-draw difference versus near-zero 48-profile OOF bias (Supplementary Table S8). (c) Out-of-profile reliability curves comparing binary mean-yield calibration against direct 30-year empirical annual shortfall probability (ECE = 0.006–0.008).", "100%")),
        ("tbl", ("<b>Table 6.</b> Seven-step profile-to-map gap decomposition across all six reference strata under SSP5-8.5 adapted management (headline cultivars Dekalb_XL82 maize [30 N] and early sorghum [0 N archive spec]): (1) APSIM Ens-6 (20 prof), (2) full 30-year APSIM 6-GCM mean [min, max] (Tema et al., in review), (3) LOPO surrogate (20 prof), (4) surrogate on raster-rebuilt predictors at the 20 profiles, (5) unweighted raster inside AOA, (6) SPAM-weighted raster inside AOA, and (7) SPAM nearest-profile weighted APSIM. Pooled three-cultivar summaries appear in Supplementary Table S3.", t6_hdr, t6_rows, t6_aln, False, [3])),
        ("fig", ("Fig5_Q1_APSIM_vs_Surrogate_Reconciliation_300dpi.png", "<b>Fig. 7.</b> Direct profile-level reconciliation between APSIM NextGen (n = 20 profiles per elevation zone) and the out-of-profile LOPO surrogate for adapted headline cultivars (Dekalb_XL82 maize, early sorghum): (a) mean SSP5-8.5 percentage yield shifts relative to 1985–2014 baseline; (b) end-century mean annual shortfall frequency (% of years &lt; 2,500 kg ha⁻¹).", "96%")),
        ("h3", "3.5 Explainable AI attribution, 2D interaction surfaces, partial dependence, and direct APSIM verification"),
        ("p", "Evaluating 10-fold profile-grouped out-of-fold permutation importance separately within each species from the single pure-APSIM HGB model clarifies distinct ecological controls without dual-explainer ambiguity (Table 7; Fig. 8a). Within maize (n = 2,160 runs), categorical cultivar identity produces by far the largest RMSE penalty when permuted (ΔRMSE = 962 ± 157 kg ha⁻¹), driven by the structural yield gap between hybrids (Dekalb_XL82, GH_5009) and local open-pollinated malawi_local, followed by root-zone bulk density (243 ± 291 kg ha⁻¹), growing-season solar radiation (179 ± 134 kg ha⁻¹), site elevation (89 ± 133 kg ha⁻¹), sowing/nitrogen management rule (85 ± 29 kg ha⁻¹), and March–May onset rainfall (63 ± 50 kg ha⁻¹). Within sorghum (n = 2,160 runs), thermal and early-season moisture variables rival cultivar choice: growing-season minimum temperature ranks first (238 ± 195 kg ha⁻¹), followed by cultivar identity (159 ± 41 kg ha⁻¹), March–May onset rainfall (151 ± 66 kg ha⁻¹), growing-season solar radiation (118 ± 78 kg ha⁻¹), management rule (73 ± 23 kg ha⁻¹), site elevation (56 ± 73 kg ha⁻¹), annual rainfall (43 ± 61 kg ha⁻¹), and root-zone organic carbon (38 ± 21 kg ha⁻¹)."),
        ("p", "Global signed marginal XAI attribution across all 60 profiles (Fig. 9a) complements permutation importance by exposing both magnitude and directional sign on annual shortfall probability: elevated growing-season minimum temperature (mean |Δp| = 0.069) drives the largest positive risk excursions (+0.20 to +0.58 in warm lowland runs), followed by cultivar identity (0.060), low growing-season solar radiation (0.053), March–May onset rainfall extremes (0.048), and fixed sowing management (0.027). Two-dimensional interaction surfaces (Fig. 9b–c) pinpoint exact compound-stress thresholds where annual shortfall probability crosses τ = 0.30: for early sorghum, risk escalates steeply once growing-season Tmin exceeds ~22.5 °C across nearly all onset rainfall regimes—and also under very cool, wet upland onsets (>800 mm; Fig. 9b)—whereas for hybrid maize (Dekalb_XL82), the τ = 0.30 boundary is breached only where high night-time temperatures (>24.5 °C) coincide with reduced radiation (<16.8 MJ m⁻² d⁻¹; Fig. 9c). Local additive decompositions at three genuinely unseen hold-out profiles trained exclusively on the 48 CV sites (Fig. 9d) transparently explain site-specific risk classification: arid rift-floor P103 (384 m; predicted shortfall p̂ = 0.75) receives large positive risk shifts from low elevation (+0.36), reduced effective radiation (+0.30), and extreme night-time heat (+0.21), whereas unseen Midland P125 (p̂ = 0.00) and Highland P150 (p̂ = 0.04) remain buffered by favorable radiation and moderate Tmin."),
        ("p", "One-dimensional partial-dependence curves across six primary environmental gradients corroborate these nonlinear thresholds (Fig. 10). Increasing growing-season minimum temperature triggers a step-like surge in shortfall probability once night-time temperatures exceed ~19–22 °C in sorghum and ~22–24.5 °C in maize as accelerated thermal-time accumulation compresses grain-filling duration (Fig. 10b). Conversely, low growing-season solar radiation (<16.8 MJ m⁻² d⁻¹ under persistent highland cloud cover) elevates maize shortfall probability above 0.30 before stabilizing near 0.12 above 17.5 MJ m⁻² d⁻¹ (Fig. 10c). March–May onset rainfall exhibits contrasting dual tails (Fig. 10a), while marginal curves for vapour-pressure deficit, annual rainfall, and soil bulk density remain flatter on average (Fig. 10d–f), indicating site-specific interaction effects."),
        ("p", "Testing the sowing adaptation mechanism directly on raw APSIM NextGen outputs across all 60 profiles (Fig. 8b) verifies the agronomic effect of pure rainfall-triggered sowing under identical nitrogen regimes. Under 1985–2014 baseline weather, adapted versus fixed (DOY 135) sowing shifts maize yield by −8 kg ha⁻¹ overall (+75 kg ha⁻¹ in Lowland and +69 kg ha⁻¹ in Midland, offset by −169 kg ha⁻¹ in cool Highland sites) and lifts sorghum by +158 kg ha⁻¹ across all zones, scaling positively with March–May onset rainfall (r = +0.24 to +0.25, p ≈ 0.06). Under end-century SSP5-8.5 ensemble forcing, the APSIM adapted-sowing yield advantage expands to +382 kg ha⁻¹ in maize (+788 kg ha⁻¹ in Midland, +181 in Lowland, +177 in Highland; baseline-adjusted climate-specific Midland increment +719 kg ha⁻¹) and +412 kg ha⁻¹ in sorghum (+342 to +484 kg ha⁻¹ across zones), verifying directly within APSIM that earlier establishment buffers warm-season shortening (noting that single-GCM forcing moderates Lowland sowing gains; Tema et al., in review)."),
        ("tbl", ("<b>Table 7.</b> Top ten pure-APSIM predictors ranked by 10-fold profile-grouped out-of-fold permutation importance (mean ΔRMSE ± fold SD, kg ha⁻¹) computed separately within maize (n = 2,160) and within sorghum (n = 2,160) on the single pure-APSIM HGB model.", t7_hdr, t7_rows, t7_aln, False, None)),
        ("fig", ("Fig4_P2_Importance_and_APSIM_Mechanism_300dpi.png", "<b>Fig. 8.</b> (a) Within-crop 10-fold profile-grouped out-of-fold permutation importance (ΔRMSE, kg ha⁻¹) from the single pure-APSIM HGB surrogate. (b) Direct APSIM NextGen verification of the adapted-minus-fixed sowing yield advantage against March–May onset rainfall across all 60 profiles under baseline and SSP5-8.5 end-century climates.", "96%")),
        ("fig", ("Fig_Q1_ExplainableAI_MarginalSHAP_and_2DInteractions_300dpi.png", "<b>Fig. 9.</b> Systematic 60-profile Explainable AI (XAI) diagnostics from the single pure-APSIM HGB model: (a) global signed conditional marginal attribution beeswarm on annual shortfall probability across all 60 profiles (N = 1,440 balanced runs, colored low-to-high predictor value); (b) 2D thermal × onset-rainfall interaction surface for early sorghum with τ = 0.30 contour and SSP5-8.5 profiles; (c) 2D thermal × solar-radiation interaction surface for Dekalb_XL82 maize; and (d) local additive XAI decomposition at three unseen hold-out sites (P103, P125, P150) using the 48-profile hold-out model.", "98%")),
        ("fig", ("Fig7_Q1_Nonlinear_PartialDependence_6Vars_300dpi.png", "<b>Fig. 10.</b> Six-variable nonlinear partial-dependence curves of predicted annual yield-shortfall probability (&lt;2,500 kg ha⁻¹) for maize (solid blue) and sorghum (dashed orange) across 35 environmental quantiles on the pure-APSIM HGB model. Shaded envelopes denote the 25th–75th percentile spread across factorial runs; horizontal dotted lines mark the τ = 0.30 risk-zoning threshold.", "100%")),
        ("h3", "3.6 Lowland elevation bimodality and 60-profile Area of Applicability"),
        ("p", "Auditing APSIM simulated early sorghum yields across all 20 Lowland profiles (<1,200 m) alongside the 60-profile predictor-space Dissimilarity Index resolves an apparent paradox between unmasked spatial projections and profile-mean Lowland declines (Fig. 11; Supplementary Table S4). Within the Lowland stratum, APSIM exhibits stark elevation bimodality: at the four lowest hyper-arid rift-floor profiles (<450 m: P100 at 365 m, P103 at 384 m, P101 at 390 m, and P104 at 418 m), low baseline rainfall (459–675 mm yr⁻¹) suppresses baseline yields to 30–1,888 kg ha⁻¹, and projected +61% ensemble precipitation increases lift end-century yields to 1,749–2,631 kg ha⁻¹—yet three of those four profiles still fail to reach 2,500 kg ha⁻¹ (Fig. 11a). By contrast, 15 of the 16 upper-Lowland profiles (809–1,199 m) experience −5% to −46% yield losses under SSP5-8.5 warming, driving the overall 20-profile APSIM Lowland decline of −8.8%."),
        ("p", "Computing the 16-variable importance-weighted Dissimilarity Index (Eq. 6) across all 1,280,284 basin pixels yields a Meyer–Pebesma AOA threshold of DI = 2.22, placing 86.9% of total basin area inside the AOA (Fig. 11b). Predictor-space coverage is nearly complete across the basin's core agricultural belts—99.9% of Midland (mean DI = 1.19) and 100.0% of Highland (mean DI = 1.15)—capturing 98.9% of MapSPAM 2020 maize cropland (198,955 of 201,172 ha) and 93.9% of sorghum cropland (90,483 of 96,363 ha). Conversely, 82.1% of the hot, arid <500 m lower-Omo pastoral floor exceeds the AOA limit (mean DI = 4.31; 35.6% of all Lowland pixels). Auditing covariate shift between the 60 point profiles and the continuous basin raster (Supplementary Table S6) reveals good point-to-raster reconstruction fidelity for elevation (r = 0.999, RMSE = 35.6 m), pH (r = 0.980), bulk density (r = 0.967), sand (r = 0.911), organic carbon (r = 0.902), and clay (r = 0.856, RMSE = 4.7%), alongside a low-power joint adversarial validation AUC of 0.504 (60 vs. 5,000 pixels). However, per-variable two-sample KS tests detect significant marginal covariate shifts in soil texture and bulk properties (Sand D = 0.549, Clay D = 0.422, p < 0.001; Bulk Density D = 0.230, OC D = 0.227, p < 0.004; Elevation D = 0.181, p = 0.036). Because the 60-profile design uses equal allocation by elevation zone (20 sites per zone), marginal shifts relative to the basin-wide pixel distribution are expected, and the Meyer–Pebesma AOA mask handles this only partially because it evaluates importance-weighted nearest-neighbour distances rather than matching marginal soil distributions."),
        ("fig", ("Fig3_P2_Lowland_Bimodality_and_AOA_Map_300dpi.png", "<b>Fig. 11.</b> (a) APSIM NextGen simulated early sorghum grain yield (adapted sowing) across all 20 Lowland profiles ordered by elevation (365–1,199 m) under baseline and SSP5-8.5 end-century climates relative to the 2,500 kg ha⁻¹ benchmark. (b) Full-basin 60-profile predictor-space Dissimilarity Index (DI) and Meyer–Pebesma Area of Applicability (AOA threshold DI = 2.22; 86.9% of basin area inside AOA).", "96%")),
        ("h3", "3.7 Full-basin spatial yield levels, conditional shortfall risk in hectares, and 30-year per-GCM shortfall audit"),
        ("p", "Figure 12 displays full-basin continuous SSP5-8.5 end-century projections of mean grain yield level and annual yield-shortfall probability for adapted Dekalb_XL82 maize and early sorghum from 4.4° N to 9.4° N, with diagonal hatching and dashed outlines flagging the 13.1% out-of-AOA lower-rift zone and solid navy contours marking the τ = 0.30 threshold (complete 6-cultivar × 4-scenario full-basin panels appear in Supplementary Figs. S1–S2). Tables 8–10 and Fig. 13 report MapSPAM 2020 V2R0 physical cropland-weighted yield levels and conditional shortfall risk strictly inside the AOA on one fully reconciled raster basis (per Section 3.4, mapped percentage yield changes are not reported as climate-change results; Table 6 provides the APSIM climate-change reference)."),
        ("p", "Within the Area of Applicability, cropland-weighted SSP5-8.5 mean yield levels for adapted Dekalb_XL82 maize remain high across Highland (4,871 vs. 4,869 kg ha⁻¹ baseline across 91,043 ha; mean annual shortfall probability 3.8%, flagging 0 ha / 0.0% at τ = 0.30; Tables 8 and 10) and Midland (4,597 vs. 4,977 kg ha⁻¹ across 96,619 ha; shortfall probability 7.4%, flagging 27 ha / 0.03%), while applicable Lowland maize (11,294 ha) averages 3,984 vs. 4,942 kg ha⁻¹ (shortfall probability 15.3%, flagging 57 ha / 0.5%; total basin adapted Dekalb_XL82 flagged = 84 ha / 0.04%)."),
        ("p", "Unfertilised early sorghum displays higher conditional risk exposure around the 2,500 kg ha⁻¹ benchmark, yet expressing risk in absolute MapSPAM 2020 hectares reframes spatial priorities (Tables 8–10; Fig. 12d, Fig. 13b). Inside the AOA (90,483 ha), SSP5-8.5 cropland-weighted yield levels average 2,790 kg ha⁻¹ in Lowland (baseline 3,188), 3,123 kg ha⁻¹ in Midland (3,313), and 3,293 kg ha⁻¹ in Highland (3,404). Although Lowland sorghum has the highest percentage share exceeding τ = 0.30 (0.2% to 52.7%), applicable Lowland sorghum comprises only 1,872 ha in total, so 52.7% corresponds to just 986 ha (9.3% of all flagged sorghum area). By contrast, Midland (10.1% = 4,596 ha) and Highland (11.7% = 5,065 ha) account for 90.7% (9,661 of 10,647 ha) of all risk-flagged sorghum cropland inside the AOA (Table 9)."),
        ("p", "Threshold and cultivar sensitivity (Tables 9–10) show that conditional flagged areas depend strongly on the yield benchmark—crucial because simulated absolute yields exceed empirical HarvestStat/CSA administrative yields by large cultivar-dependent margins (Tema et al., in review). Raising the operating cutoff from τ = 0.30 to nested-CV τ = 0.44 at 2,500 kg ha⁻¹ reduces flagged maize from 84 ha to 0 ha across all zones and halves flagged early sorghum from 10,647 ha (11.8%) to 5,303 ha (5.9%: 402 ha Lowland [21.4%], 3,057 ha Midland [6.7%], 1,844 ha Highland [4.3%]). Across yield benchmarks at τ = 0.30, flagged maize spans 0 ha (0.0%) at 2,000 kg ha⁻¹, 84 ha (0.04%) at 2,500 kg ha⁻¹, and 9,121 ha (4.6%: 1,906 Lowland, 5,656 Midland, 1,559 Highland) at 3,000 kg ha⁻¹; flagged early sorghum spans 1,496 ha (1.7%) at 2,000 kg ha⁻¹, 10,647 ha (11.8%) at 2,500 kg ha⁻¹, and 47,057 ha (52.0%: 1,869 Lowland, 31,092 Midland, 14,096 Highland) at 3,000 kg ha⁻¹. Across cultivars at 2,500 kg ha⁻¹ / τ = 0.30, flagged maize cropland remains 0.0% for Dekalb_XL82 and 1.0% for GH_5009 versus 27.6% for low-potential malawi_local, while sorghum spans 8.6% (medium), 10.0% (Buster), and 11.8% (early)."),
        ("p", "Finally, auditing true 30-year annual shortfall frequencies (fraction of 30 simulated years <2,500 kg ha⁻¹) directly across the 4,320 full 30-year individual-GCM runs (Supplementary Table S6) quantifies the exact impact of daily six-model ensemble averaging on both interannual variability and shortfall risk. Under SSP5-8.5 adapted management, single-GCM forcing raises interannual yield SD (SD ratio single-GCM / Ens-6 = 1.067 for basin maize [1.005–1.156 across zones] and 1.121 for basin unfertilised sorghum [1.073–1.224]) and CV (CV ratio = 1.322 maize, 1.261 sorghum) while elevating empirical annual shortfall frequency across BOTH crops: basin maize rises +8.6 pp from 8.7% (Ens-6) to 17.3% [9.3%, 26.3%] across the 6 GCMs (Lowland 17.7% → 34.1% [21.0, 46.3]; Midland 2.2% → 6.6% [1.8, 15.0]; Highland 6.3% → 11.2% [4.8, 17.8]), and unfertilised basin sorghum rises +10.3 pp from 25.1% to 35.4% [17.5%, 51.6%] (Lowland 45.3% → 62.3% [40.5, 79.2]; Midland 14.0% → 22.9%; Highland 15.8% → 20.9%; matched 30 N sorghum rises +6.6 pp from 8.4% to 15.0% [7.9, 23.5]). Applying the ensemble-trained HGB surrogate directly to the 720 single-GCM .met predictor sets across all 2,880 matching archive-spec runs (Maize 30 N + Sorghum 0 N) yields moderate transferability (Yield R² = 0.774, RMSE = 549 kg ha⁻¹, Bias = −252 kg ha⁻¹; p_shortfall R² = 0.728, RMSE = 0.161) but exposes a systematic +0.067 shortfall probability bias (APSIM minus surrogate: +0.041 maize, +0.093 sorghum; ECE = 0.067 vs. 0.008 under Ens-6 LOPO). Because this +6.7 pp bias precludes reliable scaling of ensemble-trained rasters to single-GCM hectares, per-GCM shortfall ranges are reported strictly at the profile level, and ensemble-mean maps should be interpreted as systematically lower than single-GCM profile shortfall frequencies for both maize and sorghum."),
        ("fig", ("Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi.png", "<b>Fig. 12.</b> Full-basin continuous SSP5-8.5 end-century projections under adapted management across the Omo–Gibe Basin (4.4°–9.4° N): (a) Maize (Dekalb_XL82) mean grain yield level; (b) Sorghum (early) mean grain yield level; (c) Maize annual yield-shortfall probability (fraction of years &lt; 2,500 kg ha⁻¹); and (d) Sorghum annual yield-shortfall probability. Diagonal hatching and dashed outlines delineate the 13.1% out-of-AOA domain (DI &gt; 2.22); solid navy contours mark the τ = 0.30 risk-zoning threshold; white circles denote the 60 APSIM simulation profiles.", "91%")),
        ("tbl", ("<b>Table 8.</b> MapSPAM 2020 V2R0 cropland-weighted yield levels (kg ha⁻¹), mean annual shortfall probability (% of years &lt; 2,500 kg ha⁻¹), and risk-zoned cropland share (p_shortfall ≥ 0.30) inside the 60-profile Area of Applicability for adapted headline cultivars (1985–2014 baseline vs. 2070–2099 SSP5-8.5). Percentages match absolute hectares in Table 10 exactly; profile-level climate changes appear in Table 6.", t8_hdr, t8_rows, t8_aln, False, [3])),
        ("tbl", ("<b>Table 9.</b> Sensitivity of MapSPAM 2020 V2R0 cropland-weighted yield levels (kg ha⁻¹) and yield-shortfall risk zoning across all six simulated cultivars inside the 60-profile Area of Applicability under adapted management across all four climate windows.", t9_hdr, t9_rows, t9_aln, False, [3])),
        ("tbl", ("<b>Table 10.</b> Raster-consistent MapSPAM 2020 V2R0 hectare and percentage sensitivity of SSP5-8.5 end-century risk-flagged cropland inside the 60-profile AOA across three yield thresholds (2,000, 2,500, and 3,000 kg ha⁻¹) and probability cutoffs τ = 0.20, 0.30† (retained map cutoff, matching Table 8 exactly), 0.40, and 0.44* (nested-CV cutoff). Total AOA cropland: Maize = 198,955 ha (Lowland 11,294; Midland 96,619; Highland 91,043); Sorghum = 90,483 ha (Lowland 1,872; Midland 45,346; Highland 43,265).", t11_hdr, t11_rows, t11_aln, False, t11_seps)),
        ("fig", ("Fig6_P2_MapSPAM_Cropland_Summary_300dpi.png", "<b>Fig. 13.</b> MapSPAM 2020 cropland-weighted (a) mean grain yield levels and (b) cropland share exceeding the τ = 0.30 annual shortfall-risk threshold inside the 60-profile Area of Applicability for adapted Dekalb_XL82 maize and early sorghum (baseline vs. SSP5-8.5 end-century).", "96%")),
    ]),
    ("4 Discussion", [
        ("h3", "4.1 Comparative strengths of boosting, bagging, neural networks, and multi-family ensembles"),
        ("p", "Benchmarking four genuinely distinct model families on identical pure-APSIM inputs reveals why single-metric model selection can overlook critical physical properties of crop-model emulators. Histogram Gradient Boosting (HGB) achieves the lowest yield RMSE (371 kg ha⁻¹ LOPO; 364 kg ha⁻¹ hold-out) and sharpest probability calibration (ECE = 0.008) because sequential residual trees capture abrupt threshold interactions between cultivar identity, soil bulk density, radiation, and temperature. Parallel tree ensembles (RF and ET) deliver strong discrimination (ROC-AUC = 0.967–0.973) and high directional sign agreement on climate deltas (92.3%–95.3%), yet average across piecewise-constant leaves that compress extreme warm-tail yield shifts (RF mean ΔY = −78 kg ha⁻¹ vs. −267 kg ha⁻¹ in APSIM; ET slope = 0.605)."),
        ("p", "In contrast, the regularized Multi-Layer Perceptron (MLP), despite slightly higher overall yield RMSE (444 kg ha⁻¹), achieves the highest single-model KGE (0.923), strongest single-model shortfall classification (PR-AUC = 0.888, F1 = 0.782, MCC = 0.750), and—most notably—preserves 76% of APSIM's mean end-century climate-change amplitude (mean ΔY = −203 kg ha⁻¹, slope = 0.735) because continuous ReLU hyperplanes extrapolate smoothly beyond historical thermal bounds. Combining all four architectures in Ens-4 captures complementary bias–variance benefits, attaining the highest annual shortfall frequency R² (0.796), highest ROC-AUC (0.977 LOPO; 0.988 hold-out), and highest ΔY correlation (r = 0.941, R² = 0.885). These results align with emerging multi-model emulator suites such as CROMES (Folberth et al., 2025) and suggest that hybrid tree–neural ensembles merit wider adoption whenever emulators must predict both absolute yields and extreme end-century climate deltas."),
        ("h3", "4.2 Spatial leakage, auxiliary proxy overfitting, and validation standards"),
        ("p", "Our 3 × 4 ablation and four-family random-vs.-LOPO comparison provide concrete quantitative evidence reinforcing warnings in spatial machine learning (Roberts et al., 2017; Meyer et al., 2019; Schratz et al., 2019; Karasiak et al., 2022). Splitting factorial crop simulations randomly across folds inflates apparent yield R² from 0.87–0.91 to 0.95–0.98 and cuts apparent RMSE nearly in half across every single model family, merely measuring interpolation among scenarios at already-seen locations. Equally important, adding 45 auxiliary satellite greenness, land-cover, terrain, and spatial-neighbour covariates that APSIM never uses degrades unseen-site generalization across both 60-profile LOPO-CV (R² 0.910 → 0.882) and 12-profile hold-out (0.907 → 0.856) while inflating hold-out over-prediction bias. Restricting crop-model surrogates strictly to physical variables that force the underlying process model—and reporting 60-profile LOPO-CV with profile-cluster bootstrap CIs beside any hold-out split—establishes a systematic, parsimonious benchmark."),
        ("h3", "4.3 Direct empirical annual shortfall probabilities versus binary mean-yield thresholding"),
        ("p", "A central practical advance of this work is predicting the 30-year empirical fraction of harvest years below 2,500 kg ha⁻¹ directly from archived annual simulations rather than dichotomizing 30-year mean yield. Binary mean-yield indicators destroy intra-run variance, treat 2,499 and 2,501 kg ha⁻¹ as opposite certainties, and force reliance on post-hoc calibration curves that break down whenever target sites experience higher failure prevalence than training sites (ECE = 0.054–0.077). By contrast, direct annual shortfall frequency regression achieves out-of-profile ECE = 0.008 (0.006 on 25 variables) with observed-to-predicted ratios near 1.0× across every risk interval and ROC-AUC = 0.970–0.977, providing decision-makers with an immediately interpretable conditional frequency metric ('expected proportion of shortfall seasons over a 30-year climate window') without post-hoc calibration tuning."),
        ("h3", "4.4 Reconciling Lowland climate responses via Meyer–Pebesma Area-of-Applicability boundaries"),
        ("p", "Integrating the Meyer and Pebesma (2021) Area of Applicability resolved a key physical-versus-statistical tension in the lower Omo–Gibe Basin. Without an applicability boundary, unmasked Lowland averages are heavily weighted by the sparsely sampled hyper-arid rift floor (<500 m, where only four simulated profiles exist and 82.1% of grid cells exceed DI = 2.22), amplifying large percentage gains from near-zero baseline yields under wetter CMIP6 projections while masking widespread upper-Lowland yield declines (−5% to −46% across 15 of 16 profiles between 809 and 1,199 m). Displaying continuous full-basin maps with explicit diagonal hatching for out-of-AOA terrain while anchoring MapSPAM 2020 cropland statistics inside the AOA preserves 98.9% of basin maize cropland and 93.9% of sorghum cropland and aligns Lowland spatial early sorghum (−12.5%) closely with APSIM (−8.8% Ens-6; −8.6% 6-GCM mean), while Table 6 explicitly discloses the cropland-weighted sign shifts in Midland maize and Highland sorghum."),
        ("h3", "4.5 Agronomic implications for cultivar targeting, absolute cropland exposure, and sowing adaptation"),
        ("p", "Coupling direct APSIM mechanism tests with hectare-resolved risk zoning clarifies where existing agronomic interventions suffice and where transformational adaptation is required. Direct verification across all 60 profiles confirms that adapted rainfall-triggered sowing delivers substantial end-century buffering in the ensemble-mean archive (+382 kg ha⁻¹ mean maize gain, reaching +788 kg ha⁻¹ in Midland; +412 kg ha⁻¹ mean sorghum gain), while individual-GCM runs in Tema et al. (in review) show that the Midland maize advantage persists robustly across all six GCMs whereas Lowland early sowing becomes exposed to single-GCM dry spells. Inside the AOA, adapted commercial maize hybrids (Dekalb_XL82, GH_5009) keep Midland and Highland cropland—representing >94% of basin maize area—below 1% risk-flagged area through 2070–2099 under SSP5-8.5 (only 84 ha flagged for Dekalb_XL82 at τ = 0.30; 0 ha at τ = 0.44), whereas continuing with low-potential local maize (malawi_local) leaves 27.6% exposed. For early sorghum, pairing percentage shares with absolute hectares is decisive: although 52.7% of applicable Lowland sorghum exceeds τ = 0.30, that comprises only 986 ha (402 ha at τ = 0.44), whereas Midland (4,596 ha) and Highland (5,065 ha) account for 91% of all risk-flagged sorghum area—pointing toward both targeted Lowland heat tolerance above 22 °C night-time temperatures (Fig. 9b, Fig. 10b) and broader Midland/Highland sorghum cultivar and fertility improvement."),
        ("h3", "4.6 Methodological limitations and future directions"),
        ("ul", [
            ("Inherited process-model limits and conditional risk framing: ", "The surrogate inherits all structural assumptions of the underlying APSIM archive (Tema et al., in review): uncalibrated cultivar parameter sets (maize at 30 kg N ha⁻¹ vs. unfertilised sorghum), constant ~350 ppm atmospheric [CO₂], near-constant Hargreaves solar radiation, 1 km SoilGrids profiles without bedrock truncation, and exclusion of biotic pests, weeds, and waterlogging. Because simulated absolute yields exceed empirical HarvestStat/CSA regional yields by substantial cultivar-dependent margins, all shortfall maps represent conditional scenario risk rather than operational forecasts (bounded across thresholds 2,000–3,000 kg ha⁻¹, cutoffs τ = 0.20–0.44, and all six cultivars in Tables 9–10)."),
            ("Climate-delta attenuation and spatial-block extrapolation error: ", "Even the least-attenuated models (MLP slope = 0.735; HGB slope = 0.733) shrink extreme warm-tail ΔY magnitudes by ~26% relative to APSIM, and contiguous 5-block spatial-block CV confirms lower extrapolation skill (R² = 0.644, RMSE = 739 kg ha⁻¹) than LOPO-CV (R² = 0.910) with significant soil-texture KS shifts between the 60 profiles and basin pixels. Scenario-minus-baseline ΔY projections should therefore draw from profile-level APSIM ensembles rather than raster subtraction of surrogate maps."),
            ("Ensemble-mean variability damping and lower-rift density: ", "Our audit of the 4,320 full 30-year individual-GCM runs (Supplementary Table S6) demonstrates that daily six-model averaging lowers empirical annual shortfall frequency (<2,500 kg ha⁻¹) by −8.6 pp in basin maize (8.7% vs. 17.3%) and −10.3 pp in unfertilised sorghum (25.1% vs. 35.4%; SD ratio 1.07–1.12, CV ratio 1.26–1.32), while the ensemble-trained HGB surrogate exhibits a +0.067 shortfall bias (ECE = 0.067) when applied directly to single-GCM predictors. Training multi-GCM surrogates directly on individual-GCM daily realisations and densifying soil–climate profiles below 500 m (where 82.1% of terrain sits outside the AOA) remain priorities for future operationalization."),
        ]),
    ]),
    ("5 Conclusions", [
        ("p", "Auditing four machine-learning families (HGB, RF, ET, MLP) and two ensembles across 18 evaluation metrics on the shared 4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen archive—reconciled against 4,320 full 30-year individual-GCM runs—shows that contiguous spatial-block validation, predictor parsimony, direct annual shortfall modeling, and explicit applicability boundaries are essential for credible regional crop-model upscaling. Under our primary spatial-extrapolation benchmark (5-block contiguous spatial-block CV), HGB (R² = 0.644, RMSE = 739 kg ha⁻¹; nested-tuned 0.638), Ens-4 (0.632), and ET (0.619) are statistically comparable (paired profile-cluster 95% CIs include zero) and outperform RF (0.572) and MLP (0.485), whereas random 8-fold CV inflates yield R² to 0.95–0.98 via site leakage and adding 45 non-APSIM covariates degrades generalization across every non-leaky scheme. Under 60-profile LOPO-CV, HGB achieves R² = 0.910 (RMSE = 371 kg ha⁻¹, ECE = 0.008) while Ens-4 leads ROC-AUC (0.977) and ΔY correlation (r = 0.941), and direct 30-year annual shortfall frequency regression removes binary miscalibration without post-hoc tuning. Because a 7-step decomposition reveals measurable profile-to-map gaps from spatial support, model attenuation, and predictor reconstruction (Midland maize, Highland maize, and Highland sorghum), mapped outputs present yield levels and conditional shortfall risk only while Table 6 anchors climate-change percentages on APSIM profiles. Inside the 60-profile AOA (86.9% basin area; >93.9% MapSPAM 2020 V2R0 cereal cropland), SSP5-8.5 risk zoning at τ = 0.30 flags 84 ha (0.04%) of adapted hybrid maize at 2,500 kg ha⁻¹ (0 ha at 2,000; 9,121 ha at 3,000 kg ha⁻¹; 0 ha at nested-CV τ = 0.44) versus 10,647 ha (11.8%) of unfertilised early sorghum (1,496 ha at 2,000; 47,057 ha [52.0%] at 3,000 kg ha⁻¹; 5,303 ha at τ = 0.44), with 91% of flagged sorghum in Midland (4,596 ha) and Highland (5,065 ha). Because simulated yields exceed administrative statistics and single-GCM forcing elevates profile shortfall by +8.6 to +10.3 pp, all spatial risk zones represent conditional scenario risk rather than operational forecasts."),
    ]),
    ("Data and code availability", [
        ("p", "The complete 4,320-run APSIM NextGen summary archive, 129,600-record annual harvest dataset, four-model 60-profile leave-one-profile-out predictions, 18-metric benchmark and ablation tables, 19-stratum subgroup diagnostics, full-basin 250 m GeoTIFF rasters, and standalone Python reproduction scripts will be deposited in a public open-access repository (Zenodo) upon manuscript acceptance and are available from the corresponding author upon reasonable request."),
    ]),
    ("Author contributions (CRediT)", [
        ("p", "Wallelgn Melese Tema: Conceptualization, Methodology, Software, Validation, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft, Writing – review & editing. Eben Afrifa-Yamoah: Supervision, Statistical methodology, Validation and diagnostic design, Writing – review & editing."),
    ]),
    ("Funding, acknowledgements, and competing interests", [
        ("p", "This work received no external commercial funding. The authors thank the African Union Commission and the Pan African University Institute of Water and Energy Sciences (PAUWES), Abou Bekr Belkaïd University of Tlemcen, for scholarship and institutional support, and Edith Cowan University for supervisory collaboration and constructive review comments. The authors declare no competing interests. Ethics declaration: not applicable."),
    ]),
]

# =========================================================================
# 1. BUILD 20-PAGE Q1 PAPER 2 MANUSCRIPT (.PDF, .DOCX, AND OVERLEAF .TEX)
# =========================================================================
html_parts = [
    f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{LATEX_CSS}</style></head><body>",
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
    "<p class='keywords'><b>Keywords:</b> surrogate modelling; APSIM NextGen; multi-model benchmark; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin</p>",
]

ms_doc = setup_latex_docx()
docx_title(ms_doc, MS_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
ms_doc.add_heading("Abstract", level=1)
docx_p(ms_doc, MS_ABSTRACT)
ms_doc.add_heading("Highlights", level=2)
for h_i in MS_HIGHLIGHTS:
    docx_bullet(ms_doc, None, h_i)
docx_p(ms_doc, "surrogate modelling; APSIM NextGen; multi-model benchmark; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin", bold_prefix="Keywords: ")

def fmt_math_html(s):
    """Replace raw ASCII math underscores in HTML prose/captions with publication-grade subscripts."""
    repl = [
        ("p_shortfall", "<i>p</i><sub>shortfall</sub>"),
        ("Y_future", "<i>Y</i><sub>future</sub>"),
        ("Y_baseline", "<i>Y</i><sub>baseline</sub>"),
        ("ΔY_Surrogate", "Δ<i>Y</i><sub>Surrogate</sub>"),
        ("ΔY_APSIM", "Δ<i>Y</i><sub>APSIM</sub>"),
        ("RMSE_ΔY", "RMSE<sub>ΔY</sub>"),
        ("Y_i", "<i>Y<sub>i</sub></i>"),
        ("Ŷ_i", "<i>Ŷ<sub>i</sub></i>"),
        ("p_i", "<i>p<sub>i</sub></i>"),
        ("p̂_i", "<i>p̂<sub>i</sub></i>"),
        ("w_j", "<i>w<sub>j</sub></i>"),
        ("d̄_LOO", "<i>d̄</i><sub>LOO</sub>"),
        ("φ_ij = f(x_i) − E_{bg}[f(x_{i,−j}, x_{bg,j})]", "<i>φ<sub>ij</sub></i> = <i>f</i>(<b>x</b><sub><i>i</i></sub>) − E<sub>bg</sub>[<i>f</i>(<b>x</b><sub><i>i</i>,−<i>j</i></sub>, <i>x</i><sub>bg,<i>j</i></sub>)]"),
    ]
    for a, b in repl:
        s = s.replace(a, b)
    return s

for sec_title, items in MS_SECTIONS:
    html_parts.append(f"<h2>{sec_title}</h2>")
    ms_doc.add_heading(sec_title, level=1)
    for kind, val in items:
        if kind == "h3":
            html_parts.append(f"<h3>{val}</h3>")
            ms_doc.add_heading(val, level=2)
        elif kind == "p":
            html_parts.append(f"<p>{fmt_math_html(val)}</p>")
            docx_p(ms_doc, val)
        elif kind == "eq":
            eq_html, eq_num, eq_plain = val
            html_parts.append(f"<div class='eq-row'><div class='eq-body'>{eq_html}</div><div class='eq-num'>{eq_num}</div></div>")
            docx_p(ms_doc, eq_plain, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif kind == "ul":
            html_parts.append("<ul class='bullets'>" + "".join(f"<li><b>{bp}</b>{fmt_math_html(tx)}</li>" for bp, tx in val) + "</ul>")
            for bp, tx in val:
                docx_bullet(ms_doc, bp, tx)
        elif kind == "tbl":
            cap, hdr, rws, aln, ab, seps = val
            html_parts.append(html_table(fmt_math_html(cap), [fmt_math_html(h) for h in hdr], rws, aln, allow_break=ab, sep_rows=seps))
            docx_booktabs_table(ms_doc, cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">"), hdr, rws, aln)
        elif kind == "fig":
            fn, cap, mw = val
            html_parts.append(html_fig(fn, fmt_math_html(cap), max_w=mw))
            w_in = 5.3 if mw == "76%" else (5.9 if mw == "91%" else 6.4)
            docx_fig(ms_doc, fn, cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">"), width_in=w_in)

html_parts.append("<h2>References</h2>")
ms_doc.add_heading("References", level=1)
for rf in REFS_FULL:
    html_parts.append(f"<p class='ref-item'>{rf}</p>")
    p_r = docx_p(ms_doc, rf)
    p_r.paragraph_format.left_indent = Inches(0.32)
    p_r.paragraph_format.first_line_indent = Inches(-0.32)
    p_r.paragraph_format.space_after = Pt(4)
    for run in p_r.runs:
        run.font.size = Pt(9.4)

html_parts.append("</body></html>")
ms_doc.save("Paper2_Manuscript_v3_Validated.docx")
render_pdf_chrome("\n".join(html_parts), os.path.join(OUT_DIR, "_ms_p2_v3_render.html"), "Paper2_Manuscript_v3_Validated.pdf")

# Write Overleaf-ready LaTeX .tex source
def tex_esc(s):
    return (s.replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%")
             .replace("#", r"\#").replace("_", r"\_").replace("²", r"$^2$").replace("⁻¹", r"$^{-1}$")
             .replace("⁻²", r"$^{-2}$").replace("−", r"$-$").replace("–", "--").replace("—", "---")
             .replace("×", r"$\times$").replace("≥", r"$\geq$").replace("≤", r"$\leq$").replace("±", r"$\pm$")
             .replace("°", r"$^\circ$").replace("τ", r"$\tau$").replace("Δ", r"$\Delta$").replace("→", r"$\rightarrow$")
             .replace("α", r"$\alpha$").replace("σ", r"$\sigma$").replace("μ", r"$\mu$").replace("≈", r"$\approx$"))

TEX_EQS = {
    "(1)": r"\begin{equation} p_{\mathrm{shortfall},i} = \frac{1}{30}\sum_{t=1}^{30}\mathbb{I}\!\left(Y_{i,t} < 2{,}500\ \mathrm{kg\,ha^{-1}}\right) \end{equation}",
    "(2)": r"\begin{equation} d = 1 - \frac{\sum_{i=1}^{N}(Y_i - \hat{Y}_i)^2}{\sum_{i=1}^{N}\left(|\hat{Y}_i - \bar{Y}| + |Y_i - \bar{Y}|\right)^2} \end{equation}",
    "(3)": r"\begin{equation} \mathrm{KGE} = 1 - \sqrt{(r-1)^2 + (\sigma_{\hat{Y}}/\sigma_Y - 1)^2 + (\mu_{\hat{Y}}/\mu_Y - 1)^2} \end{equation}",
    "(4)": r"\begin{equation} \mathrm{ECE} = \sum_{m=1}^{M}\frac{n_m}{N}\left|\bar{p}_{\mathrm{obs},m} - \bar{p}_{\mathrm{pred},m}\right| \end{equation}",
    "(5)": r"\begin{equation} \mathrm{MCC} = \frac{\mathrm{TP}\cdot\mathrm{TN} - \mathrm{FP}\cdot\mathrm{FN}}{\sqrt{(\mathrm{TP}+\mathrm{FP})(\mathrm{TP}+\mathrm{FN})(\mathrm{TN}+\mathrm{FP})(\mathrm{TN}+\mathrm{FN})}} \end{equation}",
    "(6)": r"\begin{equation} \mathrm{DI}(\mathbf{x}) = \frac{\min_{k=1,\dots,60}\sqrt{\sum_{j=1}^{16} w_j (z_{x,j} - z_{k,j})^2}}{\bar{d}_{\mathrm{LOO}}} \end{equation}",
}

tex_lines = [
    r"\documentclass[11pt,a4paper]{article}",
    r"\usepackage[utf8]{inputenc}",
    r"\usepackage[T1]{fontenc}",
    r"\usepackage{mathptmx}",
    r"\usepackage[margin=23mm]{geometry}",
    r"\usepackage{amsmath,amssymb}",
    r"\usepackage{graphicx}",
    r"\usepackage{booktabs}",
    r"\usepackage{microtype}",
    r"\usepackage[hidelinks]{hyperref}",
    r"\usepackage{setspace}",
    r"\onehalfspacing",
    r"\begin{document}",
    r"\begin{center}",
    r"{\Large\bfseries " + tex_esc(MS_TITLE) + r"\par}\vspace{8pt}",
    r"Wallelgn Melese Tema$^{1,*}$, Eben Afrifa-Yamoah$^{2}$\par\vspace{5pt}",
    r"{\small $^1$ Pan African University Institute of Water and Energy Sciences (including Climate Change) (PAUWES), Abou Bekr Belka\"{i}d University of Tlemcen, B.P. 119, P\^{o}le Chetouane, 13000 Tlemcen, Algeria\par",
    r"$^2$ School of Science, Edith Cowan University, 270 Joondalup Drive, Joondalup, WA 6027, Australia\par",
    r"$^*$Corresponding author: \texttt{hanielcj1234@gmail.com}\par}",
    r"\end{center}\vspace{6pt}",
    r"\begin{abstract}\noindent " + tex_esc(MS_ABSTRACT) + r"\end{abstract}",
    r"\noindent\textbf{Keywords:} surrogate modelling; APSIM NextGen; multi-model benchmark; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo--Gibe Basin\par\vspace{6pt}",
]
for sec_title, items in MS_SECTIONS:
    clean_sec = sec_title.split(" ", 1)[1] if sec_title[0].isdigit() else sec_title
    tex_lines.append(r"\section{" + tex_esc(clean_sec) + r"}")
    for kind, val in items:
        if kind == "h3":
            sub_t = val.split(" ", 1)[1] if val[0].isdigit() else val
            tex_lines.append(r"\subsection{" + tex_esc(sub_t) + r"}")
        elif kind == "p":
            tex_lines.append(tex_esc(val) + "\n")
        elif kind == "eq":
            tex_lines.append(TEX_EQS[val[1]])
        elif kind == "ul":
            tex_lines.append(r"\begin{itemize}")
            for bp, tx in val:
                tex_lines.append(r"\item \textbf{" + tex_esc(bp) + r"} " + tex_esc(tx))
            tex_lines.append(r"\end{itemize}")
        elif kind == "tbl":
            cap, hdr, rws, aln, _, _ = val
            col_spec = "".join("l" if a == "L" else "r" for a in aln)
            cap_clean = cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">")
            tex_lines.append(r"\begin{table}[htbp]\centering\small")
            tex_lines.append(r"\caption{" + tex_esc(cap_clean) + r"}")
            tex_lines.append(r"\resizebox{\textwidth}{!}{\begin{tabular}{" + col_spec + r"}\toprule")
            tex_lines.append(" & ".join(r"\textbf{" + tex_esc(h) + r"}" for h in hdr) + r" \\ \midrule")
            for rw in rws:
                tex_lines.append(" & ".join(tex_esc(str(x)) for x in rw) + r" \\")
            tex_lines.append(r"\bottomrule\end{tabular}}\end{table}")
        elif kind == "fig":
            fn, cap, _ = val
            cap_clean = cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">")
            tex_lines.append(r"\begin{figure}[htbp]\centering")
            tex_lines.append(r"\includegraphics[width=0.95\textwidth]{Paper2_Revision_Outputs/Figures_300dpi/" + fn + r"}")
            tex_lines.append(r"\caption{" + tex_esc(cap_clean) + r"}\end{figure}")

tex_lines.append(r"\begin{thebibliography}{99}")
for idx_r, rf in enumerate(REFS_FULL, 1):
    tex_lines.append(r"\bibitem{ref" + str(idx_r) + r"} " + tex_esc(rf))
tex_lines.append(r"\end{thebibliography}\end{document}")
with open("Paper2_Manuscript_v3_Validated.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(tex_lines))
print("Saved Overleaf-ready LaTeX source: Paper2_Manuscript_v3_Validated.tex")

# =========================================================================
# 2. UPDATED SUPPLEMENTARY MATERIAL (INCLUDING TABLE S7: FULL 18-METRIC 4-MODEL MATRIX)
# =========================================================================
SUP_TITLE = "Supplementary Material: Spatial Upscaling and Yield-Shortfall Risk Zoning of Process-Based Maize and Sorghum Simulations Across the Omo–Gibe Basin, Ethiopia"
s1_hdr = ["Predictor Group (Count)", "Variables and Units", "Status in Final Surrogate"]
s1_aln = ["L", "L", "L"]
s1_rows = [
    ["Experimental design (4)", "Crop, Cultivar, Management rule, Climate window", "Retained (APSIM factorial design)"],
    ["Terrain & radiation (2)", "Site elevation (m), Growing-season mean solar radiation (MJ m⁻² d⁻¹)", "Retained (APSIM site forcing)"],
    ["Seasonal rainfall (3)", "Annual total rainfall, March–May onset rainfall, May–September growing-season rainfall (mm)", "Retained (APSIM daily weather summary)"],
    ["Seasonal temperature & VPD (6)", "Growing-season mean Tmax, Tmin, Tmean (°C); hot days >32 °C; extreme heat days >35 °C; mean vapour-pressure deficit (kPa)", "Retained (APSIM daily weather summary)"],
    ["Root-zone soil (5)", "0–200 cm mean bulk density (g cm⁻³), organic carbon (%), pH, clay (%), sand (%)", "Retained (20-var spatial mapping model)"],
    ["Saxton–Rawls hydraulic transforms (5)", "15-bar lower limit, drained upper limit, saturation, saturated hydraulic conductivity, total PAWC (mm)", "Tested in 25-var tabular LOPO; omitted from 20-var spatial model as algebraic texture/OC/BD transforms"],
    ["Non-APSIM auxiliary covariates (45)", "Sentinel-2 NDVI/NDWI, ESA WorldCover classes & crop fractions, JRC water occurrence, TWI/aspect/slope derivatives, elevation-detrended residuals, training-fold nearest-neighbour features", "Excluded after 3×4 ablation showed out-of-profile RMSE degradation (371–383 → 425–473 kg ha⁻¹)"],
]

s2_hdr = ["Profile", "Zone", "Elev (m)", "Runs", "Fails", "APSIM Mean", "LOPO Mean", "Bias", "RMSE", "In 12-Site Split"]
s2_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R", "R"]
s2_rows = [[r.Profile_ID, r.Z, f"{r.elevation_m:.0f}", int(r.n_runs), int(r.Failures), f"{r.Sim_Mean:,.0f}", f"{r.Pred_Mean:,.0f}", f"{r.Bias_SimMinusPred:+.0f}", f"{r.RMSE:,.0f}", "Yes" if r.In_Original_12_HoldOut else "No"] for _, r in a4_p60.sort_values(["Z", "elevation_m"]).iterrows()]

s3_hdr = ["Aggregation", "Crop", "Zone", "n runs", "APSIM Base", "APSIM SSP", "APSIM Δ%", "LOPO Base", "LOPO SSP", "LOPO Δ%", "APSIM Ann. Shortfall"]
s3_aln = ["L", "L", "L", "R", "R", "R", "R", "R", "R", "R", "R"]
s3_rows = [["Unpooled (headline)" if "Headline" in r.Definition else "Pooled (3 cultivars)", r.Crop, r.Zone, int(r.n_runs), f"{r.APSIM_Base:,.0f}", f"{r.APSIM_SSP585:,.0f}", f"{r.APSIM_Chg_pct:+.1f}%", f"{r.LOPO_Base:,.0f}", f"{r.LOPO_SSP585:,.0f}", f"{r.LOPO_Chg_pct:+.1f}%", f"{r.APSIM_AnnShortfall_Base_pct:.1f}% → {r.APSIM_AnnShortfall_SSP585_pct:.1f}%"] for _, r in t7_df.iterrows()]

s4_hdr = ["Profile", "Elev (m)", "Lat (°N)", "Cell SPAM (ha)", "Baseline", "SSP2-4.5 End", "SSP5-8.5 Mid", "SSP5-8.5 End", "ΔY (kg ha⁻¹)", "ΔY (%)"]
s4_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
s4_rows = [[r.Profile_ID, f"{r.elevation_m:.0f}", f"{r.lat:.2f}", f"{r.sorghum_ha:.1f}", f"{r.baseline:,.0f}", f"{r.ssp245_end:,.0f}", f"{r.ssp585_mid:,.0f}", f"{r.ssp585_end:,.0f}", f"{r.dY_585end:+,.0f}", f"{r.Pct_585end:+.1f}%"] for _, r in a2_prof.iterrows()]

t9_main = t9_df[~t9_df.Zone.str.contains("Lowland:")]
s5_hdr = ["Domain", "Crop", "Cultivar", "Zone", "Area (ha)", "Base Yield", "SSP5-8.5", "Yield Δ%", "Mean Shortfall %", "Risk p ≥ 0.30"]
s5_aln = ["L", "L", "L", "L", "R", "R", "R", "R", "R", "R"]
s5_rows = [[r.Domain, r.Crop, r.Cultivar, r.Zone.split(" (")[0], f"{r.Cropland_ha:,.0f}", f"{r.CropWt_Base_kgha:,.0f}", f"{r.CropWt_SSP585_kgha:,.0f}", f"{r.CropWt_Chg_pct:+.1f}%", f"{r.CropWt_MeanShortfallProb_Base_pct:.1f}% → {r.CropWt_MeanShortfallProb_SSP585_pct:.1f}%", f"{r.CropWt_RiskArea_ge30_Base_pct:.1f}% → {r.CropWt_RiskArea_ge30_SSP585_pct:.1f}%"] for _, r in t9_main.iterrows()]

# Table S6 (v3): Covariate Shift KS Audit, Block-CV Paired CIs, and Full 30-Year Per-GCM Annual Shortfall & Surrogate Audit!
s6_hdr = ["Diagnostic Group", "Variable / Stratum", "Metric 1", "Metric 2", "Metric 3 / Note"]
s6_aln = ["L", "L", "R", "R", "L"]
s6_rows = []
for _, r in q1_ks.iterrows():
    s6_rows.append(["Covariate Shift & Recon.", r.Predictor, f"Recon r = {r.Recon_r:.3f}", f"KS D = {r.KS_D_TrainVsMap:.3f}", f"KS p = {r.KS_p:.4f}; RMSE = {r.Recon_RMSE:.2f}"])
for _, r in v3_t4b[v3_t4b.Resampling.str.startswith("Profile")].head(5).iterrows():
    s6_rows.append(["Block-CV Paired CI (60 prof)", r.Contrast, f"ΔR² = {r.Delta_R2:+.3f}", r.R2_CI95, f"ΔRMSE = {r.Delta_RMSE:+.1f} {r.RMSE_CI95}"])
for _, r in v3_t2[(v3_t2.Scenario=="ssp585_end") & (v3_t2.Management=="adapted") & (v3_t2.Zone=="Basin")].iterrows():
    s6_rows.append(["30-yr Per-GCM Shortfall", f"{r.Crop_N} (Basin SSP5-8.5)", f"Ens6 {r.Ens6_pShort_pct:.1f}% → 6-GCM {r.GCM_Mean_pShort_pct:.1f}%", f"SD rat {r.SD_Ratio:.2f} / CV {r.CV_Ratio:.2f}", f"Range {r.GCM_Range_pShort_pct} (+{r.Diff_pp:.1f} pp)"])
for _, r in v3_t2b.iterrows():
    s6_rows.append(["Surrogate on Single-GCMs", r.Subset, f"Y R² = {r.Yield_R2:.3f} (Bias {r.Yield_Bias_APSIMminusSurr:+.0f})", f"p R² = {r.pShort_R2:.3f}", f"p Bias = {r.pShort_Bias_APSIMminusSurr:+.3f}; ECE = {r.pShort_ECE:.3f}"])

# NEW Table S7: Complete 6 models x 3 validation schemes x 14 key metrics (including Random 8-fold CV leakage!)
s7_hdr = ["Model", "Validation", "R²", "RMSE", "MAE", "Bias", "d", "KGE", "Freq R²", "Freq RMSE", "ECE", "Brier", "ROC", "PR", "F1", "MCC"]
s7_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
s7_rows = []
s7_seps = []
for idx_b, r in q1_bench.iterrows():
    if idx_b > 0 and idx_b % 3 == 0:
        s7_seps.append(idx_b)
    v_short = r.Validation.replace("Random 8-fold CV (leaky)", "Rand-8 (leaky)").replace("60-Profile LOPO-CV", "LOPO-60").replace("12-Profile Unseen Hold-Out", "Hold-Out-12")
    s7_rows.append([
        short_model.get(r.Model, r.Model).split(" (")[0], v_short,
        f"{r.Yield_R2:.3f}", f"{r.Yield_RMSE:.0f}", f"{r.Yield_MAE:.0f}", f"{r.Yield_Bias:+.0f}",
        f"{r.Willmott_d:.3f}", f"{r.KGE:.3f}", f"{r.Freq_R2:.3f}", f"{r.Freq_RMSE:.3f}",
        f"{r.Freq_ECE:.3f}", f"{r.Brier_vs_Bin:.3f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}", f"{r.MCC:.3f}",
    ])

sup_html = [
    f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{LATEX_CSS}</style></head><body>",
    "<div class='title-block'>",
    f"<h1>{SUP_TITLE}</h1>",
    f"<p class='authors'>{MS_AUTHORS}</p>",
    "".join(f"<p class='affil'>{a}</p>" for a in MS_AFFILS),
    f"<p class='corresp'>{MS_CORRESP}</p>",
    "</div>",
    "<h2>S1 Predictor Specification and Pruning Summary</h2>",
    html_table("<b>Table S1.</b> Predictor groups evaluated in the 3×4 ablation study and final pure-APSIM spatial mapping specification.", s1_hdr, s1_rows, s1_aln, False),
    "<div class='page-break'></div>",
    "<h2>S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections</h2>",
    html_fig("FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "<b>Fig. S1.</b> Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns) across the entire Omo–Gibe Basin. Dashed contours mark the 60-profile Meyer–Pebesma Area-of-Applicability boundary (DI = 2.22).", max_w="100%", max_h="192mm"),
    "<div class='page-break'></div>",
    html_fig("FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "<b>Fig. S2.</b> Full-basin annual yield-shortfall probability (30-year empirical fraction of years &lt; 2,500 kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns). Solid navy contours mark the τ = 0.30 risk-zoning threshold; dashed outlines mark the AOA boundary (DI = 2.22).", max_w="100%", max_h="206mm"),
    "<div class='page-break'></div>",
    "<h2>S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics</h2>",
    html_table("<b>Table S2.</b> Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (72 runs per profile; N = 4,320). Bias is APSIM simulated minus out-of-profile predicted yield (kg ha⁻¹).", s2_hdr, s2_rows, s2_aln, True),
    "<h2>S4 Unpooled vs. Pooled Reconciliation &amp; Lowland Elevation Split</h2>",
    html_table("<b>Table S3.</b> Unpooled single-cultivar (n = 20 profiles per zone) versus pooled three-cultivar (n = 60 runs per zone) APSIM and LOPO surrogate reconciliation under adapted sowing.", s3_hdr, s3_rows, s3_aln, False),
    html_table("<b>Table S4.</b> APSIM NextGen simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles (&lt;1,200 m) ordered by elevation.", s4_hdr, s4_rows, s4_aln, True),
    "<h2>S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary &amp; Covariate-Shift / Per-GCM Audit</h2>",
    html_table("<b>Table S5.</b> MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars and three elevation zones, comparing Inside AOA versus unmasked All Pixels.", s5_hdr, s5_rows, s5_aln, True),
    html_table("<b>Table S6.</b> Point-to-raster predictor reconstruction accuracy, two-sample Kolmogorov–Smirnov (KS) covariate-shift audit (60 profiles vs. 5,000 basin pixels), and 2,880-run individual-GCM versus Ens-6 variability check under SSP5-8.5 adapted management.", s6_hdr, s6_rows, s6_aln, False),
    "<h2>S6 Complete Multi-Family Benchmark Across All Validation Schemes (18 Metrics) &amp; Hold-Out Site-Draw Audit</h2>",
    html_table("<b>Table S7.</b> Complete multi-metric comparison of four distinct ML model families (HGB, RF, ET, MLP) and two ensembles (Ens-4, HGB+ET) across Random 8-fold CV (leaky benchmark), 60-profile LOPO-CV, and 12-profile unseen hold-out on the complete 4,320-run archive.", s7_hdr, s7_rows, s7_aln, True, s7_seps),
    html_table("<b>Table S8.</b> Diagnostic decomposition of 48-profile out-of-fold (OOF), 12-profile unseen hold-out (70-var auxiliary vs. 20-var pure-APSIM), and 60-profile LOPO-CV performance with and without arid rift-floor profile P103 (moved from main text for conciseness).", t6b_hdr, t6b_rows, t6b_aln, False, [3]),
    "</body></html>",
]
render_pdf_chrome("\n".join(sup_html), os.path.join(OUT_DIR, "_sup_p2_v3_render.html"), "Paper2_Supplementary_v3_Validated.pdf")

sup_doc = setup_latex_docx()
docx_title(sup_doc, SUP_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
sup_doc.add_heading("S1 Predictor Specification and Pruning Summary", level=1)
docx_booktabs_table(sup_doc, "Table S1. Predictor groups evaluated in the 3×4 ablation study and final pure-APSIM spatial mapping specification.", s1_hdr, s1_rows, s1_aln)
sup_doc.add_heading("S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections", level=1)
docx_fig(sup_doc, "FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "Fig. S1. Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns). Dashed outlines mark the 60-profile Meyer–Pebesma AOA boundary (DI = 2.22).", width_in=5.8)
docx_fig(sup_doc, "FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "Fig. S2. Full-basin annual yield-shortfall probability (fraction of years < 2,500 kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns). Solid navy contours mark τ = 0.30; dashed outlines mark the AOA boundary.", width_in=5.8)
sup_doc.add_heading("S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics", level=1)
docx_booktabs_table(sup_doc, "Table S2. Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (N = 4,320).", s2_hdr, s2_rows, s2_aln)
sup_doc.add_heading("S4 Unpooled vs. Pooled Reconciliation and Lowland Elevation Split", level=1)
docx_booktabs_table(sup_doc, "Table S3. Unpooled single-cultivar (n = 20 profiles/zone) vs. pooled three-cultivar (n = 60 runs/zone) reconciliation.", s3_hdr, s3_rows, s3_aln)
docx_booktabs_table(sup_doc, "Table S4. APSIM simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles ordered by elevation.", s4_hdr, s4_rows, s4_aln)
sup_doc.add_heading("S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary and Covariate-Shift / Per-GCM Audit", level=1)
docx_booktabs_table(sup_doc, "Table S5. MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars (Inside AOA vs. All Pixels).", s5_hdr, s5_rows, s5_aln)
docx_booktabs_table(sup_doc, "Table S6. Point-to-raster predictor reconstruction accuracy, KS covariate-shift audit (60 profiles vs. 5,000 pixels), and 2,880-run individual-GCM vs. Ens-6 variability check.", s6_hdr, s6_rows, s6_aln)
sup_doc.add_heading("S6 Complete Multi-Family Benchmark Across All Validation Schemes (18 Metrics)", level=1)
docx_booktabs_table(sup_doc, "Table S7. Complete 18-metric comparison of HGB, RF, ET, MLP, Ens-4, and HGB+ET across Random 8-fold CV, 60-profile LOPO-CV, and 12-profile unseen hold-out (N = 4,320).", s7_hdr, s7_rows, s7_aln)
docx_booktabs_table(sup_doc, "Table S8. Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out, and 60-profile LOPO-CV performance with and without arid rift-floor profile P103.", t6b_hdr, t6b_rows, t6b_aln)
sup_doc.save("Paper2_Supplementary_v3_Validated.docx")
print("Saved justified Paper2_Supplementary_v3_Validated.docx")

# =========================================================================
# 3. REFRESH VERSIONED v3 RUN-CONFIRMATION ZIP
# =========================================================================
zip_path = "Paper2_Eben_RunConfirmation_Package_v3.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for fn in [
        "Paper2_Manuscript_v3_Validated.pdf",
        "Paper2_Manuscript_v3_Validated.docx",
        "Paper2_Manuscript_v3_Validated.tex",
        "Paper2_Supplementary_v3_Validated.pdf",
        "Paper2_Supplementary_v3_Validated.docx",
        "build_paper2_v3_final.py",
        "run_p2_t4_and_t2_v3.py",
        "run_p2_t1_table7_decomposition_v3.py",
    ]:
        if os.path.exists(fn):
            zf.write(fn, fn)
    for fn in sorted(os.listdir(OUT_DIR)):
        if fn.endswith(".csv"):
            zf.write(os.path.join(OUT_DIR, fn), os.path.join("Data_CSVs", fn))
    for fn in sorted(os.listdir(FIG_DIR)):
        if fn.endswith(".png"):
            zf.write(os.path.join(FIG_DIR, fn), os.path.join("Figures_300dpi", fn))
print(f"Refreshed {zip_path} ({os.path.getsize(zip_path)/(1024*1024):.1f} MB)")
print("ALL 20-PAGE Q1 DELIVERABLES BUILT SUCCESSFULLY!")
