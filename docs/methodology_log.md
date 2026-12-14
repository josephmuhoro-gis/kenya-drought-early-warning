# Methodology log: Kenya ASAL drought early-warning

## P3-01 Study area and boundaries
- Study set: the 23 ASAL counties monitored in NDMA's monthly National Drought Early Warning Bulletin (Baringo, Embu, Garissa, Isiolo, Kajiado, Kilifi, Kitui, Kwale, Laikipia, Lamu, Makueni, Mandera, Marsabit, Meru, Narok, Nyeri, Samburu, Taita Taveta, Tana River, Tharaka Nithi, Turkana, Wajir, West Pokot).
- Boundaries: OCHA COD-AB Kenya (HDX "Kenya - Subnational Administrative Boundaries", IEBC source), administrative level 1 (47 counties; Ilemi Triangle excluded). One self-intersecting polygon (West Pokot) repaired; area unchanged. Uploaded to Earth Engine as kenya_counties_cod with an asal flag.

## P3-02 Monthly county series
- Rainfall: CHIRPS v2 pentad (UCSB-CHG/CHIRPS/PENTAD), pentads summed by calendar month; county mean at 1 km sampling.
- Vegetation: MODIS MOD13Q1 v061 NDVI (250 m, 16-day), pixels with SummaryQA 0 or 1, monthly mean; county mean at 1 km.
- Output: data/raw/kenya_asal_monthly_rain_ndvi.csv, 23 counties x 308 months (Jan 2001 to Aug 2026), 7,084 rows. Checks: no duplicates, no missing values, all values in range; 2001-2020 mean annual rainfall ranges from about 330 mm (Turkana) to about 1,250 mm (Nyeri).

## P3-03 Rainfall record extension
- Rainfall extended back to January 1981 (script P3_03) so that SPI is fitted on a 30-year baseline (1991-2020).

## P3-04 Drought indices (script P3_04_drought_indices.py)
- SPI-1, SPI-3, SPI-6: rolling rainfall totals, gamma distribution fitted per county and calendar month on the 1991-2020 baseline (zero totals as a point mass), transformed to a standard normal variate. Check over the baseline: SPI-3 mean -0.003, sd 1.000; 15.6% of county-months at or below -1 (16% expected under a normal distribution).
- NDVI anomaly (ndvi_z) and Vegetation Condition Index (vci) against the 2001-2020 baseline for the same county and calendar month; vci capped to 0-100 (values outside the baseline range).
- Drought Severity Index (dsi) = mean of SPI-3 and the 3-month mean NDVI anomaly. Class thresholds fixed before validation: normal > -0.5; pre-alert -0.5 to -1.0; alert -1.0 to -1.5; alarm -1.5 to -2.0; emergency <= -2.0.
- Output: data/processed/kenya_asal_drought_indices.csv, 7,084 county-months (Jan 2001 to Aug 2026); the first two months lack a 3-month NDVI mean, 46 rows without DSI in total.
- The most recent month (Aug 2026) is provisional because the latest CHIRPS pentads may be incomplete.

## P3-05 NDMA county drought phases (script P3_05_parse_ndma_bulletins.py)
- Source: NDMA National Drought Early Warning Bulletins, knowledgeweb.ndma.go.ke (60 monthly national bulletins, 2021 to 2026, saved in data/raw/ndma_bulletins).
- Method: bulletin text extracted with pdftotext; reference month taken from the phase-classification caption (checked to lie within one month of the month in the file name); county phases read from the phase table or the overview narrative. A bulletin is accepted only if all 23 counties are assigned exactly once and no county appears under two phases.
- Result: 36 bulletins accepted (35 distinct months, February 2021 to June 2026, plus Oct 2026); 24 not used, of which 13 give the phases only on a map image and 11 have incomplete or internally inconsistent text. The list with reasons is in data/processed/ndma_phase_review.csv.
- Phase mix of the 785 county-months used in validation: Normal 517, Alert 177, Alarm 86, Emergency 3, Pre-Alert 2 (the Pre-Alert class was introduced in 2026); months labelled Recovery are excluded.

## P3-06 Validation of the indices against NDMA phases (script P3_06_validate_vs_ndma.py)
- Ordinal NDMA phase (Normal 0 to Emergency 4) against each index over 785 county-months. Intervals: 2,000 bootstrap resamples of whole months.
- Spearman correlation / AUC for NDMA Alert or worse: DSI 0.65 / 0.90; 3-month NDVI anomaly 0.73 / 0.94; SPI-6 0.59 / 0.86; SPI-3 0.41 / 0.76; SPI-1 0.15 / 0.60.
- Monthly series of mean NDMA phase against mean DSI: Spearman 0.84 (95% interval 0.68 to 0.92, 35 months). Within-month agreement across counties: median Spearman 0.32.
- The DSI threshold fixed in advance (<= -1.0) detects 20% of NDMA Alert-or-worse county-months with 12% false alarms; at <= -0.5, 58% with 17%.
- NDMA's classification draws on indicators that overlap with the satellite inputs (vegetation condition and rainfall) as well as field indicators (production, access, utilisation); the validation therefore measures agreement with the operational classification, not with independent ground truth.

## P3-07 Calibrated warning score (script P3_07_calibrated_warning_score.py)
- Logistic regression for the probability of NDMA Alert or worse from SPI-3, SPI-6, 3-month NDVI anomaly and VCI. Leave-one-year-out cross-validation (each year predicted by a model fitted on the other years).
- Out-of-sample AUC 0.93 (95% 0.88 to 0.96), hit rate 82% at 19% false-alarm ratio (probability >= 0.5). Using the previous month's satellite data to predict the bulletin phase (one-month lead): AUC 0.92 (0.87 to 0.95). Rainfall indices alone: 0.82. By year the AUC is 0.81 to 0.95.
- Output: data/processed/kenya_asal_warning_score.csv (warning probability for each county-month, 2001 to 2026; fitted on all labelled months).

