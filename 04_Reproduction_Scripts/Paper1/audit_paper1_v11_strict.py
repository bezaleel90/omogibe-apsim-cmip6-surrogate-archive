# -*- coding: utf-8 -*-
"""Strict Zero-Tolerance Final Submission Audit for Paper 1 v11."""
import os, docx
from pypdf import PdfReader

GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
p1 = docx.Document(os.path.join("01_Paper1_Final_Submission", "Manuscript_v11_Validated.docx"))
s1 = docx.Document(os.path.join("01_Paper1_Final_Submission", "Supplementary_Material_v11_Validated.docx"))

def ft(d):
    return "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows)

t1, ts1 = ft(p1), ft(s1)
r1, rs1 = PdfReader(os.path.join("01_Paper1_Final_Submission", "Manuscript_v11_Validated.pdf")), PdfReader(os.path.join("01_Paper1_Final_Submission", "Supplementary_Material_v11_Validated.pdf"))
pdf1 = "\n".join(pg.extract_text() or "" for pg in r1.pages)

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

print("=== PAPER 1 v11 ZERO-TOLERANCE FINAL SUBMISSION AUDIT ===")
chk("Q1 software-free title ('Elevation-dependent climate impacts and sowing-date adaptation...')",
    "Elevation-dependent climate impacts and sowing-date adaptation of rainfed maize and sorghum" in p1.paragraphs[0].text
    and "APSIM" not in p1.paragraphs[0].text and "process-based" not in p1.paragraphs[0].text.lower())
abs_t = p1.paragraphs[3].text; aw = len(abs_t.split())
chk("Abstract concise (<=265 words) with unmistakable 60-profile vs 9-profile spin-up subset labels",
    aw <= 265 and "nine-profile process-sensitivity subset" in abs_t and "nine-profile unspun +17.2%" in abs_t
    and "Across all 60 profiles" in abs_t and "not validated for farm-level absolute yield prediction" in abs_t, f"{aw} words")
chk("Section 2.10 Highland profile IDs exact (ZERO erroneous 'P140–P152' or 'P153–P159'; exact 13 & 7 ID lists present)",
    all(bad not in t1 for bad in ("P140–P152", "P153–P159", "P140-P152", "P153-P159")) and
    "P141–P147, P149, P152, P153, P155–P157" in t1 and "P140, P148, P150, P151, P154, P158, P159" in t1)
chk("9-profile subset vs 60-profile benchmark explicitly distinguished in Results 3.13.3, Discussion 4.1, Limitations 5.2 & Conclusions 6",
    t1.count("nine-profile unspun +17.2%") >= 4 and "primary 60-profile +17.6%" in t1)
chk("Disciplined N-mechanism hypothesis wording present in Results 3.13.3, Discussion 4.1 & Conclusions 6",
    t1.count("model-derived hypotheses requiring field") >= 3 and "163–172" not in t1 and "169–171" in t1)
chk("Exact v11 run ledger (16,974 unique runs, 522,180 site-years, 1,854 9-prof, 648 x 50-yr, 15 suites, 1,473 non-additive)",
    all(k in t1 for k in ("16,974", "522,180", "1,854", "648 fifty-year", "15 suites", "1,473")) and
    all(old not in t1 for old in ("16,344", "490,680", "1,224", "13 suites", "18 fifty-year")))
chk("Table 17 Rows G, N, O, P exact & zero lumping",
    all(k in "\n".join(c.text for r in p1.tables[16].rows for c in r.cells) for k in
        ("−11.7 / +0.3 / +6.5", "−14.9→−25.5", "−15.5→−26.4", "−3.8→−9.9", "5,165→4,119")))
chk("Figure 12 caption '(both 30 kg N ha⁻¹)', sole author Wallelgn Melese Tema, exact GitHub URL 'bezaleel90' x2 (zero 'bezalee190'), Table S0b",
    "(both 30 kg N ha⁻¹)" in pdf1 and "Wallelgn Melese Tema" in pdf1 and "Guadie" not in pdf1 and "Zerga" not in pdf1 and "Boucika" not in pdf1 and pdf1.count("bezaleel90") >= 2 and pdf1.count("bezalee190") == 0 and "Table S0b" in pdf1)
chk("All 18 main-text table grids valid (w:tblGrid == w:tc)",
    all(len(t.rows[0].cells) == len(t._tbl.tblGrid.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}gridCol")) for t in p1.tables))
chk("Supplement v11 has ZERO skipped table numbers (contiguous S35..S49 including BOTH S38 & S39) & exact S0/S0c captions",
    all(f"Table S{k}." in ts1 for k in ("0", "0b", "0c", 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, "46a", "46b", 47, 48, 49)) and
    "all 15 nine-profile process-sensitivity suites" in ts1 and "9 single-/six-GCM" in ts1 and "unique 30-year APSIM NextGen simulations" not in ts1,
    f"MS {len(r1.pages)}p ({os.path.getsize(os.path.join('01_Paper1_Final_Submission', 'Manuscript_v11_Validated.pdf'))//1024} KB), SM {len(rs1.pages)}p ({os.path.getsize(os.path.join('01_Paper1_Final_Submission', 'Supplementary_Material_v11_Validated.pdf'))//1024} KB)")

nf = sum(1 for _, c, _ in checks if not c)
print(f"\nPAPER 1 v11 TOTAL: {len(checks)-nf}/{len(checks)} PASS | {nf} FAIL")
assert nf == 0, f"{nf} checks failed!"
