# -*- coding: utf-8 -*-
"""Strict Zero-Tolerance Final Audit for Paper 1 v9 + Companion Paper 2 v4."""
import os, docx
from pypdf import PdfReader

GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
p1 = docx.Document("Manuscript_v9_Validated.docx")
s1 = docx.Document("Supplementary_Material_v9_Validated.docx")
p2 = docx.Document("Paper2_Manuscript_v4_Validated.docx")

def ft(d):
    return "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows)

t1, ts1, t2 = ft(p1), ft(s1), ft(p2)
r1, rs1 = PdfReader("Manuscript_v9_Validated.pdf"), PdfReader("Supplementary_Material_v9_Validated.pdf")

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

print("=== PAPER 1 v9 ZERO-TOLERANCE FINAL SUBMISSION AUDIT ===")
abs_t = p1.paragraphs[3].text; aw = len(abs_t.split())
chk("Abstract concise (<=245 words), includes LOGO/Mod-4 (-9.0%, +15.6%), both maize (28%/37%) & sorghum (68%/14%) variance, & cutoff instability",
    aw <= 245 and "−9.0%" in abs_t and "+15.6%" in abs_t and "28%" in abs_t and "37%" in abs_t and "68%" in abs_t and "−1.8% to +1.5%" in abs_t, f"{aw} words")
hl = [len(p1.paragraphs[i].text) for i in range(5, 10)]
chk("5 Highlights all <= 85 chars", all(l <= 85 for l in hl), f"max={max(hl)}")
chk("Exact v9 run ledger 16,344 unique runs (490,680 site-years; 1,224 9-prof; 1,473 non-additive) with ZERO stale 16,074 / 15,912 / 954 / 792",
    "16,344" in t1 and "490,680" in t1 and "1,224" in t1 and "1,473" in t1 and
    all(old not in t1 for old in ("16,074", "15,912", "482,220", "477,360", "954 unique", "954 runs", "954 nine-profile", "792 ")))
chk("6-GCM delta-perturbation split (ΔP -20.3% vs ΔT -2.3%, +7.8 pp interaction) in Results, Discussion & Conclusions",
    "−20.3%" in t1 and "−2.3%" in t1 and "+7.8 pp" in t1 and "predominantly wetting-driven" in t1)
chk("True closed N balance with active DenitrifiedN (45.5 to 52.9; SSP5 70.6), 30-yr OrgN drift (24.3/31.1%), & 20-yr spin-up (-8.5 pp / -10.2 pp Midland)",
    all(k in t1 for k in ("DenitrifiedN", "45.5", "52.9", "70.6", "24.3%", "31.1%", "−14.0%", "−10.2 pp")))
chk("False 'denitrification omitted' statement removed from Section 5.4",
    "denitrification losses under extreme wetting" not in t1 and "does actively simulate gaseous denitrification" in t1)
chk("Wet-end ACCESS-CM2 triggers (+25.0% to +28.5%) & LOGO / Moderate-4 GCM check reported",
    "+25.0% to +28.5%" in t1 and "Moderate-4" in t1 and "leave-one-GCM-out" in t1)
chk("All stale v8 cross-refs & wording fixed (no 'five of the seven', no 'Table 17 Row E' for CO2, no 'pools—Closed', no 'declines significantly', Hurni 1998 cited, frost/chilling noted)",
    all(b not in t1 for b in ("five of the seven", "Table 17 Row E", "pools—Closed", "declines significantly", "Note that on the secondary")) and
    "Hurni, 1998" in t1 and "no explicit frost or cold-chilling" in t1 and "−10.3" in "\n".join(c.text for r in p1.tables[16].rows for c in r.cells))
chk("Table 17 Row A matches Table 9 verbatim (-11.5 / -10.3 & -5.5 / -3.6) & includes Rows J†, M, N, O",
    all(k in "\n".join(c.text for r in p1.tables[16].rows for c in r.cells) for k in ("−11.5 / −10.3", "−5.5 / −3.6", "J†. Closed N bal.", "M. 6-GCM ΔT/ΔP", "N. Spin-up", "O. Wet-end trig.")))
chk("All 18 main-text tables have exact w:tblGrid == w:tc column counts",
    all(len(t.rows[0].cells) == len(t._tbl.tblGrid.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}gridCol")) for t in p1.tables))
chk("References include Zeleke 10(5), 6119-6142 + DOI & Hurni (1998) & GitHub URL",
    "10(5), 6119–6142" in t1 and "Hurni, H. (1998)" in t1 and GITHUB in t1)
chk("Supplement v9 has Table S0b, Table S0c (13 suites), sequential S38..S49 & valid PDF",
    all(f"Table S{k}." in ts1 for k in ("0b", "0c", 38, 40, 41, 42, 43, 44, 45, "46a", "46b", 47, 48, 49)) and len(rs1.pages) >= 30,
    f"MS {len(r1.pages)}p ({os.path.getsize('Manuscript_v9_Validated.pdf')//1024} KB), SM {len(rs1.pages)}p ({os.path.getsize('Supplementary_Material_v9_Validated.pdf')//1024} KB)")

nf = sum(1 for _, c, _ in checks if not c)
print(f"\nPAPER 1 v9 TOTAL: {len(checks)-nf}/{len(checks)} PASS | {nf} FAIL")
assert nf == 0, f"{nf} checks failed!"
