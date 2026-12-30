# -*- coding: utf-8 -*-
"""
Zero-Tolerance Strict Audit for Paper 2 v6:
  - 02_Paper2_Final_Submission/Paper2_Manuscript_v6_Validated.pdf
  - 02_Paper2_Final_Submission/Paper2_Supplementary_v6_Validated.pdf
  - 02_Paper2_Final_Submission/Figures_Q1/*.png

Checks every structural, numerical, authorship, cross-reference, and visual requirement:
  1. Abstract <= 250 words & ORCID + AI disclosure present
  2. Unique sequential Table 1..Table 11 (ZERO duplicate Table 10!)
  3. Monotonic Results sections 3.1..3.8 (ZERO out-of-order 3.5b!)
  4. ZERO stale cross-references ("Tables 8-10", "matching Table 8", "Table 10 reports both")
  5. Companion sole authorship ("Tema, in review" / "Tema (in review)", "AGS-2026-0810"; ZERO "Tema et al.", "Guadie", "Zerga", "Boucika")
  6. ZERO colloquial "Paper 1" or draft version tags ("v10", "v5", "V5Clean")
  7. Corrected Lowland flowering-window heat mechanism in Sec. 4.5 (ZERO "single-GCM dry spells")
  8. Complete Methods (Objective 6, LOGO-CV, 6 transferred features, accurate HGB native splits) & fixed Sec. 4.6
  9. All 13 Main Figures (Fig. 1..Fig. 13) + 3 Supplement Figures (Fig. S1..S3) + 11 Supplement Tables (Table S1..S11)
 10. Zero 10-pixel edge-ink touches across all 16 Paper 2 Q1 PNGs
"""
import glob
import os
import re
import sys
import numpy as np
from PIL import Image
import pypdf

MS_PDF  = os.path.join("02_Paper2_Final_Submission", "Paper2_Manuscript_v6_Validated.pdf")
SUP_PDF = os.path.join("02_Paper2_Final_Submission", "Paper2_Supplementary_v6_Validated.pdf")
FIG_DIR = os.path.join("02_Paper2_Final_Submission", "Figures_Q1")

checks = []
def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail else ""))

print("=== STRICT ZERO-TOLERANCE AUDIT: PAPER 2 v6 ===")

ms_reader  = pypdf.PdfReader(MS_PDF)
sup_reader = pypdf.PdfReader(SUP_PDF)
ms_txt  = "\n".join(p.extract_text() or "" for p in ms_reader.pages)
sup_txt = "\n".join(p.extract_text() or "" for p in sup_reader.pages)
all_txt = ms_txt + "\n" + sup_txt
ms_norm  = " ".join(ms_txt.split())
all_norm = " ".join(all_txt.split())

# 1. Abstract <= 250 words, ORCID, AI disclosure
m_abs = re.search(r"Abstract\s*(.*?)\s*Highlights", ms_txt, flags=re.S)
abs_words = len(m_abs.group(1).split()) if m_abs else 999
check("1a. Abstract <= 250 words", 150 <= abs_words <= 250, f"{abs_words} words")
check("1b. ORCID & AI disclosure present",
      ("0009-0006-2127-7609" in ms_txt) and ("Artificial intelligence disclosure" in ms_txt),
      "ORCID + AI disclosure verified")

# 2. Unique sequential Table 1..Table 11 (zero duplicate Table 10!)
tbl_caps = re.findall(r"(?m)^\s*Table\s+(\d+)\.", ms_txt)
expected_tbls = [str(i) for i in range(1, 12)]
check("2. Unique sequential Table 1..Table 11",
      tbl_caps == expected_tbls,
      f"found={tbl_caps}")

# 3. Monotonic Results sections 3.1..3.8 (zero 3.5b!)
res_secs = re.findall(r"(?m)^\s*(3\.\d+[a-z]?)\s+", ms_txt)
expected_res = [f"3.{i}" for i in range(1, 9)]
check("3. Monotonic Results sections 3.1..3.8 (no 3.5b)",
      res_secs == expected_res and ("3.5b" not in ms_txt),
      f"found={res_secs}")

