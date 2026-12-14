# Data package: Kenya ASAL drought early warning and exposure

Eight CSV files for the 23 arid and semi-arid (ASAL) counties monitored by the National Drought Management Authority (NDMA). Row 1 holds column names, row 2 holds [HXL](https://hxlstandard.org) hashtags, data starts in row 3 (pandas: `pd.read_csv(f, skiprows=[1])`). Every column is described in `data_dictionary.csv`.

| File | Rows | Content |
|---|---|---|
| `county_month_indicators.csv` | 7,084 | County x month (Jan 2001 to Aug 2026): rainfall, SPI-1/3/6, NDVI, NDVI z-scores, VCI, Drought Severity Index, calibrated warning probability |
| `county_population.csv` | 23 | 2019 census population, women 15-49, children under 5, comparison with WorldPop |
| `county_exposure_summary.csv` | 23 | Share of months in Alert or worse, longest spell, average people exposed, rankings |
| `asal_exposure_monthly.csv` | 306 | Counties and people in Alert or worse per month, modelled and (where available) NDMA |
| `ndma_phase_labels.csv` | 828 | County drought phases read from NDMA bulletins, Feb 2021 onwards (validation labels) |
| `validation_summary.csv` | 7 | Agreement of each index with NDMA phases, with 95% intervals |
| `warning_model_summary.csv` | 8 | Cross-validated performance of the calibrated warning score |
| `data_dictionary.csv` | 70 | File, column, HXL tag, description, unit |

Read `DATA_QUALITY.md` in the repository root before using the warning probabilities or the exposure counts.

## Sources and licences

| Data | Source | Licence / terms |
|---|---|---|
| Rainfall | CHIRPS pentad v2 (UCSB Climate Hazards Center), via Google Earth Engine | Public domain |
| Vegetation | MODIS MOD13Q1 v061 NDVI (NASA LP DAAC), via Google Earth Engine | NASA open data, no restrictions |
| County boundaries | OCHA COD-AB Kenya admin 1 (source IEBC; contributor OCHA ROSEA), Humanitarian Data Exchange | CC BY-IGO. Credit IEBC / OCHA ROSEA; not an official national administrative layer |
| Population totals | Kenya National Bureau of Statistics, 2019 Population and Housing Census, vol. I | Official statistics, cite KNBS |
| Age shares | WorldPop 2020 age-sex structure (100 m), via Google Earth Engine | CC BY 4.0 |
| Drought phases | NDMA National Drought Early Warning Bulletins (knowledgeweb.ndma.go.ke) | Government publication; labels here are transcribed facts, cite NDMA |

The derived tables in this package are released under CC BY 4.0. Please cite this repository and the sources above.
