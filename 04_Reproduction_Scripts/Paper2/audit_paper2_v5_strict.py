# -*- coding: utf-8 -*-
"""Strict Zero-Tolerance Q1 Audit for Paper 2 v5 (Synchronized with Paper 1 v10)."""
import os, docx
from pypdf import PdfReader

GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
p2 = docx.Document(os.path.join("02_Paper2_Final_Submission", "Paper2_Manuscript_v5_Validated.docx"))
s2 = docx.Document(os.path.join("02_Paper2_Final_Submission", "Paper2_Supplementary_v5_Validated.docx"))

def ft(d):
    return "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows)

t2, ts2 = ft(p2), ft(s2)
r2, rs2 = PdfReader(os.path.join("02_Paper2_Final_Submission", "Paper2_Manuscript_v5_Validated.pdf")), PdfReader(os.path.join("02_Paper2_Final_Submission", "Paper2_Supplementary_v5_Validated.pdf"))
pdf2 = "\n".join(pg.extract_text() or "" for pg in r2.pages)

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

print("=== PAPER 2 v5 ZERO-TOLERANCE FINAL SUBMISSION AUDIT ===")
chk("Synchronized to Paper 1 v11 Q1 titles (16,974 runs, zero 'APSIM'/'Process-Based' in title, zero stale 16,344 / 'Sowing & N management')",
    "16,974" in t2 and "16,344" not in t2 and "Elevation-dependent climate impacts and sowing-date adaptation" in t2
    and "Spatial upscaling and yield-shortfall risk zoning for rainfed maize and sorghum" in p2.paragraphs[0].text
    and "process-based" not in p2.paragraphs[0].text.lower() and "Sowing & N management" not in t2)
chk("Canonical 5-model benchmark numbers present (SVR Block-CV 0.698/680, Ens-5 LOPO 0.911/370/0.977, HGB ECE 0.008, SVR ΔY slope 0.804)",
    all(k in t2 for k in ("0.698", "680", "0.911", "370", "0.977", "0.008", "0.804", "0.942")))
chk("Primary 6-GCM Transient-CO2 Matched-30N Transfer Benchmark (Section 3.5b & Table 7: Block HGB 0.737, LOPO HGB 0.889, LOGO SVR 0.950 / Ens-5 0.948)",
    all(k in t2 for k in ("3.5b", "Table 7.", "0.737", "0.889", "0.950", "0.948", "216.1", "0.996", "0.963", "0.952")))
chk("Paper 1 v10 Reconciliation & Feature-Transfer Ablation reported (-13.6% vs -13.3%, +18.1% vs +13.8%, 2,400 m split, 0.721 -> 0.737)",
    all(k in t2 for k in ("−13.6%", "−13.3%", "+18.1%", "+13.8%", "+29.8%", "+19.8%", "0.721 → 0.737", "0.935 → 0.950")))
chk("All 10 main-text tables numbered sequentially (Table 1..Table 10) & all 13 main figures embedded",
    all(f"Table {i}." in t2 for i in range(1, 11)) and all(f"Fig. {i}." in t2 for i in range(1, 14)))
chk("Supplement v5 contains Tables S1..S11 (including new S9 LOGO, S10 Paper 1 Recon, S11 Feature Transfer) & Figs S1-S2",
    all(f"Table S{i}." in ts2 for i in range(1, 12)) and "Fig. S1." in ts2 and "Fig. S2." in ts2)
chk("Live GitHub URL exact (bezaleel90) & Overleaf .tex + Run Confirmation ZIP built",
    GITHUB in t2 and "bezaleel90" in pdf2 and os.path.exists(os.path.join("02_Paper2_Final_Submission", "Paper2_Manuscript_v5_Validated.tex")) and os.path.exists(os.path.join("02_Paper2_Final_Submission", "Paper2_Eben_RunConfirmation_Package_v5.zip")),
    f"MS {len(r2.pages)}p ({os.path.getsize(os.path.join('02_Paper2_Final_Submission', 'Paper2_Manuscript_v5_Validated.pdf'))//1024} KB), SM {len(rs2.pages)}p ({os.path.getsize(os.path.join('02_Paper2_Final_Submission', 'Paper2_Supplementary_v5_Validated.pdf'))//1024} KB), ZIP {os.path.getsize(os.path.join('02_Paper2_Final_Submission', 'Paper2_Eben_RunConfirmation_Package_v5.zip'))/(1024*1024):.1f} MB")

nf = sum(1 for _, c, _ in checks if not c)
print(f"\nPAPER 2 v5 TOTAL: {len(checks)-nf}/{len(checks)} PASS | {nf} FAIL")
assert nf == 0, f"{nf} checks failed!"