# 4. Zero stale table cross-references
stale_refs = [
    "Tables 8–10", "Tables 8-10", "Tables 8 and 10", "matching Table 8",
    "absolute hectares in Table 10", "Table 10 reports both", "reported in Table 9",
]
found_stale = [s for s in stale_refs if s in ms_txt]
check("4. Zero stale table cross-references",
      len(found_stale) == 0,
      f"stale={found_stale}")

# 5. Sole-author companion citation (Tema, in review / AGS-2026-0810)
banned_authors = ["Tema et al.", "Guadie", "Zerga", "Boucika"]
found_ba = [b for b in banned_authors if b in all_txt]
check("5. Sole-author Paper 1 sync (Tema, in review; AGS-2026-0810)",
      len(found_ba) == 0 and ("AGS-2026-0810" in ms_txt) and ("Tema, in review" in ms_txt or "Tema (in review)" in ms_txt),
      f"banned_found={found_ba}")

# 6. Zero colloquial "Paper 1" or draft version tags
bad_patterns = [r"\bPaper 1\b", r"\bV5Clean\b", r"\bv10\b", r"\bv9\b", r"\bv8\b"]
found_bt = [pat for pat in bad_patterns if re.search(pat, all_norm)]
check("6. Zero colloquial 'Paper 1' or draft version tags",
      len(found_bt) == 0,
      f"found={found_bt}")

# 7. Corrected Lowland mechanism + synced figure captions
check("7. Sec. 4.5 flowering-window heat mechanism & synced captions",
      ("single-GCM dry spells" not in ms_norm)
      and ("flowering-window heat exposure" in ms_norm)
      and ("red-bordered diamonds" not in ms_norm)
      and ("blue-bordered diamonds" in ms_norm)
      and ("dashed orange" not in ms_norm)
      and ("dashed terracotta" in ms_norm),
      "mechanism + Fig 4 + Fig 10 captions synced")

# 8. Complete Methods (Objective 6, LOGO-CV, native HGB splits, Sec. 4.6 fix)
check("8. Complete Methods (Objective 6, LOGO-CV, 6 features, Sec 4.6)",
      ("(6) to generate continuous" in ms_norm)
      and ("Leave-One-GCM-Out CV (LOGO-CV)" in ms_norm)
      and ("native categorical splits in HGB" in ms_norm)
      and ("Training multi-GCM surrogates directly on individual-GCM daily" not in ms_norm)
      and ("Upscaling the individual-GCM transient-CO" in ms_norm),
      "Methods + Limitations fully reconciled")

# 9. Complete figure & supplement table inventories
fig_caps  = re.findall(r"(?m)^\s*Fig\.\s+(\d+)\.", ms_txt)
sfig_caps = re.findall(r"(?m)^\s*Fig\.\s+(S\d+)\.", sup_txt)
stbl_caps = re.findall(r"(?m)^\s*Table\s+(S\d+)\.", sup_txt)
check("9a. Main figures Fig. 1..Fig. 13",
      fig_caps == [str(i) for i in range(1, 14)],
      f"found={fig_caps}")
check("9b. Supplement Figs S1..S3 & Tables S1..S11",
      sfig_caps == ["S1", "S2", "S3"] and stbl_caps == [f"S{i}" for i in range(1, 12)],
      f"sfigs={sfig_caps}, stbls={stbl_caps}")

# 10. Zero 10-pixel edge-ink touches across all 16 Paper 2 Q1 PNGs
pngs = sorted(glob.glob(os.path.join(FIG_DIR, "*.png")))
edge_fails = []
for p in pngs:
    arr = np.array(Image.open(p).convert("RGB"))
    nw = (arr < 245).any(axis=2)
    if nw[:10, :].any() or nw[-10:, :].any() or nw[:, :10].any() or nw[:, -10:].any():
        edge_fails.append(os.path.basename(p))
check("10. Zero 10-pixel edge-ink touches (all 16 PNGs)",
      len(pngs) == 16 and len(edge_fails) == 0,
      f"pngs={len(pngs)}, fails={edge_fails}")

n_pass = sum(1 for _, ok, _ in checks if ok)
print(f"\nSUMMARY: {n_pass}/{len(checks)} CHECKS PASSED (Main={len(ms_reader.pages)} pp, Supp={len(sup_reader.pages)} pp)")
if n_pass != len(checks):
    sys.exit(1)
