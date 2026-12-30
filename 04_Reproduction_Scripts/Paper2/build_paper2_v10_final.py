# -*- coding: utf-8 -*-
"""
Build Final Submission-Ready Companion Paper 2 Version 6 (100% Standalone, Zero Side-Effects):
  - 02_Paper2_Final_Submission/Paper2_Manuscript_v6_Validated.{docx, pdf, tex}
  - 02_Paper2_Final_Submission/Paper2_Supplementary_v6_Validated.{docx, pdf}
  - 02_Paper2_Final_Submission/Paper2_Eben_RunConfirmation_Package_v6.zip

Paper 2 v6 Upgrades (resolving every visual, structural, and editorial finding):
  1. Unique sequential table numbering (Table 1..Table 11; resolves duplicate Table 10 and every cross-reference).
  2. Monotonic Results numbering (Sections 3.1..3.8; eliminates out-of-order 3.5b).
  3. Complete Methods (Sections 2.1, 2.2, 2.4, 2.5, 2.7) & Objective (6) covering the companion primary
     4,320-run individual-GCM transient-CO2 matched-30N archive, 6-fold LOGO-CV, six transferred physical
     features, accurate HGB/RF/ET vs. SVR/MLP encoding, and Section 4.6 consistency.
  4. Synchronized with Paper 1 sole authorship (Tema, in review; The Journal of Agricultural Science,
     Manuscript ID AGS-2026-0810), corrected Lowland flowering-window heat mechanism (Sec. 4.5),
     and formal companion phrasing (zero colloquial "Paper 1" or legacy co-author strings).
  5. Tight <=250-word Abstract, ORCID (0009-0006-2127-7609), transparent AI disclosure, and
     synced captions for all 13 upgraded main Q1 figures + 3 upgraded supplementary Q1 maps (incl. Fig. S3).
"""
import os
import subprocess
import zipfile
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import qn, nsdecls

# =========================================================================
# CANONICAL ORGANIZED WORKSPACE PATHS
# =========================================================================
OUT_DIR  = os.path.join("04_Data_and_Archives", "Paper2_Outputs")
V4_DIR   = os.path.join(OUT_DIR, "v4_5Models")
V5_DIR   = os.path.join(OUT_DIR, "v5_Paper1Transfer")
V3_P2    = os.path.join(OUT_DIR, "v3_ReReview")
V9_DIR   = os.path.join(OUT_DIR, "v9_Rigorous")
SUB_DIR  = "02_Paper2_Final_Submission"
FIG_DIR  = os.path.abspath(os.path.join(SUB_DIR, "Figures_Q1"))
os.makedirs(SUB_DIR, exist_ok=True)
CHROME   = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
GITHUB   = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"

# =========================================================================
# LOAD ALL VERIFIED CANONICAL CSVs (SINGLE SOURCE OF TRUTH)
# =========================================================================
b5       = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_MultiMetric_Benchmark_4320.csv"))
ci5      = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_ClusterBootstrap95CI.csv"))
pdiff5   = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_PairedDiff_Bootstrap95CI.csv"))
chg5     = pd.read_csv(os.path.join(V4_DIR, "P2_v4_5Model_HoldOut_ChangeSignal_4320.csv"))

p1_b5    = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_5Model_Benchmark_4320.csv"))
p1_logo  = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_PerGCM_LOGO_Generalization.csv"))
p1_chg   = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Primary6GCM_HoldOut_ChangeSignal_576pairs.csv"))
p1_rec   = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Paper1v10_PrimaryReconciliation.csv"))
p1_abl   = pd.read_csv(os.path.join(V5_DIR, "P2_v5_Paper1_FeatureTransfer_Ablation.csv"))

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

s3_xai_path = os.path.join(OUT_DIR, "FigS3_LocalXAI_Summary.csv")
s3_xai = pd.read_csv(s3_xai_path) if os.path.exists(s3_xai_path) else None

# Load v9 rigorous validation & Primary 6-GCM matched-30N 250m map CSVs
v9_abl   = pd.read_csv(os.path.join(V9_DIR, "P2_v9_SameModel_ProxyAblation.csv"))
v9_mapcl = pd.read_csv(os.path.join(V9_DIR, "P2_v9_MappedClass_Validation.csv"))
v9_wstr  = pd.read_csv(os.path.join(V9_DIR, "P2_v9_WithinStratum_and_DemeanedLOGO.csv"))
v9_rep5  = pd.read_csv(os.path.join(V9_DIR, "P2_v9_RepeatedBlockCV_5Partitions.csv"))
v9_tune  = pd.read_csv(os.path.join(V9_DIR, "P2_v9_EqualTuning_5Families_BlockCV.csv"))
v9_low   = pd.read_csv(os.path.join(V9_DIR, "P2_v9_LowlandSubstrata_Paper1Sync.csv"))
v9_recon = pd.read_csv(os.path.join(V9_DIR, "P2_v9_6GCM_Grid_Reconstruction_Audit.csv"))
v9_p6map = pd.read_csv(os.path.join(V9_DIR, "P2_v9_Primary6GCM_MapSPAM_AOA_Matched30N.csv"))
v9_modau = pd.read_csv(os.path.join(V9_DIR, "P2_v9_ModelChoice_HGB_vs_SVR_vs_Ens5_MapAudit.csv"))

