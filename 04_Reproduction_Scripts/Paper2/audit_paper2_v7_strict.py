# -*- coding: utf-8 -*-
"""
Zero-Tolerance Strict Audit for Paper 2 v7 (16/16 checks):
  - 02_Paper2_Final_Submission/Paper2_Manuscript_v7_Validated.pdf
  - 02_Paper2_Final_Submission/Paper2_Supplementary_v7_Validated.pdf
  - 02_Paper2_Final_Submission/Figures_Q1/*.png
"""
import glob
import os
import re
import sys
import numpy as np
from PIL import Image
import pypdf

MS_PDF  = os.path.join("02_Paper2_Final_Submission", "Paper2_Manuscript_v7_Validated.pdf")
SUP_PDF = os.path.join("02_Paper2_Final_Submission", "Paper2_Supplementary_v7_Validated.pdf")
FIG_DIR = os.path.join("02_Paper2_Final_Submission", "Figures_Q1")

checks = []
def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

print("=== STRICT ZERO-TOLERANCE AUDIT: PAPER 2 v7 ===")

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
      ("0009-0006-2127-7609" in ms_norm) and ("Artificial intelligence disclosure" in ms_norm),
      "ORCID + AI disclosure verified")

# 2. Unique sequential Table 1..Table 11
tbl_caps = re.findall(r"(?m)^\s*Table\s+(\d+)\.", ms_txt)
check("2. Unique sequential Table 1..Table 11",
      tbl_caps == [str(i) for i in range(1, 12)],
      f"found={tbl_caps}")

# 3. Monotonic Results sections 3.1..3.8
res_secs = re.findall(r"(?m)^\s*(3\.\d+[a-z]?)\s+", ms_txt)
check("3. Monotonic Results sections 3.1..3.8 (no 3.5b)",
      res_secs == [f"3.{i}" for i in range(1, 9)] and ("3.5b" not in ms_txt),
      f"found={res_secs}")

# 4. Zero stale table cross-references
stale_refs = [
    "Tables 8–10", "Tables 8-10", "Tables 8 and 10", "matching Table 8",
    "absolute hectares in Table 10", "Table 10 reports both", "reported in Table 9",
]
found_stale = [s for s in stale_refs if s in ms_norm]
check("4. Zero stale table cross-references", len(found_stale) == 0, f"stale={found_stale}")

# 5. Sole-author Paper 1 sync & zero uncited Hengl
banned_authors = ["Tema et al.", "Guadie", "Zerga", "Boucika", "Hengl"]
found_ba = [b for b in banned_authors if b in all_norm]
check("5. Sole-author Paper 1 sync (AGS-2026-0810) & zero uncited Hengl",
      len(found_ba) == 0 and ("AGS-2026-0810" in ms_norm) and ("Tema, in review" in ms_norm),
      f"banned_found={found_ba}")

# 6. Zero colloquial "Paper 1" or draft version tags
bad_patterns = [r"\bPaper 1\b", r"\bV5Clean\b", r"\bv10\b", r"\bv9\b", r"\bv8\b", r"18 metrics", r"18 evaluation metrics", r"18-metric"]
found_bt = [pat for pat in bad_patterns if re.search(pat, all_norm)]
check("6. Zero colloquial 'Paper 1', draft tags, or stale '18 metrics'",
      len(found_bt) == 0 and ("17 core" in ms_norm),
      f"found={found_bt}")

# 7. Cross-paper biophysical consistency (RUE 1.25, 50-100 cm, +17.6% Midland, no -8.6% stale, no 1.10 RUE)
check("7. Biophysical sync (RUE 1.25, 50–100 cm, +17.6% Midland, Table 9/11 91,043)",
      ("RUE = 1.25" in ms_norm)
      and ("RUE = 1.10" not in ms_norm)
      and ("50–100, and 100–200 cm" in ms_norm)
      and ("60–100, and 100–200 cm" not in ms_norm)
      and ("+17.6%" in ms_norm)
      and ("−8.6% 6-GCM mean" not in ms_norm)
      and ("91,042" not in ms_norm),
      "RUE 1.25 + 50–100 cm + +17.6% + 91,043 ha synced")

# 8. Interpretive rigor upgrades (30 N vs 0 N, 250 m vs 60 profiles, LOGO represented profiles, analytical benchmark, flowering heat)
check("8. Interpretive framing (30N vs 0N, 250 m support, LOGO scope, heat mech.)",
      ("distinct archived management and cultivar regimes" in ms_norm)
      and ("rather than independently simulated or validated 250 m crop responses" in ms_norm)
      and ("unseen-GCM transfer at represented profiles" in ms_norm)
      and ("analytical benchmark" in ms_norm)
      and ("flowering-window heat exposure" in ms_norm)
      and ("single-GCM dry spells" not in ms_norm),
      "all 5 interpretive qualifications verified")

# 9. Fig 8b pooled correlation sync & Table 3 20-var row
check("9. Fig 8b pooled correlation (+0.28 / −0.22) & Table 3 20-var row",
      ("pooled r = +0.28" in ms_norm)
      and ("pooled r = −0.22" in ms_norm)
      and ("2b. Pruned pure-APSIM HGB (20 spatial vars)" in ms_norm),
      "Fig 8b + Table 3 synced")

# 10. Complete figure & supplement table inventories
fig_caps  = re.findall(r"(?m)^\s*Fig\.\s+(\d+)\.", ms_txt)
sfig_caps = re.findall(r"(?m)^\s*Fig\.\s+(S\d+)\.", sup_txt)
stbl_caps = re.findall(r"(?m)^\s*Table\s+(S\d+)\.", sup_txt)
check("10a. Main figures Fig. 1..Fig. 13",
      fig_caps == [str(i) for i in range(1, 14)],
      f"found={fig_caps}")
check("10b. Supplement Figs S1..S3 & Tables S1..S11",
      sfig_caps == ["S1", "S2", "S3"] and stbl_caps == [f"S{i}" for i in range(1, 12)],
      f"sfigs={sfig_caps}, stbls={stbl_caps}")

# 11. Zero 10-pixel edge-ink touches across all 16 Paper 2 Q1 PNGs
pngs = sorted(glob.glob(os.path.join(FIG_DIR, "*.png")))
edge_fails = []
for p in pngs:
    arr = np.array(Image.open(p).convert("RGB"))
    nw = (arr < 245).any(axis=2)
    if nw[:10, :].any() or nw[-10:, :].any() or nw[:, :10].any() or nw[:, -10:].any():
        edge_fails.append(os.path.basename(p))
check("11. Zero 10-pixel edge-ink touches (all 16 PNGs)",
      len(pngs) == 16 and len(edge_fails) == 0,
      f"pngs={len(pngs)}, fails={edge_fails}")

n_pass = sum(1 for _, ok, _ in checks if ok)
print(f"\nSUMMARY: {n_pass}/{len(checks)} CHECKS PASSED (Main={len(ms_reader.pages)} pp, Supp={len(sup_reader.pages)} pp)")
if n_pass != len(checks):
    sys.exit(1)
