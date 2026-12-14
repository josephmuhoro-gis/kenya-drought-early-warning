# Training guide: reading and using the Kenya ASAL drought early-warning products

For county and NGO analysts who need to read the monthly drought picture, check it against NDMA bulletins and report how many people are affected. About 45 minutes. No coding is needed for Parts 1 to 4.

## Part 1. What the products show (10 min)
- **SPI-3**: rainfall over the last three months compared with the 1991-2020 normal for the same months, in standard deviations. Below -1 is clearly dry.
- **NDVI anomaly (3-month)** and **VCI**: how green the vegetation is compared with the same month in 2001-2020. VCI runs from 0 (worst on record) to 100 (best).
- **Drought Severity Index (DSI)**: the average of SPI-3 and the 3-month vegetation anomaly. Negative means drier and browner than normal.
- **Warning probability**: the chance, from 0 to 100%, that NDMA would classify the county Alert or worse. A county is flagged at 50% or more.
- **People exposed**: the 2019 census population (and women 15-49, children under 5) of flagged counties.

## Part 2. Use the Earth Engine App (10 min)
App: https://gisworld-483801.projects.earthengine.app/view/kenya-drought-early-warning
1. Leave "Early-warning probability" selected and pick the latest month. Darker orange means a higher probability.
2. Change the map to DSI. Red means dry, blue means wet.
3. Click a county. Read its warning, DSI, SPI-3, vegetation anomaly and VCI for that month, and its history chart.
4. Tick the CHIRPS checkbox to see rainfall as a percentage of normal for the last three months.
5. Use Previous and Next to step through months.

## Part 3. Use the dashboard (10 min)
Open `dashboard/index.html`.
1. Move the month slider or press Play to watch drought build and ease from 2001 to 2026.
2. Choose "NDMA drought phase" on the map to see what NDMA published, then switch back to the warning to compare. Months with no readable bulletin show grey.
3. Change the population group to women 15-49 or children under 5 to see how many are in flagged counties.
4. In "Which counties are hit hardest", switch between average people and share of months. Kilifi ranks first by people, Wajir by frequency.
5. Open "Table view" if you need the numbers for the month in a report.

## Part 4. Reading it carefully (10 min)
- A flag is a prompt to look at the NDMA bulletin, rainfall and field reports, not a declaration of a drought phase.
- The warning follows the timing of drought well and the ranking of counties within one month less well. Do not rank two nearby counties on a small difference.
- Months before February 2021 are a hindcast and have not been checked against NDMA.
- Counties are averages. A county flagged Normal can still have local drought, especially large counties such as Turkana, Marsabit and Wajir.
- NDMA phases and these indices both use rainfall and vegetation, so agreement between them is not an independent test.
- Population is the 2019 census, held fixed.

## Part 5. Use the data in your own tools (5 min)
The CSVs in `data/package` are HXL-tagged: row 1 holds column names, row 2 holds hashtags, data starts in row 3. `data_dictionary.csv` describes every column.
- **Excel or Power BI**: open the CSV and delete row 2 (or skip it in Power Query: Remove Top Rows after promoting headers) before charting.
- **Python**: `pd.read_csv("county_month_indicators.csv", skiprows=[1])`.
- **QGIS**: join `county_month_indicators.csv` to the county boundaries on `pcode`.

## Exercise
Find the three months with the largest share of ASAL people in Alert or worse in 2022. Name the two counties with the highest warning in October 2022. Then check NDMA's October 2022 bulletin and note whether it agrees. Say in one sentence what the satellite view adds and what it cannot tell you.