short_m5 = {
    "Histogram Gradient Boosting (HGB)": "HGB (Boosted Trees)",
    "Random Forest (RF)": "RF (Bagged Trees)",
    "Extremely Randomized Trees (ET)": "ET (Extra-Trees)",
    "RBF-Kernel Support Vector Regression (SVR)": "SVR (RBF Kernel)",
    "Multi-Layer Perceptron Neural Net (MLP)": "MLP (Neural Net)",
    "5-Model Multi-Family Ensemble (HGB+RF+ET+SVR+MLP)": "Ens-5 (5-Family Ens.)",
    "Tree-Boosted Ensemble (HGB+ET)": "HGB+ET (Tree Ens.)",
}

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
  font-size: 11.0pt;
  line-height: 1.54;
  color: #111111;
  margin: 0;
  padding: 0;
}
.title-block { text-align: center; margin-bottom: 15pt; }
.title-block h1 {
  font-size: 15.2pt; line-height: 1.28; font-weight: bold;
  margin: 0 0 9pt 0; color: #000000; text-align: center;
}
.authors { font-size: 11pt; margin: 0 0 5pt 0; text-align: center; }
.affil { font-size: 9.2pt; line-height: 1.32; color: #222222; margin: 0 0 3pt 0; text-align: center; }
.corresp { font-size: 9.2pt; color: #222222; margin: 3pt 0 0 0; text-align: center; }
h2 {
  font-size: 12.1pt; font-weight: bold; margin: 14pt 0 5pt 0; color: #000000;
  page-break-after: avoid; break-after: avoid;
}
h3 {
  font-size: 10.7pt; font-weight: bold; margin: 11pt 0 4pt 0; color: #111111;
  page-break-after: avoid; break-after: avoid;
}
p {
  text-align: justify; text-justify: inter-word; hyphens: auto;
  margin: 0 0 7pt 0; orphans: 3; widows: 3;
}
p.noindent { text-indent: 0; }
.abstract-box { margin: 8pt 0 10pt 0; }
.abstract-title { font-weight: bold; font-size: 11pt; margin: 0 0 4pt 0; text-align: left; }
ul.highlights, ul.bullets { margin: 4pt 0 9pt 18pt; padding: 0; }
ul.highlights li, ul.bullets li { text-align: justify; hyphens: auto; margin-bottom: 3.5pt; }
.keywords { font-size: 10pt; margin: 6pt 0 12pt 0; text-align: justify; }
.eq-row {
  display: flex; align-items: center; justify-content: space-between;
  margin: 8.5pt 0 8.5pt 0; page-break-inside: avoid; break-inside: avoid;
}
.eq-body { flex: 1; text-align: center; font-family: "Cambria Math", "Times New Roman", serif; font-size: 10.5pt; }
.eq-num { width: 34pt; text-align: right; font-size: 10.2pt; }
.frac {
  display: inline-flex; flex-direction: column; align-items: stretch; text-align: center;
  vertical-align: middle; margin: 0 3pt; font-size: 9.5pt; line-height: 1.15;
}
.frac .num { border-bottom: 0.85pt solid #111; padding: 0 4pt 1.5pt 4pt; text-align: center; }
.frac .den { padding: 1.5pt 4pt 0 4pt; text-align: center; }
.fig-wrap { margin: 11pt 0 12pt 0; text-align: center; page-break-inside: avoid; break-inside: avoid; }
.fig-wrap img { max-width: 100%; height: auto; display: block; margin: 0 auto 5pt auto; }
.fig-cap { font-size: 9.3pt; line-height: 1.32; text-align: justify; hyphens: auto; margin: 0; color: #111111; }
.tbl-wrap { margin: 11pt 0 12pt 0; page-break-inside: avoid; break-inside: avoid; }
.tbl-wrap.allow-break { page-break-inside: auto; break-inside: auto; }
.tbl-cap {
  font-size: 9.3pt; line-height: 1.32; text-align: justify; margin: 0 0 4.5pt 0;
  page-break-after: avoid; break-after: avoid;
}
table.booktabs {
  width: 100%; border-collapse: collapse; font-size: 8.0pt; line-height: 1.22;
  border-top: 1.25pt solid #000000; border-bottom: 1.25pt solid #000000;
}
table.booktabs thead { display: table-header-group; }
table.booktabs thead th {
  font-weight: bold; padding: 4pt 3pt 3.5pt 3pt; border-bottom: 0.75pt solid #000000;
  vertical-align: bottom; background: transparent;
}
table.booktabs tbody td { padding: 2.6pt 3pt; vertical-align: top; border: none; }
table.booktabs tbody tr { page-break-inside: avoid; break-inside: avoid; }
table.booktabs tbody tr.grp-sep td { border-top: 0.5pt solid #999999; padding-top: 3.4pt; }
table.booktabs th.L, table.booktabs td.L { text-align: left; }
table.booktabs th.R, table.booktabs td.R { text-align: right; white-space: nowrap; }
.ref-item {
  font-size: 9.3pt; line-height: 1.34; text-align: justify;
  padding-left: 20pt; text-indent: -20pt; margin: 0 0 4pt 0;
}
.page-break { page-break-before: always; break-before: page; }
"""

def fmt_math_html(s):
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
        ("ϕ_Elev", "<i>ϕ</i><sub>Elev</sub>"),
        ("ϕ_Tmin", "<i>ϕ</i><sub>Tmin</sub>"),
        ("ϕ_Rain", "<i>ϕ</i><sub>Rain</sub>"),
        ("ϕ_BD", "<i>ϕ</i><sub>BD</sub>"),
        ("ϕ_j", "<i>ϕ<sub>j</sub></i>"),
        ("CO₂_ppm", "CO<sub>2,ppm</sub>"),
        ("WetDay_Freq_pct", "WetDay<sub>freq</sub>"),
        ("Max5Day_Rain_mm", "Max5d<sub>rain</sub>"),
        ("DryDays_yr", "DryDays<sub>yr</sub>"),
        ("PAWC_mm", "PAWC<sub>mm</sub>"),
        ("Active_SON_2m_kgha", "ActiveSON<sub>2m</sub>"),
        ("φ_ij = f(x_i) − E_{bg}[f(x_{i,−j}, x_{bg,j})]",
         "<i>φ<sub>ij</sub></i> = <i>f</i>(<b>x</b><sub><i>i</i></sub>) − E<sub>bg</sub>[<i>f</i>(<b>x</b><sub><i>i</i>,−<i>j</i></sub>, <i>x</i><sub>bg,<i>j</i></sub>)]"),
    ]
    for a, b in repl:
        s = s.replace(a, b)
    return s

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
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
        f"--print-to-pdf={os.path.abspath(pdf_path)}",
        "file:///" + os.path.abspath(html_path).replace("\\", "/"),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if res.returncode != 0 or not os.path.exists(pdf_path):
        raise RuntimeError(f"Chrome PDF failed for {pdf_path}: {res.stderr}")
    print(f"Compiled clean LaTeX-style PDF: {pdf_path} ({os.path.getsize(pdf_path)/1024:.0f} KB)")

def setup_latex_docx():
    doc = docx.Document()
    for s in doc.sections:
        s.top_margin = Inches(0.92); s.bottom_margin = Inches(0.95)
        s.left_margin = Inches(0.88); s.right_margin = Inches(0.88)
        fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = fp.add_run(); r1.font.name = "Times New Roman"; r1.font.size = Pt(10)
        fld_b = OxmlElement("w:fldChar"); fld_b.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
        fld_s = OxmlElement("w:fldChar"); fld_s.set(qn("w:fldCharType"), "separate")
        fld_e = OxmlElement("w:fldChar"); fld_e.set(qn("w:fldCharType"), "end")
        r1._r.append(fld_b); r1._r.append(instr); r1._r.append(fld_s); r1._r.append(fld_e)
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"; st.font.size = Pt(10.5); st.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    st.paragraph_format.line_spacing = 1.25; st.paragraph_format.space_after = Pt(6)
    for lvl, sz in [(1, 12.2), (2, 10.8)]:
        h = doc.styles[f"Heading {lvl}"]
        h.font.name = "Times New Roman"; h.font.size = Pt(sz); h.font.bold = True
        h.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.space_before = Pt(12 if lvl == 1 else 9); h.paragraph_format.space_after = Pt(4)
    return doc

def docx_title(doc, title, authors, affils, corresp):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(8)
    r = p.add_run(title); r.bold = True; r.font.size = Pt(15); r.font.name = "Times New Roman"
    pa = doc.add_paragraph(); pa.alignment = WD_ALIGN_PARAGRAPH.CENTER; pa.paragraph_format.space_after = Pt(5)
    ra = pa.add_run(authors); ra.font.size = Pt(11); ra.font.name = "Times New Roman"
    for af in affils:
        pf = doc.add_paragraph(); pf.alignment = WD_ALIGN_PARAGRAPH.CENTER; pf.paragraph_format.space_after = Pt(2)
        rf = pf.add_run(af); rf.font.size = Pt(9.2); rf.font.name = "Times New Roman"
    if corresp:
        pc = doc.add_paragraph(); pc.alignment = WD_ALIGN_PARAGRAPH.CENTER; pc.paragraph_format.space_after = Pt(10)
        rc = pc.add_run(corresp); rc.font.size = Pt(9.2); rc.font.name = "Times New Roman"

def docx_p(doc, txt, bold_prefix=None, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph(); p.alignment = align
    if bold_prefix:
        rb = p.add_run(bold_prefix); rb.bold = True; rb.font.name = "Times New Roman"
    r = p.add_run(txt); r.font.name = "Times New Roman"
    if italic: r.italic = True
    return p

def docx_bullet(doc, bold_prefix, txt):
    p = doc.add_paragraph(style="List Bullet"); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix); rb.bold = True; rb.font.name = "Times New Roman"
    r = p.add_run(txt); r.font.name = "Times New Roman"
    return p

def docx_booktabs_table(doc, caption, headers, rows, aligns):
    pc = doc.add_paragraph(); pc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pc.paragraph_format.keep_with_next = True; pc.paragraph_format.space_before = Pt(8); pc.paragraph_format.space_after = Pt(3)
    rc = pc.add_run(caption); rc.font.size = Pt(9.4); rc.font.name = "Times New Roman"
    tbl = doc.add_table(rows=1, cols=len(headers)); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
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
        r = p.add_run(str(h_t)); r.bold = True; r.font.size = Pt(8.0); r.font.name = "Times New Roman"
    for row_vals in rows:
        tr = tbl.add_row()
        tr._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, v in enumerate(row_vals):
            c = tr.cells[j]; c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if aligns[j] == "L" else WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(1.5); p.paragraph_format.space_after = Pt(1.5)
            r = p.add_run(str(v)); r.font.size = Pt(7.8); r.font.name = "Times New Roman"
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

def docx_fig(doc, fname, caption, width_in=6.2):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(os.path.join(FIG_DIR, fname), width=Inches(width_in))
    pc = doc.add_paragraph(); pc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pc.paragraph_format.space_after = Pt(9)
    rc = pc.add_run(caption); rc.font.size = Pt(9.2); rc.font.name = "Times New Roman"

def tex_esc(s):
    return (s.replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%")
             .replace("#", r"\#").replace("_", r"\_").replace("²", r"$^2$").replace("⁻¹", r"$^{-1}$")
             .replace("⁻²", r"$^{-2}$").replace("−", r"$-$").replace("–", "--").replace("—", "---")
             .replace("×", r"$\times$").replace("≥", r"$\geq$").replace("≤", r"$\leq$").replace("±", r"$\pm$")
             .replace("°", r"$^\circ$").replace("τ", r"$\tau$").replace("Δ", r"$\Delta$").replace("→", r"$\rightarrow$")
             .replace("α", r"$\alpha$").replace("σ", r"$\sigma$").replace("μ", r"$\mu$").replace("≈", r"$\approx$")
             .replace("ϕ", r"$\phi$").replace("φ", r"$\varphi$").replace("₂", r"$_2$").replace("₁", r"$_1$")
             .replace("₀", r"$_0$").replace("†", r"$^\dagger$"))

TEX_EQS = {
    "(1)": r"\begin{equation} p_{\mathrm{shortfall},i} = \frac{1}{30}\sum_{t=1}^{30}\mathbb{I}\!\left(Y_{i,t} < 2{,}500\ \mathrm{kg\,ha^{-1}}\right) \end{equation}",
    "(2)": r"\begin{equation} d = 1 - \frac{\sum_{i=1}^{N}(Y_i - \hat{Y}_i)^2}{\sum_{i=1}^{N}\left(|\hat{Y}_i - \bar{Y}| + |Y_i - \bar{Y}|\right)^2} \end{equation}",
    "(3)": r"\begin{equation} \mathrm{KGE} = 1 - \sqrt{(r-1)^2 + (\sigma_{\hat{Y}}/\sigma_Y - 1)^2 + (\mu_{\hat{Y}}/\mu_Y - 1)^2} \end{equation}",
    "(4)": r"\begin{equation} \mathrm{ECE} = \sum_{m=1}^{M}\frac{n_m}{N}\left|\bar{p}_{\mathrm{obs},m} - \bar{p}_{\mathrm{pred},m}\right| \end{equation}",
    "(5)": r"\begin{equation} \mathrm{MCC} = \frac{\mathrm{TP}\cdot\mathrm{TN} - \mathrm{FP}\cdot\mathrm{FN}}{\sqrt{(\mathrm{TP}+\mathrm{FP})(\mathrm{TP}+\mathrm{FN})(\mathrm{TN}+\mathrm{FP})(\mathrm{TN}+\mathrm{FN})}} \end{equation}",
    "(6)": r"\begin{equation} \mathrm{DI}(\mathbf{x}) = \frac{\min_{k=1,\dots,60}\sqrt{\sum_{j=1}^{16} w_j (z_{x,j} - z_{k,j})^2}}{\bar{d}_{\mathrm{LOO}}} \end{equation}",
}

# =========================================================================
# PROGRAMMATICALLY BUILD ALL 11 SEQUENTIAL MAIN-TEXT TABLES (Table 1..Table 11)
# =========================================================================

# Table 1: Experimental Design (Both Paired 4,320-Run Archives)
t1_hdr = ["Factorial Dimension", "Levels", "Specification and Forcing Details"]
t1_aln = ["L", "R", "L"]
t1_rows = [
    ["Soil–climate profiles", "60", "Spatially stratified across Lowland (<1,200 m; P100–P119, n = 20), Midland (1,200–1,850 m; P120–P139, n = 20), and Highland (≥1,850 m; P140–P159, n = 20); SoilGrids v2.0 (1 km, 0–200 cm 4-horizon profile) with Saxton–Rawls hydraulic limits."],
    ["Crops and cultivars", "6 (2×3)", "Maize (3): commercial hybrids Dekalb_XL82 and GH_5009, open-pollinated local check malawi_local. Sorghum (3): hybrid Buster, short-duration early, and intermediate-duration medium (primary 6-GCM archive evaluates reference cultivars Dekalb_XL82 and early at matched 30 kg N ha⁻¹)."],
    ["Management regimes", "3", "Default diagnostic baseline; fixed sowing on DOY 135 (15 May); adapted rainfall- and soil-moisture-triggered sowing (15 March–15 June window, 7-day rain ≥25 mm and ESW ≥30 mm, mean Midland DOY 83–86; MustSow = no). Identical urea (15 + 15 = 30 kg N ha⁻¹) in both maize regimes; unfertilised (0 kg N ha⁻¹) in the canonical 6-cultivar sorghum archive due to an uncoupled fertiliser template, paired with matched 30 kg N ha⁻¹ sorghum in the primary 6-GCM archive (Tema, in review). Continuous 30-year soil water and N carry-over (no annual reset)."],
    ["Climate windows (30 yr)", "4 / 3", "Canonical archive: baseline (1985–2014: CHIRPS v2.0 rain, CHIRTS-daily Tmax, ERA5-Land Tmin, Hargreaves radiation 18.7–20.1 MJ m⁻² d⁻¹, NASA POWER vapour pressure) + six-GCM NASA NEX-GDDP-CMIP6 quantile-mapped daily ensembles (SSP5-8.5 mid 2030–2059, SSP2-4.5 end 2070–2099, SSP5-8.5 end 2070–2099). Primary 6-GCM archive: 6 individual GCMs × {Hist 369, SSP2-4.5 575, SSP5-8.5 936} (1,080 single-GCM .met files; wet-day frequency 25.1% matching CHIRPS vs. 64%–76% in ensemble means)."],
    ["Atmospheric [CO₂]", "1 / 3", "Canonical 6-cultivar archive held at APSIM ambient default (~350 ppm; build 2026.11.8146.0); primary 6-GCM matched-30N archive uses transient SSP [CO₂] (369 ppm historical, 575 ppm SSP2-4.5, 936 ppm SSP5-8.5)."],
    ["Paired simulation archives", "2 × 4,320", "Two paired 4,320-run (129,600 site-year) APSIM NextGen benchmarks from the 16,974-run (522,180 site-year) companion archive (Tema, in review): (i) canonical 6-cultivar × 3-management × 4-horizon archive for multi-cultivar 250 m mapping and (ii) primary individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive (60 profiles × 6 GCMs × 2 crops × 2 managements × 3 horizons), enriched with six transferred physical predictors from all 1,080 single-GCM .met files and the companion soil audit."],
]

# Table 2: Canonical Five-Family Multi-Metric Benchmark (5-Block CV, LOPO-CV, Hold-Out)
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

# Table 3: Unconfounded SAME-MODEL-CLASS (HGB) 4x4 Baseline & Proxy Ablation Matrix (RF replication in Table S12!)
v9_hgb_abl = v9_abl[v9_abl.Model_Class == "HGB"]
t3_hdr = ["Same-Model (HGB) Feature Set", "Validation Scheme", "n runs", "R²", "RMSE", "Bias", "Map ROC", "Map F1", "Map MCC"]
t3_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
t3_rows = [[
    r.Feature_Set, r.Validation, f"{int(r.n_eval):,}",
    f"{r.R2:.3f}", f"{r.RMSE:.0f}", f"{r.Bias:+.0f}",
    f"{r.MappedClass_ROC:.3f}", f"{r.MappedClass_F1:.3f}", f"{r.MappedClass_MCC:.3f}"
] for _, r in v9_hgb_abl.iterrows()]

# Table 4: Complete 19-Stratum Subgroup Performance (60-Profile LOPO-CV, Pure-APSIM HGB)
t4_hdr = ["Dimension", "Stratum", "n", "Ann. Fail %", "R²", "RMSE", "MAE", "Bias", "d", "ECE", "ROC", "PR", "F1", "MCC"]
t4_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t4_rows = []; t4_seps = []; prev_g = None
for _, r in q1_sub.iterrows():
    if prev_g is not None and r.Group != prev_g: t4_seps.append(len(t4_rows))
    prev_g = r.Group
    st_lbl = (r.Stratum.replace("ssp245_end", "SSP2-4.5 end").replace("ssp585_mid", "SSP5-8.5 mid")
              .replace("ssp585_end", "SSP5-8.5 end").replace("baseline", "Baseline (1985–2014)")
              .replace("adapted", "Adapted sowing (rain-triggered)").replace("default", "Default practice")
              .replace("fixed", "Fixed sowing (DOY 135)"))
    t4_rows.append([
        r.Group, st_lbl, f"{int(r.n):,}", f"{r.AnnShortfall_pct:.1f}%",
        f"{r.R2:.3f}", f"{int(np.floor(r.RMSE + 0.5))}", f"{int(np.floor(r.MAE + 0.5))}", f"{r.Bias:+.0f}",
        f"{r.Willmott_d:.3f}", f"{r.Freq_ECE:.3f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}",
        f"{r.F1:.3f}", f"{r.MCC:.3f}",
    ])

# Table 5: Five-Family Hold-Out Climate-Change Signal Validation (n = 648 pairs)
t5_hdr = ["Model Family", "Pairs (n)", "APSIM ΔY", "Surr. ΔY", "OLS Slope", "Pearson r", "Corr. R²", "RMSE_ΔY", "Sign Agree", "Sign (|ΔY| ≥ 100)"]
t5_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
t5_rows = [[
    short_m5.get(r.Model, r.Model), int(r.n_pairs), f"{r.Mean_dY_APSIM:+.1f}", f"{r.Mean_dY_Surr:+.1f}",
    f"{r.OLS_Slope:.3f}", f"{r.Pearson_r:.3f}", f"{r.Corr_R2:.3f}", f"{r.RMSE_dY:.1f}",
    f"{r.Sign_Agree_pct:.1f}%", f"{r.Sign_Agree_ge100_pct:.1f}%",
] for _, r in chg5.iterrows()]

# Table 6: 7-Step Profile-to-Map Gap Decomposition
t6_hdr = ["Crop (Cultivar)", "Zone", "(1) APSIM Ens-6", "(2) APSIM 6-GCM (350 ppm)", "(3) LOPO Prof20", "(4) Surr. Ras@P20", "(5) Unw. Ras AOA", "(6) SPAM Ras AOA", "(7) APSIM SPAM-Wt"]
t6_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
t6_rows = []
for _, r in v3_t1.iterrows():
    s6_v = "0.0%" if abs(r.S6_Surr_SPAMRas_AOA) < 0.05 else f"{r.S6_Surr_SPAMRas_AOA:+.1f}%"
    t6_rows.append([
        f"{r.Crop} ({r.Cultivar})", r.Zone, f"{r.S1_APSIM_Ens6:+.1f}%", r.S2_APSIM_6GCM,
        f"{r.S3_LOPO_Prof20:+.1f}%", f"{r.S4_Surr_RasAtProf20:+.1f}%", f"{r.S5_Surr_UnwRas_AOA:+.1f}%",
        s6_v, f"{r.S7a_APSIM_SPAMWt:+.1f}%",
    ])

# Table 7: Primary 6-GCM Transient-CO2 Matched-30N Transfer Benchmark (5-Block CV, LOPO, LOGO-CV)
t7_hdr = ["Model Family & Validation Split (Primary 6-GCM, 30 N, SSP CO₂)", "R²", "RMSE", "KGE", "Freq R²", "ECE", "ROC", "PR", "F1"]
t7_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R"]
t7_rows = []
for sp_full, sp_tag in [
    ("5-Block Spatial-Block CV",       "5-Block CV"),
    ("60-Profile LOPO-CV",             "LOPO-60"),
    ("6-GCM Leave-One-GCM-Out (LOGO)", "LOGO-6GCM"),
]:
    for m_full, m_lbl in short_m5.items():
        if m_full == "Tree-Boosted Ensemble (HGB+ET)": continue
        r = p1_b5[(p1_b5.Model == m_full) & (p1_b5.Validation == sp_full)].iloc[0]
        t7_rows.append([
            f"{m_lbl} [{sp_tag}]", f"{r.Yield_R2:.3f}", f"{r.Yield_RMSE:.1f}", f"{r.KGE:.3f}",
            f"{r.Freq_R2:.3f}", f"{r.Freq_ECE:.3f}", f"{r.ROC_AUC:.3f}", f"{r.PR_AUC:.3f}", f"{r.F1:.3f}",
        ])

# Table 8: Top-10 Within-Crop Grouped Out-of-Fold Permutation Importance
plain_names = {
    "Cultivar_Name": "Cultivar identity", "Soil_Mean_BD": "Root-zone bulk density (0–200 cm)",
    "GS_Radn_Mean_MJ": "Growing-season solar radiation", "elevation_m": "Site elevation",
    "Management": "Sowing-date management rule (adapted vs. fixed)", "Onset_Rain_MAM_mm": "March–May onset rainfall",
    "Soil_Mean_Sand_pct": "Root-zone sand fraction", "GS_Rain_MJJAS_mm": "May–September seasonal rainfall",
    "Annual_Rain_mm": "Annual total rainfall", "Soil_Mean_pH": "Root-zone soil pH",
    "GS_Tmin_Mean_C": "Growing-season minimum temperature", "Soil_Mean_OC_pct": "Root-zone organic carbon",
    "GS_Tmean_C": "Growing-season mean temperature", "Soil_Mean_KS": "Saturated hydraulic conductivity",
}
t8_hdr = ["Rank", "Maize Predictor (n = 2,160)", "Maize ΔRMSE ± SD (kg ha⁻¹)", "Sorghum Predictor (n = 2,160)", "Sorghum ΔRMSE ± SD (kg ha⁻¹)"]
t8_aln = ["R", "L", "R", "L", "R"]
t8_rows = []
for i in range(10):
    rm = imp_df[imp_df.Crop == "Maize"].iloc[i]; rs = imp_df[imp_df.Crop == "Sorghum"].iloc[i]
    t8_rows.append([i + 1, plain_names.get(rm.Predictor, rm.Predictor), f"{rm.Delta_RMSE_kgha:.0f} ± {rm.Fold_SD_kgha:.0f}",
                    plain_names.get(rs.Predictor, rs.Predictor), f"{rs.Delta_RMSE_kgha:.0f} ± {rs.Fold_SD_kgha:.0f}"])

# Table 9: PRIMARY 6-GCM TRANSIENT-CO2 MATCHED-30N MapSPAM 2020 Zonal Risk Zoning (Ens-5 across all 6 GCMs!)
t9_hdr = ["Crop (30 N)", "Zone", "AOA (ha)", "Hist → SSP5-8.5 Yield", "Mean pShort %", "Flagged τ=0.30 ha [6-GCM] (%)", "Loss ≥15% ha (%)", "Loss ≥25% ha (%)"]
t9_aln = ["L", "L", "R", "R", "R", "R", "R", "R"]
t9_rows = []
_p6_585 = v9_p6map[v9_p6map.Scenario == "ssp585_end"]
for cr_lbl in ["Maize (30 N)", "Sorghum (30 N)"]:
    for zn_lbl in ["Lowland", "Midland", "Highland", "Basin"]:
        s = _p6_585[(_p6_585.Crop == cr_lbl) & (_p6_585.Zone == zn_lbl)]
        aoa_h = int(np.floor(s.AOA_Cropland_ha.iloc[0] + 0.5))
        yh = s.Hist369_Yield.iloc[0]; yf = s.Future_Yield.mean(); chg = s.Yield_Chg_pct.mean()
        ps0 = s.Hist369_pShort_pct.iloc[0]; psf = s.Future_pShort_pct.mean()
        f_m = s.Flagged_tau30_ha.mean(); f_mn = s.Flagged_tau30_ha.min(); f_mx = s.Flagged_tau30_ha.max()
        f_p = s.Flagged_tau30_pct.mean()
        r15_h = s.RelLoss_ge15pct_ha.mean(); r15_p = s.RelLoss_ge15pct_pct.mean()
        r25_h = s.RelLoss_ge25pct_ha.mean(); r25_p = s.RelLoss_ge25pct_pct.mean()
        t9_rows.append([
            cr_lbl, zn_lbl, f"{aoa_h:,}", f"{yh:,.0f} → {yf:,.0f} ({chg:+.1f}%)",
            f"{ps0:.1f}% → {psf:.1f}%",
            f"{f_m:,.0f} [{f_mn:,.0f}–{f_mx:,.0f}] ({f_p:.1f}%)",
            f"{r15_h:,.0f} ({r15_p:.1f}%)", f"{r25_h:,.0f} ({r25_p:.1f}%)"
        ])

# Table 10: Six-Cultivar Basin-Wide Cropland Sensitivity Inside AOA
t10_in = t8_df[t8_df.Domain == "Inside AOA"]
t10_hdr = ["Crop", "Cultivar", "AOA Area (ha)", "Baseline", "SSP2-4.5 End", "SSP5-8.5 Mid", "SSP5-8.5 End", "Mean Shortfall %", "Risk Area p ≥ 0.30"]
t10_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
t10_rows = [[r.Crop, r.Cultivar, f"{r.Cropland_ha:,.0f}", f"{r.CropWt_Base:,.0f}", f"{r.CropWt_SSP245_end:,.0f}",
             f"{r.CropWt_SSP585_mid:,.0f}", f"{r.CropWt_SSP585_end:,.0f}",
             f"{r.CropWt_MeanAnnShortfall_Base_pct:.1f}% → {r.CropWt_MeanAnnShortfall_SSP585_pct:.1f}%",
             f"{r.CropWt_RiskArea_ge30pct_Base_pct:.1f}% → {r.CropWt_RiskArea_ge30pct_SSP585_pct:.1f}%"] for _, r in t10_in.iterrows()]

# Table 11: Raster-Consistent Hectare & Percentage Threshold Sensitivity (UNIQUELY NUMBERED Table 11!)
t11_hdr = ["Crop (Cultivar)", "Threshold (kg ha⁻¹)", "Cutoff τ", "Lowland ha (%)", "Midland ha (%)", "Highland ha (%)", "Basin AOA ha (%)"]
t11_aln = ["L", "R", "R", "R", "R", "R", "R"]
t11_rows = []; t11_seps = []
ha_ssp = q1_ha[q1_ha.Scenario == "ssp585_end"]
for cr, clbl, tot_cr in [("Maize", "Maize (Dekalb_XL82)", 198955.0), ("Sorghum", "Sorghum (early)", 90483.0)]:
    if t11_rows: t11_seps.append(len(t11_rows))
    for thr in [2000, 2500, 3000]:
        for tau in [0.20, 0.30, 0.40, 0.44]:
            if thr in [2000, 3000] and tau in [0.20, 0.40]: continue
            sub = ha_ssp[(ha_ssp.Crop == cr) & (ha_ssp.Threshold_kgha == thr) & (ha_ssp.Tau == tau)].set_index("Zone")
            lo_h, lo_p = sub.loc["Lowland", "Flagged_ha"], sub.loc["Lowland", "Flagged_pct"]
            mi_h, mi_p = sub.loc["Midland", "Flagged_ha"], sub.loc["Midland", "Flagged_pct"]
            hi_h, hi_p = sub.loc["Highland", "Flagged_ha"], sub.loc["Highland", "Flagged_pct"]
            bt_h = lo_h + mi_h + hi_h; bt_p = 100.0 * bt_h / tot_cr
            tau_lbl = f"{tau:.2f}*" if tau == 0.44 else (f"{tau:.2f}†" if (thr == 2500 and tau == 0.30) else f"{tau:.2f}")
            t11_rows.append([clbl, f"{thr:,}", tau_lbl, f"{lo_h:,.0f} ({lo_p:.1f}%)", f"{mi_h:,.0f} ({mi_p:.1f}%)", f"{hi_h:,.0f} ({hi_p:.1f}%)", f"{bt_h:,.0f} ({bt_p:.1f}%)"])

# =========================================================================
# PEER-REVIEWED Q1 REFERENCES (39 COMPLETE CITATIONS, SOLE-AUTHOR PAPER 1)
# =========================================================================
REFS_V6 = [
    "Abdisa, T. B., Diga, G. M., & Tolessa, A. R. (2022). Impact of climate variability on rain-fed maize and sorghum yield among smallholder farmers. Cogent Food & Agriculture, 8(1), 2057656. https://doi.org/10.1080/23311932.2022.2057656",
    "Abera, K., Crespo, O., Seid, J., & Mequanint, F. (2018). Simulating the impact of climate change on maize production in Ethiopia, East Africa. Environmental Systems Research, 7, 4. https://doi.org/10.1186/s40068-018-0107-z",
    "Abera, K., Gayler, S., Piepho, H.-P., & Streck, T. (2025). Spatiotemporal climatic signals in cereal yield variability and trends in Ethiopia. Scientific Reports, 15, 37159. https://doi.org/10.1038/s41598-025-23452-7",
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
    "Smola, A. J., & Schölkopf, B. (2004). A tutorial on support vector regression. Statistics and Computing, 14(3), 199–222. https://doi.org/10.1023/B:STCO.0000035301.49549.88",
    "Tema, W. M. (in review). Elevation-dependent climate impacts and sowing-date adaptation of rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin. The Journal of Agricultural Science (Manuscript ID AGS-2026-0810).",
    "Thomas, T. S., Dorosh, P. A., & Robertson, R. D. (2019). Climate change impacts on crop yields in Ethiopia. ESSP Working Paper 130. International Food Policy Research Institute.",
    "Thrasher, B., Wang, W., Michaelis, A., Melton, F., Lee, T., & Nemani, R. (2022). NASA Global Daily Downscaled Projections, CMIP6. Scientific Data, 9, 262. https://doi.org/10.1038/s41597-022-01393-4",
    "Wadoux, A. M. J.-C., Heuvelink, G. B. M., de Bruin, S., & Brus, D. J. (2021). Spatial cross-validation is not the right way to evaluate map accuracy. Ecological Modelling, 457, 109692. https://doi.org/10.1016/j.ecolmodel.2021.109692",
    "Wakjira, M. T., Peleg, N., Six, J., & Molnar, P. (2025). Green water availability and water-limited crop yields under a changing climate in Ethiopia. Hydrology and Earth System Sciences, 29, 863–886. https://doi.org/10.5194/hess-29-863-2025",
    "Willmott, C. J. (1981). On the validation of models. Physical Geography, 2(2), 184–194. https://doi.org/10.1080/02723646.1981.10642213",
    "Xiao, L., Wang, G., Zhou, H., Jin, X., & Luo, Z. (2022). Coupling agricultural system models with machine learning to facilitate regional predictions of management practices and crop production. Environmental Research Letters, 17, 114027. https://doi.org/10.1088/1748-9326/ac9c71",
]

# =========================================================================
# FRONT MATTER (ABSTRACT STRICTLY <= 250 WORDS, ORCID, ZERO DRAFT TAGS)
# =========================================================================
MS_TITLE   = "Spatial upscaling and yield-shortfall risk zoning for rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin"
SUP_TITLE  = "Supplementary Material: Spatial upscaling and yield-shortfall risk zoning for rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin"
MS_AUTHORS = "Wallelgn Melese Tema¹*, Eben Afrifa-Yamoah²"
MS_AFFILS  = [
    "¹ Pan African University Institute of Water and Energy Sciences (including Climate Change) (PAUWES), Abou Bekr Belkaïd University of Tlemcen, B.P. 119, Pôle Chetouane, 13000 Tlemcen, Algeria",
    "² School of Science, Edith Cowan University, 270 Joondalup Drive, Joondalup, WA 6027, Australia",
]
MS_CORRESP = "*Corresponding author: hanielcj1234@gmail.com | ORCID (W. M. Tema): 0009-0006-2127-7609"

MS_ABSTRACT = (
    "We audit five ML families—Histogram Gradient Boosting (HGB), Random Forest (RF), Extremely Randomized Trees "
    "(ET), RBF-Kernel Support Vector Regression (SVR), and Multi-Layer Perceptron (MLP)—plus Ens-5 across paired "
    "4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen archives (Tema, in review): (i) a primary "
    "individual-GCM transient-CO₂ (369→575/936 ppm) matched-30 kg N ha⁻¹ archive and (ii) a canonical six-cultivar "
    "ensemble-mean archive (30 N maize, 0 N sorghum). Across five geographic 5-block CV partitions, architecture "
    "rankings depend on archive structure (canonical SVR R² = 0.652 ± 0.019; primary 6-GCM HGB 0.705 ± 0.077, "
    "Ens-5 0.689 ± 0.088), while equal-effort nested tuning shifts R² by ≤0.008 and random CV inflates R² to "
    "0.95–0.98. Holding model class fixed (HGB), adding 49–54 non-APSIM remote-sensing/auxiliary proxies degrades "
    "hold-out R² from 0.914 to 0.840. Direct validation against the mapped risk class I(p_shortfall ≥ 0.30) yields "
    "primary Ens-5 ROC-AUC = 0.963 (5-Block) and 0.977 (LOPO), while de-meaned leave-one-GCM-out CV retains "
    "within-profile climate R² = 0.638 (ΔY r = 0.886; raw R² = 0.936 [Table 7: 0.948]). Rebuilding full-basin "
    "500 m Ens-5 maps (harmonized with the 250 m reference domain) directly on the primary 6-GCM matched-30 N "
    "archive inside the 60-profile Area of Applicability (86.9% basin; >93.9% MapSPAM cropland) reverses the "
    "canonical ensemble-mean/0 N contrast (84 ha maize vs. 10,647 ha sorghum): under SSP5-8.5 (τ = 0.30), 30 N "
    "maize flags 17,316 ha [6-GCM: 475–39,840] (8.7%) and 60,185 ha (30.2%) losing ≥15% below baseline versus "
    "1,221 ha [55–3,344] (1.4%) and 7,110 ha (7.9%) for 30 N sorghum."
)
assert len(MS_ABSTRACT.split()) <= 250, f"Abstract too long: {len(MS_ABSTRACT.split())} words!"
print(f"Abstract word count verified: {len(MS_ABSTRACT.split())} words (<= 250 limit)")

MS_HIGHLIGHTS = [
    "Primary 6-GCM matched-30N Ens-5 maps reverse canonical ensemble-mean risk ranking.",
    "SSP5-8.5 flags 17,316 ha (8.7%) 30N maize vs 1,221 ha (1.4%) 30N sorghum (τ=0.30).",
    "Bias-immune relative loss (≥15%) hits 30.2% of maize vs 7.9% of sorghum cropland.",
    "Same-model (HGB) proxy ablation proves 54 non-APSIM proxies cut hold-out R² to 0.84.",
    "De-meaned LOGO climate R² (0.638) and 5-partition block CV bound surrogate transfer.",
]
assert all(len(h) <= 85 for h in MS_HIGHLIGHTS), f"Highlight exceeds 85 chars: {[len(h) for h in MS_HIGHLIGHTS]}"
print(f"Highlights verified (<= 85 chars each): {[len(h) for h in MS_HIGHLIGHTS]}")

# Dynamic Fig. S3 quantitative summary sentence (100% from computed CSV!)
if s3_xai is not None:
    s3_map = {r.Predictor: r for _, r in s3_xai.iterrows()}
    s3_sent = (
        f" Extending local XAI across every valid 250 m basin pixel for SSP5-8.5 adapted early sorghum "
        f"(Supplementary Fig. S3) shows that growing-season minimum temperature (basin-mean |Δp| = "
        f"{s3_map['GS_Tmin_Mean_C'].Mean_Abs_dP:.3f}; dominant driver across "
        f"{s3_map['GS_Tmin_Mean_C'].Dominant_Basin_Area_pct:.0f}% of basin area) and March–May onset rainfall "
        f"(mean |Δp| = {s3_map['Onset_Rain_MAM_mm'].Mean_Abs_dP:.3f}; dominant across "
        f"{s3_map['Onset_Rain_MAM_mm'].Dominant_Basin_Area_pct:.0f}%) govern the vast majority of continuous "
        f"spatial risk variation, whereas elevation (mean |Δp| = {s3_map['elevation_m'].Mean_Abs_dP:.3f}; "
        f"{s3_map['elevation_m'].Dominant_Basin_Area_pct:.0f}%) and root-zone soil bulk density "
        f"(mean |Δp| = {s3_map['Soil_Mean_BD'].Mean_Abs_dP:.3f}; "
        f"{s3_map['Soil_Mean_BD'].Dominant_Basin_Area_pct:.0f}%) exert secondary localized shifts."
    )
else:
    s3_sent = (
        " Extending local marginal XAI across every valid 250 m basin pixel for SSP5-8.5 adapted early sorghum "
        "(Supplementary Fig. S3) further confirms that growing-season minimum temperature and March–May onset "
        "rainfall dominate continuous landscape risk shifts while elevation and bulk density act secondarily."
    )

# =========================================================================
# COMPLETE MANUSCRIPT SECTIONS (MONOTONIC 3.1..3.8, UNIQUE TABLE 1..11)
# =========================================================================
MS_SECTIONS_V6 = [
    ("1 Introduction", [
        ("p", "Rainfed maize (Zea mays L.) and sorghum (Sorghum bicolor (L.) Moench) form the backbone of smallholder caloric security and rural livelihoods across southwestern Ethiopia. Within the Omo–Gibe Basin, rapid elevation transitions from <400 m on the semi-arid lower-Omo rift floor to >3,000 m in the cool northern highlands compress sharply contrasting thermal, radiative, moisture, and edaphic regimes across short geographic distances. Process-based cropping-systems models such as APSIM NextGen (Holzworth et al., 2018) mechanistically simulate daily phenological development, canopy radiation interception, root-zone water uptake, nitrogen mineralization, and atmospheric CO₂ interactions across these agro-ecological gradients. In our companion spatially explicit APSIM NextGen assessment across 60 stratified soil–climate profiles in the Omo–Gibe Basin (Tema, in review), 16,974 unique simulations (522,180 site-years)—anchored by a primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ benchmark alongside a canonical 4,320-run six-cultivar factorial archive—validated against multi-scale empirical crop-cut and administrative datasets showed that end-century warming shortens cereal growing seasons by 22%–28% under SSP5-8.5, while pure rainfall-triggered sowing delivers consistent Midland maize buffering alongside pronounced inter-GCM spread."),
        ("p", "Shared-archive disclosure and distinct scientific contribution: This companion study shares the canonical 4,320-run six-cultivar factorial archive and the primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive from the 16,974-run companion study (Tema, in review), which evaluated point-scale biophysical impacts, empirical validation, and process mechanisms across the 60 profiles. Nothing from the point-scale agronomic impact assessment is duplicated as a primary result here; instead, this paper addresses a distinct surrogate-modelling and spatial-upscaling problem: (i) multi-family machine-learning emulation across five distinct algorithmic families (HGB, RF, ET, SVR, MLP) and 17 core performance metrics (plus five pairwise climate-delta diagnostics); (ii) spatial-validation auditing (repeated 5-partition spatial-block CV with paired cluster-bootstrap CIs, 60-profile LOPO-CV, empirical variograms, and unconfounded 4 × 4 same-model proxy ablation); (iii) direct 30-year annual yield-shortfall probability modeling, climate-delta preservation auditing, and a 7-step profile-to-map gap decomposition; (iv) direct retraining on the companion primary individual-GCM transient-CO₂ matched-30N archive with six transferred physical features and de-meaned 6-fold leave-one-GCM-out (LOGO-CV) climate-anomaly transfer; (v) unified 60-profile and 250 m landscape Explainable AI diagnostics; and (vi) full-basin 500 m primary 6-GCM matched-30 N risk maps (harmonized with the 250 m SoilGrids/SRTM domain) bounded by a Meyer–Pebesma Area of Applicability and reconciled in absolute hectares and relative yield-loss exposure on MapSPAM 2020 cropland."),
        ("p", "Across East Africa, regional crop-impact projections exhibit wide divergence reflecting differences in spatial scale, process representation, and agronomic baselines. Site-specific DSSAT evaluations across Ethiopian stations project maize yield losses of 24%–43% at warmer rift-valley sites alongside modest gains at cool highland stations (Abera et al., 2018), whereas national statistical, econometric, and water-balance assessments span −18% to +18% depending on rainfall pathways and cultivar duration (Thomas et al., 2019; Kassaye et al., 2021; Abdisa et al., 2022; Mohammed and Misganaw, 2022; Abera et al., 2025; Wakjira et al., 2025). Translating point-based APSIM simulations into spatially continuous agricultural risk information faces two structural bottlenecks. First, running multi-decade daily soil–crop simulations across >10⁶ grid cells at 250 m resolution remains computationally prohibitive for multi-cultivar, multi-management ensembles. Second, reporting only 30-year mean yield changes obscures interannual harvest shortfall risk: semi-arid agro-ecosystems can retain mean yields near or above subsistence benchmarks while crossing critical crop-failure thresholds in three or more years out of ten."),
        ("p", "Statistical and machine-learning surrogates (emulators) offer an attractive bridge between mechanistic crop simulations and continuous landscape mapping (Shahhosseini et al., 2021; Xiao et al., 2022; Folberth et al., 2025). However, four recurring methodological weaknesses frequently compromise the scientific credibility of gridded crop-model emulators in the applied literature. First, evaluating multi-scenario simulation archives via random cross-validation distributes factorial runs from identical locations across training and test partitions, enabling flexible algorithms to memorize static soil and elevation signatures and severely overstate spatial transferability (Roberts et al., 2017; Schratz et al., 2019; Karasiak et al., 2022). Second, empirical comparisons rarely contrast genuinely distinct model families—such as sequential gradient-boosted trees (Friedman, 2001; Ke et al., 2017), parallel bagged random forests (Breiman, 2001), randomized split trees (Geurts et al., 2006), margin-regularized kernel regression (Smola and Schölkopf, 2004), and continuous neural networks (Kingma and Ba, 2015)—across regression accuracy, hydrological agreement, probabilistic calibration, imbalanced classification, and pairwise climate-change signal preservation simultaneously. Third, augmenting crop-model surrogates with auxiliary satellite greenness, land-cover, or spatial-neighbour features that the process model never observes introduces spurious spatial proxies that degrade unseen-site generalization and extrapolate unpredictably outside the training predictor envelope unless bounded by a formal Area of Applicability (Meyer et al., 2019; Meyer and Pebesma, 2021; Wadoux et al., 2021; de Bruin et al., 2022). Fourth, defining crop failure as a hard binary indicator on 30-year mean yield discards annual harvest variance and makes post-hoc probability calibration brittle whenever validation subsets differ in base risk rate (Guo et al., 2017)."),
        ("p", "To resolve these methodological and regional gaps—extending multi-model emulator suites such as CROMES (Folberth et al., 2025) by uniting multi-partition spatial validation, direct annual shortfall modeling, climate-delta amplitude auditing, profile-to-map discrepancy decomposition, and AOA-bounded matched-N risk mapping—we pursue four focused objectives across the paired 4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen archives: (1) to benchmark five distinct ML families (HGB, RF, ET, SVR, MLP) and Ens-5 across repeated 5-block spatial CV, 60-profile LOPO-CV, equal-effort nested tuning, within-stratum spatial R², and direct validation of the mapped shortfall class I(p_shortfall ≥ 0.30); (2) to separate spatial leakage and auxiliary-proxy overfitting from model-class differences via an unconfounded same-model 4 × 4 ablation (4, 20, 25, and 74 predictors); (3) to audit pairwise climate-change delta (ΔY) preservation, 7-step profile-to-map discrepancies, within-profile de-meaned leave-one-GCM-out (LOGO-CV) climate-anomaly transfer, and 60-profile / landscape Explainable AI; and (4) to rebuild full-basin risk zoning directly on the primary 6-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive across all six CMIP6 GCMs inside a 60-profile Meyer–Pebesma AOA—reporting both absolute (τ = 0.30, 0.44) and bias-immune relative yield-loss (≥15%, ≥25%) MapSPAM 2020 exposure, audited across HGB, SVR, and Ens-5 and contrasted against the secondary canonical ensemble-mean / 0 N sorghum archive."),
        ("fig", ("Fig1_P2_StudyArea_OmoGibe_300dpi.png", "<b>Fig. 1.</b> Study area and spatial transfer domain of the Omo–Gibe Basin: (a) SRTM elevation (Crameri batlow hillshade), Ethiopia locator inset, and the 60 stratified APSIM profiles colored by their five contiguous geographic cross-validation blocks (diamonds mark the 12 unseen hold-out profiles); and (b) nearest-neighbor distance (NND) densities normalized to the Meyer–Pebesma Dissimilarity Index (DI = d / d̄_LOO) showing that random 8-fold CV collapses near zero (site leakage) whereas 5-block spatial CV approaches the basin-wide 250 m prediction-to-sample distance distribution (vertical dash-dot line: AOA threshold, DI = 2.22).", "96%")),
    ]),
    ("2 Materials and methods", [
        ("h3", "2.1 Study area and paired 4,320-run APSIM NextGen simulation archives"),
        ("p", "The Omo–Gibe Basin spans approximately 79,000 km² in southwestern Ethiopia (basin extent 4.4°–9.4° N, 35.3°–38.4° E), draining southward from humid volcanic highlands (>3,000 m; simulated profile elevations 365–3,428 m a.s.l. from SRTM; Farr et al., 2007) through intensively cultivated sub-humid midland plateaus into the hot, semi-arid lower-Omo rift valley bordering Lake Turkana (Fig. 1). Consistent with our companion biophysical study (Tema, in review), 60 spatially stratified soil–climate profiles (P100–P159; 20 profiles per agro-ecological zone) represent the basin's primary environmental strata: Lowland (<1,200 m; P100–P119), Midland (1,200–1,850 m; P120–P139), and Highland (≥1,850 m; P140–P159)."),
        ("p", "Each simulation run comprises a continuous 30-year daily APSIM NextGen simulation (build 2026.11.8146.0; Holzworth et al., 2018) with continuous soil water and mineral nitrogen carry-over (no annual 1 January resets; planting density 3.8 plants m⁻² maize and 4.2 plants m⁻² sorghum, 0.75 m row spacing, 0.05 m sowing depth; active runtime sorghum RUE = 1.25 g MJ⁻¹ verified in the companion template audit; Tema, in review). Two paired 4,320-run (129,600 site-year) archives from the 16,974-run (522,180 site-year) companion study (Tema, in review) are benchmarked (Table 1): (i) the canonical six-cultivar factorial archive (60 profiles × 6 cultivars [maize hybrids Dekalb_XL82, GH_5009, open-pollinated check malawi_local; sorghum hybrid Buster, short-duration early, intermediate medium] × 3 management labels [default diagnostic; fixed sowing DOY 135; adapted rainfall-triggered sowing within 15 March–15 June requiring 7-day rain ≥25 mm and ESW ≥30 mm, MustSow = no] × 4 climate horizons; maize 30 kg N ha⁻¹ urea split 15 + 15 vs. unfertilised 0 kg N ha⁻¹ effective sorghum in the archived factorial due to an uncoupled fertiliser template), which supports continuous 250 m multi-cultivar spatial mapping under the ensemble-mean forcing architecture; and (ii) the companion primary individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive (60 profiles × 6 individual GCMs × 2 reference cultivars [Dekalb_XL82 maize, early sorghum, both at matched 30 kg N ha⁻¹] × 2 managements [fixed, adapted] × 3 transient-CO₂ horizons [1,440 Hist 369 + 1,440 SSP2-4.5 575 + 1,440 SSP5-8.5 936]), which eliminates ensemble-mean wet-day inflation, constant-CO₂ bias, and cross-crop nitrogen confounding while enabling direct unseen-GCM transfer testing at represented profiles. In addition, the companion 4,320-run constant-350-ppm individual-GCM runs are used to quantify how daily ensemble averaging dampens interannual yield variability and annual shortfall frequency."),
        ("tbl", ("<b>Table 1.</b> Factorial experimental design and climate, soil, and atmospheric [CO₂] forcing specification of the paired 4,320-run (129,600 site-year) Omo–Gibe Basin APSIM NextGen archives shared with Tema (in review).", t1_hdr, t1_rows, t1_aln, False, None)),
        ("h3", "2.2 Climate forcing, physical feature transfer, and 250 m gridded predictors"),
        ("p", "Daily historical baseline meteorological forcing (1985–2014; 30 years) was compiled on a regular 0.05° (~5.5 km; 100 × 64 grid) covering the entire basin from CHIRPS v2.0 daily precipitation (Funk et al., 2015), CHIRTS-daily maximum air temperature (Funk et al., 2019), ERA5-Land daily minimum air temperature (Muñoz-Sabater et al., 2021), Hargreaves temperature-range daily solar radiation (held near-constant across horizons at 18.7–20.1 MJ m⁻² d⁻¹; zero Tmax < Tmin inversions verified across all files), and NASA POWER-referenced vapour pressure rising with warming. Future climate projections span SSP5-8.5 mid-century (2030–2059), SSP2-4.5 end-century (2070–2099), and SSP5-8.5 end-century (2070–2099) from six NASA NEX-GDDP-CMIP6 GCMs (ACCESS-CM2, CMCC-ESM2, EC-Earth3, MPI-ESM1-2-HR, MRI-ESM2-0, and UKESM1-0-LL; Thrasher et al., 2022), bias-corrected against the 1985–2014 baseline via empirical quantile mapping. Whereas the canonical six-cultivar archive averages daily series across the six GCMs (inflating wet-day frequency to 64%–76%) at constant ~350 ppm [CO₂], the primary individual-GCM archive retains all 1,080 single-GCM daily .met files (wet-day frequency 25.1%, matching CHIRPS) with transient SSP [CO₂] (369 → 575/936 ppm)."),
        ("p", "Four-horizon root-zone soil profiles (0–20, 20–50, 50–100, and 100–200 cm; layer thicknesses 200, 300, 500, and 1,000 mm in APSIM) were extracted from SoilGrids v2.0 (1 km resolution; Poggio et al., 2021), supplying bulk density, organic carbon, pH, clay, and sand fractions from which hydraulic limits (15-bar lower limit, drained upper limit, saturation, saturated hydraulic conductivity, and total plant-available water capacity [PAWC]) were derived via Saxton and Rawls (2006) pedotransfer equations. To evaluate whether explicit process diagnostics from the companion biophysical study improve surrogate transferability, six physical predictors were extracted directly from all 1,080 single-GCM .met files and the companion 2 m soil audit—ambient/SSP atmospheric CO₂ (CO₂_ppm), annual wet-day frequency ≥1 mm (WetDay_Freq_pct), annual maximum 5-day rainfall (Max5Day_Rain_mm), annual dry-day count <1 mm (DryDays_yr), total 0–200 cm plant-available water capacity (PAWC_mm), and active 0–200 cm soil organic nitrogen pool (Active_SON_2m_kgha)—creating a 24-predictor primary 6-GCM feature set (2 design factors [Crop, Management] + 16 base elevation/climate/soil predictors + 6 transferred physical features) tested via ablation against the base 18-predictor set. For continuous 250 m full-basin mapping across all 1,280,284 valid basin pixels, the exact 30-year seasonal climate summaries (annual rainfall, March–May onset rainfall, May–September growing-season rainfall, growing-season mean Tmax, Tmin, Tmean, hot days >32 °C, extreme heat days >35 °C, and FAO-56 Tetens vapour-pressure deficit; Allen et al., 1998) were computed on the native 0.05° NetCDF grid, bicubically resampled to the 250 m SRTM/soil grid first, and then thermally adjusted using an environmental lapse rate of −6.0 °C km⁻¹ relative to the bicubically smoothed 0.05° reference elevation. Importantly, resampling refines output grid spacing rather than adding independent native 250 m climate or soil observations; throughout this study, the 250 m outputs represent spatially continuous surrogate predictions generated from 60 stratified APSIM soil–climate profiles rather than independently simulated or validated 250 m crop responses."),
        ("h3", "2.3 Target formulation: mean grain yield and 30-year annual shortfall probability"),
        ("p", "Two physically interpretable continuous targets were computed for each of the 4,320 simulation runs on a 0% dry-grain basis. First, mean grain yield (Y_i, kg ha⁻¹) is the 30-year arithmetic mean of annual harvest yields. Second, rather than binarizing 30-year mean yield into a discontinuous step indicator (which discards interannual variance and makes post-hoc probability calibration brittle under base-rate shifts), we define the empirical annual yield-shortfall probability directly from the 30 annual harvests archived for every run i:"),
        ("eq", ("<i>p</i><sub>shortfall,<i>i</i></sub> = <span class='frac'><span class='num'>1</span><span class='den'>30</span></span> &sum;<sub><i>t</i>=1</sub><sup>30</sup> &#x1D540;(<i>Y</i><sub><i>i,t</i></sub> &lt; 2,500 kg ha<sup>&minus;1</sup>)", "(1)", "p_shortfall,i = (1/30) Σ_{t=1..30} I(Y_{i,t} < 2,500 kg ha⁻¹)   (1)")),
        ("p", "The 2,500 kg ha⁻¹ dry-grain benchmark (~2,857 kg ha⁻¹ at 12.5% commercial grain storage moisture) is adopted as an analytical benchmark complementing the severe biophysical crop-failure floor (≤500 kg ha⁻¹) examined in Tema (in review), rather than a universal farm profitability threshold across all cultivars and crops. Because Tema (in review) established that simulated absolute yields exceed empirical HarvestStat/CSA regional averages (~2,030–2,150 kg ha⁻¹ maize and ~1,380–1,500 kg ha⁻¹ sorghum in 1995–2014) by substantial cultivar-dependent margins, all spatial shortfall outputs represent conditional scenario risk within the APSIM modeling envelope rather than operational yield forecasts or independently observed farm-failure probabilities. Because flagged areas are highly sensitive to the chosen yield benchmark, we evaluate raster-consistent shortfall sensitivity across three yield thresholds (2,000, 2,500, and 3,000 kg ha⁻¹) and four probability cutoffs (τ = 0.20, 0.30, 0.40, and the nested-CV optimum τ = 0.44), reporting both percentage shares and absolute MapSPAM 2020 hectares across all six simulated cultivars."),
        ("h3", "2.4 Five distinct machine-learning model families and multi-family ensembles"),
        ("p", "To systematically evaluate whether algorithmic structure affects out-of-profile yield accuracy, probability reliability, spatial-block extrapolation, and climate-change signal preservation, we benchmarked five genuinely distinct supervised learning families alongside two multi-family ensembles on the identical 20-variable pure-APSIM spatial predictor set (zero missing values across all 4,320 runs; 4 categorical design factors handled via native categorical splits in HGB and one-hot encoding in RF, ET, SVR, and MLP, plus 16 continuous elevation, seasonal climate, and root-zone soil properties; z-score standardization for SVR and MLP and MLP's 10% early-stopping validation split are fitted strictly inside each training fold to prevent preprocessing leakage), and retrained the identical five families on the 24-predictor primary 6-GCM transient-CO₂ matched-30N archive:"),
        ("ul", [
            ("Histogram Gradient Boosting (HGB): ", "Additive stage-wise regression trees using histogram-binned split finding (Friedman, 2001; Ke et al., 2017; learning rate = 0.05, 150 boosting iterations, 64 histogram bins, maximum 23 leaves per tree, minimum 15 observations per leaf, native categorical splits). Sequential residual fitting captures sharp nonlinear interactions among temperature, radiation, cultivar, and management."),
            ("Random Forest (RF): ", "Parallel bootstrap-aggregated ensemble of 100 regression trees (Breiman, 2001; maximum depth 16, minimum 4 samples per leaf, 70% feature subsampling per split) reducing prediction variance through independent bootstrap averaging."),
            ("Extremely Randomized Trees (ET): ", "Ensemble of 100 trees (Geurts et al., 2006; maximum depth 18, minimum 3 samples per leaf, 75% feature subsampling) selecting split thresholds uniformly at random across candidate predictors, yielding smoother piecewise-constant response approximations than deterministic greedy splits."),
            ("RBF-Kernel Support Vector Regression (SVR): ", "Margin-regularized kernel regression with radial basis functions (Smola and Schölkopf, 2004; z-score standardized predictors, C = 10.0 and ε = 0.10 t ha⁻¹ for yield; C = 2.0 and ε = 0.02 for shortfall probability; automatic scaled kernel width γ). Smooth global kernel interpolation tests whether margin regularization improves broad sub-basin spatial extrapolation, unseen-GCM transfer, and warm-tail ΔY preservation over piecewise-constant trees."),
            ("Multi-Layer Perceptron Neural Network (MLP): ", "Feed-forward continuous neural network with two hidden layers of 96 and 48 rectified linear units (ReLU), z-score standardized predictors, L2 weight decay (α = 0.05), and Adam stochastic optimization (Kingma and Ba, 2015; initial learning rate 0.005, early stopping on a 10% internal validation split with 12-epoch patience, maximum 160 epochs). Continuous smooth activations allow linear extrapolation along extreme warming gradients."),
            ("Multi-Family Ensembles (Ens-5 and HGB+ET): ", "An equal-weight five-family average combining boosting, bagging, extra-trees, kernel SVR, and neural predictions (Ens-5 = [HGB + RF + ET + SVR + MLP]/5) and a two-family tree ensemble (HGB+ET = [HGB + ET]/2) to test whether cross-family variance cancellation improves out-of-profile skill, spatial-block discrimination, and ΔY correlation."),
        ]),
        ("p", "For each model family, separate regressors were trained for 30-year mean yield (Y) and direct 30-year annual shortfall probability (p_shortfall, clipped to [0, 1]). Primary hyperparameters were fixed a priori using conservative regularization to prevent fold-specific tuning leakage; to ensure fair equal-effort comparison across architectures, we additionally executed nested 4-fold profile-grouped hyperparameter tuning inside the 5-block spatial-block CV loop for ALL five ML families (HGB, RF, ET, SVR, MLP; three regularized configurations per family, Supplementary Table S12) alongside nested-CV selection of the operating threshold τ (yielding τ = 0.44 vs. τ = 0.30)."),
        ("h3", "2.5 Validation hierarchy, repeated block CV, de-meaned LOGO-CV, and same-model ablation"),
        ("p", "Because each of the 60 profiles generates 72 factorial runs sharing identical static soil and topographic attributes, valid spatial evaluation requires grouping all 72 runs of a profile into the same fold. We evaluate a five-tier validation hierarchy across the paired 4,320-run archives: (i) 5-block contiguous geographic spatial-block CV (primary partition: five geometrically verified non-overlapping Voronoi sub-basins via k-means on longitude and latitude without an exclusion buffer—zero profiles from any other block fall inside any block's convex hull—yielding nearest training-to-test distances of 33.9–42.4 km minimum and 48.7–98.5 km median per block [overall across 60 sites: min 33.9 km, median 70.5 km, IQR 48.0–97.5 km, max 177.8 km], more than double LOPO-60's 31.9 km median nearest-neighbour spacing [28.2–52.2 km]), complemented by repeated multi-partition spatial-block CV across five distinct geographic blockings (k-means seeds 42, 7, 99; five equal-count latitude strips; and Ward hierarchical geographic clustering; Supplementary Table S12) to verify partition stability; (ii) 60-profile leave-one-profile-out CV (LOPO-CV); (iii) a fixed-seed zone-stratified 12-profile hold-out split (four per zone: P103, P109, P112, P113; P122, P125, P134, P138; P142, P144, P150, P159; n = 864 canonical runs and n = 576 unseen primary 6-GCM ΔY pairs); (iv) 6-fold Leave-One-GCM-Out CV (LOGO-CV) on the primary 4,320-run individual-GCM transient-CO₂ matched-30N archive, holding out one complete CMIP6 GCM (n = 720 runs) at a time at the 60 represented profiles—evaluated BOTH on raw yield and after subtracting each profile's mean (within-profile de-meaned climate-response R², inter-GCM spread R², and 2,880-pair LOGO ΔY skill) so between-profile variance does not conflate climate transfer with spatial extrapolation; and (v) random 8-fold CV across runs (leaky reference). Because run-level R² across 4,320 runs incorporates between-cultivar and between-crop variance, we also report within-stratum (Crop × Cultivar × Scenario and Crop × Management × Scenario) spatial R² and RMSE. Residual spatial structure was audited via Global Moran's I (6-NN inverse-distance weights, 999 permutations, noting low power at n = 60) and omnidirectional semivariograms (0–350 km)."),
        ("p", "To separate auxiliary-proxy overfitting cleanly from model-class differences, we ran an unconfounded same-model-class 4 × 4 ablation holding the estimator strictly constant (HGB alone in Table 3 and Fig. 5a, replicated with RF alone in Supplementary Table S12) across four nested predictor sets—(1) design factors only (4 vars), (2) pure-APSIM spatial inputs (20 vars), (3) pure-APSIM + five Saxton–Rawls hydraulic transforms (25 vars), and (4) full 74-variable set adding 49–54 Sentinel-2 NDVI/NDWI, ESA WorldCover, JRC water, terrain/TWI, soil P/CEC/bedrock, and interaction covariates—across Random 8-fold, 5-Block Spatial CV, 60-Profile LOPO-CV, and 12-Profile Hold-Out. On the primary 6-GCM archive, a separate physical feature-transfer ablation tests adding the six companion physical predictors (18 → 24 vars on Primary 6-GCM; 20 → 22 vars [+PAWC, +ActiveSON] on Canonical) on both HGB and SVR. Uncertainty uses 2,000-resample paired profile-cluster bootstraps evaluating both models on the identical resampled 60-profile index set within each replicate (conditional on the 60-profile sample)."),
        ("h3", "2.6 Multi-metric evaluation suite"),
        ("p", "Model skill was evaluated simultaneously across 17 core performance metrics spanning three target families—(1–6) six continuous grain-yield metrics, (7–10) four annual shortfall-frequency and calibration metrics, and (11–17) seven binary shortfall-classification metrics—complemented by five pairwise climate-change delta (ΔY) diagnostics. For continuous grain yield (Y_i vs. Ŷ_i across N runs), we computed (1) R², (2) RMSE, (3) MAE, (4) mean bias (mean of Y_i − Ŷ_i, so negative values indicate surrogate over-prediction), (5) Willmott's index of agreement (d; Willmott, 1981), and (6) Kling–Gupta Efficiency (KGE; Gupta et al., 2009):"),
        ("eq", ("<i>d</i> = 1 &minus; <span class='frac'><span class='num'>&sum;<sub><i>i</i>=1</sub><sup><i>N</i></sup> (<i>Y<sub>i</sub></i> &minus; <i>&Ycirc;<sub>i</sub></i>)<sup>2</sup></span><span class='den'>&sum;<sub><i>i</i>=1</sub><sup><i>N</i></sup> (|<i>&Ycirc;<sub>i</sub></i> &minus; <i>Y&#772;</i>| + |<i>Y<sub>i</sub></i> &minus; <i>Y&#772;</i>|)<sup>2</sup></span></span>", "(2)", "d = 1 − Σ(Y_i − Ŷ_i)² / Σ(|Ŷ_i − Ȳ| + |Y_i − Ȳ|)²   (2)")),
        ("eq", ("KGE = 1 &minus; &radic;[(<i>r</i> &minus; 1)<sup>2</sup> + (<i>&sigma;<sub>&Ycirc;</sub></i>/<i>&sigma;<sub>Y</sub></i> &minus; 1)<sup>2</sup> + (<i>&mu;<sub>&Ycirc;</sub></i>/<i>&mu;<sub>Y</sub></i> &minus; 1)<sup>2</sup>]", "(3)", "KGE = 1 − sqrt[(r − 1)² + (σ_Ŷ/σ_Y − 1)² + (μ_Ŷ/μ_Y − 1)²]   (3)")),
        ("p", "where r is the Pearson correlation, σ denotes standard deviation, and μ denotes mean yield. For annual shortfall probability (p_i vs. p̂_i), we evaluated (7) Freq R², (8) Freq RMSE, (9) Freq MAE, and (10) M-bin Expected Calibration Error (ECE; Guo et al., 2017) across six probability intervals ([0, 0.1), [0.1, 0.2), [0.2, 0.35), [0.35, 0.5), [0.5, 0.7), [0.7, 1.0]), noting explicitly that ECE here quantifies surrogate calibration against APSIM-simulated 30-year shortfall frequencies rather than independent empirical calibration against farm-level crop failures:"),
        ("eq", ("ECE = &sum;<sub><i>m</i>=1</sub><sup><i>M</i></sup> <span class='frac'><span class='num'><i>n<sub>m</sub></i></span><span class='den'><i>N</i></span></span> |<i>p&#772;</i><sub>obs,<i>m</i></sub> &minus; <i>p&#772;</i><sub>pred,<i>m</i></sub>|", "(4)", "ECE = Σ_{m=1..M} (n_m / N) |p̄_obs,m − p̄_pred,m|   (4)")),
        ("p", "Against the exact mapped high-risk class I(p_shortfall,i ≥ 0.30) (primary risk-zoning validation target) as well as the legacy binary mean-yield indicator I(Y_i < 2,500 kg ha⁻¹) (retained for benchmark continuity), we report (11) Brier score, (12) ROC-AUC, (13) PR-AUC, and at τ = 0.30, (14) precision, (15) recall, (16) F1 score, and (17) Matthews Correlation Coefficient (MCC; Chicco and Jurman, 2020):"),
        ("eq", ("MCC = <span class='frac'><span class='num'>TP&middot;TN &minus; FP&middot;FN</span><span class='den'>&radic;[(TP+FP)(TP+FN)(TN+FP)(TN+FN)]</span></span>", "(5)", "MCC = (TP·TN − FP·FN) / sqrt[(TP+FP)(TP+FN)(TN+FP)(TN+FN)]   (5)")),
        ("p", "Finally, to audit climate-change responsiveness directly, we computed pairwise scenario-minus-baseline yield deltas (ΔY = Y_future − Y_baseline for identical profile, cultivar, and management across n = 648 unseen hold-out pairs on the canonical archive and n = 576 unseen 6-GCM pairs on the primary archive), quantifying Pearson r, R², OLS slope of ΔY_Surrogate on ΔY_APSIM, RMSE_ΔY, and directional sign agreement overall and for substantive shifts (|ΔY_APSIM| ≥ 100 kg ha⁻¹)."),
        ("h3", "2.7 Attribution, partial dependence, direct APSIM verification, and Area of Applicability"),
        ("p", "To avoid conflicting rankings from dual explainers or inter-species mean offsets, all explainable AI (XAI) diagnostics were derived strictly from the single pure-APSIM HGB model across all 60 profiles rather than from small hold-out subsets or conflicting algorithms. We combined five complementary lenses: (i) 10-fold profile-grouped out-of-fold permutation importance separately within maize (n = 2,160) and within sorghum (n = 2,160); (ii) global signed marginal feature attribution based on empirical background-quantile replacement (φ_ij = f(x_i) − E_{bg}[f(x_{i,−j}, x_{bg,j})], replacing predictor j marginally across 20 empirical training quantiles for continuous variables or all unique levels for categoricals over a systematically balanced 1,440-run sample [every third factorial run across all 60 sites]—explicitly a single-feature perturbation attribution rather than a coalitional Shapley-value decomposition, so attributions are not strictly additive across correlated features); (iii) 1D nonlinear partial-dependence curves (with 25th–75th percentile bands) and 2D environmental interaction surfaces (growing-season Tmin × March–May onset rainfall for sorghum; Tmin × solar radiation for maize); (iv) local site-level marginal perturbation attributions at three contrasting unseen hold-out profiles (P103 Lowland, P125 Midland, P150 Highland) using the 48-profile hold-out model (25 empirical training quantiles); and (v) spatially continuous 250 m local marginal XAI attribution maps (ϕ_Elev, ϕ_Tmin, ϕ_Rain, ϕ_BD across 11 empirical quantiles, plus categorical dominant local driver argmax |ϕ_j|; Supplementary Fig. S3) across every valid basin pixel for SSP5-8.5 adapted early sorghum. Because surrogate attributions describe statistical variance partitioning across 60 sites rather than mechanistic crop physiology, the core management hypothesis—how the adapted-minus-fixed sowing advantage varies with March–May onset rainfall—was verified directly on the APSIM NextGen outputs across all 60 profiles."),
        ("p", "For continuous full-basin mapping (500 m computation grid covering 320,079 valid basin cells, harmonised with the 250 m SoilGrids/SRTM reference domain), we build TWO cleanly separated map products: (i) PRIMARY headline risk maps trained directly on the primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive (24 pure-APSIM predictors; Ens-5 five-family ensemble primary, directly audited against single-model HGB and SVR) and projected across ALL SIX individual CMIP6 GCMs (ACCESS-CM2, CMCC-ESM2, EC-Earth3, MPI-ESM1-2-HR, MRI-ESM2-0, UKESM1-0-LL) for historical (369 ppm), SSP2-4.5 (575 ppm), and SSP5-8.5 (936 ppm) using the companion study's EQM-downscaled 0.05° per-GCM NetCDFs coupled with elevation-aware 3D thin-plate-spline alignment to the 1,080 single-GCM .met files (leave-one-out out-of-sample reconstruction audit across all 60 profiles × 6 GCMs [n = 360]: r = 0.903–0.998, bias ≈ 0.0 across all 13 climate variables, Supplementary Table S12); and (ii) secondary multi-cultivar sensitivity maps on the canonical ensemble-mean 6-cultivar archive (audited across HGB, SVR, and Ens-5) to quantify cultivar diversity and ensemble-mean variability damping. Alongside the absolute 2,500 kg ha⁻¹ shortfall threshold (τ = 0.30 and 0.44), we compute threshold-independent relative yield-loss exposure (percentage of AOA cropland losing ≥15% and ≥25% below Hist 369 baseline yield), which is immune to absolute cultivar yield bias. Following Meyer and Pebesma (2021), we standardized the 16 continuous environmental predictors by training mean and standard deviation, weighted each variable j by its normalized out-of-profile permutation importance w_j, and computed the Dissimilarity Index (DI) for every pixel x relative to its nearest simulated profile k ∈ {1, …, 60}:"),
        ("eq", ("DI(<b>x</b>) = <span class='frac'><span class='num'>min<sub><i>k</i>=1..60</sub> &radic;[ &sum;<sub><i>j</i>=1</sub><sup>16</sup> <i>w<sub>j</sub></i> (<i>z<sub>x,j</sub></i> &minus; <i>z<sub>k,j</sub></i>)<sup>2</sup> ]</span><span class='den'><i>d&#772;</i><sub>LOO</sub></span></span>", "(6)", "DI(x) = min_{k=1..60} sqrt[ Σ_j w_j (z_{x,j} − z_{k,j})² ] / d̄_LOO   (6)")),
        ("p", "where d̄_LOO is the mean leave-one-out nearest-neighbour distance among the 60 training profiles. Pixels exceeding the Tukey upper fence (Q75 + 1.5 × IQR) of the 60 profiles' leave-one-out DI distribution (DI > 2.22) lie outside the Area of Applicability (AOA). Crucially, membership inside the AOA indicates predictor-space similarity to the 60 sampled profiles—not independent empirical validation or 250 m crop-simulation accuracy. Full-basin maps display continuous coverage across the entire basin with diagonal hatching and dashed outlines marking the out-of-AOA zone, while primary MapSPAM 2020 V2R0 (IFPRI, 2024) physical cropland-weighted zonal averages are computed strictly inside the AOA (unmasked full-basin statistics appear in Supplementary Table S5)."),
    ]),
    ("3 Results", [
        ("h3", "3.1 Multi-family benchmark across five ML algorithms and 17 core metrics"),
        ("p", "Table 2 and Fig. 2 compare all five ML families (HGB, RF, ET, SVR, MLP) and both ensembles (Ens-5, HGB+ET) on identical 20-variable pure-APSIM inputs, leading with 5-block contiguous geographic spatial-block CV (N = 4,320), followed by 60-profile LOPO-CV (N = 4,320) and 12-profile hold-out (n = 864; complete metrics including leaky random CV appear in Supplementary Table S7). Under the primary k-means 5-block spatial-block CV partition, RBF-kernel SVR achieves the highest point-estimate yield R² (0.698 [0.618, 0.788], RMSE = 680 kg ha⁻¹, KGE = 0.772, ROC-AUC = 0.902), followed by Ens-5 (0.665 [0.578, 0.756], RMSE = 717 kg ha⁻¹), HGB (0.644 [0.567, 0.709], RMSE = 739 kg ha⁻¹), HGB+ET (0.638), ET (0.619), RF (0.572), and MLP (0.485); however, paired 2,000-resample profile-cluster bootstrap CIs among SVR, Ens-5, HGB, and ET overlap zero (HGB − SVR = −0.054 [−0.156, +0.017]), whereas SVR strictly outperforms MLP (+0.214 [+0.064, +0.400]) and HGB strictly outperforms RF (+0.073 [+0.052, +0.093]). Repeating spatial-block CV across five distinct geographic blockings (k-means seeds 42, 7, 99; five equal-count latitude bands; and Ward clustering; Supplementary Table S12) confirms both the stability of SVR on the canonical archive (R² = 0.652 ± 0.019 [0.619, 0.662], RMSE = 730 ± 19 kg ha⁻¹ vs. HGB 0.621 ± 0.055, Ens-5 0.604 ± 0.080, ET 0.599 ± 0.049, RF 0.562 ± 0.041, MLP 0.351 ± 0.276) and the archive-dependence of rankings (on the primary 6-GCM archive, HGB 0.705 ± 0.077 and Ens-5 0.689 ± 0.088 exceed SVR 0.653 ± 0.013, although SVR retains the tightest partition variance). Equal-effort nested 4-fold profile-grouped tuning across ALL five families shifts 5-block R² by only −0.004 to +0.008 on both archives (Supplementary Table S12), confirming that architecture rankings are not an artifact of selective tuning. Evaluating spatial skill strictly within (Crop × Cultivar × Scenario) strata—removing all between-cultivar and between-crop variance—confirms strong within-stratum LOPO transfer (HGB mean R² = 0.860, Ens-5 0.834; Primary 6-GCM HGB 0.871, Ens-5 0.866) and more challenging within-stratum 5-block extrapolation (Canonical HGB 0.455, Ens-5 0.430; Primary 6-GCM HGB 0.701, Ens-5 0.673; Supplementary Table S12)."),
        ("p", "For within-basin site transferability under 60-profile LOPO-CV, all five families achieve high accuracy (yield R² = 0.866–0.910; Willmott d = 0.962–0.976; ROC-AUC = 0.965–0.974), while combining all five architectures in Ens-5 achieves the best overall LOPO yield and classification performance (R² = 0.911 [0.866, 0.939], RMSE = 370 kg ha⁻¹, MAE = 255 kg ha⁻¹, Freq R² = 0.797, ROC-AUC = 0.977 [0.958, 0.989], PR-AUC = 0.888, F1 = 0.785, MCC = 0.754). Among single models under LOPO-CV, HGB leads continuous yield (R² = 0.910 [0.858, 0.941], RMSE = 371 kg ha⁻¹, bias +7 kg ha⁻¹, Willmott d = 0.976, lowest ECE = 0.008), strictly outperforming RF (paired ΔR² = +0.045 [+0.021, +0.073]), ET (+0.029 [+0.001, +0.055]), and MLP (+0.039 [+0.006, +0.070]) while remaining comparable to SVR (+0.035 [−0.008, +0.072]) and Ens-5 (Ens-5 − HGB = +0.001 [−0.017, +0.022]; Fig. 2a–b). Out-of-profile HGB residuals remain centered near zero across all elevation zones (Lowland bias +17, SD 372; Midland +17, SD 294; Highland −13, SD 433 kg ha⁻¹; Fig. 2c)."),
        ("p", "On probabilistic shortfall discrimination under LOPO-CV, Ens-5 produces strictly positive ROC-AUC gains over both HGB (+0.007 [+0.001, +0.015]) and SVR (+0.012 [+0.002, +0.027]). Validating directly against the exact mapped high-risk class I(p_shortfall ≥ 0.30) (rather than mean yield <2,500 kg ha⁻¹; Supplementary Table S12) yields strong spatial-risk classification across both archives: on the canonical archive (prevalence 20.7%), Ens-5 achieves 5-block ROC-AUC = 0.896, PR-AUC = 0.751, F1 = 0.663, MCC = 0.605 (LOPO ROC = 0.967, PR = 0.881, F1 = 0.814, MCC = 0.767); on the primary 6-GCM matched-30N archive (prevalence 11.0%), Ens-5 achieves 5-block ROC-AUC = 0.963, PR-AUC = 0.839, F1 = 0.704, MCC = 0.689 (LOPO ROC = 0.977, F1 = 0.781, MCC = 0.760; LOGO ROC = 0.983, F1 = 0.800, MCC = 0.779). Because Ens-5 combines the complementary variance-reduction and ΔY-preservation strengths of all five families, Ens-5 is adopted as our primary full-basin mapping surrogate (Section 3.8, audited directly against HGB and SVR), while HGB supports single-model marginal XAI interpretability (Section 3.6)."),
        ("tbl", ("<b>Table 2.</b> Multi-family, multi-metric benchmark of five distinct ML model families (HGB, RF, ET, SVR, MLP) and two ensembles (Ens-5, HGB+ET) trained strictly on the 20 pure-APSIM inputs, ordered by 5-block contiguous geographic spatial-block CV (primary mapping benchmark, N = 4,320; 2,000-resample profile-cluster bootstrap 95% CIs), 60-profile LOPO-CV (N = 4,320), and 12-profile unseen hold-out validation (n = 864). Yield RMSE, MAE, and Bias (APSIM − predicted) are in kg ha⁻¹; F1 and MCC are evaluated at τ = 0.30. Complete 17-metric results including leaky random 8-fold CV appear in Supplementary Table S7.", t2_hdr, t2_rows, t2_aln, False, [7, 14])),
        ("fig", ("Fig2_Q1_5Model_Benchmark_and_Errors_300dpi.png", "<b>Fig. 2.</b> Five-family ML surrogate benchmark (HGB, RF, ET, SVR, MLP) and Ens-5 on the 4,320-run archive: (a) out-of-sample grain yield R² across 5-block spatial CV (with 95% profile-cluster bootstrap CIs), 60-profile LOPO-CV (95% CIs), 12-profile hold-out, and primary 6-GCM LOGO-CV, contrasted against the shaded leaky random 8-fold band (0.95–0.98); (b) LOPO-CV yield RMSE (bars with 95% CIs) and annual shortfall calibration error (ECE, right axis); and (c) HGB out-of-profile residuals stratified by elevation zone.", "100%")),
        ("p", "Figure 3 inspects probabilistic discrimination, operating-threshold trade-offs, and calibration reliability jointly across all five ML families (HGB, RF, ET, SVR, MLP) and Ens-5. Both ROC curves (LOPO AUC = 0.965–0.977; 12-site hold-out AUC = 0.974–0.989; Fig. 3a) and precision–recall curves (LOPO PR-AUC = 0.841–0.888; hold-out PR-AUC = 0.932–0.969; Fig. 3b) confirm consistently high shortfall ranking across all algorithms. Reconciling operating cutoffs across validation schemes (Fig. 3c; Supplementary Table S6) clarifies the choice between τ = 0.30 (LOPO F1-optimal: HGB F1 = 0.764; Ens-5 F1 = 0.785, MCC = 0.754) and τ = 0.44 (nested-CV optimal): under our primary 5-block spatial-block CV benchmark, HGB achieves higher F1 and recall at τ = 0.30 (F1 = 0.593, MCC = 0.520, Recall = 0.641, Precision = 0.552; peak Block-CV F1 = 0.600 at τ = 0.34) than at τ = 0.44 (F1 = 0.575, MCC = 0.521, Recall = 0.502, Precision = 0.671). Maps therefore display the τ = 0.30 contour for higher risk-detection recall while Table 11 reports both τ = 0.30 and τ = 0.44 consistently. Multi-model reliability curves (Fig. 3d) confirm that defining shortfall directly as the 30-year empirical annual fraction (Eq. 1) produces well-calibrated probabilities across every algorithm without post-hoc isotonic tuning (LOPO ECE = 0.008 for HGB, 0.013 for MLP, 0.015 for RF, 0.017 for SVR, 0.018 for Ens-5, and 0.023 for ET)."),
        ("fig", ("Fig_Q1_MultiModel_ROC_PR_F1_Calibration_5Models_300dpi.png", "<b>Fig. 3.</b> Five-family classification, threshold sensitivity, and calibration diagnostics across HGB, RF, ET, SVR, MLP, and Ens-5 on the 4,320-run archive: (a) ROC curves (60-profile LOPO and 12-profile hold-out AUCs); (b) Precision–Recall curves marking the single operating threshold τ = 0.30; (c) Precision, Recall, F1, and MCC across operating thresholds τ ∈ [0.05, 0.85]; and (d) out-of-profile reliability curves with predicted-probability bin-count distribution on the direct 30-year annual shortfall frequency target without post-hoc calibration (ECE = 0.008–0.023; shaded 0.10–0.20 interval highlights the prior binary-target miscalibration zone).", "96%")),
        ("h3", "3.2 Spatial leakage audit, residual spatial structure, 4×4 same-model ablation, and P103 sensitivity"),
        ("p", "Contrasting all four spatial tiers of the validation hierarchy (Table 2; Fig. 4b) quantifies how strongly random splitting overstates spatial generalization across every algorithm. Random 8-fold CV inflates yield R² to 0.947–0.978 (RMSE = 183–286 kg ha⁻¹ across the five families, peaking at R² = 0.978 and RMSE = 183 kg ha⁻¹ for SVR; Supplementary Table S7), halving apparent error relative to 60-profile LOPO-CV (370–454 kg ha⁻¹) and understating contiguous 5-block extrapolation error (680–889 kg ha⁻¹) by more than threefold."),
        ("p", "Mapping out-of-profile LOPO RMSE across all 60 profiles inside the Omo–Gibe Basin (Fig. 4a) confirms uniform generalization without localized regional error clusters. Empirical omnidirectional variograms (Supplementary Table S6) show that raw APSIM profile-mean semivariance climbs 8.5-fold with geographic distance—from 163,084 (kg ha⁻¹)² at 0–50 km to 1,389,550 (kg ha⁻¹)² at 250–350 km (Global Moran's I = +0.605, p = 0.001)—whereas HGB LOPO residual semivariance stays essentially flat across distance (44,271–49,966 (kg ha⁻¹)² from 0 to 250 km; Moran's I = −0.047, p = 0.553; Ens-5 I = −0.074, p = 0.297). Together, these diagnostics indicate substantial attenuation of broad-scale residual spatial structure after including the 20 pure-APSIM physical predictors, although the n = 60 profile sample constrains the statistical power of autocorrelation tests."),
        ("fig", ("Fig_Q1_SpatialHoldOut_ErrorMap_and_BlockCV_5Models_300dpi.png", "<b>Fig. 4.</b> Systematic spatial hold-out diagnostics across the Omo–Gibe Basin: (a) spatial distribution of 60-profile LOPO yield RMSE across the 48 CV profiles (circles) and 12 unseen hold-out profiles (blue-bordered diamonds), showing attenuation of spatial autocorrelation (raw APSIM Moran's I = +0.61, p = 0.001 → HGB LOPO residual I = −0.05, p = 0.553; flat variogram 44,271–49,966); and (b) four-scheme spatial validation hierarchy contrasting leaky random 8-fold CV, 60-profile LOPO-CV, 12-profile unseen hold-out, and 5-block contiguous geographic spatial-block CV across all five ML families and Ens-5.", "98%")),
        ("p", "Table 3 and Fig. 5a present the unconfounded same-model-class 4 × 4 predictor ablation on the canonical 4,320-run archive, holding the estimator strictly constant (HGB alone; replicated independently with RF alone in Supplementary Table S12). Experimental design factors alone explain only 31.7% of yield variance (5-block R² = 0.202, RMSE = 1,106 kg ha⁻¹). Adding the 16 pure-APSIM spatial predictors (20 variables total) lifts HGB LOPO-CV R² to 0.910 (RMSE = 371 kg ha⁻¹, mapped-class F1 = 0.789), 5-block R² to 0.644 (RMSE = 739 kg ha⁻¹), and 12-profile hold-out R² to 0.914 (RMSE = 364 kg ha⁻¹, bias = −150 kg ha⁻¹), slightly outperforming the 25-variable set with collinear Saxton–Rawls transforms (5-block R² = 0.629, LOPO R² = 0.907). Crucially, expanding the SAME HGB estimator to all 74 variables (adding 49–54 Sentinel-2 NDVI/NDWI, land-cover, terrain, soil P/CEC/bedrock, and interaction covariates) leaves leaky random CV unchanged (0.972 vs. 0.971) but degrades every non-leaky spatial split: 5-block R² falls from 0.644 to 0.623 (RMSE 739 → 761 kg ha⁻¹, mapped-class F1 0.637 → 0.618), LOPO-CV R² drops from 0.910 to 0.889 (RMSE 371 → 412 kg ha⁻¹), and 12-profile hold-out R² drops sharply from 0.914 to 0.840 (RMSE 364 → 499 kg ha⁻¹, bias doubling from −150 to −297 kg ha⁻¹). Replicating the exact 4 × 4 design with RF alone confirms the same out-of-profile degradation (LOPO R² 0.871 → 0.853; hold-out R² 0.833 → 0.782; RMSE 510 → 582 kg ha⁻¹), proving that auxiliary-proxy overfitting is a genuine predictor effect rather than a model-class artifact."),
        ("p", "Figure 5b–c audits profile-level robustness and sensitivity to arid rift-floor profile P103 (384 m elevation). Under full 60-profile LOPO-CV across all 4,320 runs, removing P103 (59 profiles, n = 4,248 runs) leaves performance virtually unchanged (R² = 0.895 [0.837, 0.932] vs. 0.904 [0.850, 0.937]; RMSE = 384 vs. 383 kg ha⁻¹; PR-AUC = 0.839 vs. 0.868; Fig. 5c; Supplementary Table S8), showing that basin-wide skill does not rest on a single extreme profile."),
        ("tbl", ("<b>Table 3.</b> Unconfounded same-model-class (HGB) 4 × 4 baseline and predictor ablation matrix across four nested feature sets (4 design factors, 20 pure-APSIM spatial inputs, 25 pure-APSIM + hydraulic transforms, and 74 full +RS/Topo/Aux features) and four validation splits on the canonical 4,320-run archive, reporting direct mapped-class I(p_shortfall ≥ 0.30) ROC, F1, and MCC (RF same-model replication in Supplementary Table S12).", t3_hdr, t3_rows, t3_aln, False, [4, 8, 12])),
        ("fig", ("Fig1_P2_Ablation_and_LOPO_Validation_300dpi.png", "<b>Fig. 5.</b> Unconfounded same-model proxy ablation, spatial leakage, and P103 sensitivity on the canonical 4,320-run archive: (a) same-model HGB 4 × 4 ablation contrasting design factors (4 vars), pure-APSIM spatial inputs (20 vars), pure-APSIM + hydraulic transforms (25 vars), and full +RS/Topo/Aux features (74 vars) across Random-8, 5-Block spatial, LOPO-60, and Hold-Out-12 splits; (b) 60-profile LOPO yield parity hexbin for HGB (R² = 0.910, RMSE = 371 kg ha⁻¹, bias +7 kg ha⁻¹; log₁₀ density on Crameri batlow); and (c) full Precision–Recall curves across all 60 sites (PR-AUC = 0.868) versus 59 sites excluding arid rift-floor profile P103 (PR-AUC = 0.839).", "100%")),
        ("h3", "3.3 Subgroup generalization across crops, elevation zones, cultivars, management, and climate windows"),
        ("p", "Aggregate accuracy can mask systematic weaknesses within specific agro-ecological or management strata; Table 4 therefore disaggregates 60-profile LOPO-CV performance of the pure-APSIM HGB surrogate across 18 factorial strata (two crops, three elevation zones, six cultivars, three management rules, and four climate scenarios) alongside the overall pooled benchmark (19 rows in Table 4). Out-of-profile transferability is consistently strong across both species, with higher R² and slightly higher absolute RMSE in maize (R² = 0.921, RMSE = 403 kg ha⁻¹, ECE = 0.004, F1 = 0.810, MCC = 0.776) than in lower-yielding sorghum (R² = 0.876, RMSE = 337 kg ha⁻¹, ECE = 0.014, recall = 0.947)."),
        ("p", "Across elevation zones, out-of-profile skill peaks in Lowland (R² = 0.936, RMSE = 373 kg ha⁻¹, PR-AUC = 0.936, recall = 0.969, F1 = 0.830) and Midland (R² = 0.923, lowest RMSE = 295 kg ha⁻¹, ROC-AUC = 0.987), where moisture and temperature gradients follow smooth physiographic controls. Highland profiles exhibit slightly wider residual scatter (R² = 0.797, RMSE = 433 kg ha⁻¹, ROC-AUC = 0.925, PR-AUC = 0.613), reflecting steeper local soil bulk-density and cool-temperature variance across volcanic upland plateaus. Across individual cultivars, out-of-profile ROC-AUC ranges from 0.942 (malawi_local) to 0.994 (Dekalb_XL82), with low calibration error (ECE = 0.009–0.019) in every cultivar. Crucially, across climate windows, out-of-profile skill remains high under severe end-century SSP5-8.5 forcing (R² = 0.870, RMSE = 415 kg ha⁻¹, near-zero bias +8 kg ha⁻¹, ECE = 0.015, ROC-AUC = 0.950, recall = 0.916)."),
        ("tbl", ("<b>Table 4.</b> Disaggregated 60-profile LOPO-CV performance of the pure-APSIM HGB surrogate across 18 crop, elevation-zone, cultivar, management, and climate-scenario strata alongside the overall pooled benchmark (19 rows; N = 4,320 runs). Annual Fail % denotes the empirical mean 30-year annual shortfall frequency (&lt;2,500 kg ha⁻¹).", t4_hdr, t4_rows, t4_aln, False, t4_seps)),
        ("h3", "3.4 Climate-change signal validation, profile-to-map reconciliation, and probability reliability"),
        ("p", "Validating pairwise climate-change responses (ΔY = Y_future − Y_baseline for identical profile, cultivar, and management across n = 648 unseen hold-out pairs on the complete 4,320-run archive; Table 5) uncovers a clear structural divergence among the five machine-learning families. Every model achieves high directional correlation with APSIM's simulated climate impact (Pearson r = 0.903–0.933; sign agreement = 88.6%–93.2%, rising to 92.4%–96.4% for substantive shifts |ΔY_APSIM| ≥ 100 kg ha⁻¹), and the 5-model ensemble (Ens-5) achieves the strongest overall ΔY correlation and lowest error (r = 0.942, R² = 0.888, RMSE_ΔY = 331.1 kg ha⁻¹, 95.8% sign agreement for |ΔY| ≥ 100 kg ha⁻¹)."),
        ("p", "However, piecewise-constant tree ensembles attenuate APSIM's end-century warm-tail losses (APSIM mean ΔY = −267.4 kg ha⁻¹ across hold-out pairs: RF mean ΔY = −77.9 kg ha⁻¹ [slope = 0.672], ET −146.3 [0.605], HGB −157.6 [0.733]), whereas smooth continuous architectures retain far more climate-delta amplitude—led by RBF-kernel SVR (mean ΔY = −254.4 kg ha⁻¹ [95% of APSIM amplitude], highest OLS slope = 0.804, lowest single-model RMSE_ΔY = 345.2 kg ha⁻¹, and highest substantive sign agreement of 96.4%) followed by MLP (−203.4 kg ha⁻¹, slope = 0.735; Table 5; Fig. 6a). Table 6 executes a formal 7-step profile-to-map gap decomposition across all six reference strata (SSP5-8.5 adapted management): (1) APSIM Ens-6 profile mean → (3) LOPO surrogate at the 20 profiles → (4) surrogate on raster-rebuilt predictors at the 20 profiles → (5) unweighted raster inside AOA → (6) SPAM-weighted raster inside AOA, benchmarked beside (2) full 30-year 6-GCM APSIM and (7) SPAM nearest-profile weighted APSIM. Large sign or magnitude divergences appear in three strata: Midland maize (+3.3% APSIM Ens-6 and −10.5% 6-GCM vs. −7.6% mapped; −10.9 pp gap vs. Ens-6), Highland maize (−5.9% Ens-6 and −17.6% 6-GCM vs. 0.0% mapped; +6.0 pp gap), and Highland sorghum (+6.4% Ens-6 and −2.3% 6-GCM vs. −3.3% mapped; −9.6 pp gap). Crucially, the decomposition refutes SPAM cropland weighting as the primary cause of these three divergences—SPAM weighting (step 6 minus step 5) adds only +1.4 pp in Midland maize, +0.5 pp in Highland maize, and −0.2 pp in Highland sorghum, and SPAM-weighted APSIM profiles (step 7) stay close to unweighted APSIM in the Highlands (−5.8% maize, +6.1% sorghum). Instead, each gap has a distinct, measurable source: Midland maize is driven by spatial support between the 20 profiles and all AOA pixels (−8.2 pp, step 5 − 4) plus model attenuation (−4.7 pp, step 3 − 1); Highland maize is driven by predictor reconstruction error (+3.1 pp, step 4 − 3) plus spatial support (+1.8 pp); and Highland sorghum is driven by model attenuation (−5.9 pp, step 3 − 1) plus predictor reconstruction (−2.8 pp, step 4 − 3). In the Lowland, spatial support (−6.9 pp maize, −5.7 pp sorghum) dominates because the AOA mask excludes the 5 wetting-responsive <500 m rift-floor pixels, bringing mapped AOA shifts (−19.4% maize, −12.5% sorghum) into alignment with SPAM-weighted APSIM (−21.9% and −18.7%) and full 30-year 6-GCM APSIM (−24.6% and −21.9%). Because mapped zonal percentages cannot be reconciled with APSIM across all strata, mapped percentage changes are NOT reported as primary climate-change results; the continuous maps present yield levels and conditional shortfall probability only, with Table 6's profile-level APSIM rows serving as the authoritative reference for yield change."),
        ("p", "Regarding hold-out site-draw bias (detailed in Supplementary Table S8; Fig. 6b), the 12 held-out sites average 431 kg ha⁻¹ lower simulated yield than the 48 training sites (48-profile OOF bias = −23 kg ha⁻¹ vs. 12-profile pure-APSIM hold-out bias = −150 kg ha⁻¹, reduced from −268 kg ha⁻¹ after proxy pruning), whereas full 60-profile LOPO-CV eliminates site-draw bias (+5 to +7 kg ha⁻¹). Reliability auditing (Fig. 6c) confirms that predicting the 30-year empirical annual shortfall probability directly across all 129,600 site-years eliminates binary calibration breakdown without post-hoc tuning (LOPO ECE = 0.008; observed 0.178 vs. predicted 0.177; observed-to-predicted ratios 0.93×–1.03× across every bin)."),
        ("tbl", ("<b>Table 5.</b> Five-family hold-out climate-change signal validation (ΔY = Y_future − Y_baseline for identical profile, cultivar, and management; n = 648 unseen pairs across 12 hold-out profiles on the canonical 4,320-run archive). Mean ΔY and RMSE_ΔY are in kg ha⁻¹.", t5_hdr, t5_rows, t5_aln, False, [5])),
        ("fig", ("Fig2_P2_ChangeSignal_and_Calibration_Diagnostics_300dpi.png", "<b>Fig. 6.</b> Climate-change signal attenuation, source of hold-out bias, and probability calibration: (a) hold-out climate-change deltas (ΔY = Y_future − Y_baseline, n = 648 unseen pairs) comparing HGB (slope = 0.733) and RBF-kernel SVR (slope = 0.804, preserving 95% of mean amplitude; Ens-5 r = 0.942); (b) decomposition of archived auxiliary-feature hold-out bias (−326 kg ha⁻¹) into raw profile site-draw shift (−431 kg ha⁻¹) versus near-zero 48-profile OOF error (−23 kg ha⁻¹); and (c) reliability curves with predicted-probability bin-count distribution showing collapse of calibration error from ECE = 0.076–0.086 to 0.008 via direct 30-year annual shortfall frequency modeling (shaded 0.10–0.20 marks the prior binary miscalibration interval).", "100%")),
        ("tbl", ("<b>Table 6.</b> Sequential seven-step profile-to-map gap decomposition (a step-by-step accounting of forcing, surrogate attenuation, predictor reconstruction, spatial support, and weighting differences—not seven independent validations) across all six reference strata under SSP5-8.5 adapted management (canonical 350-ppm archive spec: Dekalb_XL82 maize [30 N] and early sorghum [0 N]): (1) APSIM Ens-6 (20 prof), (2) 350-ppm APSIM 6-GCM archive counterpart mean [min, max] matching canonical CO₂ and sorghum 0 N spec (Tema, in review), (3) LOPO surrogate (20 prof), (4) surrogate on raster-rebuilt predictors at the 20 profiles, (5) unweighted raster inside AOA, (6) SPAM-weighted raster inside AOA, and (7) SPAM nearest-profile weighted APSIM. Matched-30N transient-CO₂ primary 6-GCM benchmarks appear in Section 3.5 and Table 7; pooled three-cultivar summaries appear in Supplementary Table S3.", t6_hdr, t6_rows, t6_aln, False, [3])),
        ("h3", "3.5 Retraining on primary 6-GCM transient-CO₂ matched-30N archive and unseen-GCM (LOGO-CV) transfer"),
        ("p", "To evaluate five-family emulation on the companion primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ benchmark (1,440 Hist 369 + 2,880 SSP2-4.5 575 / SSP5-8.5 936 runs; Maize 30 N and Sorghum 30 N; Fixed and Adapted), all five families and Ens-5 were retrained on 24 pure-APSIM predictors (2 design factors + 16 base climate/soil inputs + 6 physical features transferred from the 1,080 single-GCM .met files and soil audit: CO₂_ppm, WetDay_Freq_pct, Max5Day_Rain_mm, DryDays_yr, PAWC_mm, and Active_SON_2m_kgha; Table 7; Fig. 7). Under 5-block geographic spatial-block CV, HGB (R² = 0.737, RMSE = 493.8 kg ha⁻¹, KGE = 0.808; 5-partition mean 0.705 ± 0.077) and Ens-5 (R² = 0.734, RMSE = 496.9 kg ha⁻¹, mapped-class ROC-AUC = 0.963, F1 = 0.704; 5-partition mean 0.689 ± 0.088) lead, followed by RF (0.714), ET (0.693), SVR (0.632; 5-partition mean 0.653 ± 0.013), and MLP (0.540). Under 60-profile LOPO-CV, HGB (R² = 0.889, RMSE = 320.3 kg ha⁻¹, ECE = 0.007) and Ens-5 (R² = 0.884, mapped-class ROC = 0.977, F1 = 0.781) lead. Holding out one entire CMIP6 GCM at a time at the 60 represented profiles (6-fold LOGO-CV; n = 720 runs per GCM; Fig. 7b; Supplementary Table S9) yields raw yield R² = 0.934–0.950 (Ens-5 = 0.948 [0.913–0.963 across all six GCMs]; SVR = 0.950 on Table 7's hyperparameter check). Because raw LOGO-CV retains all 60 profiles in training—so between-profile variance is known—we explicitly de-meaned predictions within each (Profile × Crop × Management) cell to isolate pure climate-transfer skill (Supplementary Table S12): Ens-5 retains within-profile climate-response R² = 0.638 (HGB 0.624, SVR 0.619), pure inter-GCM spread R² = 0.420 (HGB 0.398, SVR 0.390), and full 2,880-pair LOGO ΔY skill of r = 0.886, R² = 0.778, RMSE = 263.5 kg ha⁻¹ (SVR slope = 0.789; HGB 0.768; Ens-5 0.722; mapped-class LOGO ROC = 0.983, F1 = 0.800). On the 576 unseen hold-out 6-GCM ΔY pairs (Supplementary Table S10), Ens-5 achieves r = 0.883 (94.1% sign agreement, mean ΔY = −274.0 vs. −299.7 kg ha⁻¹). Out-of-profile LOPO and LOGO Ens-5 surrogates preserve the sign and regional ranking of primary companion benchmarks with 2–10 pp attenuation on steep spatial contrasts (Fig. 7a; Supplementary Table S10): fixed maize basin loss under SSP2-4.5 (−8.5% APSIM vs. −7.7% LOPO / −8.2% LOGO) and SSP5-8.5 (−13.6% vs. −13.3% / −14.1%), Midland sowing gain (+17.6% [+715 kg ha⁻¹] vs. +13.4% [+549] LOPO / +14.8% [+605] LOGO), Lowland 30 N sorghum (−11.5% vs. −11.4% / −12.0%), and the 2,400 m Highland sorghum split (≤2,400 m: +0.2% vs. −0.8% / −0.1%; >2,400 m: +29.8% vs. +19.8% / +27.4%)."),
        ("fig", ("Fig5_Q1_APSIM_vs_Surrogate_Reconciliation_300dpi.png", "<b>Fig. 7.</b> Direct transfer and reconciliation of the companion primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ benchmark (24 pure-APSIM predictors): (a) horizontal dumbbell comparison of SSP5-8.5 vs. Hist 369 yield shifts between APSIM Primary 6-GCM, out-of-profile LOPO Ens-5, and unseen-GCM LOGO Ens-5 across fixed/adapted maize, Lowland sorghum, and the exploratory 2,400 m Highland sorghum boundary; (b) per-GCM leave-one-GCM-out (LOGO-CV; unseen-GCM transfer at represented profiles) yield R² and Ens-5 ROC-AUC across all six held-out CMIP6 models; and (c) physical feature-transfer ablation contrasting the base 18 pure-APSIM predictors against the 24-predictor transferred set (+CO₂, wet-day frequency, max 5-day rain, dry days, PAWC, active soil organic N).", "100%")),
        ("tbl", ("<b>Table 7.</b> Five-family ML surrogate benchmark retrained directly on the companion primary 4,320-run individual-GCM transient-CO₂ (369 → 575/936 ppm) matched-30 kg N ha⁻¹ archive (24 pure-APSIM predictors including six transferred physical features) across 5-block contiguous spatial-block CV (geographic extrapolation), 60-profile LOPO-CV (within-basin site transfer), and 6-fold Leave-One-GCM-Out CV (LOGO-CV; unseen-GCM transfer at represented profiles). Per-GCM LOGO breakdowns, 576-pair ΔY checks, and feature-transfer ablations appear in Supplementary Tables S9–S11.", t7_hdr, t7_rows, t7_aln, False, [6, 12])),
        ("h3", "3.6 Explainable AI attribution, 2D interaction surfaces, partial dependence, and direct APSIM verification"),
        ("p", "Evaluating 10-fold profile-grouped out-of-fold permutation importance separately within each species from the single pure-APSIM HGB model clarifies distinct ecological controls without dual-explainer ambiguity (Table 8; Fig. 8a), recognizing that permutation importance shares credit among correlated predictors and does not establish independent physiological causation. Within maize (n = 2,160 runs), categorical cultivar identity produces by far the largest RMSE penalty when permuted (ΔRMSE = 962 ± 157 kg ha⁻¹), driven by the structural yield gap between hybrids (Dekalb_XL82, GH_5009) and local open-pollinated malawi_local, followed by a secondary tier of soil, radiation, and management variables whose exact ordering carries wide fold-to-fold dispersion: root-zone bulk density (243 ± 291 kg ha⁻¹; wide fold SD indicating strong site-dependent sensitivity rather than a fixed rank), growing-season solar radiation (179 ± 134 kg ha⁻¹), site elevation (89 ± 133 kg ha⁻¹), sowing-date management rule (85 ± 29 kg ha⁻¹), and March–May onset rainfall (63 ± 50 kg ha⁻¹). Within sorghum (n = 2,160 runs), thermal and early-season moisture variables rival cultivar choice: growing-season minimum temperature ranks first (238 ± 195 kg ha⁻¹), followed by cultivar identity (159 ± 41 kg ha⁻¹), March–May onset rainfall (151 ± 66 kg ha⁻¹), growing-season solar radiation (118 ± 78 kg ha⁻¹), management rule (73 ± 23 kg ha⁻¹), site elevation (56 ± 73 kg ha⁻¹), annual rainfall (43 ± 61 kg ha⁻¹), and root-zone organic carbon (38 ± 21 kg ha⁻¹)."),
        ("p", "Global signed marginal feature attribution based on background-quantile replacement across all 60 profiles (Fig. 9a) complements permutation importance by exposing statistical magnitude and directional sign on simulated annual shortfall probability: elevated growing-season minimum temperature (mean |Δp| = 0.069) is associated with the largest positive risk excursions (+0.20 to +0.58 in warm lowland runs), followed by cultivar identity (0.060), low growing-season solar radiation (0.053), March–May onset rainfall extremes (0.048), and fixed sowing management (0.027). Two-dimensional interaction surfaces (Fig. 9b–c) identify candidate compound-stress risk transitions within the sampled simulation domain where simulated annual shortfall probability crosses τ = 0.30: on the 2D interaction surface for early sorghum, model-associated risk escalates steeply once growing-season Tmin exceeds ~22.5 °C across nearly all onset rainfall regimes—and also under very cool, wet upland onsets (>800 mm; Fig. 9b)—whereas for hybrid maize (Dekalb_XL82), the τ = 0.30 contour is crossed only where high night-time temperatures (>24.5 °C) coincide with reduced radiation (<16.8 MJ m⁻² d⁻¹; Fig. 9c). Local marginal perturbation attributions at three genuinely unseen hold-out profiles trained exclusively on the 48 CV sites (Fig. 9d) transparently explain site-specific risk classification: arid rift-floor P103 (384 m; predicted shortfall p̂ = 0.75) receives large positive attributions from low elevation (+0.36), reduced effective radiation (+0.30), and extreme night-time heat (+0.21), whereas unseen Midland P125 (p̂ = 0.00) and Highland P150 (p̂ = 0.04) remain buffered by favorable radiation and moderate Tmin." + s3_sent),
        ("p", "One-dimensional partial-dependence curves across six primary environmental gradients corroborate these model-associated transitions, noting that marginal curves average across correlated environmental covariates and do not independently establish universal biological limits (Fig. 10). On the 1D marginal curve (which integrates over all moisture and radiation regimes rather than isolating the 2D interaction contour above), simulated shortfall probability rises broadly across ~19–22 °C in sorghum (ahead of the sharp ~22.5 °C crossing on the 2D surface in Fig. 9b) and ~22–24.5 °C in maize as accelerated thermal-time accumulation compresses simulated grain-filling duration (Fig. 10b). Conversely, low growing-season solar radiation (<16.8 MJ m⁻² d⁻¹ under persistent highland cloud cover) elevates simulated maize shortfall probability above 0.30 before stabilizing near 0.12 above 17.5 MJ m⁻² d⁻¹ (Fig. 10c). March–May onset rainfall exhibits contrasting dual tails (Fig. 10a), while marginal curves for vapour-pressure deficit, annual rainfall, and soil bulk density remain flatter on average (Fig. 10d–f), indicating site-specific interaction effects."),
        ("p", "Testing the sowing adaptation mechanism directly on raw APSIM NextGen outputs across all 60 profiles (Fig. 8b, plotting the pooled maize + sorghum profile means) verifies the agronomic effect of pure rainfall-triggered sowing under identical within-crop nitrogen regimes. Under 1985–2014 baseline weather, adapted versus fixed (DOY 135) sowing shifts maize yield by −8 kg ha⁻¹ overall (+75 kg ha⁻¹ in Lowland and +69 kg ha⁻¹ in Midland, offset by −169 kg ha⁻¹ in cool Highland sites) and lifts sorghum by +158 kg ha⁻¹ across all zones (pooled mean +75 kg ha⁻¹), scaling positively with March–May onset rainfall (pooled r = +0.28; maize r = +0.24, sorghum r = +0.25). Under end-century SSP5-8.5 ensemble forcing, the APSIM adapted-sowing yield advantage expands to +382 kg ha⁻¹ in maize (+788 kg ha⁻¹ in Midland, +181 in Lowland, +177 in Highland; baseline-adjusted climate-specific Midland increment +719 kg ha⁻¹) and +412 kg ha⁻¹ in sorghum (+342 to +484 kg ha⁻¹ across zones; pooled mean +397 kg ha⁻¹), while the cross-site slope against onset rainfall turns mildly negative (pooled r = −0.22; maize r = −0.32, sorghum r = 0.00; Fig. 8b) because wetter end-century climates shift the largest sowing gains toward intermediate- and drier-onset sites. This verifies directly within APSIM that earlier establishment buffers warm-season shortening (noting that single-GCM forcing moderates upper-Lowland sowing gains due to earlier flowering-window heat exposure; Tema, in review)."),
        ("tbl", ("<b>Table 8.</b> Top ten pure-APSIM predictors ranked by 10-fold profile-grouped out-of-fold permutation importance (mean ΔRMSE ± fold SD, kg ha⁻¹) computed separately within maize (n = 2,160) and within sorghum (n = 2,160) on the single pure-APSIM HGB model.", t8_hdr, t8_rows, t8_aln, False, None)),
        ("fig", ("Fig4_P2_Importance_and_APSIM_Mechanism_300dpi.png", "<b>Fig. 8.</b> (a) Within-crop 10-fold profile-grouped out-of-fold permutation importance (ΔRMSE, kg ha⁻¹) from the single pure-APSIM HGB surrogate. (b) Direct APSIM NextGen verification of the pooled maize + sorghum adapted-minus-fixed sowing yield advantage against March–May onset rainfall across all 60 profiles under baseline (r = +0.28) and SSP5-8.5 end-century (r = −0.22) climates.", "96%")),
        ("fig", ("Fig_Q1_ExplainableAI_MarginalSHAP_and_2DInteractions_300dpi.png", "<b>Fig. 9.</b> Systematic 60-profile Explainable AI (XAI) diagnostics from the single pure-APSIM HGB model: (a) global signed marginal feature attribution (background-quantile replacement, distinct from coalitional Shapley values) on simulated annual shortfall probability across all 60 profiles (N = 1,440 balanced runs, colored low-to-high predictor value); (b) 2D thermal × onset-rainfall interaction surface for early sorghum with τ = 0.30 contour and SSP5-8.5 profiles; (c) 2D thermal × solar-radiation interaction surface for Dekalb_XL82 maize; and (d) local marginal perturbation attributions at three unseen hold-out sites (P103, P125, P150) using the 48-profile hold-out model.", "98%")),
        ("fig", ("Fig7_Q1_Nonlinear_PartialDependence_6Vars_300dpi.png", "<b>Fig. 10.</b> Six-variable nonlinear partial-dependence curves of predicted annual yield-shortfall probability (&lt;2,500 kg ha⁻¹) for maize (solid navy) and sorghum (dashed terracotta) across 35 environmental quantiles on the pure-APSIM HGB model: (a) March–May onset rainfall, (b) growing-season Tmin, (c) solar radiation, (d) vapour-pressure deficit, (e) annual rainfall, and (f) root-zone bulk density. Shaded envelopes denote the 25th–75th percentile spread; horizontal dotted lines mark τ = 0.30.", "100%")),
        ("h3", "3.7 Lowland sub-strata harmonization with companion paper and Meyer–Pebesma AOA"),
        ("p", "Harmonizing the Lowland disaggregation strictly with Tema (in review)—splitting the 20 Lowland profiles into 5 arid rift-floor profiles (P100–P104; including four <450 m sites P100, P101, P103, P104 plus southern flank P102 at 1,171 m, while P106 at 459 m sits inside the 15 upper-Lowland profiles P105–P119)—resolves the apparent rift-floor contradiction between archives. On the primary 6-GCM transient-CO₂ matched-30 N archive (adapted sowing, SSP5-8.5), BOTH Lowland sub-strata decline: the 5 rift-floor profiles lose −20.4% in maize (2,915 → 2,319 kg ha⁻¹, shortfall prob 40.4% → 54.6%) and −7.0% in sorghum (2,520 → 2,345 kg ha⁻¹, 34.0% → 59.1%), while the 15 upper-Lowland profiles lose −20.9% in maize (4,893 → 3,870 kg ha⁻¹, 3.8% → 19.9%) and −12.5% in sorghum (3,633 → 3,178 kg ha⁻¹, 2.7% → 15.5%). By contrast, the legacy ensemble-mean archive produces artefactual rift-floor wetting gains (+149.0% maize, +140.1% sorghum across P100–P104 from near-zero baselines 945–1,067 kg ha⁻¹ due to wet-day inflation) while upper-Lowland profiles still decline (−20.0% maize, −22.3% sorghum; Fig. 11a; Supplementary Table S4)."),
        ("p", "Computing the 16-variable importance-weighted Dissimilarity Index (Eq. 6) across all basin pixels yields a Meyer–Pebesma AOA threshold of DI = 2.22, placing 86.9% of total basin area inside the AOA (Fig. 11b). Predictor-space coverage is nearly complete across the core agricultural belts—99.9% of Midland (mean DI = 1.19) and 100.0% of Highland (mean DI = 1.15)—capturing 98.9% of MapSPAM 2020 maize cropland (198,955 of 201,172 ha) and 93.9% of sorghum cropland (90,483 of 96,363 ha), while 82.1% of the sparsely sampled hyper-arid <500 m lower-Omo pastoral floor exceeds the AOA limit (mean DI = 4.31; 35.6% of all Lowland pixels). Across the 60 simulated profiles, leave-one-out DI spans 0.16–1.54 (peaking at hyper-arid P100 where Local Data Point Density drops to sparse support; Fig. 11c–d); inside the AOA (DI ≤ 2.22), site error shows no steep monotonic rise with DI, while DI > 2.22 cleanly flags genuine extrapolation beyond the 60-site convex hull. Point-to-raster covariate-shift audits (Supplementary Table S6) verify high soil/elevation reconstruction fidelity (elevation r = 0.999, pH 0.980, BD 0.967, sand 0.911, OC 0.902, clay 0.856) alongside expected marginal KS shifts from equal-zone profile stratification (Sand D = 0.549, Clay D = 0.422, p < 0.001)."),
        ("fig", ("Fig3_P2_Lowland_Bimodality_and_AOA_Map_300dpi.png", "<b>Fig. 11.</b> Lowland sub-zone divergence and Meyer–Pebesma Area-of-Applicability (AOA) diagnostics: (a) canonical ensemble-mean early sorghum trajectories across all 20 Lowland profiles illustrating the artefactual rift-floor wetting gains on the four &lt;450 m sites (P100, P101, P103, P104, shaded green; P102 at 1,171 m sits in the upper list) contrasted with upper-Lowland declines (note: under primary 6-GCM forcing, both P100–P104 rift-floor and P105–P119 upper-Lowland profiles decline); (b) basin-wide Dissimilarity Index (DI; Crameri lajolla) with diagonal hatching marking outside-AOA extrapolation (DI &gt; 2.22; 13.1% of basin); (c) training-domain Local Data Point Density (LPD) by elevation; and (d) kernel-smoothed DI vs. site LOPO-RMSE profile with 95% bootstrap band highlighting P100 (DI = 1.54), P103, and the shaded outside-AOA domain (DI &gt; 2.22).", "96%")),
        ("h3", "3.8 Primary 6-GCM matched-30N full-basin risk zoning, relative yield-loss exposure, and model-choice audit"),
        ("p", "Rebuilding the headline full-basin risk maps directly on the primary 4,320-run individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive using our five-family ensemble (Ens-5) across all six CMIP6 GCMs (LOO point-to-raster climate audit across all 60 profiles × 6 GCMs [n = 360]: r = 0.903–0.998, bias ≈ 0.0 across all 13 climate predictors; PAWC r = 0.822, Active SON r = 0.830; Supplementary Table S12) transforms the basin risk picture relative to the legacy ensemble-mean / 0 N sorghum archive (Fig. 12, Fig. 13, Table 9). Under SSP5-8.5 (936 ppm CO₂) with both crops at matched 30 kg N ha⁻¹ and adapted sowing, MapSPAM 2020-weighted yield levels inside the AOA harmonize in sign and elevation gradient with Tema (in review): Maize (30 N, 198,955 ha) declines −10.0% basin-wide (4,850 → 4,362 [6-GCM: 3,937–4,807] kg ha⁻¹; Lowland −22.9%, Midland −12.4%, Highland −6.1%), while Sorghum (30 N, 90,483 ha) declines −3.0% basin-wide (3,832 → 3,715 [3,442–3,991] kg ha⁻¹; Lowland −13.3%, Midland −6.8%, Highland +1.4% gain)."),
        ("p", "Crucially, removing ensemble-mean variability damping and cross-crop nitrogen confounding completely reverses the mapped crop exposure ranking (Table 9; Fig. 12c,f; Fig. 13a). Inside the AOA under SSP5-8.5 at τ = 0.30, Maize (30 N) annual shortfall probability rises from 3.6% to 9.9% [6-GCM: 4.3–16.5%], flagging 17,316 ha [6-GCM range: 475–39,840 ha] (8.7% of AOA maize cropland: 4,617 ha [40.9%] in Lowland, 9,207 ha [9.5%] in Midland, and 3,493 ha [3.8%] in Highland; 2,509 ha [1.3%] at τ = 0.44)—a 206-fold increase over the legacy ensemble-mean HGB map (84 ha, 0.04%). Conversely, matched-30 N Sorghum annual shortfall probability stays much lower (1.6% → 4.2% [1.7–7.3%]), flagging only 1,221 ha [55–3,344 ha] (1.4% of AOA sorghum cropland: 477 ha [25.5%] Lowland, 579 ha [1.3%] Midland, 165 ha [0.4%] Highland; 177 ha [0.2%] at τ = 0.44)—a 9-fold reduction from the legacy unfertilised 0 N sorghum map (10,647 ha, 11.8%). Under moderate SSP2-4.5 (575 ppm), Ens-5 flags 3,034 ha [92–10,749] (1.5%) of 30 N maize versus 288 ha [19–885] (0.3%) of 30 N sorghum. Thus, at matched fertility under realistic per-GCM interannual variability, maize holds 14× greater risk-flagged cropland exposure than sorghum."),
        ("p", "Threshold-independent relative yield-loss exposure—which is immune to absolute cultivar yield bias—confirms the exact same maize-dominant vulnerability gradient (Table 9; Fig. 13b). Under SSP5-8.5 across the six GCMs, 60,185 ha (30.2%) of AOA maize cropland experiences ≥15% yield loss below Hist 369 baseline (70.8% Lowland, 37.2% Midland, 17.9% Highland) and 26,164 ha (13.2%) loses ≥25%, whereas only 7,110 ha (7.9%) of AOA sorghum cropland loses ≥15% (41.7% Lowland, 10.8% Midland, 3.2% Highland) and 323 ha (0.4%) loses ≥25% (SSP2-4.5 ≥15% loss: 24,585 ha [12.3%] maize vs. 1,100 ha [1.2%] sorghum)."),
        ("p", "Auditing model-family choice directly on the full-basin primary 6-GCM grid (HGB vs. SVR vs. Ens-5; Supplementary Table S12) shows that forcing and nitrogen specification dwarf surrogate architecture choice: across the six GCMs under SSP5-8.5 (τ = 0.30), basin Maize (30 N) flagged area spans 15,962 ha [896–35,153] (8.0%) for HGB, 17,316 ha [475–39,840] (8.7%) for Ens-5, and 20,562 ha [1,185–45,670] (10.3%) for ΔY-preserving SVR (~29% higher than HGB, reflecting SVR's lower warm-tail attenuation), while Sorghum (30 N) stays virtually invariant across architectures (HGB 1,216 ha [1.3%], Ens-5 1,221 ha [1.4%], SVR 1,189 ha [1.3%]). For cultivar-diversity sensitivity, Tables 10–11 retain the secondary canonical six-cultivar ensemble-mean benchmark—explicitly labelled as lower-bound ensemble-mean exposure (0–9,121 ha maize across 2,000–3,000 kg ha⁻¹, 0.0% Dekalb_XL82 and 1.0% GH_5009 vs. 27.6% local malawi_local; 1,496–47,057 ha unfertilised 0 N sorghum)—alongside the profile-level 30-year single-GCM vs. ensemble-mean variability audit (Supplementary Table S6, showing daily averaging lowers empirical annual shortfall frequency by −8.6 pp in maize and −10.3 pp in unfertilised sorghum and induces a +0.067 shortfall bias when ensemble-trained surrogates are applied directly to single-GCM forcing)."),
        ("fig", ("Fig5_P2_Spatial_Yield_and_ShortfallRisk_Maps_300dpi.png", "<b>Fig. 12.</b> Primary full-basin 500 m SSP5-8.5 (936 ppm CO₂) surrogate projections (harmonized with the 250 m SoilGrids/SRTM domain) generated directly on the individual-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive via Ens-5 across all six CMIP6 GCMs (adapted sowing; extrapolated from 60 stratified APSIM profiles) for Maize (Dekalb_XL82, 30 N; a–c) and Sorghum (early, 30 N; d–f): (a, d) 6-GCM mean dry-grain yield (Crameri batlow); (b, e) 6-GCM mean 30-year annual shortfall probability (Crameri lajolla; solid navy contour marks τ = 0.30); and (c, f) three-class Risk–AOA decision zones distinguishing inside-AOA low risk (&lt;0.30), actionable high risk (≥0.30), and outside-AOA extrapolation (diagonal hatching, DI &gt; 2.22). Secondary canonical six-cultivar maps appear in Supplementary Figs. S1–S2 and local XAI driver maps in Fig. S3.", "98%")),
        ("tbl", ("<b>Table 9.</b> Primary 6-GCM transient-CO₂ matched-30 kg N ha⁻¹ MapSPAM 2020 V2R0 cropland-weighted yield levels, annual shortfall probability (&lt;2,500 kg ha⁻¹), risk-flagged area at τ = 0.30 (6-GCM mean and [min–max] range), and bias-immune relative yield-loss exposure (≥15% and ≥25% loss below Hist 369) inside the 60-profile Area of Applicability under SSP5-8.5 adapted sowing (Ens-5 primary mapper; HGB and SVR map audits and SSP2-4.5 results appear in Supplementary Table S12).", t9_hdr, t9_rows, t9_aln, False, [4])),
        ("tbl", ("<b>Table 10.</b> Secondary cultivar-diversity sensitivity (canonical ensemble-mean archive, constant 350 ppm, maize 30 N vs. unfertilised sorghum 0 N; lower-bound ensemble-mean exposure) of MapSPAM 2020 V2R0 cropland-weighted yield levels (kg ha⁻¹) and risk zoning across all six cultivars inside the 60-profile AOA.", t10_hdr, t10_rows, t10_aln, False, [3])),
        ("tbl", ("<b>Table 11.</b> Secondary threshold- and cutoff-sensitivity matrix on the canonical ensemble-mean archive (lower-bound 30 N maize vs. unfertilised 0 N sorghum exposure inside the 60-profile AOA) across yield thresholds (2,000, 2,500, and 3,000 kg ha⁻¹) and cutoffs τ = 0.20, 0.30†, 0.40, and 0.44* (nested-CV). Total AOA cropland: Maize = 198,955 ha (Lowland 11,294; Midland 96,619; Highland 91,043; ±1 ha rounding; 84 ha = 0.04%, shown as 0.0% at one decimal place); Sorghum = 90,483 ha (Lowland 1,872; Midland 45,346; Highland 43,265); primary 6-GCM matched-30 N exposure appears in Table 9 above.", t11_hdr, t11_rows, t11_aln, False, t11_seps)),
        ("fig", ("Fig6_P2_MapSPAM_Cropland_Summary_300dpi.png", "<b>Fig. 13.</b> Primary 6-GCM transient-CO₂ matched-30 kg N ha⁻¹ MapSPAM 2020 cropland exposure inside the 60-profile AOA under SSP5-8.5 adapted sowing (Ens-5 across all six CMIP6 GCMs): (a) risk-flagged cropland hectares at τ = 0.30 (6-GCM mean bars with [min, max] inter-GCM error bars and percentage shares), contrasted in the inset with the reversed canonical ensemble-mean / 0 N sorghum contrast (0.08k vs. 10.6k ha); and (b) bias-immune relative yield-loss exposure showing AOA cropland share experiencing ≥15% and ≥25% yield loss below Hist 369 baseline.", "96%")),
    ]),
    ("4 Discussion", [
        ("h3", "4.1 Comparative strengths of ML families across archives, partitions, and climate transfer"),
        ("p", "Benchmarking five distinct model families across repeated 5-block partitions and equal-effort nested tuning shows that no single algorithm dominates every task or archive. On the canonical six-cultivar archive, smooth margin-regularized SVR exhibits the tightest multi-partition spatial-block stability (R² = 0.652 ± 0.019 across five blockings) and retains 95% of APSIM's mean warm-tail ΔY amplitude (OLS slope = 0.804), whereas piecewise-constant trees attenuate extreme warm-tail losses (RF mean ΔY = −78 kg ha⁻¹ vs. −267 kg ha⁻¹). On the primary 6-GCM transient-CO₂ matched-30 N archive, tree-based HGB (5-partition mean R² = 0.705 ± 0.077) and Ens-5 (0.689 ± 0.088) overtake SVR (0.653 ± 0.013), and equal-effort nested tuning shifts 5-block R² by ≤0.008 across all five families. Same-archive physical feature-transfer ablation (Fig. 7c; Supplementary Table S11) clarifies why: HGB improves monotonically when the six companion physical predictors are added (Primary 18 → 24 vars: 5-block R² 0.721 → 0.737; Canonical 20 → 22 vars [+PAWC/+ActiveSON]: 0.644 → 0.653), whereas isotropic RBF SVR gains on LOPO (0.785 → 0.828) and LOGO (0.935 → 0.950) but loses 5-block skill on both archives (Primary 18 → 24: 0.698 → 0.632; Canonical 20 → 22: 0.698 → 0.645). De-meaned LOGO-CV confirms that raw LOGO R² (0.934–0.950) reflects known between-profile structure; after removing all profile means, Ens-5 still captures within-profile climate-response R² = 0.638 (inter-GCM spread R² = 0.420; 2,880-pair ΔY r = 0.886, R² = 0.778), supporting multi-architecture ensembles such as Ens-5 (aligned with CROMES; Folberth et al., 2025) over single-model emulators."),
        ("h3", "4.2 Unconfounded proxy overfitting, spatial leakage, and validation standards"),
        ("p", "Our unconfounded same-model-class 4 × 4 ablation (holding HGB strictly fixed in Table 3 and Fig. 5a, replicated with RF alone in Supplementary Table S12) resolves any model-class confound and reinforces core spatial-ML warnings (Roberts et al., 2017; Meyer et al., 2019; Schratz et al., 2019; Karasiak et al., 2022). Splitting factorial simulations randomly across folds inflates yield R² to 0.95–0.98 across every architecture while hiding threefold larger sub-basin extrapolation errors. Adding 49–54 non-APSIM satellite, land-cover, terrain, and auxiliary covariates to the exact same HGB estimator leaves leaky random CV untouched (0.972 vs. 0.971) but degrades 5-block R² (0.644 → 0.623), LOPO-CV R² (0.910 → 0.889), and 12-site hold-out R² (0.914 → 0.840, doubling bias from −150 to −297 kg ha⁻¹), with identical out-of-profile degradation in RF. Reporting within-stratum spatial R², multi-partition block CV, and direct validation of the mapped risk class I(p_shortfall ≥ 0.30) provides a transparent validation standard."),
        ("h3", "4.3 Annual shortfall-frequency modeling, relative loss thresholds, and forcing reversal"),
        ("p", "Predicting the continuous 30-year empirical annual shortfall fraction [0, 1] directly via squared-loss regression naturally yields tighter surrogate calibration against APSIM frequencies (LOPO ECE = 0.007–0.008) than dichotomizing 30-year mean yield into {0, 1}, though this reflects target formulation rather than independent farm-level reliability. More importantly, our Section 3.8 full-basin rebuild demonstrates that forcing and nitrogen architecture dominate mapped risk: replacing the variability-damped canonical ensemble-mean / 0 N sorghum archive (84 ha maize vs. 10,647 ha sorghum) with full-basin Primary 6-GCM transient-CO₂ matched-30 N Ens-5 projections across all six CMIP6 GCMs increases flagged 30 N maize exposure 206-fold to 17,316 ha [475–39,840] (8.7%) while reducing matched-30 N sorghum 9-fold to 1,221 ha [55–3,344] (1.4%). Expressing exposure via bias-immune relative yield loss (≥15% and ≥25% below Hist 369) removes dependence on the 2,500 kg ha⁻¹ absolute threshold and confirms the exact same maize-dominant gradient (30.2% vs. 7.9% losing ≥15%). Model-family choice on the same 6-GCM grid shifts basin maize area by only ±15%–29% (HGB 15,962 vs. Ens-5 17,316 vs. SVR 20,562 ha), proving that forcing and nitrogen fidelity matter far more than tree-vs.-kernel choice."),
        ("h3", "4.4 Harmonized Lowland dynamics and Meyer–Pebesma Area-of-Applicability boundaries"),
        ("p", "Harmonizing the Lowland split strictly with Tema (in review)—5 rift-floor profiles (P100–P104) versus 15 upper-Lowland profiles (P105–P119)—removes any contradiction between companion papers: on primary 6-GCM forcing, BOTH sub-strata lose yield under SSP5-8.5 (−20.4% and −20.9% maize; −7.0% and −12.5% sorghum), whereas the large rift-floor wetting gains (+149% / +140%) exist only in the legacy wet-inflated ensemble-mean archive. Bounding full-basin maps with the 60-profile Meyer–Pebesma AOA (DI ≤ 2.22; 86.9% basin area, >93.9% MapSPAM cropland) masks 82.1% of the sparsely sampled hyper-arid <500 m rift floor where predictor extrapolation exceeds the training convex hull (max LOO DI = 1.54), while clearly disclosing that AOA membership indicates predictor-space similarity rather than independent 250 m field validation."),
        ("h3", "4.5 Candidate agronomic priorities under matched nitrogen and 6-GCM uncertainty"),
        ("p", "Coupling direct APSIM mechanism tests with Primary 6-GCM matched-30 N cropland exposure clarifies candidate research priorities across the Omo–Gibe Basin. At matched 30 kg N ha⁻¹ under SSP5-8.5 adapted sowing, maize carries ~14× greater absolute shortfall-flagged exposure (17,316 ha [8.7%], concentrated in Midland 9,207 ha, Lowland 4,617 ha [40.9%], and Highland 3,493 ha) and nearly 4× higher relative yield-loss share (30.2% vs. 7.9% losing ≥15%) than sorghum (1,221 ha [1.4%], Highland +1.4% gain). Even within Midland maize—where Tema (in review) shows rainfall-triggered sowing delivers a consistent +17.6% advantage across all six GCMs—37.2% of cropland still loses ≥15% under SSP5-8.5, while Lowland early sowing risks flowering-window heat exposure. Secondary canonical cultivar sensitivity (Table 10) further shows that maintaining low-potential local maize (malawi_local, 27.6% flagged even under variability-damped forcing) or unfertilised sorghum (0 N, 10,647 ha flagged) dramatically widens vulnerability, underscoring cultivar replacement, fertility management, and heat-tolerant breeding around the model-associated ~22–24.5 °C night-time risk transitions (Figs. 9–10, Supplementary Fig. S3) as candidate priorities for field trials."),
        ("h3", "4.6 Methodological limitations and future directions"),
        ("ul", [
            ("Inherited process-model limits and conditional risk framing: ", "The surrogates inherit the structural bounds of Tema (in review): uncalibrated APSIM library cultivars, near-constant Hargreaves radiation, 1 km SoilGrids profiles without bedrock truncation, exclusion of pests/weeds/waterlogging, and 20-year SOM equilibrium spin-up sensitivity (which deepens 6-GCM maize losses by 8.4–9.0 pp on the 9-profile spin-up benchmark in Tema, in review, and is not yet propagated into the unspun 60-profile training archive). Because simulated absolute yields exceed empirical HarvestStat/CSA averages by cultivar-dependent margins, both absolute (2,500 kg ha⁻¹) and bias-immune relative (≥15% / ≥25% loss) metrics should be interpreted jointly as conditional scenario exposure rather than operational forecasts."),
            ("60-profile support, climate-delta attenuation, and spatial-block error: ", "Full-basin 250 m/500 m maps extrapolate from 60 stratified soil–climate profiles (5-block spatial RMSE = 494–534 kg ha⁻¹ on primary 6-GCM; 680–777 kg ha⁻¹ on canonical) amid soil-texture KS shifts between profiles and basin pixels. Even with Ens-5 and SVR reducing warm-tail ΔY attenuation (LOGO ΔY slope 0.72–0.79; canonical hold-out SVR 0.804), profile-level APSIM ensembles remain the authoritative reference for exact zonal yield-change percentages (Table 6)."),
            ("Inter-GCM spread and rift-floor profile density: ", "Wide inter-GCM hectare ranges under SSP5-8.5 (Maize 475–39,840 ha; Sorghum 55–3,344 ha) show that climate-model structural uncertainty vastly exceeds ML architecture spread (15,962–20,562 ha). Densifying soil–climate profiles below 500 m (82.1% outside AOA) and propagating equilibrium SOM spin-up and locally calibrated Ethiopian cultivars across all 60 profiles remain priorities for operational risk mapping."),
        ]),
    ]),
    ("5 Conclusions", [
        ("p", "Auditing five ML families (HGB, RF, ET, SVR, MLP) and Ens-5 across paired 4,320-run Omo–Gibe Basin APSIM NextGen archives (Tema, in review) yields five core lessons for regional crop-model upscaling. First, repeated 5-partition spatial-block CV (median 70.5 km train–test spacing) and equal-effort nested tuning (|ΔR²| ≤ 0.008) show that architecture rankings depend on archive structure (canonical SVR R² = 0.652 ± 0.019; primary 6-GCM HGB 0.705 ± 0.077, Ens-5 0.689 ± 0.088), while random CV inflates R² to 0.95–0.98 and unconfounded same-model (HGB and RF) ablation proves that 49–54 non-APSIM remote-sensing/auxiliary proxies degrade unseen-site generalization (HGB hold-out R² 0.914 → 0.840). Second, removing between-profile variance in 6-fold LOGO-CV separates true climate-transfer skill (Ens-5 within-profile climate R² = 0.638, inter-GCM spread R² = 0.420, 2,880-pair ΔY r = 0.886, R² = 0.778) from raw R² (0.936 [Table 7: 0.948]), while direct validation against the mapped risk class I(p_shortfall ≥ 0.30) confirms strong spatial discrimination (Primary Ens-5 5-Block ROC = 0.963, F1 = 0.704; LOPO ROC = 0.977, F1 = 0.781). Third, rebuilding full-basin 500 m Ens-5 risk maps (harmonized with the 250 m reference domain) directly on the primary 6-GCM transient-CO₂ matched-30 kg N ha⁻¹ archive across all six CMIP6 GCMs inside the 60-profile AOA (86.9% basin; >93.9% MapSPAM cropland) reverses the canonical ensemble-mean / 0 N sorghum contrast (84 ha vs. 10,647 ha): under SSP5-8.5 (τ = 0.30), 30 N maize flags 17,316 ha [6-GCM: 475–39,840] (8.7%) versus 1,221 ha [55–3,344] (1.4%) for 30 N sorghum, confirmed independently by bias-immune relative yield loss (≥15% loss: 60,185 ha [30.2%] maize vs. 7,110 ha [7.9%] sorghum). Fourth, forcing and nitrogen specification (206× maize shift) and inter-GCM uncertainty dwarf ML family choice (HGB 15,962 vs. Ens-5 17,316 vs. SVR 20,562 ha). Fifth, harmonizing the Lowland split (5 rift-floor P100–P104 vs. 15 upper-Lowland P105–P119) confirms that both sub-strata lose yield under primary 6-GCM forcing, establishing conditional scenario exposure to guide candidate field-trial and adaptation priorities rather than operational yield forecasts."),
    ]),
    ("Data and code availability", [
        ("p", "The canonical 4,320-run six-cultivar archive, the companion primary 4,320-run individual-GCM transient-CO₂ matched-30N feature/target archive, five-family LOPO/Block-CV/LOGO-CV predictions, 17-metric benchmark and feature-transfer ablation tables, and standalone Python reproduction scripts are publicly archived at " + GITHUB + " alongside the 16,974-run companion study (Tema, in review; unpublished manuscript texts withheld during peer review), with a persistent Zenodo DOI to be minted upon publication."),
    ]),
    ("Author contributions (CRediT)", [
        ("p", "Wallelgn Melese Tema: Conceptualization, Methodology, Software, Validation, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft, Writing – review & editing. Eben Afrifa-Yamoah: Supervision, Statistical methodology, Validation and diagnostic design, Writing – review & editing."),
    ]),
    ("Funding, acknowledgements, AI disclosure, and competing interests", [
        ("p", "This work received no external commercial funding. The authors thank the African Union Commission and the Pan African University Institute of Water and Energy Sciences (PAUWES), Abou Bekr Belkaïd University of Tlemcen, for scholarship and institutional support, and Edith Cowan University for supervisory collaboration and constructive review comments. Artificial intelligence disclosure: Generative AI coding and editorial assistants were used to assist with Python script drafting, figure styling, and text copy-editing under direct author supervision; all simulation data, statistical computations, verification audits, and scientific interpretations were executed, validated, and approved by the authors. The authors declare no competing interests. Ethics declaration: not applicable."),
    ]),
]

# =========================================================================
# 1. RENDER PAPER 2 v6 MANUSCRIPT (.DOCX, .PDF, AND OVERLEAF .TEX)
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
    "<p class='keywords'><b>Keywords:</b> surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; leave-one-GCM-out validation; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin</p>",
]

ms_doc = setup_latex_docx()
docx_title(ms_doc, MS_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
ms_doc.add_heading("Abstract", level=1); docx_p(ms_doc, MS_ABSTRACT)
ms_doc.add_heading("Highlights", level=2)
for h_i in MS_HIGHLIGHTS: docx_bullet(ms_doc, None, h_i)
docx_p(ms_doc, "surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; leave-one-GCM-out validation; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo–Gibe Basin", bold_prefix="Keywords: ")

for sec_title, items in MS_SECTIONS_V6:
    html_parts.append(f"<h2>{sec_title}</h2>"); ms_doc.add_heading(sec_title, level=1)
    for kind, val in items:
        if kind == "h3":
            html_parts.append(f"<h3>{val}</h3>"); ms_doc.add_heading(val, level=2)
        elif kind == "p":
            html_parts.append(f"<p>{fmt_math_html(val)}</p>"); docx_p(ms_doc, val)
        elif kind == "eq":
            eq_html, eq_num, eq_plain = val
            html_parts.append(f"<div class='eq-row'><div class='eq-body'>{eq_html}</div><div class='eq-num'>{eq_num}</div></div>")
            docx_p(ms_doc, eq_plain, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif kind == "ul":
            html_parts.append("<ul class='bullets'>" + "".join(f"<li><b>{bp}</b>{fmt_math_html(tx)}</li>" for bp, tx in val) + "</ul>")
            for bp, tx in val: docx_bullet(ms_doc, bp, tx)
        elif kind == "tbl":
            cap, hdr, rws, aln, ab, seps = val
            html_parts.append(html_table(fmt_math_html(cap), [fmt_math_html(h) for h in hdr], rws, aln, allow_break=ab, sep_rows=seps))
            docx_booktabs_table(ms_doc, cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">"), hdr, rws, aln)
        elif kind == "fig":
            fn, cap, mw = val
            html_parts.append(html_fig(fn, fmt_math_html(cap), max_w=mw))
            w_in = 5.3 if mw == "76%" else (5.9 if mw == "91%" else 6.4)
            docx_fig(ms_doc, fn, cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">"), width_in=w_in)

html_parts.append("<h2>References</h2>"); ms_doc.add_heading("References", level=1)
for rf in REFS_V6:
    html_parts.append(f"<p class='ref-item'>{rf}</p>")
    p_r = docx_p(ms_doc, rf)
    p_r.paragraph_format.left_indent = Inches(0.32); p_r.paragraph_format.first_line_indent = Inches(-0.32); p_r.paragraph_format.space_after = Pt(4)
    for run in p_r.runs: run.font.size = Pt(9.4)
html_parts.append("</body></html>")

ms_docx_p = os.path.join(SUB_DIR, "Paper2_Manuscript_v10_Validated.docx")
ms_pdf_p  = os.path.join(SUB_DIR, "Paper2_Manuscript_v10_Validated.pdf")
ms_tex_p  = os.path.join(SUB_DIR, "Paper2_Manuscript_v10_Validated.tex")
ms_doc.save(ms_docx_p)
render_pdf_chrome("\n".join(html_parts), os.path.join(OUT_DIR, "_ms_p2_v10_render.html"), ms_pdf_p)

# Overleaf-ready .tex
tex_lines = [
    r"\documentclass[11pt,a4paper]{article}", r"\usepackage[utf8]{inputenc}", r"\usepackage[T1]{fontenc}",
    r"\usepackage{mathptmx}", r"\usepackage[margin=23mm]{geometry}", r"\usepackage{amsmath,amssymb}",
    r"\usepackage{graphicx}", r"\usepackage{booktabs}", r"\usepackage{microtype}",
    r"\usepackage[hidelinks]{hyperref}", r"\usepackage{setspace}", r"\onehalfspacing", r"\begin{document}",
    r"\begin{center}", r"{\Large\bfseries " + tex_esc(MS_TITLE) + r"\par}\vspace{8pt}",
    r"Wallelgn Melese Tema$^{1,*}$, Eben Afrifa-Yamoah$^{2}$\par\vspace{5pt}",
    r"{\small $^1$ Pan African University Institute of Water and Energy Sciences (including Climate Change) (PAUWES), Abou Bekr Belka\"{i}d University of Tlemcen, B.P. 119, P\^{o}le Chetouane, 13000 Tlemcen, Algeria\par",
    r"$^2$ School of Science, Edith Cowan University, 270 Joondalup Drive, Joondalup, WA 6027, Australia\par",
    r"$^*$Corresponding author: \texttt{hanielcj1234@gmail.com} $|$ ORCID (W. M. Tema): \texttt{0009-0006-2127-7609}\par}\end{center}\vspace{6pt}",
    r"\begin{abstract}\noindent " + tex_esc(MS_ABSTRACT) + r"\end{abstract}",
    r"\noindent\textbf{Keywords:} surrogate modelling; APSIM NextGen; five-family ML benchmark; Support Vector Regression; leave-one-GCM-out validation; spatial cross-validation; Area of Applicability; yield-shortfall risk zoning; MapSPAM; Omo--Gibe Basin\par\vspace{6pt}",
]
for sec_title, items in MS_SECTIONS_V6:
    clean_sec = sec_title.split(" ", 1)[1] if sec_title[0].isdigit() else sec_title
    tex_lines.append(r"\section{" + tex_esc(clean_sec) + r"}")
    for kind, val in items:
        if kind == "h3":
            sub_t = val.split(" ", 1)[1] if val[0].isdigit() else val
            tex_lines.append(r"\subsection{" + tex_esc(sub_t) + r"}")
        elif kind == "p": tex_lines.append(tex_esc(val) + "\n")
        elif kind == "eq": tex_lines.append(TEX_EQS[val[1]])
        elif kind == "ul":
            tex_lines.append(r"\begin{itemize}")
            for bp, tx in val: tex_lines.append(r"\item \textbf{" + tex_esc(bp) + r"} " + tex_esc(tx))
            tex_lines.append(r"\end{itemize}")
        elif kind == "tbl":
            cap, hdr, rws, aln, _, _ = val
            col_spec = "".join("l" if a == "L" else "r" for a in aln)
            cap_clean = cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">")
            tex_lines.append(r"\begin{table}[htbp]\centering\small\caption{" + tex_esc(cap_clean) + r"}")
            tex_lines.append(r"\resizebox{\textwidth}{!}{\begin{tabular}{" + col_spec + r"}\toprule")
            tex_lines.append(" & ".join(r"\textbf{" + tex_esc(h) + r"}" for h in hdr) + r" \\ \midrule")
            for rw in rws: tex_lines.append(" & ".join(tex_esc(str(x)) for x in rw) + r" \\")
            tex_lines.append(r"\bottomrule\end{tabular}}\end{table}")
        elif kind == "fig":
            fn, cap, _ = val
            cap_clean = cap.replace("<b>", "").replace("</b>", "").replace("&lt;", "<").replace("&gt;", ">")
            tex_lines.append(r"\begin{figure}[htbp]\centering\includegraphics[width=0.95\textwidth]{Figures_Q1/" + fn + r"}\caption{" + tex_esc(cap_clean) + r"}\end{figure}")
tex_lines.append(r"\begin{thebibliography}{99}")
for idx_r, rf in enumerate(REFS_V6, 1): tex_lines.append(r"\bibitem{ref" + str(idx_r) + r"} " + tex_esc(rf))
tex_lines.append(r"\end{thebibliography}\end{document}")
with open(ms_tex_p, "w", encoding="utf-8") as f: f.write("\n".join(tex_lines))
print(f"Saved Overleaf-ready LaTeX source: {ms_tex_p}")

# =========================================================================
# 2. BUILD PAPER 2 v6 SUPPLEMENTARY MATERIAL (Figs S1-S3 + Tables S1-S11)
# =========================================================================
s1_hdr = ["Predictor Group (Count)", "Variables and Units", "Status in Final Surrogates"]
s1_aln = ["L", "L", "L"]
s1_rows = [
    ["Experimental design (4 / 2)", "Crop, Cultivar, Management rule, Climate window (Crop + Management in primary 6-GCM)", "Retained (APSIM factorial design)"],
    ["Terrain & radiation (2)", "Site elevation (m), Growing-season mean solar radiation (MJ m⁻² d⁻¹)", "Retained (APSIM site forcing)"],
    ["Seasonal rainfall (3)", "Annual total rainfall, March–May onset rainfall, May–September growing-season rainfall (mm)", "Retained (APSIM daily weather summary)"],
    ["Seasonal temperature & VPD (6)", "Growing-season mean Tmax, Tmin, Tmean (°C); hot days >32 °C; extreme heat days >35 °C; mean VPD (kPa)", "Retained (APSIM daily weather summary)"],
    ["Root-zone soil (5)", "0–200 cm mean bulk density (g cm⁻³), organic carbon (%), pH, clay (%), sand (%)", "Retained (20-var spatial mapping model)"],
    ["Transferred companion physical features (6)", "CO₂ (ppm), annual wet-day frequency ≥1 mm (%), max 5-day rainfall (mm), dry days <1 mm (yr⁻¹), 0–200 cm PAWC (mm), active 0–200 cm soil organic N (kg N ha⁻¹)", "Retained in primary 6-GCM 24-var transfer model (Table 7; Table S11)"],
    ["Saxton–Rawls hydraulic transforms (5)", "15-bar lower limit, drained upper limit, saturation, saturated hydraulic conductivity, total PAWC (mm)", "Tested in 25-var tabular LOPO (Table 3); omitted from 20-var spatial map model"],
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
for _, r in v3_t2[(v3_t2.Scenario == "ssp585_end") & (v3_t2.Management == "adapted") & (v3_t2.Zone == "Basin")].iterrows():
    s6_rows.append(["30-yr Per-GCM Shortfall", f"{r.Crop_N} (Basin SSP5-8.5)", f"Ens6 {r.Ens6_pShort_pct:.1f}% → 6-GCM {r.GCM_Mean_pShort_pct:.1f}%", f"SD {r.SD_Ratio:.2f} / CV {r.CV_Ratio:.2f}", f"Range {r.GCM_Range_pShort_pct} (+{r.Diff_pp:.1f} pp)"])
for _, r in v3_t2b.iterrows():
    s6_rows.append(["Surrogate on Single-GCMs", r.Subset, f"Y R² = {r.Yield_R2:.3f} (Bias {r.Yield_Bias_APSIMminusSurr:+.0f})", f"p R² = {r.pShort_R2:.3f}", f"p Bias = {r.pShort_Bias_APSIMminusSurr:+.3f}; ECE = {r.pShort_ECE:.3f}"])
# Exact 6-bin ECE breakdown for HGB LOPO (N = 4,320; sample-weighted sum = 0.0079 -> 0.008)
_lopo_pred = pd.read_csv(os.path.join(OUT_DIR, "Q1_4Model_LOPO_AllPredictions_4320.csv"))
_yt = _lopo_pred["Emp_Fail_Freq_30yr"].values
_yp = np.clip(_lopo_pred["PredF_HGB"].values, 0.0, 1.0)
_edges = [0.0, 0.1, 0.2, 0.35, 0.5, 0.7, 1.00001]
for _bi in range(len(_edges) - 1):
    _lo, _hi = _edges[_bi], _edges[_bi + 1]
    _m = (_yp >= _lo) & (_yp < _hi) if _bi < len(_edges) - 2 else (_yp >= _lo) & (_yp <= 1.0)
    _lbl = f"[{_lo:.2f}, {_hi:.2f})" if _bi < len(_edges) - 2 else f"[{_lo:.2f}, 1.00]"
    _nm = int(_m.sum()); _po = float(_yt[_m].mean()); _pp = float(_yp[_m].mean())
    _wt = (_nm / len(_yt)) * abs(_po - _pp)
    s6_rows.append(["6-Bin ECE (HGB LOPO)", f"Bin {_lbl}", f"n = {_nm:,} ({100*_nm/len(_yt):.1f}%)", f"pred {_pp:.3f} vs. obs {_po:.3f}", f"|Δ| = {abs(_po-_pp):.4f}; wt = {_wt:.5f}"])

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

s8_hdr = ["Evaluation Split & Specification", "Sites", "Runs", "Fail %", "Yield R² [95% CI]", "RMSE", "Bias", "ROC", "PR", "Prec / Rec"]
s8_aln = ["L", "R", "R", "R", "R", "R", "R", "R", "R", "R"]
s8_rows = [
    ["48-Profile OOF (Pure-APSIM HGB, training partition)", "48", "3,456", "12.9%", "0.886", "420", "−23", "0.95", "0.80", "0.74 / 0.73"],
    ["12-Profile Hold-Out (70-var + auxiliary covariates)", "12", "864", "22.8%", "0.856", "473", "−268", "0.96", "0.87", "0.80 / 0.76"],
    ["12-Profile Hold-Out (Pure-APSIM HGB, 20-var spatial)", "12", "864", "22.8%", "0.914", "364", "−150", "0.98", "0.93", "0.89 / 0.85"],
    ["60-Profile LOPO-CV (Complete 4,320, 25-var APSIM)", "60", "4,320", "14.6%", "0.904 [0.850, 0.937]", "383", "+5", "0.96", "0.81", "0.73 / 0.81"],
    ["59-Profile LOPO-CV (Complete 4,320, excl. P103)", "59", "4,248", "13.2%", "0.895 [0.837, 0.932]", "384", "+7", "0.95", "0.75", "0.70 / 0.79"],
    ["60-Profile LOPO-CV (Complete 4,320, 20-var spatial)", "60", "4,320", "14.6%", "0.910 [0.858, 0.941]", "371", "+7", "0.97", "0.87", "0.67 / 0.90"],
]

s9_hdr = ["Held-Out GCM", "Model", "n", "Yield R²", "RMSE", "Bias", "Freq R²", "ECE", "ROC-AUC"]
s9_aln = ["L", "L", "R", "R", "R", "R", "R", "R", "R"]
s9_rows = [[r.HeldOut_GCM, r.Model, int(r.n), f"{r.Yield_R2:.3f}", f"{r.Yield_RMSE:.1f}", f"{r.Yield_Bias:+.1f}", f"{r.Freq_R2:.3f}", f"{r.Freq_ECE:.3f}", f"{r.ROC_AUC:.3f}"] for _, r in p1_logo.iterrows()]

s10_hdr = ["Benchmark Stratum (Primary 6-GCM, 30 N, SSP CO₂)", "APSIM ROM (%)", "LOPO Ens-5 (%)", "LOGO Ens-5 (%)", "APSIM pShort (%)", "LOPO pShort (%)"]
s10_aln = ["L", "R", "R", "R", "R", "R"]
s10_rows = [[r.Benchmark_Stratum, f"{r.APSIM_Primary_ROM:+.1f}", f"{r.LOPO_Ens5_ROM:+.1f}", f"{r.LOGO_Ens5_ROM:+.1f}", f"{r.APSIM_pShort_pct:.1f}", f"{r.LOPO_Ens5_pShort_pct:.1f}"] for _, r in p1_rec.iterrows()]

s11_hdr = ["Archive", "Feature Set", "Model", "5-Block R²", "5-Block RMSE", "LOPO R²", "LOPO RMSE", "LOGO R²", "LOGO RMSE"]
s11_aln = ["L", "L", "L", "R", "R", "R", "R", "R", "R"]
s11_rows = [[r.Archive, str(r.Feature_Set).replace("Paper 1 v10", "Companion").replace("Paper 1", "Companion"), r.Model, f"{r.BlockCV_R2:.3f}", f"{r.BlockCV_RMSE:.1f}", f"{r.LOPO_R2:.3f}", f"{r.LOPO_RMSE:.1f}",
             "—" if pd.isna(r.LOGO_R2) else f"{r.LOGO_R2:.3f}", "—" if pd.isna(r.LOGO_RMSE) else f"{r.LOGO_RMSE:.1f}"] for _, r in p1_abl.iterrows()]

# Table S12: Complete v9 Rigorous Audits (5-Partition Block CV, Equal Tuning, Mapped-Class, De-meaned LOGO, 6-GCM Grid LOO Audit, Model-Choice Map Audit, RF Same-Model Ablation)
s12_hdr = ["Audit Block", "Stratum / Model / Predictor", "Metric 1", "Metric 2", "Metric 3 / Range"]
s12_aln = ["L", "L", "R", "R", "L"]
s12_rows = []
for arch_l in v9_rep5["Archive"].unique():
    sub = v9_rep5[v9_rep5.Archive == arch_l]
    for mn in ["HGB", "RF", "ET", "SVR", "MLP", "Ens-5"]:
        sm = sub[sub.Model == mn]
        s12_rows.append([f"5-Part Block CV ({arch_l[:7]})", mn, f"R² = {sm.Yield_R2.mean():.3f} ± {sm.Yield_R2.std():.3f}", f"RMSE = {sm.Yield_RMSE.mean():.0f} ± {sm.Yield_RMSE.std():.0f}", f"Range [{sm.Yield_R2.min():.3f}, {sm.Yield_R2.max():.3f}]; MapF1 {sm.MappedClass_F1.mean():.3f}"])
for _, r in v9_tune.iterrows():
    s12_rows.append([f"Equal Tuning ({r.Archive[:7]})", r.Model, f"Fixed R² = {r.Fixed_R2:.3f}", f"Tuned R² = {r.NestedTuned_R2:.3f}", f"ΔR² = {r.Delta_R2:+.3f} (RMSE {r.Fixed_RMSE:.0f} → {r.NestedTuned_RMSE:.0f})"])
for _, r in v9_wstr[v9_wstr.Diagnostic.str.contains("De-meaned LOGO")].iterrows():
    s12_rows.append(["De-meaned LOGO (6-GCM)", r.Model, f"Raw {r.Min_Stratum_R2:.3f} | Clim {r.Mean_Stratum_R2:.3f}", f"Inter-GCM R² = {r.Median_Stratum_R2:.3f}", f"ΔY r = {r.DeltaY_r:.3f}, R² = {r.DeltaY_R2:.3f}, slope = {r.DeltaY_Slope:.3f}"])
for _, r in v9_abl[(v9_abl.Model_Class == "RF") & (v9_abl.Validation.isin(["5-Block Spatial-Block CV", "60-Profile LOPO-CV", "12-Profile Unseen Hold-Out"]))].iterrows():
    if "Design" in r.Feature_Set: continue
    s12_rows.append(["RF Same-Model Ablation", f"{r.Feature_Set} [{r.Validation[:8]}]", f"R² = {r.R2:.3f}", f"RMSE = {r.RMSE:.0f}", f"Bias = {r.Bias:+.0f}; MapF1 = {r.MappedClass_F1:.3f}"])
for _, r in v9_recon.iterrows():
    s12_rows.append(["6-GCM Grid LOO Audit (n=360)", r.Predictor, f"LOO r = {r.LOO_Pearson_r:.3f}", f"RMSE = {r.LOO_RMSE:.2f}", f"Bias = {r.LOO_Bias:+.2f}"])
for _, r in v9_modau[v9_modau.Zone == "Basin"].iterrows():
    s12_rows.append([f"Map Audit ({r.Archive[:13]})", f"{r.Crop} | {r.Model}", f"Y = {r.Mean_Yield:,.0f} | pS = {r.Mean_pShort_pct:.1f}%", f"τ=0.30: {r.Flagged_PerGCM_Mean_ha:,.0f} ha ({r.Flagged_PerGCM_Mean_pct:.2f}%)", f"6-GCM range [{r.Flagged_PerGCM_Min_ha:,.0f}–{r.Flagged_PerGCM_Max_ha:,.0f}] ha"])

fig_s3_cap_html = fmt_math_html(
    "<b>Fig. S3.</b> Spatially varying 250 m local XAI attributions (marginal shortfall-probability shifts Δp under "
    "SSP5-8.5 adapted sorghum, early cultivar) across the four primary biophysical drivers: (a) elevation (ϕ_Elev), "
    "(b) growing-season minimum temperature (ϕ_Tmin), (c) March–May onset rainfall (ϕ_Rain), and (d) root-zone soil "
    "bulk density (ϕ_BD) on a shared zero-centered Crameri vik scale (dashed contour = 0; corner badges report "
    "basin-mean |Δp|), plus (e) categorical dominant local driver (argmax |ϕ_j| with percentage basin area dominated). "
    "Diagonal hatching marks pixels outside the 60-profile AOA (DI &gt; 2.22)."
)

sup_html = [
    f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>{LATEX_CSS}</style></head><body>",
    "<div class='title-block'>", f"<h1>{SUP_TITLE}</h1>", f"<p class='authors'>{MS_AUTHORS}</p>",
    "".join(f"<p class='affil'>{a}</p>" for a in MS_AFFILS), f"<p class='corresp'>{MS_CORRESP}</p></div>",
    "<h2>S1 Predictor Specification and Pruning Summary</h2>",
    html_table("<b>Table S1.</b> Predictor groups evaluated in the canonical 3×4 proxy ablation, the primary 6-GCM physical feature-transfer ablation, and final pure-APSIM spatial mapping specification.", s1_hdr, s1_rows, s1_aln, False),
    "<div class='page-break'></div><h2>S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections &amp; Local XAI Maps</h2>",
    html_fig("FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "<b>Fig. S1.</b> Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns; Crameri batlow). Diagonal hatching and dashed outlines mark outside-AOA extrapolation (DI &gt; 2.22).", max_w="100%", max_h="194mm"),
    "<div class='page-break'></div>",
    html_fig("FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "<b>Fig. S2.</b> Full-basin annual yield-shortfall probability (30-year empirical fraction of years &lt; 2,500 kg ha⁻¹) under adapted management for all six cultivars (rows) and four climate scenarios (columns; Crameri lajolla). Solid navy contours mark the τ = 0.30 risk-zoning threshold; diagonal hatching and dashed outlines mark outside-AOA extrapolation (DI &gt; 2.22).", max_w="100%", max_h="206mm"),
    "<div class='page-break'></div>",
    html_fig("FigS3_P2_SpatialLocalXAI_250m_300dpi.png", fig_s3_cap_html, max_w="100%", max_h="195mm"),
    "<div class='page-break'></div><h2>S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics</h2>",
    html_table("<b>Table S2.</b> Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (72 runs per profile; N = 4,320).", s2_hdr, s2_rows, s2_aln, True),
    "<h2>S4 Unpooled vs. Pooled Reconciliation &amp; Lowland Elevation Split</h2>",
    html_table("<b>Table S3.</b> Unpooled single-cultivar (n = 20 profiles/zone) vs. pooled three-cultivar (n = 60 runs/zone) APSIM and LOPO surrogate reconciliation.", s3_hdr, s3_rows, s3_aln, False),
    html_table("<b>Table S4.</b> APSIM NextGen simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles (&lt;1,200 m) ordered by elevation.", s4_hdr, s4_rows, s4_aln, True),
    "<h2>S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary &amp; Covariate-Shift / Paired Bootstrap / Per-GCM Audit</h2>",
    html_table("<b>Table S5.</b> MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars (Inside AOA vs. All Pixels).", s5_hdr, s5_rows, s5_aln, True),
    html_table("<b>Table S6.</b> Point-to-raster predictor reconstruction accuracy, two-sample KS covariate-shift audit, five-family paired profile-cluster bootstrap 95% CIs (Block-CV &amp; LOPO), 4,320-run individual-GCM vs. Ens-6 shortfall check, and sample-weighted 6-bin ECE breakdown (HGB LOPO, N = 4,320; Σ(n_m/N)|p̄_obs − p̄_pred| = 0.0079).", s6_hdr, s6_rows, s6_aln, True),
    "<h2>S6 Complete Five-Family Multi-Metric Benchmark Across All Four Validation Schemes &amp; Hold-Out Site-Draw Audit</h2>",
    html_table("<b>Table S7.</b> Complete 14-column metric summary (from the 17-metric core evaluation suite) of five distinct ML model families (HGB, RF, ET, SVR, MLP) and two ensembles (Ens-5, HGB+ET) across 5-Block Spatial-Block CV, 60-Profile LOPO-CV, 12-Profile Unseen Hold-Out, and Random 8-fold CV (leaky benchmark).", s7_hdr, s7_rows, s7_aln, True, s7_seps),
    html_table("<b>Table S8.</b> Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out (70-var auxiliary vs. 20-var pure-APSIM), and 60-profile LOPO-CV performance with and without arid rift-floor profile P103.", s8_hdr, s8_rows, s8_aln, False, [3]),
    "<div class='page-break'></div><h2>S7 Primary 6-GCM Transient-CO₂ Matched-30N Transfer, Per-GCM LOGO-CV &amp; Feature-Transfer Ablation</h2>",
    html_table("<b>Table S9.</b> Per-GCM Leave-One-GCM-Out (LOGO-CV) unseen climate-model generalization across all six held-out CMIP6 models (n = 720 runs per GCM; HGB, SVR, and Ens-5 on the companion primary 4,320-run transient-CO₂ matched-30N archive).", s9_hdr, s9_rows, s9_aln, True, [3, 6, 9, 12, 15]),
    html_table("<b>Table S10.</b> Direct reconciliation of the companion primary 6-GCM transient-CO₂ matched-30N headline climate-change responses and annual shortfall frequencies against out-of-profile LOPO Ens-5 and unseen-GCM LOGO Ens-5 surrogates.", s10_hdr, s10_rows, s10_aln, False),
    html_table("<b>Table S11.</b> Physical feature-transfer ablation quantifying the effect of transferring six process predictors (CO₂, wet-day frequency, max 5-day rain, dry days, PAWC, active soil organic N) on HGB and SVR across primary 6-GCM and canonical 6-cultivar archives.", s11_hdr, s11_rows, s11_aln, False, [4]),
    "<div class='page-break'></div><h2>S8 Multi-Partition Block CV, Equal-Effort Tuning, De-meaned LOGO, 6-GCM Grid LOO Audit &amp; Model-Choice Map Audit</h2>",
    html_table("<b>Table S12.</b> Comprehensive verification audit covering 5-partition repeated geographic block CV, equal-effort nested hyperparameter tuning across all five ML families, within-profile de-meaned LOGO-CV climate-anomaly and ΔY skill, RF same-model proxy ablation replication, 60-profile × 6-GCM LOO climate-grid reconstruction audit (n = 360), and HGB vs. SVR vs. Ens-5 basin map-hectare sensitivity across both archives.", s12_hdr, s12_rows, s12_aln, True),
    "</body></html>",
]
sup_pdf_p  = os.path.join(SUB_DIR, "Paper2_Supplementary_v10_Validated.pdf")
sup_docx_p = os.path.join(SUB_DIR, "Paper2_Supplementary_v10_Validated.docx")
render_pdf_chrome("\n".join(sup_html), os.path.join(OUT_DIR, "_sup_p2_v10_render.html"), sup_pdf_p)

sup_doc = setup_latex_docx()
docx_title(sup_doc, SUP_TITLE, MS_AUTHORS, MS_AFFILS, MS_CORRESP)
sup_doc.add_heading("S1 Predictor Specification and Pruning Summary", level=1)
docx_booktabs_table(sup_doc, "Table S1. Predictor groups evaluated in the canonical 3×4 ablation, primary 6-GCM feature-transfer ablation, and final pure-APSIM spatial mapping specification.", s1_hdr, s1_rows, s1_aln)
sup_doc.add_heading("S2 Full-Basin Six-Cultivar × Four-Scenario Spatial Projections & Local XAI Maps", level=1)
docx_fig(sup_doc, "FigS1_P2_FullBasin_All6Cultivars_Yield_300dpi.png", "Fig. S1. Full-basin simulated mean grain yield (kg ha⁻¹) under adapted management for all six cultivars and four scenarios (Crameri batlow; hatched = outside AOA).", width_in=5.8)
docx_fig(sup_doc, "FigS2_P2_FullBasin_All6Cultivars_ShortfallProb_300dpi.png", "Fig. S2. Full-basin annual yield-shortfall probability (fraction of years < 2,500 kg ha⁻¹) under adapted management (Crameri lajolla; hatched = outside AOA).", width_in=5.8)
docx_fig(sup_doc, "FigS3_P2_SpatialLocalXAI_250m_300dpi.png", "Fig. S3. Spatially varying 250 m local XAI attributions (ϕ_Elev, ϕ_Tmin, ϕ_Rain, ϕ_BD on zero-centered Crameri vik with basin-mean |Δp|) and dominant local risk driver (Sorghum early, SSP5-8.5 adapted).", width_in=6.3)
sup_doc.add_heading("S3 Site-by-Site 60-Profile Leave-One-Profile-Out Diagnostics", level=1)
docx_booktabs_table(sup_doc, "Table S2. Per-profile leave-one-profile-out (60-fold LOPO-CV) diagnostics across all 60 profiles (N = 4,320).", s2_hdr, s2_rows, s2_aln)
sup_doc.add_heading("S4 Unpooled vs. Pooled Reconciliation and Lowland Elevation Split", level=1)
docx_booktabs_table(sup_doc, "Table S3. Unpooled single-cultivar vs. pooled three-cultivar reconciliation.", s3_hdr, s3_rows, s3_aln)
docx_booktabs_table(sup_doc, "Table S4. APSIM simulated early sorghum yields (kg ha⁻¹, adapted sowing) across all 20 Lowland profiles ordered by elevation.", s4_hdr, s4_rows, s4_aln)
sup_doc.add_heading("S5 Complete Six-Cultivar MapSPAM 2020 Zonal Summary, Paired Bootstrap CIs & Per-GCM Audit", level=1)
docx_booktabs_table(sup_doc, "Table S5. MapSPAM 2020 cropland-weighted yield and annual shortfall-risk zoning across all six cultivars.", s5_hdr, s5_rows, s5_aln)
docx_booktabs_table(sup_doc, "Table S6. Predictor reconstruction, KS covariate-shift audit, five-family paired bootstrap CIs, per-GCM shortfall check, and 6-bin sample-weighted HGB LOPO ECE breakdown (N = 4,320; total ECE = 0.0079).", s6_hdr, s6_rows, s6_aln)
sup_doc.add_heading("S6 Complete Five-Family Multi-Metric Benchmark Across All Four Validation Schemes", level=1)
docx_booktabs_table(sup_doc, "Table S7. Complete 14-column metric summary (from the 17-metric core evaluation suite) of HGB, RF, ET, SVR, MLP, Ens-5, and HGB+ET across all four validation schemes (N = 4,320).", s7_hdr, s7_rows, s7_aln)
docx_booktabs_table(sup_doc, "Table S8. Diagnostic decomposition of 48-profile OOF, 12-profile unseen hold-out, and 60-profile LOPO-CV performance with and without P103.", s8_hdr, s8_rows, s8_aln)
sup_doc.add_heading("S7 Primary 6-GCM Transient-CO₂ Matched-30N Transfer, LOGO-CV & Feature-Transfer Ablation", level=1)
docx_booktabs_table(sup_doc, "Table S9. Per-GCM Leave-One-GCM-Out (LOGO-CV) generalization across all six held-out CMIP6 models (companion primary archive).", s9_hdr, s9_rows, s9_aln)
docx_booktabs_table(sup_doc, "Table S10. Direct reconciliation of companion primary 6-GCM transient-CO₂ matched-30N responses against LOPO and LOGO Ens-5 surrogates.", s10_hdr, s10_rows, s10_aln)
docx_booktabs_table(sup_doc, "Table S11. Physical feature-transfer ablation on primary 6-GCM and canonical 6-cultivar archives.", s11_hdr, s11_rows, s11_aln)
sup_doc.add_heading("S8 Multi-Partition Block CV, Equal-Effort Tuning, De-meaned LOGO & Model-Choice Map Audit", level=1)
docx_booktabs_table(sup_doc, "Table S12. Extended verification audit: 5-partition repeated block CV, equal-effort 5-family nested tuning, de-meaned LOGO climate-anomaly skill, RF same-model ablation, 6-GCM grid LOO reconstruction, and HGB vs. SVR vs. Ens-5 map-hectare audit.", s12_hdr, s12_rows, s12_aln)
sup_doc.save(sup_docx_p)
print(f"Saved justified {sup_docx_p}")

# =========================================================================
# 3. BUILD Paper2_Eben_RunConfirmation_Package_v9.zip
# =========================================================================
zip_path = os.path.join(SUB_DIR, "Paper2_Eben_RunConfirmation_Package_v10.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for p_f in [ms_pdf_p, ms_docx_p, ms_tex_p, sup_pdf_p, sup_docx_p]:
        if os.path.exists(p_f): zf.write(p_f, os.path.basename(p_f))
    for sc_f in [
        r"03_Scripts\Paper2\run_5models_q1_benchmark_p2_v4.py",
        r"03_Scripts\Paper2\run_p2_v5_paper1_transfer_benchmark.py",
        r"03_Scripts\Paper2\upgrade_paper2_q1_figures.py",
        r"03_Scripts\Paper2\upgrade_paper2_supp_and_xai_maps.py",
        r"03_Scripts\Paper2\build_paper2_v10_final.py",
        r"03_Scripts\Paper2\audit_paper2_v10_strict.py",
        r"03_Scripts\Paper2\run_p2_v9_rigorous_ml_audits.py",
        r"03_Scripts\Paper2\build_p2_v9_primary_6gcm_250m_maps.py",
        r"03_Scripts\Paper2\upgrade_paper2_v9_figures.py",
    ]:
        if os.path.exists(sc_f): zf.write(sc_f, os.path.join("Scripts", os.path.basename(sc_f)))
    for sub_d, arc_d in [(V9_DIR, "Data_CSVs_v9_Rigorous"), (V5_DIR, "Data_CSVs_v5_Paper1Transfer"), (V4_DIR, "Data_CSVs_v4_5Models"), (V3_P2, "Data_CSVs_v3_ReReview")]:
        for fn in sorted(os.listdir(sub_d)):
            if fn.endswith(".csv"): zf.write(os.path.join(sub_d, fn), os.path.join(arc_d, fn))
    if os.path.exists(s3_xai_path):
        zf.write(s3_xai_path, os.path.join("Data_CSVs_v5_Paper1Transfer", os.path.basename(s3_xai_path)))
    for fn in sorted(os.listdir(FIG_DIR)):
        if fn.endswith(".png"):
            zf.write(os.path.join(FIG_DIR, fn), os.path.join("Figures_Q1", fn))
print(f"BUILT {zip_path} ({os.path.getsize(zip_path)/(1024*1024):.1f} MB) — PAPER 2 v10 COMPLETE!")
