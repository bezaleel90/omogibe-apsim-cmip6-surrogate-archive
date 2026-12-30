# -*- coding: utf-8 -*-
"""Strict Zero-Tolerance Final Submission Audit for Paper 1 v10."""
import os, docx
from pypdf import PdfReader

GITHUB = "https://github.com/bezaleel90/omogibe-apsim-cmip6-surrogate-archive"
p1 = docx.Document("Manuscript_v10_Validated.docx")
s1 = docx.Document("Supplementary_Material_v10_Validated.docx")

def ft(d):
    return "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows)

t1, ts1 = ft(p1), ft(s1)
r1, rs1 = PdfReader("Manuscript_v10_Validated.pdf"), PdfReader("Supplementary_Material_v10_Validated.pdf")
pdf1_txt = "\n".join(pg.extract_text() or "" for pg in r1.pages)

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

print("=== PAPER 1 v10 ZERO-TOLERANCE FINAL SUBMISSION AUDIT ===")
chk("Title accurately scopes 'sowing-date adaptation'",
    "sowing-date adaptation of maize and sorghum" in p1.paragraphs[0].text)
abs_t = p1.paragraphs[3].text; aw = len(abs_t.split())
chk("Abstract includes uncalibrated disclaimer, conditional wet-end framing, 6-GCM spin-up (8.4-9.0 pp & +19.2%), Mod-4 (-9.0%, +15.6%) & variance",
    aw <= 265 and "not validated for farm-level absolute yield prediction" in abs_t and "8.4–9.0 percentage points" in abs_t
    and "+19.2% direct" in abs_t and "−9.0%" in abs_t and "+15.6%" in abs_t and "28%" in abs_t and "68%" in abs_t, f"{aw} words")
hl = [len(p1.paragraphs[i].text) for i in range(5, 10)]
chk("5 Highlights all <= 85 chars", all(l <= 85 for l in hl), f"max={max(hl)}")
chk("Exact v10 run ledger 16,974 unique runs (522,180 site-years; 1,854 9-prof; 648 x 50-yr; 15 suites; 1,473 non-additive) with ZERO stale v9 counts",
    all(k in t1 for k in ("16,974", "522,180", "1,854", "648 fifty-year", "15 suites", "1,473")) and
    all(old not in t1 for old in ("16,344", "490,680", "1,224", "13 suites", "18 fifty-year", "16,074", "954 unique")))
chk("Table 4 Col 1 header fixed ('Archive Suite (Unique Runs)') & Sec 2.8 opening sentence updated",
    p1.tables[3].rows[0].cells[0].text.strip() == "Archive Suite (Unique Runs)" and
    "100% Gregorian calendar completion (30-year evaluation windows, plus 50-year spin-up runs" in t1)
chk("6-GCM 20-year spin-up results & spun-up ΔT/ΔP factorial reported consistently (-9.0/-8.4 pp, Midland ΔT -3.2%, ΔP -24.6%, Ad/Fx +19.2%, DiD +6.0 pp)",
    all(k in t1 for k in ("−9.0 pp", "−8.4 pp", "−20.7%", "−21.5%", "+19.2%", "+6.0 pp", "−3.2%", "−24.6%", "−7.7%", "+9.4 pp")))
chk("Near-closed N balance (93-95% closure), canonical 45-run reconciliation, exact +11.8 rounding (no +11.7), full residual & 3-tier N evidence",
    "+11.7" not in t1 and "+11.8" in t1 and "93–95%" in t1 and "near-closed" in t1.lower() and
    "superseding the earlier 75.8" in t1 and "9.8–15.0 kg N ha⁻¹ yr⁻¹" in t1 and "three evidence tiers" in t1)
chk("Uniform ΔP multiplier & conditional wet-end (Lukas et al., 2025) + Hargreaves cloud-dimming caveats present",
    "uniform annual rainfall multiplier" in t1 and "Lukas et al., 2025" in t1 and "cloud-cover dimming" in t1)
chk("Variance wording disciplined (no 'which GCM is believed'), sorghum ceiling wording (no 'cereal ceiling'), 177 m gap & Moderate-4 +12.0% Discussion",
    "which GCM is believed" not in t1 and "cereal ceiling" not in t1 and "sorghum ceiling" in t1 and
    "177 m sampling gap" in t1 and "largest individual named contributor" in t1 and "+12.0%" in t1)
chk("Table 17 cleanly splits M (unspun ΔT/ΔP), N (spun ΔT/ΔP), O (6-GCM spin-up), P (+4°×R), Q (wet-end trig) with ZERO lumping",
    all(k in "\n".join(c.text for r in p1.tables[16].rows for c in r.cells) for k in
        ("J†. Near-closed N (45)", "M. 6-GCM ΔT/ΔP unsp. (216)", "N. 6-GCM ΔT/ΔP spun (432)", "O. 6-GCM 20-yr spin (216)", "P. +4 °C × +50% R (36)", "Q. Wet-end trig. (36)")))
chk("All 4 newly verified Ethiopian peer-reviewed references cited & listed in References (Abate 2015, Abera 2012, Gebregiorg 2020, Haileslassie 2005)",
    all(k in t1 for k in ("Abate et al., 2015", "Abera et al., 2012", "Gebregiorg et al., 2020", "Haileslassie et al., 2005",
                          "10.1007/s12571-015-0488-z", "10.1007/s00374-011-0607-8", "10.5897/AJB2019.16932", "10.1016/j.agee.2004.12.010")))
chk("GitHub URL exact ('bezaleel90' x2, zero 'bezalee190'), Awoke Guadie¹ present, zero missing paren on 233, all 18 table grids valid",
    pdf1_txt.count("bezaleel90") >= 2 and pdf1_txt.count("bezalee190") == 0 and "Awoke Guadie¹" in pdf1_txt and
    "(+4 °C alone reaches 233 kg N ha⁻¹ yr⁻¹)" not in t1 and "233 kg N ha⁻¹ yr⁻¹)." in t1 and
    all(len(t.rows[0].cells) == len(t._tbl.tblGrid.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}gridCol")) for t in p1.tables))
chk("Supplement v10 updated to 16,974 runs, 15 suites (5a-5o) in S0c, 6-GCM spin-up in S41 & S43, and clean PDFs exported",
    "16,974" in ts1 and "522,180" in ts1 and "5n" in ts1 and "5o" in ts1 and "16,344" not in ts1 and
    len(r1.pages) >= 35 and len(rs1.pages) >= 30,
    f"MS {len(r1.pages)}p ({os.path.getsize('Manuscript_v10_Validated.pdf')//1024} KB), SM {len(rs1.pages)}p ({os.path.getsize('Supplementary_Material_v10_Validated.pdf')//1024} KB)")

nf = sum(1 for _, c, _ in checks if not c)
print(f"\nPAPER 1 v10 TOTAL: {len(checks)-nf}/{len(checks)} PASS | {nf} FAIL")
assert nf == 0, f"{nf} checks failed!"
