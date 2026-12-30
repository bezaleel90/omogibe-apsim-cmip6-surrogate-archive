# Omo–Gibe Basin APSIM NextGen Climate-Sensitivity & Multi-Family ML Surrogate Archive

This repository provides the reproducible simulation summary archives, validation datasets, diagnostic outputs, Python scripts, representative APSIM NextGen templates, and companion manuscripts (Word `.docx`, compiled `.pdf`, and LaTeX `.tex`) for two linked studies across the Omo–Gibe River Basin, southwestern Ethiopia (60 elevation-stratified soil–climate profiles spanning 365–3,428 m a.s.l.):

1. **Paper 1 (v9 — Process-Based Sensitivity Assessment):**
   *Climate-change impacts and adaptation of maize and sorghum across agro-ecological zones of the Omo-Gibe Basin, Ethiopia: an elevation-stratified APSIM NextGen sensitivity assessment*
   - Wallelgn Melese Tema, Awoke Guadie, Abdulatif Zerga, and Hamid Boucika
   - **16,344 unique APSIM NextGen simulations (16,326 thirty-year runs + 18 fifty-year spin-up runs = 490,680 simulated site-years; 100% completion)** + 1,473 non-additive daily-logging re-executions, led by individual-GCM model-by-model pairing under transient SSP CO₂ (369 → 575 / 936 ppm) at matched nitrogen supply (30 kg N ha⁻¹), with a 216-run six-GCM ΔT vs. ΔP delta-perturbation factorial, true closed N mass balance including active denitrification (`DenitrifiedN`), 20-year SOM spin-up check, wet-end (`ACCESS-CM2`) and moderate (`MRI-ESM2-0`) onset-threshold tests, and Leave-One-GCM-Out / Moderate-4 uncertainty checks.
   - Files: `01_Paper1_APSIM_Sensitivity_v9/Manuscripts/Manuscript_v9_Validated.{docx,pdf}` and `Supplementary_Material_v9_Validated.{docx,pdf}`.

2. **Paper 2 (v4 — Five-Family ML Emulation & Spatial Risk Zoning):**
   *Spatial Upscaling and Yield-Shortfall Risk Zoning of Process-Based Maize and Sorghum Simulations Across the Omo–Gibe Basin, Ethiopia*
   - Wallelgn Melese Tema and Eben Afrifa-Yamoah
   - Benchmarks **five genuinely distinct machine-learning model families** (`HGB`, `RF`, `ET`, `SVR`, `MLP`) plus two ensembles (`Ens-5`, `HGB+ET`) across 18 metrics and a four-tier spatial validation hierarchy (5-block contiguous spatial-block CV, 60-profile LOPO-CV, 12-profile unseen hold-out, and leaky random 8-fold CV), bounded by a 60-profile Meyer–Pebesma Area of Applicability (86.9% of basin area; >93.9% of MapSPAM 2020 V2R0 cropland) and reconciled against full 30-year individual-GCM runs.
   - Files: `02_Paper2_ML_Spatial_Upscaling_v4/Manuscripts/Paper2_Manuscript_v4_Validated.{docx,pdf,tex}` and `Paper2_Supplementary_v4_Validated.{docx,pdf}`.

## Software Environment
- **Crop simulator:** APSIM NextGen `build 2026.11.8146.0` (https://www.apsim.info/)
- **Python:** Python 3.12 (`numpy`, `pandas`, `scipy 1.18.0`, `scikit-learn 1.9.0`, `statsmodels 0.14.6`, `matplotlib`, `rasterio`, `netCDF4`, `python-docx`, `pypdf`)

## Repository Structure
- `01_Paper1_APSIM_Sensitivity_v9/` — Final Paper 1 v9 manuscripts (`.docx`, `.pdf`), supplementary material (`Tables S0–S49`), verified diagnostic CSVs (6-GCM ΔT/ΔP factorial, closed N balance with active denitrification & 30-yr SOM drift, 20-year spin-up, half-SOM `0.50 × OC`, MRI & ACCESS onset-threshold checks, LOGO / Moderate-4 GCM sensitivity, CHIRTS `>35 °C`, 36-cell pre/post-EQM audit, primary 6-GCM variance decomposition, Highland `2,200/2,400/2,600 m` cutoffs), and 300-DPI figures.
- `02_Paper2_ML_Spatial_Upscaling_v4/` — Final Paper 2 v4 manuscripts (`.docx`, `.pdf`, `.tex`), supplementary material, 5-model benchmark/bootstrap/change-signal/ablation/AOA CSVs, and 300-DPI figures.
- `03_Canonical_Datasets_and_Templates/` — Canonical 4,320-run summary archive (`OmoGibe_V6_Canonical_4320_Base.csv`), 1,200-record empirical evaluation dataset (CIMMYT TAMASA 2016 `n = 329`, CSA 1996–2022, HarvestStat Africa v1.2), master validation statistics, and representative APSIM NextGen `.apsimx` templates.
- `04_Reproduction_Scripts/` — End-to-end Python scripts for APSIM execution, diagnostics, 5-family ML training, figure rendering, document compilation, and zero-tolerance consistency audits.

## External Public Input Datasets (Not Duplicated Due to Size)
All gridded raw forcing and geospatial inputs are publicly available from their official archives:
- **CHIRPS v2.0** (0.05° daily rainfall, 1985–2014): https://data.chc.ucsb.edu/products/CHIRPS-2.0/
- **CHIRTS v1.0** (0.05° daily Tmax, 1985–2014): https://data.chc.ucsb.edu/products/CHIRTSdaily/
- **ERA5-Land** (0.1° daily Tmin): https://cds.climate.copernicus.eu/
- **NASA NEX-GDDP-CMIP6** (0.25° daily GCMs): https://www.nccs.nasa.gov/services/data-collections/land-based-products/nex-gddp-cmip6
- **SoilGrids v2.0** (1 km soil profiles): https://soilgrids.org/
- **MapSPAM 2020 V2R0** (IFPRI, 2024): https://doi.org/10.7910/DVN/SWPENT

## License
Code and reproduction scripts are released under the MIT License; manuscripts, figures, and derived summary tables are shared under CC-BY-4.0 for peer review and academic reuse.
