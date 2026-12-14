#!/usr/bin/env python3
"""
P3-09  Data package: HXL-tagged tables + data dictionary
Project 3: Kenya ASAL drought early-warning and food-security exposure

Reads the analysis outputs in data/processed and writes data/package/:
  county_month_indicators.csv     county x month: rainfall, SPI, NDVI anomaly, VCI, DSI, warning probability
  county_population.csv           23 counties: census population, age groups, WorldPop comparison
  county_exposure_summary.csv     23 counties: how often and how many people in Alert or worse
  asal_exposure_monthly.csv       month: counties and people in Alert or worse (model and NDMA)
  ndma_phase_labels.csv           county phases read from NDMA bulletins (validation labels)
  validation_summary.csv          agreement of each index with NDMA phases
  warning_model_summary.csv       cross-validated performance of the calibrated warning score
  data_dictionary.csv             file, column, HXL tag, description, unit
Each CSV has column names in row 1 and HXL hashtags in row 2.

Usage: python P3_09_build_data_package.py <data/processed> <data/package>
"""
import sys, os
import pandas as pd

PROC = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/package"
os.makedirs(OUT, exist_ok=True)

PC = ("pcode", "#adm1+code", "Kenya COD-AB county code (OCHA / IEBC)", "text")
CN = ("county", "#adm1+name", "County name (COD-AB spelling)", "text")

def build_county_month():
    ind = pd.read_csv(f"{PROC}/kenya_asal_drought_indices.csv")
    sc = pd.read_csv(f"{PROC}/kenya_asal_warning_score.csv").rename(columns={"month": "date"})[["pcode", "date", "warning_prob"]]
    df = ind.merge(sc, on=["pcode", "date"], how="left")
    assert len(df) == len(ind)
    df["warning_alert"] = (df.warning_prob >= 0.5).astype("Int64").where(df.warning_prob.notna())
    return df

