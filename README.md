# Omo–Gibe Basin APSIM NextGen Climate-Sensitivity & Multi-Family ML Surrogate Archive

This repository provides the reproducible simulation summary archives, validation datasets, diagnostic outputs, high-resolution Q1 figures, Python reproduction scripts, and representative APSIM NextGen templates for two companion studies across the Omo–Gibe River Basin, southwestern Ethiopia (60 elevation-stratified soil–climate profiles spanning 365–3,428 m a.s.l.). Unpublished manuscript and supplementary text files (`.docx`, `.pdf`, `.tex`) are intentionally withheld from this public repository during peer review.

1. **Paper 1 (v11 — Submitted to *The Journal of Agricultural Science*, Manuscript ID `AGS-2026-0810`):**
   *Elevation-dependent climate impacts and sowing-date adaptation of rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin*
   - **Author:** Wallelgn Melese Tema (ORCID: `0009-0006-2127-7609`)
   - **16,974 unique APSIM NextGen simulations (16,326 thirty-year runs + 648 fifty-year spin-up runs = 522,180 simulated site-years; 100% completion)** + 1,473 non-additive daily-logging re-executions, led by individual-GCM model-by-model pairing under transient SSP CO₂ (369 → 575 / 936 ppm) at matched nitrogen supply (30 kg N ha⁻¹), with unspun (216 runs) and 20-year spun-up (432 runs) six-GCM ΔT vs. ΔP factorials, a complete 216-run six-GCM 20-year SOM spin-up fixed-vs-adapted benchmark, near-closed N mass balance (93–95% closure) including active denitrification (`DenitrifiedN`), wet-end (`ACCESS-CM2`) and moderate (`MRI-ESM2-0`) onset-threshold tests, and Leave-One-GCM-Out / Moderate-4 uncertainty checks.
   - Archived outputs: `01_Paper1_APSIM_Sensitivity_v11/Diagnostics_CSVs/` and `01_Paper1_APSIM_Sensitivity_v11/Figures_Q1/` (13 main + 10 supplementary Q1 figures on the shared Crameri/Okabe–Ito companion design system).

2. **Paper 2 (v10 — Five-Family ML Emulation, Primary 6-GCM Matched-30N Risk Zoning & Rigorous Spatial Validation):**
   *Spatial upscaling and yield-shortfall risk zoning for rainfed maize and sorghum in Ethiopia’s Omo–Gibe Basin*
   - **Authors:** Wallelgn Melese Tema (ORCID: `0009-0006-2127-7609`) and Eben Afrifa-Yamoah
   - Benchmarks **five distinct machine-learning families** (`HGB`, `RF`, `ET`, `SVR`, `MLP`) plus `Ens-5` across paired 4,320-run APSIM NextGen archives: (i) the **primary individual-GCM transient-CO₂ (`369 → 575/936 ppm`) matched-30 kg N ha⁻¹ archive** and (ii) the canonical six-cultivar ensemble-mean archive (`30 N` maize, `0 N` sorghum). Includes repeated 5-partition spatial-block CV, equal-effort nested tuning across all five families (`|ΔR²| ≤ 0.008`), unconfounded same-model-class (`HGB` and `RF`) 4×4 proxy ablation, direct mapped-class `I(p_shortfall ≥ 0.30)` validation, within-profile de-meaned LOGO climate-anomaly skill (`R² = 0.638`, `ΔY r = 0.886`), and **full-basin Primary 6-GCM transient-CO₂ matched-30 N `Ens-5` risk maps** (LOO climate audit `r = 0.903–0.998`) inside the 60-profile Meyer–Pebesma AOA (`17,316 ha [8.7%]` 30 N maize vs. `1,221 ha [1.4%]` 30 N sorghum at `τ = 0.30`; bias-immune `≥15%` yield-loss exposure `30.2% vs. 7.9%`), audited across `HGB`, `SVR`, and `Ens-5`.
   - Archived outputs: `02_Paper2_ML_Spatial_Upscaling_v10/Diagnostics_CSVs/` and `02_Paper2_ML_Spatial_Upscaling_v10/Figures_Q1/` (13 main + 3 supplementary Q1 figures).

## Software Environment
- **Crop simulator:** APSIM NextGen `build 2026.11.8146.0` (https://www.apsim.info/)
- **Python:** Python 3.12 (`numpy`, `pandas`, `scipy 1.18.0`, `scikit-learn 1.9.0`, `statsmodels 0.14.6`, `matplotlib`, `rasterio`, `netCDF4`, `python-docx`, `pypdf`)

## Repository Structure
- `01_Paper1_APSIM_Sensitivity_v11/` — Verified diagnostic CSVs (unspun & 20-year spun-up 6-GCM ΔT/ΔP factorials, full 6-GCM 20-year spin-up fixed-vs-adapted benchmark, near-closed N balance with active denitrification & 30-yr SOM drift, half-SOM `0.50 × OC`, MRI & ACCESS onset-threshold checks, LOGO / Moderate-4 GCM sensitivity, CHIRTS `>35 °C`, 36-cell pre/post-EQM audit, primary 6-GCM variance decomposition, Highland `2,200/2,400/2,600 m` cutoffs) and 23 Q1 figures.
- `02_Paper2_ML_Spatial_Upscaling_v10/` — Five-model canonical & primary 6-GCM transient-CO₂ matched-30N benchmarks, 5-partition repeated block CV, equal-effort tuning, unconfounded same-model proxy ablation, direct mapped-class validation, de-meaned LOGO climate-anomaly skill, Primary 6-GCM MapSPAM AOA exposure & HGB/SVR/Ens-5 map audit CSVs + 16 Q1 figures (13 main + 3 supplementary).
- `03_Canonical_Datasets_and_Templates/` — Canonical 4,320-run summary archive (`OmoGibe_V6_Canonical_4320_Base.csv`), 1,200-record empirical evaluation dataset (CIMMYT TAMASA 2016 `n = 329`, CSA 1996–2022, HarvestStat Africa v1.2), master validation statistics, and representative APSIM NextGen `.apsimx` templates.
- `04_Reproduction_Scripts/` — End-to-end Python scripts for APSIM diagnostics, 5-family ML training, shared Crameri/Okabe–Ito visualization, document compilation, and zero-tolerance consistency audits.

## External Public Input Datasets (Not Duplicated Due to Size)
All gridded raw forcing and geospatial inputs are publicly available from their official archives:
- **CHIRPS v2.0** (0.05° daily rainfall, 1985–2014): https://data.chc.ucsb.edu/products/CHIRPS-2.0/
- **CHIRTS v1.0** (0.05° daily Tmax, 1985–2014): https://data.chc.ucsb.edu/products/CHIRTSdaily/
- **ERA5-Land** (0.1° daily Tmin): https://cds.climate.copernicus.eu/
- **NASA NEX-GDDP-CMIP6** (0.25° daily GCMs): https://www.nccs.nasa.gov/services/data-collections/land-based-products/nex-gddp-cmip6
- **SoilGrids v2.0** (1 km soil profiles): https://soilgrids.org/
- **MapSPAM 2020 V2R0** (IFPRI, 2024): https://doi.org/10.7910/DVN/SWPENT

## License
Code and reproduction scripts are released under the MIT License; figures and derived summary tables are shared under CC-BY-4.0 for peer review and academic reuse.