## P3-08 Population and exposure (script P3_08_exposure.py)
- Population: county totals from the KNBS 2019 Population and Housing Census (23 counties, 17,089,055 people; data/raw/kenya_county_population_2019_census.csv). Women aged 15-49 (4.13 million) and children under 5 (2.41 million) are the census total multiplied by each county's WorldPop 2020 age shares. WorldPop 2020 county totals were compared with the census and not used for totals: the ASAL total is 21.7 million (1.27 times the census) and the ratio by county ranges from 0.70 to 3.08, highest in Mandera, Wajir and Garissa. The census total is the official enumeration, and exposure here is a county-level quantity.
- Population is held at the 2019 census level for all months (no projection), so exposed numbers for later years are conservative.
- Exposure: a county-month is in Alert or worse when the calibrated warning probability is >= 0.5; exposed people = county population in those county-months.
- Check against NDMA: for the 30 months with a complete bulletin, out-of-sample modelled exposed population against the NDMA-observed one: Pearson 0.96, Spearman 0.93; mean 5.6 million modelled against 6.0 million observed; mean absolute error 1.2 million (7% of the ASAL population).
- Hindcast 2001-2020: the model was fitted on 2021-2026 labels only. The annual mean share of the ASAL population in Alert or worse peaks in 2009 (93%), 2017 (83%), 2022 (81%), 2011 (72%) and is lowest in 2020 (0.4%), 2007 (8%) and 2024 (8%). Hindcast values before 2021 are a model extrapolation, not validated against NDMA labels.

## P3-09 Data package and quality statement (script P3_09_build_data_package.py)
- Eight HXL-tagged CSVs written to data/package (county-month indicators and warning score, county population, county exposure summary, monthly ASAL exposure, NDMA phase labels, validation summary, warning model summary) plus a 70-row data dictionary. The script stops if any column is missing from, or not documented in, the dictionary.
- DATA_QUALITY.md lists the checks and results and nine limitations. requirements.txt lists the Python packages; pdftotext is needed for the bulletin parser.
- Licences recorded: CHIRPS public domain; MODIS NASA open data; WorldPop CC BY 4.0; KNBS census cite; NDMA bulletins cite; COD-AB licence to confirm on the HDX page. Derived tables CC BY 4.0.

## P3-10 Interactive dashboard (dashboard/index.html, built from data.js by P3_10_build_dashboard_data.py)
- Static page, no server or external libraries; opens from the folder or from GitHub Pages. Data are the HXL package tables (county-month indicators, population, exposure, NDMA labels, validation), boundaries simplified to 0.01 degrees for display only.
- Map indicators: warning probability, DSI, SPI-3, NDVI anomaly, VCI, rainfall, NDMA phase. Probability and rainfall use one-hue sequential scales; DSI, SPI, NDVI anomaly and VCI use a red (dry) to blue (wet) scale with a grey midpoint. Month slider with animation, population group selector (all, women 15-49, children under 5), county detail with NDMA phase strip, ASAL-wide exposure series (model and NDMA), county ranking (3 measures), validation and limitations panels, table view, light and dark themes, keyboard operation.
- Months before February 2021 are marked as hindcast on the page.
- Checked in a headless browser: no script errors at desktop and phone width, light and dark.

## P3-11 Earth Engine App (scripts/gee/P3_11_drought_app.js)
- Published app: https://gisworld-483801.projects.earthengine.app/view/kenya-drought-early-warning. Reads the county boundaries asset and a county-month table (data/processed/kenya_asal_county_month_gee.csv, 7,038 rows) uploaded as an Earth Engine asset; optional live CHIRPS layer showing 3-month rainfall as a percentage of the 1991-2020 normal.
- Controls: indicator, month (previous/next), county click with history chart. Months before February 2021 carry a hindcast notice. Opened and checked in a signed-out browser window.

## P3-12 Training guide (docs/training_guide.md)
- Five-part guide (about 45 minutes) on reading the indices, using the app and dashboard, interpreting flags with the stated limits, and using the HXL tables in Excel, Python and QGIS, with one exercise.

## Licence check, county boundaries
- OCHA COD-AB Kenya (HDX dataset cod-ab-ken; source IEBC; contributor OCHA ROSEA): licence Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO), as stated on the HDX dataset page. Sharing the county asset and the app is allowed with credit. HDX notes the layer is not an official administrative layer from national authorities.

## P3-13 Power BI inputs (scripts/python/P3_13_build_powerbi_inputs.py, powerbi/)
- Clean tables for Power BI (the HXL hashtag row removed): County_Month (7,038 rows, with NDMA phase joined where a bulletin exists), Counties (23), Exposure_Monthly (306), Validation (7), Warning_Model (8). A TopoJSON of the 23 ASAL counties (simplified for display, 33 KB) for the Shape map. POWERBI_GUIDE.md gives the model, DAX measures and the three report pages.

## P3-14 Power BI report (powerbi/Kenya_ASAL_Drought.pbix)
- Three pages: (1) overview with month selector, KPI cards (share of ASAL population exposed, people exposed, counties flagged), a shape map of warning probability by county, the 2001-2026 exposure series and a county table; (2) county ranking by average people in Alert or worse and by share of months flagged; (3) validation table against NDMA phase labels with a limitations note.
- Model: County_Month related many-to-one to Counties; measures defined in DAX (Avg Warning, Avg DSI, Counties Flagged, People Exposed, ASAL Population, Share Exposed). Population is the 2019 census.
- Visuals carry descriptive titles and alt text. Exports: Kenya_ASAL_Drought_report.pdf and one PNG per page, all in powerbi/.
