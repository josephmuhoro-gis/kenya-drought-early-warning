#!/usr/bin/env python3
"""
P3-08  Population exposed to drought, by county and month
Project 3: Kenya ASAL drought early-warning and food-security exposure

Population: KNBS 2019 census county totals (data/raw/kenya_county_population_2019_census.csv). The age groups
women 15-49 and children under 5 are the census total multiplied by the county's WorldPop 2020 age shares
(data/raw/kenya_asal_worldpop2020_by_county.csv). WorldPop county totals are not used because they differ from
the census (national total +27%, north-eastern counties up to 3x).

Exposure: a county-month is "in Alert or worse" when the calibrated warning probability is >= 0.5.
Exposed people = county population in those county-months. Population is held at the 2019 census level
for every month.

Outputs (data/processed)
  kenya_asal_population.csv            county population (census) with age-group estimates
  exposure_monthly.csv                 per month: counties in Alert or worse, people exposed (model), and where
                                       an NDMA bulletin exists, the same from NDMA's phases
  exposure_by_county.csv               per county: share of months in Alert or worse, longest spell, people-months
  exposure_check_vs_ndma.csv           agreement between modelled and NDMA-observed exposed population
Usage: python P3_08_exposure.py <data/raw> <data/processed>
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr, pearsonr

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
PROC = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
THR = 0.5


def longest_run(flags):
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def main():
    cen = pd.read_csv(f"{RAW}/kenya_county_population_2019_census.csv")[["county", "pop_2019_census"]]
    wp = pd.read_csv(f"{RAW}/kenya_asal_worldpop2020_by_county.csv")
    pop = cen.merge(wp, on="county", how="left")
    assert len(pop) == 23 and pop.pop_total.notna().all()
    pop["share_women_15_49"] = pop.women_15_49 / pop.pop_total
    pop["share_children_u5"] = pop.children_u5 / pop.pop_total
    pop["women_15_49_est"] = (pop.pop_2019_census * pop.share_women_15_49).round(0)
    pop["children_u5_est"] = (pop.pop_2019_census * pop.share_children_u5).round(0)
    pop["worldpop_2020_total"] = pop.pop_total.round(0)
    pop["worldpop_to_census_ratio"] = (pop.pop_total / pop.pop_2019_census).round(3)
    pop = pop[["pcode", "county", "pop_2019_census", "women_15_49_est", "children_u5_est", "share_women_15_49",
               "share_children_u5", "worldpop_2020_total", "worldpop_to_census_ratio"]].round(4)
    pop.to_csv(f"{PROC}/kenya_asal_population.csv", index=False)
    print("population (census) total:", int(pop.pop_2019_census.sum()), "| women 15-49:", int(pop.women_15_49_est.sum()),
          "| under 5:", int(pop.children_u5_est.sum()))

    sc = pd.read_csv(f"{PROC}/kenya_asal_warning_score.csv", parse_dates=["month"])
    sc = sc.merge(pop[["county", "pop_2019_census", "women_15_49_est", "children_u5_est"]], on="county")
    sc["alert"] = (sc.warning_prob >= THR).astype(int)
    for c, n in [("pop_2019_census", "people"), ("women_15_49_est", "women"), ("children_u5_est", "u5")]:
        sc[f"{n}_exposed"] = sc[c] * sc.alert
    mon = sc.groupby("month").agg(counties_alert=("alert", "sum"), people_exposed=("people_exposed", "sum"),
                                  women_15_49_exposed=("women_exposed", "sum"), children_u5_exposed=("u5_exposed", "sum")).reset_index()
    tot = pop.pop_2019_census.sum()
    mon["share_of_asal_population"] = (mon.people_exposed / tot).round(4)

    # NDMA-observed exposure for the months with a bulletin
    lab = pd.read_csv(f"{PROC}/ndma_phase_labels.csv", parse_dates=["month"])
    lab["rank"] = lab.month_source.map({"caption": 0, "title": 1, "filename": 2})
    lab = lab.sort_values(["county", "month", "rank"]).drop_duplicates(["county", "month"])
    lab = lab[lab.phase != "Recovery"].merge(pop[["county", "pop_2019_census"]], on="county")
    lab["alert"] = lab.phase.isin(["Alert", "Alarm", "Emergency"]).astype(int)
    obs = lab.groupby("month").apply(lambda x: pd.Series({"ndma_counties_alert": x.alert.sum(),
                                                         "ndma_people_exposed": (x.alert * x.pop_2019_census).sum(),
                                                         "ndma_counties_labelled": len(x)})).reset_index()
    obs = obs[obs.ndma_counties_labelled == 23]
    mon = mon.merge(obs, on="month", how="left")
    mon["month"] = mon.month.dt.strftime("%Y-%m-%d")
    mon.to_csv(f"{PROC}/exposure_monthly.csv", index=False)

    # modelled exposure, out of sample (cross-validated probabilities), against NDMA's
    cv = pd.read_csv(f"{PROC}/warning_cv_predictions.csv", parse_dates=["month"])
    cv = cv[cv.lead == 0].merge(pop[["county", "pop_2019_census"]], on="county")
    cv["pred"] = (cv.p >= THR).astype(int)
    cvm = cv.groupby("month").apply(lambda x: pd.Series({"obs": (x.y * x.pop_2019_census).sum(), "pred": (x.pred * x.pop_2019_census).sum(),
                                                          "n": len(x)})).reset_index()
    cvm = cvm[cvm.n == 23]
    r = pearsonr(cvm.obs, cvm.pred)[0]
    rho = spearmanr(cvm.obs, cvm.pred).correlation
    bias = (cvm.pred - cvm.obs).mean()
    mae = (cvm.pred - cvm.obs).abs().mean()
    chk = pd.DataFrame([{"months": len(cvm), "pearson": round(r, 3), "spearman": round(rho, 3),
                         "mean_observed_people": round(cvm.obs.mean()), "mean_modelled_people": round(cvm.pred.mean()),
                         "bias_people": round(bias), "mean_abs_error_people": round(mae),
                         "mean_abs_error_share_of_population": round(mae / tot, 3)}])
    chk.to_csv(f"{PROC}/exposure_check_vs_ndma.csv", index=False)
    print(chk.T.to_string(header=False))

    # county summary
    rows = []
    for c, d in sc.sort_values("month").groupby("county"):
        p = pop[pop.county == c].iloc[0]
        d21 = d[d.month >= "2021-01-01"]
        rows.append({"pcode": p.pcode, "county": c, "pop_2019_census": int(p.pop_2019_census),
                     "months": len(d), "pct_months_alert_2001_2026": round(100 * d.alert.mean(), 1),
                     "pct_months_alert_2021_2026": round(100 * d21.alert.mean(), 1),
                     "longest_spell_months": longest_run(d.alert.values),
                     "avg_people_in_alert": round(p.pop_2019_census * d.alert.mean()),
                     "avg_children_u5_in_alert": round(p.children_u5_est * d.alert.mean()),
                     "avg_women_15_49_in_alert": round(p.women_15_49_est * d.alert.mean())})
    cs = pd.DataFrame(rows).sort_values("avg_people_in_alert", ascending=False)
    cs["rank_by_people"] = range(1, len(cs) + 1)
    cs["rank_by_frequency"] = cs.pct_months_alert_2001_2026.rank(ascending=False, method="min").astype(int)
    cs.to_csv(f"{PROC}/exposure_by_county.csv", index=False)
    print(cs[["county", "pop_2019_census", "pct_months_alert_2001_2026", "pct_months_alert_2021_2026", "longest_spell_months",
              "avg_people_in_alert", "rank_by_people", "rank_by_frequency"]].to_string(index=False))

    # national series
    m = mon.copy(); m["month"] = pd.to_datetime(m.month); m["year"] = m.month.dt.year
    ann = m.groupby("year").share_of_asal_population.mean().round(3)
    print("annual mean share of ASAL population in Alert or worse:", ann.to_dict())
    top = m.sort_values("people_exposed", ascending=False).head(5)[["month", "counties_alert", "people_exposed", "share_of_asal_population"]]
    print(top.to_string(index=False))


if __name__ == "__main__":
    main()
