# -*- coding: utf-8 -*-
"""
One-command reproducible entry point for BOTH Omo-Gibe Basin companion manuscripts.
Run from the project root:
  python reproduce_all.py --audit          # Run strict zero-tolerance audits on Paper 1 & Paper 2
  python reproduce_all.py --paper1-figs    # Regenerate all 23 Paper 1 Q1 figures (13 main + 10 supp)
  python reproduce_all.py --paper2-figs    # Regenerate all 16 Paper 2 Q1 figures (13 main + 3 supp)
  python reproduce_all.py --sync-paper1    # Re-embed Paper 1 Q1 figures & export clean PDF
  python reproduce_all.py --build-paper2   # Rebuild Paper 2 v10 manuscript, supplement & zip
  python reproduce_all.py --all            # Run full figure regeneration, builds & strict audits
"""
import argparse, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))

def run_py(rel_script):
    cmd = [sys.executable, os.path.join(ROOT, rel_script)]
    print(f"\n>>> Running: {rel_script}", flush=True)
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        sys.exit(res.returncode)

def main():
    ap = argparse.ArgumentParser(description="Reproduce Omo-Gibe Basin companion manuscripts.")
    ap.add_argument("--audit",       action="store_true", help="Run Paper 1 & Paper 2 strict submission audits")
    ap.add_argument("--paper1-figs", action="store_true", help="Regenerate Paper 1 Main (1-13) & Supp (S1-S10) Q1 figures")
    ap.add_argument("--paper2-figs", action="store_true", help="Regenerate Paper 2 Main (1-13) & Supp (S1-S3) Q1 figures")
    ap.add_argument("--sync-paper1",  action="store_true", help="Re-embed Paper 1 Q1 figures and export Paper 1 PDF")
    ap.add_argument("--build-paper2", action="store_true", help="Build Paper 2 v10 manuscript, supplement & zip")
    ap.add_argument("--all",          action="store_true", help="Run full pipeline (figures + builds + audits)")
    args = ap.parse_args()

    if not any([args.audit, args.paper1_figs, args.paper2_figs, args.sync_paper1, args.build_paper2, args.all]):
        args.audit = True

    if args.all or args.paper1_figs:
        run_py(r"03_Scripts\Paper1\upgrade_paper1_q1_figures.py")
        run_py(r"03_Scripts\Paper1\upgrade_paper1_supp_figures.py")

    if args.all or args.sync_paper1:
        run_py(r"03_Scripts\Paper1\sync_paper1_v11_captions_and_reembed.py")
        subprocess.run([
            sys.executable, "-c",
            "import sys; sys.path.insert(0, r'03_Scripts\\Paper1'); "
            "import export_paper1_docx_to_pdf as ep; "
            "ep.docx_to_pdf_chrome(r'01_Paper1_Final_Submission\\Manuscript_v11_Validated.docx', "
            "r'01_Paper1_Final_Submission\\Manuscript_v11_Validated.pdf')"
        ], cwd=ROOT, check=True)

    if args.all or args.paper2_figs:
        run_py(r"03_Scripts\Paper2\upgrade_paper2_q1_figures.py")
        run_py(r"03_Scripts\Paper2\upgrade_paper2_supp_and_xai_maps.py")
        run_py(r"03_Scripts\Paper2\upgrade_paper2_v9_figures.py")

    if args.all or args.build_paper2:
        run_py(r"03_Scripts\Paper2\build_paper2_v10_final.py")

    if args.all or args.audit:
        run_py(r"03_Scripts\Paper1\audit_paper1_v11_strict.py")
        run_py(r"03_Scripts\Paper2\audit_paper2_v10_strict.py")
        print("\nALL STRICT SUBMISSION AUDITS PASSED (Paper 1: 10/10 | Paper 2 v10: 13/13)!")

if __name__ == "__main__":
    main()