SPEC = {
 "county_month_indicators.csv": (build_county_month, [PC, CN,
  ("date", "#date+month", "First day of the month (YYYY-MM-DD)", "date"),
  ("rain_mm", "#indicator+rain+total", "Monthly rainfall, county mean of CHIRPS pentad (sum of pentads)", "mm"),
  ("spi1", "#indicator+spi+m1", "Standardised Precipitation Index, 1 month (gamma fit per county and calendar month, baseline 1991-2020)", "z"),
  ("spi3", "#indicator+spi+m3", "SPI over 3 months", "z"),
  ("spi6", "#indicator+spi+m6", "SPI over 6 months", "z"),
  ("ndvi", "#indicator+ndvi", "County mean MODIS MOD13Q1 NDVI (quality-filtered, monthly mean of 16-day composites)", "index"),
  ("ndvi_z", "#indicator+ndvi_z", "NDVI z-score against the same calendar month, baseline 2001-2020", "z"),
  ("ndvi_z3", "#indicator+ndvi_z+m3", "3-month mean NDVI z-score", "z"),
  ("vci", "#indicator+vci", "Vegetation Condition Index, 0-100 (capped), baseline 2001-2020", "0-100"),
  ("dsi", "#indicator+dsi", "Drought Severity Index = mean of SPI-3 and 3-month NDVI z-score (negative = drier/browner)", "z"),
  ("dsi_class", "#status+dsi_class", "Fixed a priori DSI class: normal > -0.5; pre-alert -0.5 to -1; alert -1 to -1.5; alarm -1.5 to -2; emergency <= -2", "text"),
  ("warning_prob", "#indicator+prob+alert_or_worse", "Calibrated probability that NDMA classifies the county Alert or worse (logistic model on SPI-3, SPI-6, NDVI z3, VCI; fitted on 2021-2026 NDMA labels; earlier months are extrapolation)", "0-1"),
  ("warning_alert", "#status+warning_flag", "1 if warning_prob >= 0.5", "0/1")]),
 "county_population.csv": (lambda: pd.read_csv(f"{PROC}/kenya_asal_population.csv"), [PC, CN,
  ("pop_2019_census", "#population+total", "County population, KNBS 2019 census", "people"),
  ("women_15_49_est", "#population+f+age_15_49", "Women aged 15-49: census total times WorldPop 2020 age share", "people"),
  ("children_u5_est", "#population+children+age_0_4", "Children under 5: census total times WorldPop 2020 age share", "people"),
  ("share_women_15_49", "#indicator+share+f_15_49", "WorldPop 2020 share of women 15-49", "fraction"),
  ("share_children_u5", "#indicator+share+u5", "WorldPop 2020 share of children under 5", "fraction"),
  ("worldpop_2020_total", "#population+worldpop", "WorldPop 2020 age-sex (UN-adjusted) county total, for comparison only", "people"),
  ("worldpop_to_census_ratio", "#indicator+ratio+worldpop_census", "WorldPop total divided by census total", "ratio")]),
 "county_exposure_summary.csv": (lambda: pd.read_csv(f"{PROC}/exposure_by_county.csv"), [PC, CN,
  ("pop_2019_census", "#population+total", "County population, KNBS 2019 census", "people"),
  ("months", "#meta+months", "Months with a warning score (Mar 2001 to Aug 2026)", "months"),
  ("pct_months_alert_2001_2026", "#indicator+pct+alert_all", "Share of months with warning probability >= 0.5", "percent"),
  ("pct_months_alert_2021_2026", "#indicator+pct+alert_2021_26", "Same, 2021-2026 only (the period with NDMA labels)", "percent"),
  ("longest_spell_months", "#indicator+months+longest_spell", "Longest run of consecutive months in Alert or worse", "months"),
  ("avg_people_in_alert", "#affected+inneed+avg", "Average number of people in Alert-or-worse months (population times share of months)", "people"),
  ("avg_children_u5_in_alert", "#affected+children+age_0_4+avg", "Same for children under 5", "people"),
  ("avg_women_15_49_in_alert", "#affected+f+age_15_49+avg", "Same for women 15-49", "people"),
  ("rank_by_people", "#indicator+rank+people", "Rank by average people in Alert or worse (1 = most)", "rank"),
  ("rank_by_frequency", "#indicator+rank+frequency", "Rank by share of months in Alert or worse (ties share a rank)", "rank")]),
 "asal_exposure_monthly.csv": (lambda: pd.read_csv(f"{PROC}/exposure_monthly.csv"), [
  ("month", "#date+month", "First day of the month", "date"),
  ("counties_alert", "#indicator+counties+alert", "Counties with warning probability >= 0.5 (of 23)", "counties"),
  ("people_exposed", "#affected+inneed", "People in those counties (2019 census population)", "people"),
  ("women_15_49_exposed", "#affected+f+age_15_49", "Women 15-49 in those counties", "people"),
  ("children_u5_exposed", "#affected+children+age_0_4", "Children under 5 in those counties", "people"),
  ("share_of_asal_population", "#indicator+share+exposed", "People exposed as a share of the 23-county population", "fraction"),
  ("ndma_counties_alert", "#indicator+counties+alert+ndma", "Counties NDMA classified Alert, Alarm or Emergency (months with a full 23-county bulletin only)", "counties"),
  ("ndma_people_exposed", "#affected+inneed+ndma", "People in those counties (census)", "people"),
  ("ndma_counties_labelled", "#meta+counties_labelled", "Counties with an NDMA phase that month", "counties")]),
 "ndma_phase_labels.csv": (lambda: pd.read_csv(f"{PROC}/ndma_phase_labels.csv"), [CN,
  ("month", "#date+month", "Month classified by the bulletin (from the map caption, checked against the title)", "date"),
  ("phase", "#status+drought_phase", "NDMA drought phase: Normal, Alert, Alarm, Emergency, Recovery (Pre-Alert where used)", "text"),
  ("month_source", "#meta+month_source", "Where the month was read from", "text"),
  ("method", "#meta+method", "table = county table; narrative = text paragraph", "text"),
  ("source_file", "#meta+source_file", "NDMA National Drought Early Warning Bulletin file the label was read from", "text")]),
 "validation_summary.csv": (lambda: pd.read_csv(f"{PROC}/validation_ndma_summary.csv"), [
  ("index", "#indicator+name", "Index tested", "text"),
  ("description", "#meta+description", "What the index is", "text"),
  ("n", "#meta+n", "County-months compared (Recovery months excluded)", "county-months"),
  ("spearman", "#indicator+spearman", "Spearman correlation with the NDMA phase order (higher = closer agreement)", "rho"),
  ("spearman_lo", "#indicator+spearman+lo", "95% CI lower (bootstrap by month, 2,000 resamples)", "rho"),
  ("spearman_hi", "#indicator+spearman+hi", "95% CI upper", "rho"),
  ("auc_alert_or_worse", "#indicator+auc", "Area under the ROC curve for detecting NDMA Alert or worse", "AUC"),
  ("auc_lo", "#indicator+auc+lo", "95% CI lower", "AUC"),
  ("auc_hi", "#indicator+auc+hi", "95% CI upper", "AUC")]),
 "warning_model_summary.csv": (lambda: pd.read_csv(f"{PROC}/warning_model_cv_summary.csv"), [
  ("predictors", "#meta+predictors", "Predictor set: rain (SPI), veg (NDVI z3, VCI), both, or DSI alone", "text"),
  ("lead_months", "#meta+lead_months", "0 = same month; 1 = predictors from the month before", "months"),
  ("n", "#meta+n", "County-months", "county-months"),
  ("ndma_alert_or_worse", "#meta+n_positive", "County-months NDMA classified Alert or worse", "county-months"),
  ("cv_auc", "#indicator+auc", "Leave-one-year-out cross-validated AUC", "AUC"),
  ("auc_lo", "#indicator+auc+lo", "95% CI lower (bootstrap by month)", "AUC"),
  ("auc_hi", "#indicator+auc+hi", "95% CI upper", "AUC"),
  ("hit_rate_p50", "#indicator+hit_rate", "Share of NDMA Alert-or-worse county-months flagged at probability >= 0.5", "fraction"),
  ("false_alarm_ratio_p50", "#indicator+false_alarm_ratio", "Share of flags that were NDMA Normal or Pre-Alert", "fraction"),
  ("specificity_p50", "#indicator+specificity", "Share of NDMA Normal/Pre-Alert county-months not flagged", "fraction")]),
}

def write_hxl(df, tags, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(",".join(df.columns) + "\n")
        f.write(",".join(tags) + "\n")
    df.to_csv(path, mode="a", header=False, index=False, encoding="utf-8", lineterminator="\n")

def main():
    dd = []
    for out, (loader, cols) in SPEC.items():
        df = loader()
        names = [c[0] for c in cols]
        assert set(df.columns) == set(names), (out, set(df.columns) ^ set(names))
        df = df[names]
        write_hxl(df, [c[1] for c in cols], f"{OUT}/{out}")
        dd += [(out, c, t, d, u) for c, t, d, u in cols]
        print(out, df.shape)
    pd.DataFrame(dd, columns=["file", "column", "hxl_tag", "description", "unit"]).to_csv(f"{OUT}/data_dictionary.csv", index=False)
    print("data_dictionary.csv", len(dd), "rows")

if __name__ == "__main__":
    main()
