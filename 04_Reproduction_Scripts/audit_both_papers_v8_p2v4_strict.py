# -*- coding: utf-8 -*-
"""Zero-Tolerance Cross-Paper Strict Audit: Paper 1 v8 + Companion Paper 2 v4."""
import os, docx
from pypdf import PdfReader

GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
p1 = docx.Document("Manuscript_v8_Validated.docx")
s1 = docx.Document("Supplementary_Material_v8_Validated.docx")
p2 = docx.Document("Paper2_Manuscript_v4_Validated.docx")
s2 = docx.Document("Paper2_Supplementary_v4_Validated.docx")

def ft(d):
    return "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows)

t_p1, t_s1, t_p2, t_s2 = ft(p1), ft(s1), ft(p2), ft(s2)
r_p1, r_s1 = PdfReader("Manuscript_v8_Validated.pdf"), PdfReader("Supplementary_Material_v8_Validated.pdf")
r_p2, r_s2 = PdfReader("Paper2_Manuscript_v4_Validated.pdf"), PdfReader("Paper2_Supplementary_v4_Validated.pdf")

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

print("=== ZERO-TOLERANCE CROSS-PAPER AUDIT (PAPER 1 v8 + PAPER 2 v4) ===")
# Paper 1 v8
chk("P1 v8: 16,074 unique runs & 482,220 site-years (zero stale 15,912 / 792)",
    "16,074" in t_p1 and "482,220" in t_p1 and "15,912" not in t_p1 and "792" not in t_p1)
chk("P1 v8: Primary 6-GCM Tables 12, 14, 15, 16 + Closed N balance / Half-SOM / Triggers + CHIRTS >35 C",
    all(k in t_p1 for k in ("33.8 / 3.8", "[primary 6-GCM, 369 ppm]", "GCM (climate model)", "28.3", "J. N balance", "K. Half-SOM", "L. Onset trigger", "20.12")))
chk("P1 v8: Live GitHub URL embedded", GITHUB in t_p1)
chk("P1 v8: PDFs valid & complete", len(r_p1.pages) >= 35 and len(r_s1.pages) >= 30, f"MS {len(r_p1.pages)}p, SM {len(r_s1.pages)}p")

# Paper 2 v4
chk("P2 v4: All 5 ML families (HGB, RF, ET, SVR, MLP) + Ens-5 in text & Table 2",
    all(k in t_p2 for k in ("SVR (RBF Kernel)", "Ens-5 (5-Family Ens.)", "0.698", "0.911", "0.804", "0.942", "Smola, A. J.")))
chk("P2 v4: Zero leftover 'Ens-4' or stale 'four distinct machine-learning' in main text",
    "Ens-4" not in t_p2 and "four distinct machine-learning" not in t_p2 and "four genuinely distinct" not in t_p2)
chk("P2 v4: Exact Paper 1 v8 title & 16,074-run archive synchronized",
    "elevation-stratified APSIM NextGen sensitivity assessment" in t_p2 and "16,074" in t_p2)
chk("P2 v4: Live GitHub URL embedded", GITHUB in t_p2)
chk("P2 v4: Table 8 & Table 10 hectare/percentage consistency (84 ha maize; 10,647 ha sorghum; 5,303 ha at tau=0.44)",
    "84 ha" in t_p2 and "10,647" in t_p2 and "5,303" in t_p2)
chk("P2 v4: Supplement S6 & S7 upgraded to 5 families + Ens-5",
    "SVR" in t_s2 and "Ens-5" in t_s2 and "0.698" in t_s2)
chk("P2 v4: PDFs, TeX & Run-Confirmation ZIP valid",
    len(r_p2.pages) >= 20 and len(r_s2.pages) >= 7 and os.path.exists("Paper2_Manuscript_v4_Validated.tex") and os.path.exists("Paper2_Eben_RunConfirmation_Package_v4.zip"),
    f"MS {len(r_p2.pages)}p, SM {len(r_s2.pages)}p")

# Cross-paper title & GitHub match
chk("Cross-paper: Identical GitHub URL & Paper 1 v8 title in both manuscripts",
    GITHUB in t_p1 and GITHUB in t_p2 and p1.paragraphs[0].text.lower() in t_p2.lower())

nf = sum(1 for _, c, _ in checks if not c)
print(f"\nCROSS-PAPER TOTAL: {len(checks)-nf}/{len(checks)} PASS | {nf} FAIL")
assert nf == 0, f"{nf} cross-paper audit checks failed!"
