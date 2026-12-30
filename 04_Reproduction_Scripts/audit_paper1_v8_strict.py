# -*- coding: utf-8 -*-
"""Strict Zero-Tolerance Audit for Paper 1 v8 (Manuscript_v8_Validated & Supplementary_Material_v8_Validated)."""
import os, re, docx
from pypdf import PdfReader

doc  = docx.Document("Manuscript_v8_Validated.docx")
sdoc = docx.Document("Supplementary_Material_v8_Validated.docx")
GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"

def full_text(d):
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            parts.append(" | ".join(c.text.strip() for c in r.cells))
    return "\n".join(parts)

ms_txt = full_text(doc)
sm_txt = full_text(sdoc)

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

print("=== PAPER 1 v8 ZERO-TOLERANCE STRICT AUDIT ===")
abs_t = doc.paragraphs[3].text
abs_w = len(abs_t.split())
chk("Abstract concise (<= 225 words), zero table refs & zero square brackets", abs_w <= 225 and "Table " not in abs_t and "[" not in abs_t, f"{abs_w} words")
chk("Abstract reports transient CO2 headline, marginal q=0.049, 1,875-2,310 m, RUE <=4.4 pp & GCM 28% variance",
    "q = 0.049" in abs_t and "1,875–2,310 m" in abs_t and "4.4 percentage points" in abs_t and "28%" in abs_t)
hl_lens = [len(doc.paragraphs[i].text) for i in range(5, 10)]
chk("5 Highlights all <= 85 chars & Highlight 1 mentions wet-day frequency and CHIRTS >35 C",
    all(l <= 85 for l in hl_lens) and "wet-day frequency" in doc.paragraphs[5].text and "CHIRTS >35 °C" in doc.paragraphs[5].text,
    f"max={max(hl_lens)}")
chk("Exact run ledger 16,074 unique runs (482,220 site-years; 954 9-profile; 1,428 non-additive) with ZERO stale 15,912 / 477,360 / 792",
    "16,074" in ms_txt and "482,220" in ms_txt and "954" in ms_txt and "1,428" in ms_txt and
    "15,912" not in ms_txt and "477,360" not in ms_txt and "792" not in ms_txt)
chk("Zero banned causal overclaims ('proves', 'confirming nitrate', 'confirming N-leaching')",
    all(b not in ms_txt.lower() for b in ("proves ", "confirming nitrate", "confirming n-leaching")))
chk("Tables 8-9 drop climate significance asterisks (%*)",
    "%*" not in "\n".join(c.text for ti in (7, 8) for r in doc.tables[ti].rows for c in r.cells))
chk("Table 12 upgraded to Primary 6-GCM CV & Failure (33.8 / 3.8 Lowland; 20.2 / 0.1 Midland)",
    "33.8 / 3.8" in "\n".join(c.text for r in doc.tables[11].rows for c in r.cells) and
    "20.2 / 0.1" in "\n".join(c.text for r in doc.tables[11].rows for c in r.cells))
chk("Table 14 includes Primary 6-GCM Dekalb_XL82 rows directly inside the table & 30-year single-year weather bound in prose",
    "[primary 6-GCM, 369 ppm]" in "\n".join(c.text for r in doc.tables[13].rows for c in r.cells) and
    "4,132–6,971 kg ha⁻¹" in ms_txt and "30/30 years" in ms_txt)
chk("Table 15 upgraded to Primary 6-GCM Lowland sub-strata (-20.9, -20.4, -42.0, -51.9)",
    all(k in "\n".join(c.text for r in doc.tables[14].rows for c in r.cells) for k in ("−20.9", "−20.4", "−42.0", "−51.9")))
chk("Table 16 upgraded to Primary 6-GCM exact-df nested ANOVA (GCM 28.3% Maize dY; Zone 8.0% Maize / 33.8% Sorghum dY)",
    all(k in "\n".join(c.text for r in doc.tables[15].rows for c in r.cells) for k in ("GCM (climate model)", "28.3", "8.0", "33.8")))
chk("Table 17 includes Sections J (Closed N balance), K (Half-SOM 0.50xOC), L (Onset thresholds 15/20..35/45)",
    all(k in "\n".join(c.text for r in doc.tables[16].rows for c in r.cells) for k in ("J. N balance", "K. Half-SOM", "L. Onset trigger")))
chk("CHIRTS >35 C exceedance (20.12 d/yr) & per-GCM EQM max shift (7.6 pp) & symmetric cutoffs (2,200/2,600 m) reported",
    "20.12" in ms_txt and "7.6 pp" in ms_txt and "2,200 m" in ms_txt and "2,600 m" in ms_txt)
chk("GitHub URL embedded in Data availability", GITHUB in ms_txt)
chk("All 18 main-text tables have exact w:tblGrid == w:tc column counts",
    all(len(t.rows[0].cells) == len(t._tbl.tblGrid.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}gridCol")) for t in doc.tables))
ref_i = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "References")
no_doi = [p.text[:55] for p in doc.paragraphs[ref_i+1:] if p.text.strip() and "doi.org" not in p.text]
chk("All journal references carry verified DOIs (only CSA report & companion MS excluded)", len(no_doi) == 2, str(no_doi))

pdf_r  = PdfReader("Manuscript_v8_Validated.pdf")
spdf_r = PdfReader("Supplementary_Material_v8_Validated.pdf")
chk("Manuscript v8 PDF valid & complete", len(pdf_r.pages) >= 35, f"{len(pdf_r.pages)} pages, {os.path.getsize('Manuscript_v8_Validated.pdf')//1024} KB")
chk("Supplement v8 has sequential Tables S39..S45 + S0b & valid PDF",
    all(f"Table S{k}." in sm_txt for k in (39, 40, 41, 42, 43, 44)) and "Table S0b." in sm_txt and "Table S45a." in sm_txt and len(spdf_r.pages) >= 30,
    f"{len(spdf_r.pages)} pages, {os.path.getsize('Supplementary_Material_v8_Validated.pdf')//1024} KB")

n_fail = sum(1 for _, c, _ in checks if not c)
print(f"\nTOTAL: {len(checks) - n_fail}/{len(checks)} PASS | {n_fail} FAIL")
assert n_fail == 0, f"{n_fail} audit checks failed!"
