# Kenya ASAL drought early warning and food-security exposure

A monthly drought monitoring and early-warning product for the 23 arid and semi-arid (ASAL) counties that Kenya's National Drought Management Authority (NDMA) tracks. It combines satellite rainfall and vegetation into a county drought index, turns it into a calibrated early-warning probability, tests both against NDMA's own drought phases, and counts the people living in counties in Alert or worse.

**Live products**
- Earth Engine App: https://gisworld-483801.projects.earthengine.app/view/kenya-drought-early-warning
- Interactive dashboard: https://josephmuhoro-gis.github.io/kenya-drought-early-warning/dashboard/

## Main results
- Drought Severity Index (rainfall plus vegetation) agrees with NDMA phases on 785 county-months: Spearman 0.65, AUC for Alert or worse 0.90.
- The calibrated warning score, tested leave-one-year-out, reaches AUC 0.93 for the same month and 0.92 one month ahead; it flags 82% of NDMA Alert-or-worse county-months, with 19% false alarms.
- Modelled population in Alert or worse tracks NDMA-based counts over 30 months (correlation 0.96, mean error 7% of the ASAL population).
- Limits are stated in `DATA_QUALITY.md`: NDMA phases share inputs with the satellite indices, the score is better at timing than at ranking counties within a month, and months before February 2021 are a hindcast.

## Data (open)
CHIRPS rainfall (UCSB), MODIS NDVI (NASA), OCHA COD-AB county boundaries (IEBC, CC BY-IGO), KNBS 2019 census, WorldPop 2020 age structure, NDMA drought bulletins. Derived tables are in `data/package` as HXL-tagged CSVs with a data dictionary.

## Repository
| Folder | Content |
|---|---|
| `scripts/gee` | Earth Engine exports (rainfall, NDVI) and the Earth Engine App |
| `scripts/python` | Indices, NDMA bulletin parser, validation, warning model, exposure, data package, dashboard data (P3_04 to P3_10) |
| `data/package` | Final tables, data dictionary, README |
| `dashboard` | Interactive web dashboard (open `index.html`) |
| `docs` | Methodology log, training guide |
| `DATA_QUALITY.md` | Checks, results and limitations |

## Reproduce
1. Run the two Earth Engine exports (`P3_02`, `P3_03`) and save the CSVs to `data/raw`.
2. Place the NDMA bulletins in `data/raw/ndma_bulletins` (not included; download from knowledgeweb.ndma.go.ke).
3. `pip install -r requirements.txt`, then run `P3_04` to `P3_10` in order (each script lists its inputs and outputs at the top).

Author: Joseph Muhoro Mwangi

## Power BI report
`powerbi/Kenya_ASAL_Drought.pbix` is a three-page report (overview, county ranking, validation). A PDF export and a PNG of each page are in `powerbi/`; see `powerbi/POWERBI_GUIDE.md` for the model and DAX measures.
