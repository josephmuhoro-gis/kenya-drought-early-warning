#!/usr/bin/env python3
"""
P3-04  Drought indices for the 23 ASAL counties
Project 3: Kenya ASAL drought early-warning and food-security exposure

Inputs (data/raw):
  kenya_asal_monthly_rain_1981_2000.csv   CHIRPS monthly county rainfall, 1981-2000
  kenya_asal_monthly_rain_ndvi.csv        CHIRPS rainfall + MODIS NDVI, 2001-2026
Output (data/processed):
  kenya_asal_drought_indices.csv          one row per county-month

Indices
  spi1, spi3, spi6   Standardised Precipitation Index (McKee et al. 1993). Rolling k-month rainfall
                     totals, gamma distribution fitted per county and calendar month on the
                     1991-2020 baseline, zero-rainfall months handled as a point mass, transformed
                     to a standard normal variate.
  ndvi_z             NDVI anomaly: (NDVI - mean) / sd for the same county and calendar month,
                     baseline 2001-2020.
  vci                Vegetation Condition Index (Kogan 1995): (NDVI - min) / (max - min) x 100 over
                     the same county and calendar month, baseline 2001-2020; values outside the
                     baseline range are capped at 0 and 100.
  ndvi_z3            3-month mean of ndvi_z.
  dsi                Drought Severity Index = mean of spi3 and ndvi_z3 (equal weights).
  dsi_class          Fixed thresholds (set before validation, not fitted):
                     > -0.5 normal; -0.5 to -1.0 pre-alert; -1.0 to -1.5 alert;
                     -1.5 to -2.0 alarm; <= -2.0 emergency.

Usage: python P3_04_drought_indices.py <data/raw> <data/processed>
"""
import sys
import numpy as np, pandas as pd
from scipy import stats

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
SPI_BASE = (1991, 2020)
NDVI_BASE = (2001, 2020)


def spi_series(x, dates):
    """SPI for one county and one accumulation. x = rolling totals (NaN allowed)."""
    out = pd.Series(np.nan, index=x.index)
    mon = dates.dt.month
    yr = dates.dt.year
    for m in range(1, 13):
        sel = (mon == m)
        base = sel & yr.between(*SPI_BASE) & x.notna()
        xb = x[base].values
        if len(xb) < 25:
            continue
        q = (xb <= 1e-6).mean()                       # probability of zero total
        pos = xb[xb > 1e-6]
        if len(pos) < 10:
            continue
        a, loc, scale = stats.gamma.fit(pos, floc=0)
        v = x[sel & x.notna()]
        g = stats.gamma.cdf(v.clip(lower=0), a, loc=0, scale=scale)
        h = q + (1 - q) * g
        h = np.where(v <= 1e-6, q / 2 if q > 0 else 1e-6, h)
        h = np.clip(h, 1e-6, 1 - 1e-6)
        out.loc[v.index] = stats.norm.ppf(h)
    return out


def main():
    r1 = pd.read_csv(f"{RAW}/kenya_asal_monthly_rain_1981_2000.csv", parse_dates=["date"])
    r2 = pd.read_csv(f"{RAW}/kenya_asal_monthly_rain_ndvi.csv", parse_dates=["date"])
    rain = pd.concat([r1[["pcode", "county", "date", "rain_mm"]], r2[["pcode", "county", "date", "rain_mm"]]])
    rain = rain.sort_values(["county", "date"]).reset_index(drop=True)
    assert rain.groupby("county").size().nunique() == 1 and not rain.rain_mm.isna().any()

    out = []
    for c, d in rain.groupby("county"):
        d = d.sort_values("date").reset_index(drop=True)
        for k in (1, 3, 6):
            roll = d.rain_mm.rolling(k, min_periods=k).sum()
            d[f"spi{k}"] = spi_series(roll, d.date)
        out.append(d)
    idx = pd.concat(out)

    nd = r2[["pcode", "date", "ndvi"]]
    idx = idx.merge(nd, on=["pcode", "date"], how="left")
    idx["month"] = idx.date.dt.month
    idx["year"] = idx.date.dt.year
    b = idx[idx.year.between(*NDVI_BASE)].groupby(["pcode", "month"]).ndvi.agg(["mean", "std", "min", "max"]).reset_index()
    idx = idx.merge(b, on=["pcode", "month"], how="left")
    idx["ndvi_z"] = (idx.ndvi - idx["mean"]) / idx["std"]
    idx["vci"] = (100 * (idx.ndvi - idx["min"]) / (idx["max"] - idx["min"])).clip(0, 100)   # 0 = at or below baseline minimum
    idx = idx.sort_values(["county", "date"])
    idx["ndvi_z3"] = idx.groupby("county").ndvi_z.transform(lambda s: s.rolling(3, min_periods=3).mean())
    idx["dsi"] = idx[["spi3", "ndvi_z3"]].mean(axis=1, skipna=False)
    bins = [-np.inf, -2.0, -1.5, -1.0, -0.5, np.inf]
    labels = ["emergency", "alarm", "alert", "pre-alert", "normal"]
    idx["dsi_class"] = pd.cut(idx.dsi, bins=bins, labels=labels, right=True).astype(object)
    cols = ["pcode", "county", "date", "rain_mm", "spi1", "spi3", "spi6", "ndvi", "ndvi_z", "ndvi_z3", "vci", "dsi", "dsi_class"]
    res = idx[idx.date >= "2001-01-01"][cols].copy()
    for c in ["rain_mm", "spi1", "spi3", "spi6", "ndvi", "ndvi_z", "ndvi_z3", "vci", "dsi"]:
        res[c] = res[c].round(3)
    res["date"] = res.date.dt.strftime("%Y-%m-%d")
    res.to_csv(f"{PROC}/kenya_asal_drought_indices.csv", index=False)
    print("written", res.shape)

    # checks: SPI over its baseline should be ~N(0,1)
    chk = idx[idx.year.between(*SPI_BASE)]
    print("SPI-3 over baseline: mean %.3f sd %.3f" % (chk.spi3.mean(), chk.spi3.std()))
    print("share SPI-3 <= -1 (expect ~16%%): %.1f%%" % (100 * (chk.spi3 <= -1).mean()))
    print("share SPI-3 <= -2 (expect ~2.3%%): %.1f%%" % (100 * (chk.spi3 <= -2).mean()))
    print("NDVI-z baseline mean %.3f sd %.3f" % (idx[idx.year.between(*NDVI_BASE)].ndvi_z.mean(), idx[idx.year.between(*NDVI_BASE)].ndvi_z.std()))
    print("rows without DSI:", int(res.dsi.isna().sum()))


if __name__ == "__main__":
    main()
