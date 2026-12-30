# -*- coding: utf-8 -*-
"""
Shared Companion Q1 Scientific Visualization Style System (Paper 1 & Paper 2).
Implements:
  - Nature/Elsevier print column widths (90 mm, 140 mm, 185 mm)
  - Locked semantic Okabe-Ito / editorial color palettes across BOTH companion papers
  - Exact Crameri (2020, Nature Communications) perceptual colormaps: batlow, bamako, lajolla, lipari, vik
  - Shared Omo-Gibe Basin map base renderer (EPSG:4326, aspect=1/cos(7 deg), uniform ticks, scale bar, north arrow)
  - Dual vector PDF (TrueType fonttype=42) + high-DPI PNG exporter & outside panel labeling
"""
import os
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.collections import PatchCollection
from matplotlib.ticker import FuncFormatter
import shapefile

STYLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "q1_pub.mplstyle")
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BASIN_SHP  = os.path.join(PROJECT_ROOT, "04_Data_and_Archives", "Geospatial_and_Core", "shapefile_extracted", "shapefile", "omo_gibe.shp")

# Print widths in inches (Elsevier / Nature standard)
W_SINGLE = 90.0 / 25.4    # 3.54 in
W_1P5    = 140.0 / 25.4   # 5.51 in
W_DOUBLE = 185.0 / 25.4   # 7.28 in
W_WIDE   = 190.0 / 25.4   # 7.48 in

# Locked semantic colors shared across Paper 1 and Paper 2
ZONE_COLORS = {
    "Lowland":  "#C84B31",   # terracotta / vermilion
    "Midland":  "#E09F3E",   # ochre / amber
    "Highland": "#2B5C8F",   # steel navy
    "Basin":    "#1F2937",   # charcoal
}
ZONE_MARKERS = {
    "Lowland":  "o",
    "Midland":  "s",
    "Highland": "^",
}
SCEN_COLORS = {
    "Historical":       "#64748B",  # slate
    "Baseline":         "#64748B",
    "SSP2-4.5":         "#0072B2",  # Okabe-Ito blue
    "SSP5-8.5 (350)":   "#D55E00",  # Okabe-Ito vermilion
    "SSP5-8.5 (936)":   "#009E73",  # Okabe-Ito bluish-green teal
    "SSP5-8.5 mid":     "#E69F00",  # amber
}
CROP_COLORS = {
    "Maize":   "#1B4F72",  # deep navy
    "Sorghum": "#C85A32",  # burnt sienna
}
MODEL_COLORS = {
    "HGB":    "#1B4F72",  # deep navy
    "RF":     "#009E73",  # teal
    "ET":     "#E09F3E",  # ochre
    "SVR":    "#0072B2",  # crisp blue
    "MLP":    "#8E5B9A",  # muted plum
    "Ens-5":  "#C84B31",  # terracotta red
    "HGB+ET": "#4A9386",  # sage
}
GREY = "#64748B"

# Exact Crameri (2020, Nature Communications) perceptual RGB anchor ramps (256-level LUTs)
_CRAMERI_STOPS = {
    "batlow": [
        "#011959", "#0C2C5D", "#154360", "#225B60", "#3B7059", "#5C814C",
        "#818C3F", "#AC933C", "#D5994E", "#F3A474", "#FBB7A2", "#FACCFA",
    ],
    "bamako": [
        "#003A47", "#0C4B4C", "#1F5D4B", "#3A6E45", "#5C7E3D", "#818C38",
        "#A79B38", "#CAA940", "#E5BC54", "#F6D373", "#FFE69C", "#FFF6C7",
    ],
    "lajolla": [
        "#FFFFCC", "#FCE39A", "#F6C26B", "#EC9F4A", "#DF7A3B", "#CD5635",
        "#B43934", "#922633", "#6B1B2E", "#461522", "#260F15", "#190C0E",
    ],
    "lipari": [
        "#031326", "#162A4C", "#363E68", "#5E4F77", "#875C77", "#AE6B6E",
        "#D07E62", "#E8995C", "#F4BA69", "#F7DC88", "#FAF2B3", "#FDFAD4",
    ],
    "vik": [
        "#001260", "#06337A", "#1E5B9A", "#4A88B8", "#82B4D4", "#BFD8E7",
        "#ECECEC", "#E9D1B9", "#DFAA80", "#CE7F4D", "#B25329", "#8B2C16", "#590007",
    ],
}

CMAPS = {}
for _name, _hexes in _CRAMERI_STOPS.items():
    CMAPS[_name] = LinearSegmentedColormap.from_list(f"crameri_{_name}", _hexes, N=256)
    CMAPS[_name + "_r"] = CMAPS[_name].reversed()

def apply_q1_style():
    plt.style.use(STYLE_PATH)
    # Register colormaps safely if not already registered
    for nm, cm in CMAPS.items():
        if nm not in mpl.colormaps:
            try:
                mpl.colormaps.register(cm, name=nm)
            except Exception:
                pass

def panel_label(ax, letter, x=-0.10, y=1.06, fontsize=9.5):
    """Place bold lowercase panel identifier cleanly outside the top-left of ax."""
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=fontsize,
            fontweight="bold", va="bottom", ha="left", color="#111111")

def add_outside_legend(ax, ncol=3, y=1.02, fontsize=7.2, **kwargs):
    """Place a frameless legend cleanly above axes so it NEVER overlaps data."""
    kw = dict(loc="lower center", bbox_to_anchor=(0.5, y), ncol=ncol, frameon=False,
              fontsize=fontsize, columnspacing=0.9, handletextpad=0.45, handlelength=1.4)
    kw.update(kwargs)
    return ax.legend(**kw)

