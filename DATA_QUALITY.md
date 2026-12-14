# Data quality statement: Kenya ASAL drought early warning and exposure

Scope: 23 NDMA-monitored ASAL counties, monthly, January 2001 to August 2026. Prepared by Joseph Muhoro Mwangi.

## What was checked, and the result

| Check | Result |
|---|---|
| Export completeness: 23 counties x 308 months (2001-2026) and 23 x 240 months (1981-2000) of rainfall and NDVI | No missing or empty values in the exports |
| SPI calibration over the 1991-2020 baseline | SPI-3 mean -0.003, standard deviation 1.000, 15.6% of months at or below -1 |
| County boundaries | 47 counties, 23 flagged ASAL; one invalid polygon (West Pokot) repaired, area unchanged |
| NDMA phase extraction | 36 bulletins accepted (35 distinct months, Feb 2021 to Jun 2026, plus Oct 2026), month taken from the map caption and checked to within one month of the title; 24 bulletins not used (13 maps without phase text, 11 with incomplete or conflicting text) |
| Validation, 785 county-months (Normal 517, Alert 177, Alarm 86, Emergency 3, Pre-Alert 2; Recovery excluded) | DSI Spearman 0.65 (0.54-0.71); AUC for Alert or worse 0.90 (0.85-0.94); 95% intervals bootstrapped by month |
| Calibrated warning score, leave-one-year-out | AUC 0.93 (0.88-0.96) same month, 0.92 (0.87-0.95) one month ahead; flags 82% of NDMA Alert-or-worse county-months, 19% of flags are false alarms |
| Exposure against NDMA, 30 months with a full bulletin | Pearson 0.96, mean modelled 5.6 million people against 6.0 million observed, mean absolute error 1.2 million (7% of population) |

## Limitations to keep in mind

1. **Agreement, not independent truth.** NDMA phases are themselves built from rainfall, vegetation and other indicators, so the validation shows how well the satellite indices reproduce the operational classification. It is not a test against food insecurity or livestock outcomes.
2. **Better at "when" than "where".** The monthly ASAL-wide series agrees closely with NDMA (Spearman 0.84), but within a single month the ranking of counties agrees less (median Spearman 0.32).
3. **Fixed thresholds are conservative.** A fixed DSI of -1 detects 19% of NDMA Alert-or-worse county-months; the calibrated score exists for that reason. Use `warning_prob`, not `dsi_class`, for warning.
4. **Labels cover 2021 to 2026 only.** The warning model was fitted on those months. Scores for 2001-2020 are a hindcast and have not been validated against NDMA phases. Bulletins for 2016-2020 exist but were not used. 2024 had no Alert-or-worse county-months, so the cross-validated AUC for that year is not defined.
5. **Few Emergency and Pre-Alert labels** (3 and 2 county-months), so those classes are not evaluated separately. Alert, Alarm and Emergency are combined into "Alert or worse".
6. **Population is fixed at the 2019 census** for all months. Exposure counts for earlier years are over-stated relative to the population at the time and counts for recent years are slightly low.
7. **Population source choice.** WorldPop county totals are 1.27 times the census for the 23 counties (0.70 to 3.08 by county; largest in Mandera, Wajir, Garissa). Census totals are used; WorldPop supplies only age shares. The WorldPop totals are kept in `county_population.csv`.
8. **County means hide local variation.** One value per county per month means within-county pockets of drought are not visible, especially for large counties such as Turkana, Marsabit and Wajir.
9. **Dates.** NDMA bulletins classify the previous month; `ndma_phase_labels.csv` uses the month the bulletin classifies. Where two bulletins cover the same county-month, both rows are kept in the label file and the first by priority (caption, then title, then filename) is used in the analysis.

## Reproducibility

Scripts `P3_02` to `P3_09` regenerate every table from the Earth Engine exports and the NDMA bulletins. Random procedures use fixed seeds. `requirements.txt` lists the Python packages; `pdftotext` (Poppler) is needed to read the bulletins.
