# -*- coding: utf-8 -*-
"""
Strict Zero-Tolerance Pre-Submission Audit for Companion Paper 2 Version 9
===========================================================================
Audits Paper2_Manuscript_v9_Validated.pdf, Paper2_Supplementary_v9_Validated.pdf,
and all 16 upgraded Q1 figures (02_Paper2_Final_Submission/Figures_Q1/*.png).
Exits non-zero on ANY failure.
"""
import os, re, sys
import numpy as np
from PIL import Image
import pypdf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SUB  = os.path.join(ROOT, "02_Paper2_Final_Submission")
MS_PDF  = os.path.join(SUB, "Paper2_Manuscript_v10_Validated.pdf")
SUP_PDF = os.path.join(SUB, "Paper2_Supplementary_v10_Validated.pdf")
FIG_DIR = os.path.join(SUB, "Figures_Q1")

def extract_pdf(p):
    r = pypdf.PdfReader(p)
    return "\n".join((pg.extract_text() or "") for pg in r.pages), len(r.pages)

ms_txt, ms_pp   = extract_pdf(MS_PDF)
sup_txt, sup_pp = extract_pdf(SUP_PDF)
ms_norm = " ".join(ms_txt.split())
sup_norm = " ".join(sup_txt.split())

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    tag = "PASS" if ok else "FAIL"
    print(f"  [{tag}] {name}" + (f" — {detail}" if detail else ""))

print("=== STRICT ZERO-TOLERANCE AUDIT: PAPER 2 v10 ===")

# 1. Abstract <= 250 words & ORCID & AI disclosure
m_abs = re.search(r"Abstract\s+(.*?)\s+Highlights", ms_norm, re.S)
abs_words = len(m_abs.group(1).split()) if m_abs else 999
check("1a. Abstract <= 250 words", abs_words <= 250, f"{abs_words} words")
check("1b. ORCID & AI disclosure present", ("0009-0006-2127-7609" in ms_txt) and ("Artificial intelligence disclosure" in ms_txt), "ORCID + AI disclosure verified")

# 2. Unique sequential Tables 1..11 (no duplicates)
tbl_caps = re.findall(r"Table\s+(\d+)\.", ms_txt)
check("2. Unique sequential Table 1..Table 11", tbl_caps == [str(i) for i in range(1, 12)], f"found={tbl_caps}")

# 3. Monotonic Results 3.1..3.8 (zero 3.5b)
res_secs = re.findall(r"\b(3\.\d+[a-z]?)\s+[A-Z]", ms_txt)
check("3. Monotonic Results sections 3.1..3.8", res_secs == [f"3.{i}" for i in range(1, 9)], f"found={res_secs}")

# 4. Zero stale table cross-references
stale_refs = [s for s in ["Table 10b", "Section 3.5b", "Sec. 3.5b"] if s in ms_txt]
check("4. Zero stale cross-references", not stale_refs, f"stale={stale_refs}")

# 5. Sole-author Paper 1 sync (AGS-2026-0810) & zero uncited Hengl
banned = [s for s in ["Tema et al.", "Guadie", "Zerga", "Boucika", "Hengl"] if s in ms_txt or s in sup_txt]
check("5. Sole-author Paper 1 sync (AGS-2026-0810) & zero Hengl", (not banned) and ("AGS-2026-0810" in ms_txt), f"banned={banned}")

# 6. Zero colloquial 'Paper 1' or draft version tags ('v9', 'v8', 'v6')
draft_hits = []
for pat, lbl in [(r"\bPaper 1\b", "Paper 1"), (r"\bv[1-9](?!\.\d)\b", "vN draft tag"), (r"\b18 metrics\b", "18 metrics")]:
    if re.search(pat, ms_norm) or re.search(pat, sup_norm):
        draft_hits.append(lbl)
check("6. Zero colloquial 'Paper 1', draft tags, or stale '18 metrics'", not draft_hits, f"found={draft_hits}")

# 7. Primary 6-GCM matched-30N headline full-basin maps & relative loss verified
v9_map_checks = [
    ("17,316" in ms_norm, "Primary 6-GCM Maize 30N 17,316 ha"),
    ("1,221" in ms_norm, "Primary 6-GCM Sorghum 30N 1,221 ha"),
    ("60,185" in ms_norm and "30.2%" in ms_norm, "Bias-immune Maize >=15% loss 60,185 ha (30.2%)"),
    ("7,110" in ms_norm and "7.9%" in ms_norm, "Bias-immune Sorghum >=15% loss 7,110 ha (7.9%)"),
    ("15,962" in ms_norm and "20,562" in ms_norm, "Model-choice map audit HGB 15,962 vs SVR 20,562 ha"),
    ("−6.1%" in ms_norm and "+1.4%" in ms_norm, "Highland maize -6.1% & sorghum +1.4% harmonized"),
]
bad7 = [lbl for ok, lbl in v9_map_checks if not ok]
check("7. Primary 6-GCM matched-30N maps, relative loss & model-choice audit", not bad7, "all primary 6-GCM map metrics synced" if not bad7 else f"missing={bad7}")