def save_q1(fig, stem, out_dir=".", dpi=450, pad_inches=0.14, extra_artists=None):
    """Export both high-DPI PNG and editable TrueType vector PDF with generous margin."""
    os.makedirs(out_dir, exist_ok=True)
    png_p = os.path.join(out_dir, stem + ".png")
    pdf_p = os.path.join(out_dir, stem + ".pdf")
    extra = [lg for lg in getattr(fig, "legends", [])]
    if getattr(fig, "_suptitle", None) is not None:
        extra.append(fig._suptitle)
    if extra_artists:
        extra.extend(extra_artists)
    kw = dict(bbox_inches="tight", pad_inches=pad_inches)
    if extra:
        kw["bbox_extra_artists"] = extra
    fig.savefig(png_p, dpi=dpi, **kw)
    fig.savefig(pdf_p, **kw)
    plt.close(fig)
    return png_p, pdf_p

# Cached basin polygons for consistent map styling across both papers
_BASIN_POLY_CACHE = None
def get_basin_polygons(shp_path=BASIN_SHP):
    global _BASIN_POLY_CACHE
    if _BASIN_POLY_CACHE is not None:
        return _BASIN_POLY_CACHE
    sf = shapefile.Reader(shp_path)
    polys = []
    for shp in sf.shapes():
        pts = np.asarray(shp.points)
        parts = list(shp.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            polys.append(pts[parts[i]:parts[i+1]])
    _BASIN_POLY_CACHE = polys
    return polys

def format_lon_lat_ticks(ax, xticks=(36, 37, 38), yticks=(5, 6, 7, 8, 9)):
    ax.set_xticks(list(xticks))
    ax.set_yticks(list(yticks))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(round(v))}°E"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(round(v))}°N"))

def draw_basin_base(ax, facecolor="#F3F4F6", edgecolor="#1F2937", lw=0.95,
                    xlim=(35.15, 38.55), ylim=(4.32, 9.52),
                    show_scalebar=True, show_north=True, zorder_fill=1, zorder_edge=5):
    """Consistent Omo-Gibe Basin geometry, aspect=1/cos(7 deg), ticks, scale bar & north arrow."""
    polys = get_basin_polygons()
    if facecolor is not None:
        pc = PatchCollection([MplPolygon(p, closed=True) for p in polys],
                             facecolor=facecolor, edgecolor="none", zorder=zorder_fill)
        ax.add_collection(pc)
    for p in polys:
        ax.plot(p[:, 0], p[:, 1], color=edgecolor, lw=lw, zorder=zorder_edge)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect(1.0 / np.cos(np.deg2rad(7.0)))
    format_lon_lat_ticks(ax)
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.65)
        ax.spines[sp].set_color("#333333")
    if show_scalebar:
        # 100 km at 7 deg N = 100 / (111.32 * cos(7 deg)) = 0.905 deg longitude
        sx0, sy0 = xlim[0] + 0.10, ylim[0] + 0.22
        sx1 = sx0 + 100.0 / (111.32 * np.cos(np.deg2rad(7.0)))
        ax.plot([sx0, sx1], [sy0, sy0], color="white", lw=3.4, solid_capstyle="butt", zorder=9)
        ax.plot([sx0, sx1], [sy0, sy0], color="#111111", lw=1.8, solid_capstyle="butt", zorder=10)
        ax.plot([sx0, sx0], [sy0 - 0.055, sy0 + 0.055], color="#111111", lw=1.0, zorder=10)
        ax.plot([sx1, sx1], [sy0 - 0.055, sy0 + 0.055], color="#111111", lw=1.0, zorder=10)
        ax.text(0.5 * (sx0 + sx1), sy0 + 0.09, "100 km", ha="center", va="bottom",
                fontsize=6.6, fontweight="bold", color="#111111", zorder=11,
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.84))
    if show_north:
        nx, ny = xlim[0] + 0.26, ylim[1] - 0.56
        ax.annotate("", xy=(nx, ny + 0.36), xytext=(nx, ny),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.32",
                                    color="#111111", lw=1.05), zorder=10)
        ax.text(nx, ny - 0.06, "N", ha="center", va="top", fontsize=7.4,
                fontweight="bold", color="#111111", zorder=10)

def draw_ethiopia_inset(ax_in, title="Ethiopia & Omo–Gibe Basin"):
    """Draw verified Ethiopia national boundary + red Omo-Gibe Basin locator."""
    import geopandas as gpd
    sf_w = shapefile.Reader(gpd.datasets.get_path("naturalearth_lowres"), encoding="latin1")
    name_idx = [f[0] for f in sf_w.fields[1:]].index("name")
    for sr in sf_w.iterShapeRecords():
        if sr.record[name_idx] == "Ethiopia":
            pts = np.asarray(sr.shape.points)
            parts = list(sr.shape.parts) + [len(pts)]
            for i in range(len(parts) - 1):
                ring = pts[parts[i]:parts[i+1]]
                ax_in.add_patch(MplPolygon(ring, closed=True, facecolor="#E5E7EB", edgecolor="#374151", linewidth=0.7, zorder=2))
    for ring in get_basin_polygons():
        ax_in.add_patch(MplPolygon(ring, closed=True, facecolor="#C84B31", edgecolor="#7F1D1D", linewidth=0.65, zorder=4))
    ax_in.set_xlim(32.3, 48.7); ax_in.set_ylim(2.6, 15.5)
    ax_in.set_aspect("equal")
    ax_in.set_xticks([]); ax_in.set_yticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax_in.spines[sp].set_visible(True); ax_in.spines[sp].set_color("#94A3B8"); ax_in.spines[sp].set_linewidth(0.6)
    ax_in.set_title(title, fontsize=7.0, fontweight="bold", pad=3)
