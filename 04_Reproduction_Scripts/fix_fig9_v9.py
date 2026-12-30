# -*- coding: utf-8 -*-
"""Regenerate Fig 9 (v9) with clean stacked 2-row bottom legend so ZERO text clips at page margins."""
import numpy as np
np.long = np.int64; np.ulong = np.uint64
import pandas as pd
import rasterio
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RBFInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans", "Arial"],
    "font.size": 9.1, "axes.edgecolor": "#262626", "axes.linewidth": 0.85,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": "#E2E6EA", "grid.linewidth": 0.65,
    "legend.frameon": False, "savefig.dpi": 300, "pdf.fonttype": 42,
})

h6   = pd.read_csv(r"P1_Diagnostics_v6\P1_v6_6GCM_HistBaselines_2880runs.csv")
fco2 = pd.read_csv(r"P1_Diagnostics_v5\P1_v5_6GCM_TransientCO2_2880runs.csv")
ref_tif = r"ml research\ML_Outputs\V5_Canonical_3984\Rasters_250m\V5Clean_250m_Maize_Dekalb_XL82_adapted_baseline_Yield_kgha.tif"
stack_p = r"OmoGibe_Manuscript_Repo\01_data\inputs\spatial_and_soil\OmoGibe_FullBasin_ML_Covariate_Stack.tif"
full_base = pd.read_csv(r"ml research\ML_Outputs\OmoGibe_V6_Canonical_4320_Base.csv")
p60_cov = full_base[full_base.Scenario=="baseline"][["Profile_ID","lon","lat","elevation_m","Soil_Mean_OC_pct"]].drop_duplicates("Profile_ID").sort_values("Profile_ID")

with rasterio.open(ref_tif) as ref, rasterio.open(stack_p) as st:
    H9, W9 = ref.height // 3, ref.width // 3
    ref_b9 = ref.read(1, out_shape=(H9, W9)); nodata9 = ref.nodata; bounds9 = ref.bounds
    g_elev9 = st.read(28, out_shape=(H9, W9))
    g_oc9   = np.nanmean(np.stack([st.read(b, out_shape=(H9, W9)) for b in (11, 12, 24, 25)], axis=0), axis=0) / 10.0

valid9 = (ref_b9 != nodata9) & np.isfinite(ref_b9) & np.isfinite(g_elev9)
bad_oc = valid9 & (~np.isfinite(g_oc9))
if bad_oc.any(): g_oc9[bad_oc] = float(p60_cov["Soil_Mean_OC_pct"].median())

extent9 = [bounds9.left, bounds9.right, bounds9.bottom, bounds9.top]
xs9 = np.linspace(bounds9.left, bounds9.right, W9); ys9 = np.linspace(bounds9.top, bounds9.bottom, H9)
XX9, YY9 = np.meshgrid(xs9, ys9)
basin_smooth9 = gaussian_filter(valid9.astype(np.float32), sigma=0.8)

lon_m, lon_s = p60_cov.lon.mean(), p60_cov.lon.std()
lat_m, lat_s = p60_cov.lat.mean(), p60_cov.lat.std()
elv_m, elv_s = p60_cov.elevation_m.mean(), p60_cov.elevation_m.std()
oc_m,  oc_s  = p60_cov.Soil_Mean_OC_pct.mean(), p60_cov.Soil_Mean_OC_pct.std()

X60_tps = np.column_stack([
    (p60_cov.lon.values - lon_m) / lon_s, (p60_cov.lat.values - lat_m) / lat_s,
    0.65 * (p60_cov.elevation_m.values - elv_m) / elv_s, 0.35 * (p60_cov.Soil_Mean_OC_pct.values - oc_m) / oc_s,
])
Xpix_tps = np.column_stack([
    (XX9[valid9] - lon_m) / lon_s, (YY9[valid9] - lat_m) / lat_s,
    0.65 * (g_elev9[valid9] - elv_m) / elv_s, 0.35 * (g_oc9[valid9] - oc_m) / oc_s,
])

def interp_full_basin(vals60, lo_clip, hi_clip, smooth_rbf=1.2):
    rbf = RBFInterpolator(X60_tps, vals60, kernel="thin_plate_spline", smoothing=smooth_rbf)
    pred = np.clip(rbf(Xpix_tps), lo_clip, hi_clip)
    grid = np.full((H9, W9), np.nan, dtype=np.float32); grid[valid9] = pred
    wm = valid9.astype(np.float32)
    gs = gaussian_filter(np.where(valid9, grid, 0.0), sigma=1.0) / np.maximum(gaussian_filter(wm, sigma=1.0), 1e-6)
    grid[valid9] = np.clip(gs[valid9], lo_clip, hi_clip)
    return grid

div_q1 = LinearSegmentedColormap.from_list("q1_terracotta_navy",
    ["#8E2E1D", "#B5432E", "#E3A494", "#F7F7F5", "#8EB4D0", "#2B6A94", "#16354D"], N=256)