# 8. Rigorous v9 ML audits verified (same-model ablation, mapped-class, de-meaned LOGO, 5-part block CV, equal tuning, Lowland sync)
v9_ml_checks = [
    ("0.840" in ms_norm and "499" in ms_norm and "0.889" in ms_norm and "1,106" in ms_norm, "Same-model HGB ablation exact Table 3 sync"),
    ("0.963" in ms_norm and "0.704" in ms_norm, "Direct mapped-class I(p>=0.30) Primary Ens-5 5-Block ROC 0.963 / F1 0.704"),
    ("0.638" in ms_norm and "0.420" in ms_norm and "Table 7: 0.948" in ms_norm, "De-meaned LOGO 0.638 / 0.420 & raw 0.936 [Table 7: 0.948] sync"),
    ("0.652" in ms_norm and "0.705" in ms_norm, "Repeated 5-partition spatial-block CV (0.652 / 0.705)"),
    ("0.008" in ms_norm and "Equal-effort" in ms_norm, "Equal-effort nested tuning across all 5 families"),
    ("P100–P104" in ms_norm and "P105–P119" in ms_norm and "−20.4%" in ms_norm, "Harmonized 5 rift-floor / 15 upper-Lowland split"),
    ("37159" in ms_norm and "three-class Risk–AOA decision zones" in ms_norm and "(aggr_)" not in ms_norm, "Abera 37159, Fig 12 three-class caption, zero stray (aggr_)"),
]
bad8 = [lbl for ok, lbl in v9_ml_checks if not ok]
check("8. Same-model ablation, mapped-class, de-meaned LOGO, 5-part CV & Lowland sync", not bad8, "all v9 ML rigor upgrades verified" if not bad8 else f"missing={bad8}")

# 9. Biophysical & code-level sync
bio_checks = [
    ("1.25 g MJ" in ms_norm, "Sorghum RUE = 1.25"),
    ("50–100" in ms_norm, "SoilGrids 50–100 cm layer"),
    ("337 kg" in ms_norm, "Sorghum RMSE 337"),
    ("0.35" in ms_norm, "ECE [0.2, 0.35) bin"),
    ("33.9 km" in ms_norm and "70.5 km" in ms_norm, "5-block km distances"),
    ("convex hull" in ms_norm, "Voronoi convex-hull contiguity"),
    ("3.8 plants" in ms_norm, "APSIM planting density"),
]
bad9 = [lbl for ok, lbl in bio_checks if not ok]
check("9. Biophysical, spatial-block km & code-level sync", not bad9, "all biophysical & geometric checks synced" if not bad9 else f"missing={bad9}")

# 10. Figures 1..13 & Supplement Figs S1..S3 + Tables S1..S12
mfigs = re.findall(r"Fig\.\s+(\d+)\.", ms_txt)
sfigs = re.findall(r"Fig\.\s+(S\d+)\.", sup_txt)
stbls = re.findall(r"Table\s+(S\d+)\.", sup_txt)
check("10a. Main figures Fig. 1..Fig. 13", mfigs == [str(i) for i in range(1, 14)], f"found={mfigs}")
check("10b. Supplement Figs S1..S3 & Tables S1..S12", sfigs == ["S1", "S2", "S3"] and stbls == [f"S{i}" for i in range(1, 13)], f"sfigs={sfigs}, stbls={stbls}")

# 11. Zero 10-pixel edge-ink touches across all 16 PNGs
pngs = sorted(f for f in os.listdir(FIG_DIR) if f.endswith(".png"))
edge_fails = []
for fn in pngs:
    arr = np.array(Image.open(os.path.join(FIG_DIR, fn)).convert("RGB"))
    nw = (arr < 245).any(axis=2)
    t, b, l, r = nw[:10, :].any(), nw[-10:, :].any(), nw[:, :10].any(), nw[:, -10:].any()
    if any([t, b, l, r]):
        edge_fails.append(f"{fn}(T={t},B={b},L={l},R={r})")
check("11. Zero 10-pixel edge-ink touches (all 16 PNGs)", len(pngs) == 16 and not edge_fails, f"pngs={len(pngs)}, fails={edge_fails}")

passed = sum(1 for _, ok, _ in checks if ok)
print(f"\nSUMMARY: {passed}/{len(checks)} CHECKS PASSED (Main={ms_pp} pp, Supp={sup_pp} pp)")
sys.exit(0 if passed == len(checks) else 1)
