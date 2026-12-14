#!/usr/bin/env python3
"""
P3-13  Inputs for the Power BI report (clean CSVs without the HXL row, and a TopoJSON for the Shape map)
Usage: python P3_13_build_powerbi_inputs.py <data/package> <county zip or shapefile> <powerbi dir>
"""
import sys, os, json
import pandas as pd, geopandas as gpd, topojson as tp

PKG = sys.argv[1] if len(sys.argv) > 1 else "data/package"
GEO = sys.argv[2] if len(sys.argv) > 2 else "data/processed/kenya_counties_cod_gee.zip"
OUT = sys.argv[3] if len(sys.argv) > 3 else "powerbi"
os.makedirs(f"{OUT}/data", exist_ok=True)
rd = lambda f: pd.read_csv(f"{PKG}/{f}", skiprows=[1])

cm = rd("county_month_indicators.csv")
cm = cm[cm.warning_prob.notna()].copy()
cm["date"] = pd.to_datetime(cm.date)
nd = rd("ndma_phase_labels.csv"); nd["month"] = pd.to_datetime(nd.month)
nd["rk"] = nd.month_source.map({"caption": 0, "title": 1, "filename": 2})
nd = nd.sort_values(["county", "month", "rk"]).drop_duplicates(["county", "month"])[["county", "month", "phase"]]
cm = cm.merge(nd, left_on=["county", "date"], right_on=["county", "month"], how="left").drop(columns="month").rename(columns={"phase": "ndma_phase"})
cm["warning_alert"] = cm.warning_alert.astype(int)
cm = cm[["county", "date", "warning_prob", "warning_alert", "dsi", "spi3", "ndvi_z3", "vci", "rain_mm", "ndma_phase"]]
cm["date"] = cm.date.dt.strftime("%Y-%m-%d")
cm.to_csv(f"{OUT}/data/County_Month.csv", index=False)

pop = rd("county_population.csv"); sm = rd("county_exposure_summary.csv")
c = pop.merge(sm[["pcode", "pct_months_alert_2001_2026", "pct_months_alert_2021_2026", "longest_spell_months", "avg_people_in_alert",
                  "avg_children_u5_in_alert", "avg_women_15_49_in_alert"]], on="pcode")
c = c[["county", "pcode", "pop_2019_census", "women_15_49_est", "children_u5_est", "pct_months_alert_2001_2026",
       "pct_months_alert_2021_2026", "longest_spell_months", "avg_people_in_alert", "avg_children_u5_in_alert", "avg_women_15_49_in_alert"]]
c.to_csv(f"{OUT}/data/Counties.csv", index=False)

rd("asal_exposure_monthly.csv").to_csv(f"{OUT}/data/Exposure_Monthly.csv", index=False)
rd("validation_summary.csv").to_csv(f"{OUT}/data/Validation.csv", index=False)
rd("warning_model_summary.csv").to_csv(f"{OUT}/data/Warning_Model.csv", index=False)

g = gpd.read_file(GEO).to_crs(4326)
g["geometry"] = g.geometry.simplify(0.005, preserve_topology=True)
g = g[g.asal == 1][["county", "geometry"]]
assert len(g) == 23
tp.Topology(g, object_name="counties", prequantize=1e5).to_json(f"{OUT}/kenya_asal_counties.topojson")
print({f: len(pd.read_csv(f"{OUT}/data/{f}")) for f in os.listdir(f"{OUT}/data")}, os.path.getsize(f"{OUT}/kenya_asal_counties.topojson"))
