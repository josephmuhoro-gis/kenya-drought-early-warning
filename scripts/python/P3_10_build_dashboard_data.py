#!/usr/bin/env python3
"""
P3-10  Build the data file for the dashboard (dashboard/data.js)
Project 3: Kenya ASAL drought early warning and exposure

Reads data/package (HXL tables) and the county boundaries, writes dashboard/data.js:
  window.DATA = { months, counties[ {pcode,name,asal,pop,women,u5,ring(s) of simplified geometry,
                  series{warn,dsi,spi3,ndvi_z3,vci,rain}, ndma{month_index:phase}} ],
                  exposure monthly, county summary, validation, model }
Geometry is simplified (0.01 degree tolerance) for display only.
Usage: python P3_10_build_dashboard_data.py <data/package> <county zip or shapefile> <dashboard dir>
"""
import sys, json, os
import numpy as np, pandas as pd, geopandas as gpd

PKG = sys.argv[1] if len(sys.argv) > 1 else "data/package"
GEO = sys.argv[2] if len(sys.argv) > 2 else "data/processed/kenya_counties_cod_gee.zip"
OUT = sys.argv[3] if len(sys.argv) > 3 else "dashboard"
os.makedirs(OUT, exist_ok=True)

def rd(f):
    return pd.read_csv(f"{PKG}/{f}", skiprows=[1])

def r(x, n):
    return None if pd.isna(x) else round(float(x), n)

ind = rd("county_month_indicators.csv")
ind["date"] = pd.to_datetime(ind.date)
months = sorted(ind[ind.warning_prob.notna()].date.unique())
months = [pd.Timestamp(m) for m in months]
mi = {m: i for i, m in enumerate(months)}
labels = [m.strftime("%Y-%m") for m in months]

pop = rd("county_population.csv").set_index("pcode")
summ = rd("county_exposure_summary.csv").set_index("pcode")
ndma = rd("ndma_phase_labels.csv")
ndma["month"] = pd.to_datetime(ndma.month)
rank = {"caption": 0, "title": 1, "filename": 2}
ndma["rk"] = ndma.month_source.map(rank)
ndma = ndma.sort_values(["county", "month", "rk"]).drop_duplicates(["county", "month"])

g = gpd.read_file(GEO).to_crs(4326)
g["geometry"] = g.geometry.simplify(0.01, preserve_topology=True)
fields = [("warning_prob", "warn", 3), ("dsi", "dsi", 2), ("spi3", "spi3", 2), ("ndvi_z3", "ndvi_z3", 2), ("vci", "vci", 1), ("rain_mm", "rain", 1)]

def rings(geom):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    out = []
    for p in polys:
        out.append([[round(x, 3), round(y, 3)] for x, y in p.exterior.coords])
    return out

counties = []
for _, row in g.iterrows():
    c = {"pcode": row.pcode, "name": row.county, "asal": int(row.asal), "rings": rings(row.geometry)}
    if row.pcode in pop.index:
        p = pop.loc[row.pcode]
        c.update(pop=int(p.pop_2019_census), women=int(p.women_15_49_est), u5=int(p.children_u5_est))
        s = summ.loc[row.pcode]
        c["summary"] = {k: (None if pd.isna(s[k]) else float(s[k])) for k in
                        ["pct_months_alert_2001_2026", "pct_months_alert_2021_2026", "longest_spell_months", "avg_people_in_alert",
                         "avg_children_u5_in_alert", "avg_women_15_49_in_alert"]}
        d = ind[ind.pcode == row.pcode].set_index("date")
        c["series"] = {k: [r(d.loc[m, col], n) if m in d.index else None for m in months] for col, k, n in fields}
        nd = ndma[ndma.county == row.county]
        c["ndma"] = {str(mi[m]): ph for m, ph in zip(nd.month, nd.phase) if m in mi}
    counties.append(c)
assert sum(c["asal"] for c in counties) == 23 and sum("series" in c for c in counties) == 23

ex = rd("asal_exposure_monthly.csv"); ex["month"] = pd.to_datetime(ex.month)
ex = ex.set_index("month")
exposure = {
    "counties": [int(ex.loc[m, "counties_alert"]) for m in months],
    "people": [int(ex.loc[m, "people_exposed"]) for m in months],
    "women": [int(ex.loc[m, "women_15_49_exposed"]) for m in months],
    "u5": [int(ex.loc[m, "children_u5_exposed"]) for m in months],
    "ndma_counties": [None if pd.isna(ex.loc[m, "ndma_counties_alert"]) else int(ex.loc[m, "ndma_counties_alert"]) for m in months],
    "ndma_people": [None if pd.isna(ex.loc[m, "ndma_people_exposed"]) else int(ex.loc[m, "ndma_people_exposed"]) for m in months],
}
val = rd("validation_summary.csv"); mod = rd("warning_model_summary.csv")
data = {"months": labels, "firstValidated": "2021-02", "total_pop": int(pop.pop_2019_census.sum()),
        "counties": counties, "exposure": exposure,
        "validation": json.loads(val.to_json(orient="records")), "model": json.loads(mod.to_json(orient="records"))}
with open(f"{OUT}/data.js", "w", encoding="utf-8") as f:
    f.write("window.DATA=" + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n")
print("months", len(labels), "counties", len(counties), "bytes", os.path.getsize(f"{OUT}/data.js"))
