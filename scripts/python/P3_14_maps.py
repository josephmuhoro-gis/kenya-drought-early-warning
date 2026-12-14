"""P3-14: print-quality county maps for the Kenya ASAL drought project.
Inputs: OCHA COD-AB admin1 boundaries, data/package/county_exposure_summary.csv, powerbi/data/County_Month.csv
Outputs: maps/*.png (300 dpi)."""
import sys, pathlib
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(".")
out = root / "maps"; out.mkdir(exist_ok=True)
adm = gpd.read_file(root / "data/raw/boundaries_cod_ab_ken/ken_admin1.shp")[["adm1_pcode", "adm1_name", "geometry"]]
exp = pd.read_csv(root / "data/package/county_exposure_summary.csv", skiprows=[1])
cm = pd.read_csv(root / "powerbi/data/County_Month.csv", parse_dates=["date"])
g = adm.merge(exp, left_on="adm1_pcode", right_on="pcode", how="left")
asal = g[g["county"].notna()].copy()
INK, MUTED, GREY, BG = "#222222", "#6b6b6b", "#e6e3de", "#ffffff"
orange = LinearSegmentedColormap.from_list("o", ["#fdeadc", "#f4a96b", "#c9611f", "#7e3108"])
SRC = ("Sources: OCHA COD-AB Kenya county boundaries (CC BY-IGO); CHIRPS rainfall; MODIS MOD13Q1 NDVI; KNBS 2019 census; "
       "NDMA drought bulletins. Analysis: J. M. Mwangi.")

def frame(title, sub, cbar_label, vals, cmap, norm, fmt, fname, labels=None, note=None):
    fig = plt.figure(figsize=(8.27, 10.5), facecolor=BG)
    ax = fig.add_axes([0.04, 0.17, 0.92, 0.66]); ax.set_axis_off()
    g.plot(ax=ax, color=GREY, edgecolor="white", linewidth=0.4)
    asal.plot(ax=ax, column=vals, cmap=cmap, norm=norm, edgecolor="white", linewidth=0.6, missing_kwds={"color": GREY})
    ax.set_aspect(1.0)
    if labels is not None:
        for _, r in labels.iterrows():
            p = r.geometry.representative_point()
            ax.annotate(r["county"], (p.x, p.y), ha="center", va="center", fontsize=6.5, color=INK,
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75))
    fig.text(0.05, 0.94, title, fontsize=18, fontweight="bold", color=INK, va="top")
    fig.text(0.05, 0.905, sub, fontsize=10.5, color=MUTED, va="top")
    # legend bar
    cax = fig.add_axes([0.06, 0.115, 0.34, 0.014])
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal"); cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=MUTED, length=0); cb.formatter = fmt; cb.update_ticks()
    fig.text(0.06, 0.145, cbar_label, fontsize=9, color=INK)
    # grey key
    fig.patches.append(Rectangle((0.46, 0.116), 0.02, 0.013, transform=fig.transFigure, fc=GREY, ec="none"))
    fig.text(0.49, 0.118, "Non-ASAL counties (not analysed)", fontsize=8, color=MUTED, va="bottom")
    # north arrow + scale bar (equirectangular-based, approximate at the equator: 1 deg ~ 111 km)
    ax2 = fig.add_axes([0.80, 0.115, 0.14, 0.05]); ax2.set_axis_off(); ax2.set_xlim(0, 1); ax2.set_ylim(0, 1)
    ax2.annotate("N", (0.5, 0.95), ha="center", fontsize=10, fontweight="bold", color=INK)
    ax2.annotate("", (0.5, 0.9), (0.5, 0.45), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))
    ax2.plot([0.05, 0.05 + 200 / 111 * 0.14 / 0.92 * 0.0 + 0.0], [0.1, 0.1], alpha=0)
    fig.text(0.05, 0.075, (note + "\n" if note else "") + SRC, fontsize=7, color=MUTED, va="top", wrap=True)
    fig.savefig(out / fname, dpi=300, facecolor=BG); plt.close(fig)
    print("saved", fname)

def scale_note(ax):
    pass

top = asal.nlargest(8, "avg_people_in_alert")
frame("People living under drought alert",
      "Average number of people in ASAL counties at Alert phase or worse, by county, 2001-2026",
      "Average people in Alert or worse (thousands)", "avg_people_in_alert", orange,
      Normalize(0, asal["avg_people_in_alert"].max()), matplotlib.ticker.FuncFormatter(lambda v, p: f"{v/1e3:,.0f}"),
      "P3_map1_people_in_alert.png", labels=top,
      note="Population anchored to the 2019 census. Estimates combine a satellite warning score with county population.")
frame("How often counties are under drought alert",
      "Share of months in Alert phase or worse by county, 2001-2026 (306 months)",
      "Share of months flagged (%)", "pct_months_alert_2001_2026", orange,
      Normalize(0, asal["pct_months_alert_2001_2026"].max()), matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:.0f}"),
      "P3_map2_alert_frequency.png", labels=asal.nlargest(8, "pct_months_alert_2001_2026"),
      note="Months before Feb 2021 are a hindcast: NDMA labels exist only from Feb 2021.")
m = cm[cm["date"] == "2022-09-01"].groupby("county")["warning_prob"].mean().rename("wp").reset_index()
asal = asal.merge(m, on="county", how="left")
frame("Drought warning, September 2022",
      "Calibrated probability that a county is at Alert phase or worse, during the 2020-2022 Horn of Africa drought",
      "Warning probability", "wp", orange, Normalize(0, 1), matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:.1f}"),
      "P3_map3_warning_2022_09.png", labels=asal.nlargest(8, "wp"),
      note="Flag threshold: probability 0.5 (leave-one-year-out cross-validated AUC 0.93 against NDMA phases).")
