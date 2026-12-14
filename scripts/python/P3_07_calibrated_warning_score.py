#!/usr/bin/env python3
"""
P3-07  Calibrated early-warning score, evaluated out of sample
Project 3: Kenya ASAL drought early-warning and food-security exposure

Model: logistic regression for the probability that NDMA classifies a county in Alert or worse (phase >= Alert),
with satellite indices as predictors. Evaluation uses leave-one-year-out cross-validation: each calendar
year of labelled months is predicted by a model fitted on the other years, so no month is scored by a model
that has seen its year.

Predictor sets compared
  rain        SPI-3, SPI-6
  veg         3-month NDVI anomaly, VCI
  both        SPI-3, SPI-6, NDVI anomaly (3-month), VCI
  dsi         the Drought Severity Index of P3_04 (as a single predictor)
Lead 0: indices of the same month as the NDMA label. Lead 1: indices of the previous month, which is the
early-warning use (the satellite data available before the bulletin is written).

Output (data/processed):
  warning_model_cv_summary.csv        out-of-sample AUC, hit rate and false-alarm ratio per predictor set and lead
  warning_cv_predictions.csv          out-of-sample probabilities for the labelled county-months (both-index model)
  kenya_asal_warning_score.csv        warning probability for every county-month 2001-2026 (final model fitted on all
                                      labelled months; the out-of-sample figures are those in the summary)
Usage: python P3_07_calibrated_warning_score.py <data/processed>
"""
import sys
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from scipy.stats import rankdata

PROC = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
SETS = {"rain": ["spi3", "spi6"], "veg": ["ndvi_z3", "vci"], "both": ["spi3", "spi6", "ndvi_z3", "vci"], "dsi": ["dsi"]}
rng = np.random.default_rng(42)
NBOOT = 2000


def auc(score, pos):
    pos = pos.astype(bool)
    n1, n0 = pos.sum(), (~pos).sum()
    r = rankdata(score)
    return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def model():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))


def shifted(idx, lead):
    d = idx.copy()
    if lead:
        d["month"] = d["month"] + pd.DateOffset(months=lead)
    return d


def main():
    idx = pd.read_csv(f"{PROC}/kenya_asal_drought_indices.csv", parse_dates=["date"]).rename(columns={"date": "month"})
    lab = pd.read_csv(f"{PROC}/ndma_phase_labels.csv", parse_dates=["month"])
    lab = lab[lab.phase != "Recovery"].copy()
    lab["y"] = lab.phase.isin(["Alert", "Alarm", "Emergency"]).astype(int)
    lab["rank"] = lab.month_source.map({"caption": 0, "title": 1, "filename": 2})
    lab = lab.sort_values(["county", "month", "rank"]).drop_duplicates(["county", "month"])
    rows = []
    cvpred = {}
    for lead in (0, 1):
        df = lab.merge(shifted(idx, lead), on=["county", "month"], how="inner")
        df["year"] = df.month.dt.year
        for name, cols in SETS.items():
            d = df.dropna(subset=cols + ["y"]).reset_index(drop=True)
            p = np.zeros(len(d))
            for yr in d.year.unique():
                tr, te = d.year != yr, d.year == yr
                if d.loc[tr, "y"].nunique() < 2:
                    p[te] = d.loc[tr, "y"].mean(); continue
                m = model().fit(d.loc[tr, cols], d.loc[tr, "y"])
                p[te] = m.predict_proba(d.loc[te, cols])[:, 1]
            d["p"] = p
            a = auc(p, d.y.values)
            mons = d.month.unique(); g = {m: x for m, x in d.groupby("month")}
            bs = []
            for _ in range(NBOOT):
                b = pd.concat([g[m] for m in rng.choice(mons, len(mons), replace=True)])
                if b.y.nunique() == 2:
                    bs.append(auc(b.p.values, b.y.values))
            lo, hi = np.percentile(bs, [2.5, 97.5])
            pred = d.p >= 0.5
            hit = (pred & (d.y == 1)).sum() / (d.y == 1).sum()
            far = (pred & (d.y == 0)).sum() / max(pred.sum(), 1)
            spec = (~pred & (d.y == 0)).sum() / (d.y == 0).sum()
            rows.append({"predictors": name, "lead_months": lead, "n": len(d), "ndma_alert_or_worse": int(d.y.sum()),
                         "cv_auc": round(a, 3), "auc_lo": round(lo, 3), "auc_hi": round(hi, 3),
                         "hit_rate_p50": round(hit, 3), "false_alarm_ratio_p50": round(far, 3), "specificity_p50": round(spec, 3)})
            cvpred[(name, lead)] = d[["county", "month", "y", "p"]]
    pd.concat([cvpred[("both", 0)].assign(lead=0), cvpred[("both", 1)].assign(lead=1)]).to_csv(f"{PROC}/warning_cv_predictions.csv", index=False)
    summ = pd.DataFrame(rows)
    print(summ.to_string(index=False))
    summ.to_csv(f"{PROC}/warning_model_cv_summary.csv", index=False)

    # per-year out-of-sample AUC for the main model (both, lead 1) to show it is not carried by one year
    d = cvpred[("both", 1)].copy(); d["year"] = d.month.dt.year
    py = []
    for yr, x in d.groupby("year"):
        py.append({"year": yr, "n": len(x), "alert_or_worse_share": round(x.y.mean(), 2),
                   "auc": round(auc(x.p.values, x.y.values), 3) if x.y.nunique() == 2 else None})
    print(pd.DataFrame(py).to_string(index=False))
    pd.DataFrame(py).to_csv(f"{PROC}/warning_model_cv_by_year.csv", index=False)

    # final model, all labelled months, lead 0 predictors applied to every county-month
    cols = SETS["both"]
    tr = lab.merge(idx, on=["county", "month"], how="inner").dropna(subset=cols + ["y"])
    m = model().fit(tr[cols], tr.y)
    coef = dict(zip(cols, m[-1].coef_[0].round(3)))
    print("standardised coefficients:", coef)
    allp = idx.dropna(subset=cols).copy()
    allp["warning_prob"] = m.predict_proba(allp[cols])[:, 1].round(3)
    out = allp[["pcode", "county", "month", "dsi", "warning_prob"]].copy()
    out["month"] = out.month.dt.strftime("%Y-%m-%d")
    out.to_csv(f"{PROC}/kenya_asal_warning_score.csv", index=False)
    print("score rows", len(out))


if __name__ == "__main__":
    main()
