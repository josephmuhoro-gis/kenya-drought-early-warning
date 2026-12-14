#!/usr/bin/env python3
"""
P3-06  Validate the drought indices against NDMA's published county drought phases
Project 3: Kenya ASAL drought early-warning and food-security exposure

Inputs (data/processed):
  kenya_asal_drought_indices.csv   county-month indices (P3_04)
  ndma_phase_labels.csv            NDMA county phases extracted from the bulletins (P3_05)
Outputs (data/processed):
  validation_ndma_county_months.csv   joined county-months used in the validation
  validation_ndma_summary.csv         metrics with 95% intervals

Ordinal scale for NDMA phases: Normal 0, Pre-Alert 1, Alert 2, Alarm 3, Emergency 4.
Months labelled Recovery are left out (a post-drought status, not a point on the severity scale).

Metrics
  Spearman     rank correlation between an index (sign reversed, so higher = drier) and the NDMA ordinal phase
               over all county-months.
  AUC          probability that a county-month in NDMA Alert-or-worse has a drier index than one in
               Normal/Pre-Alert (0.5 = no skill). Threshold-free.
  Hit rate / false-alarm ratio at the thresholds fixed in advance (DSI <= -1.0 for Alert; <= -0.5 for Pre-Alert).
  Monthly series  correlation between the monthly mean NDMA ordinal and the monthly mean index across the
               ASAL counties.
  Within-month spatial agreement  median over months of the Spearman correlation across the 23 counties.
Uncertainty: 2,000 bootstrap resamples of whole months (county-months in one month are not independent).

Usage: python P3_06_validate_vs_ndma.py <data/processed>
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr, rankdata, pearsonr

PROC = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
ORD = {"Normal": 0, "Pre-Alert": 1, "Alert": 2, "Alarm": 3, "Emergency": 4}
INDICES = {"dsi": "Drought Severity Index (rain + vegetation)", "spi3": "SPI-3 (rainfall only)",
           "spi1": "SPI-1 (rainfall only)", "spi6": "SPI-6 (rainfall only)", "ndvi_z3": "NDVI anomaly, 3-month (vegetation only)",
           "vci": "Vegetation Condition Index"}
rng = np.random.default_rng(42)
NBOOT = 2000


def auc(score, positive):
    """Mann-Whitney AUC of score for separating positives from negatives."""
    pos = positive.astype(bool)
    n1, n0 = pos.sum(), (~pos).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(score)
    return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def metrics(df, col):
    d = df.dropna(subset=[col])
    s = -d[col].values                                # higher = drier
    rho = spearmanr(s, d.ordinal).correlation
    a = auc(s, (d.ordinal >= 2).values)
    return rho, a


def boot(df, col):
    months = df.month.unique()
    g = {m: x for m, x in df.groupby("month")}
    rhos, aucs = [], []
    for _ in range(NBOOT):
        pick = rng.choice(months, len(months), replace=True)
        b = pd.concat([g[m] for m in pick])
        r, a = metrics(b, col)
        rhos.append(r); aucs.append(a)
    return np.nanpercentile(rhos, [2.5, 97.5]), np.nanpercentile(aucs, [2.5, 97.5])


def main():
    idx = pd.read_csv(f"{PROC}/kenya_asal_drought_indices.csv", parse_dates=["date"])
    lab = pd.read_csv(f"{PROC}/ndma_phase_labels.csv", parse_dates=["month"])
    lab = lab[lab.phase != "Recovery"].copy()
    lab["ordinal"] = lab.phase.map(ORD)
    # one bulletin per month: if two bulletins give the same month, keep the one whose month came from the caption
    lab["rank"] = lab.month_source.map({"caption": 0, "title": 1, "filename": 2})
    lab = lab.sort_values(["county", "month", "rank"]).drop_duplicates(["county", "month"])
    idx = idx.rename(columns={"date": "month"})
    # also the index one month earlier (does the index lead NDMA's classification?)
    prev = idx[["county", "month", "dsi", "spi3", "ndvi_z3"]].copy()
    prev["month"] = prev["month"] + pd.DateOffset(months=1)
    prev = prev.rename(columns={"dsi": "dsi_prev", "spi3": "spi3_prev", "ndvi_z3": "ndvi_z3_prev"})
    df = lab.merge(idx, on=["county", "month"], how="inner").merge(prev, on=["county", "month"], how="left")
    df = df.dropna(subset=["dsi"])
    df.to_csv(f"{PROC}/validation_ndma_county_months.csv", index=False)
    nm = df.month.nunique()
    print(f"county-months {len(df)} | months {nm} | {df.month.min().date()} to {df.month.max().date()}")
    print("NDMA phase mix:", df.phase.value_counts().to_dict())

    rows = []
    for col, name in list(INDICES.items()) + [("dsi_prev", "DSI one month earlier")]:
        rho, a = metrics(df, col)
        (rl, rh), (al, ah) = boot(df, col)
        rows.append({"index": col, "description": name, "n": int(df[col].notna().sum()), "spearman": round(rho, 3),
                     "spearman_lo": round(rl, 3), "spearman_hi": round(rh, 3), "auc_alert_or_worse": round(a, 3),
                     "auc_lo": round(al, 3), "auc_hi": round(ah, 3)})
    summ = pd.DataFrame(rows)
    print(summ.to_string(index=False))

    # thresholds fixed in advance
    out = []
    for lvl, nd, th in [("Alert or worse", 2, -1.0), ("Pre-Alert or worse", 1, -0.5)]:
        pos = df.ordinal >= nd
        pred = df.dsi <= th
        hit = (pred & pos).sum() / pos.sum()
        far = (pred & ~pos).sum() / max(pred.sum(), 1)
        neg_ok = (~pred & ~pos).sum() / (~pos).sum()
        out.append({"index": "dsi", "description": f"threshold DSI <= {th} vs NDMA {lvl}", "n": len(df),
                    "hit_rate": round(hit, 3), "false_alarm_ratio": round(far, 3), "specificity": round(neg_ok, 3),
                    "ndma_positive": int(pos.sum()), "index_positive": int(pred.sum())})
    thr = pd.DataFrame(out)
    print(thr.to_string(index=False))

    # monthly mean series
    mm = df.groupby("month").agg(ndma=("ordinal", "mean"), dsi=("dsi", "mean"), spi3=("spi3", "mean"), ndvi_z3=("ndvi_z3", "mean"))
    r_m = spearmanr(-mm.dsi, mm.ndma).correlation
    bs = []
    mons = mm.index.values
    for _ in range(NBOOT):
        pick = rng.choice(len(mons), len(mons), replace=True)
        bs.append(spearmanr(-mm.dsi.values[pick], mm.ndma.values[pick]).correlation)
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    print(f"monthly mean series: Spearman {r_m:.3f} (95% {lo:.3f} to {hi:.3f}), {len(mm)} months")

    # within-month spatial agreement
    sp = []
    for m, x in df.groupby("month"):
        if x.ordinal.nunique() > 1:
            sp.append(spearmanr(-x.dsi, x.ordinal).correlation)
    print(f"within-month spatial Spearman: median {np.nanmedian(sp):.3f} over {len(sp)} months with spatial variation (IQR {np.nanpercentile(sp,25):.2f} to {np.nanpercentile(sp,75):.2f})")

    # months with Alert or worse: how does the index rank the NDMA Alarm counties?
    summ.to_csv(f"{PROC}/validation_ndma_summary.csv", index=False)
    thr.to_csv(f"{PROC}/validation_ndma_thresholds.csv", index=False)
    pd.DataFrame([{"metric": "monthly_mean_series_spearman", "value": round(r_m, 3), "lo": round(lo, 3), "hi": round(hi, 3), "n_months": len(mm)},
                  {"metric": "within_month_spatial_spearman_median", "value": round(np.nanmedian(sp), 3), "lo": round(np.nanpercentile(sp, 25), 3),
                   "hi": round(np.nanpercentile(sp, 75), 3), "n_months": len(sp)}]).to_csv(f"{PROC}/validation_ndma_series.csv", index=False)
    return df


if __name__ == "__main__":
    main()