h369_p = h6[h6.CO2_ppm==369].groupby(["Crop_N","Management","Profile_ID"])["Hist_Yield"].mean().unstack("Management")
f936_p = fco2[fco2.Scenario=="ssp585_end"].groupby(["Crop_N","Management","Profile_ID"])["Mean_Yield"].mean().unstack("Management")

v_maize_h = h369_p.loc["Maize_30N"]["adapted"].reindex(p60_cov.Profile_ID).values
v_maize_d = (f936_p.loc["Maize_30N"]["adapted"] - f936_p.loc["Maize_30N"]["fixed"]).reindex(p60_cov.Profile_ID).values
v_sorgh_h = h369_p.loc["Sorghum_30N"]["adapted"].reindex(p60_cov.Profile_ID).values
v_sorgh_d = (f936_p.loc["Sorghum_30N"]["adapted"] - f936_p.loc["Sorghum_30N"]["fixed"]).reindex(p60_cov.Profile_ID).values

fig, axes = plt.subplots(2, 2, figsize=(11.2, 11.1), gridspec_kw={"hspace": 0.27, "wspace": 0.36})
specs9 = [
    (axes[0,0], "a", "Maize (30 N): 6-GCM Historical (369 ppm)",
     v_maize_h, interp_full_basin(v_maize_h, 900, 6300, 1.0), "YlGnBu", 1000, 6200, "Mean grain yield (kg ha⁻¹)", False),
    (axes[0,1], "b", "Maize (30 N): SSP5-8.5 + 936 ppm (Adapted − Fixed)",
     v_maize_d, interp_full_basin(v_maize_d, -1300, 1700, 1.4), div_q1, -1200, 1600, "Adapted − Fixed yield (kg ha⁻¹)", True),
    (axes[1,0], "c", "Sorghum (30 N): 6-GCM Historical (369 ppm)",
     v_sorgh_h, interp_full_basin(v_sorgh_h, 900, 4900, 1.0), "YlGnBu", 1000, 4800, "Mean grain yield (kg ha⁻¹)", False),
    (axes[1,1], "d", "Sorghum (30 N): SSP5-8.5 + 936 ppm (Adapted − Fixed)",
     v_sorgh_d, interp_full_basin(v_sorgh_d, -650, 650, 1.4), div_q1, -600, 600, "Adapted − Fixed yield (kg ha⁻¹)", True),
]
for ax, lt, ttl, vals60, grid2d, cmap, vmin, vmax, cblab, is_diff in specs9:
    im = ax.imshow(grid2d, extent=extent9, origin="upper", cmap=cmap, vmin=vmin, vmax=vmax, zorder=2)
    if is_diff:
        wm9 = valid9.astype(np.float32)
        g_zc = gaussian_filter(np.where(valid9, grid2d, 0.0), sigma=5.0) / np.maximum(gaussian_filter(wm9, sigma=5.0), 1e-6)
        ax.contour(XX9, YY9, np.where(valid9, g_zc, np.nan), levels=[0.0], colors=["#262626"], linestyles="--", linewidths=1.0, zorder=3)
    ax.contour(XX9, YY9, basin_smooth9, levels=[0.5], colors=["#1A1A1A"], linewidths=0.95, zorder=4)
    ax.scatter(p60_cov.lon.values, p60_cov.lat.values, c=vals60, cmap=cmap, vmin=vmin, vmax=vmax, s=36, edgecolor="#111111", lw=0.75, zorder=5)
    cb = plt.colorbar(im, ax=ax, fraction=0.044, pad=0.03, shrink=0.86)
    cb.set_label(cblab, fontsize=8.4)
    if is_diff: cb.ax.axhline(0.0, color="#262626", lw=1.1, ls="--")
    ax.set_xlim(bounds9.left - 0.12, bounds9.right + 0.12); ax.set_ylim(bounds9.bottom - 0.12, bounds9.top + 0.15)
    ax.set_xlabel("Longitude (°E)", fontsize=8.6); ax.set_ylabel("Latitude (°N)", fontsize=8.6)
    ax.grid(True, alpha=0.32, zorder=0)
    ax.set_title(f"({lt})  {ttl}", loc="center", pad=10, fontsize=9.35, fontweight="bold", color="#1A1A1A")

leg9 = [
    Line2D([0], [0], marker="o", color="w", markerfacecolor="#8EB4D0", markeredgecolor="#111111", markersize=6.2,
           label="60 APSIM simulation profiles (exact site means) on elevation- & OC-informed TPS visual surface"),
    Line2D([0], [0], color="#333333", lw=1.0, ls="--", label="Zero-difference contour (Adapted = Fixed)"),
]
fig.legend(handles=leg9, loc="lower center", ncol=1, bbox_to_anchor=(0.5, -0.045), fontsize=8.2)
fig.savefig("Fig9_Primary_6GCM_SpatialMap_v9_300dpi.png", dpi=300, bbox_inches="tight", pad_inches=0.14)
fig.savefig("Fig9_Primary_6GCM_SpatialMap_v9_300dpi.pdf", bbox_inches="tight", pad_inches=0.14)
plt.close(fig)
print("SAVED Fig9_Primary_6GCM_SpatialMap_v9_300dpi.png (clean stacked legend, zero clipping)!")
