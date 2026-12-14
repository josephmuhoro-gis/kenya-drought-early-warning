# Power BI report: Kenya ASAL drought early warning

Builds a three-page report from the clean tables in `powerbi/data`. Use Power BI Desktop (free, Windows). Save the file as `powerbi/Kenya_ASAL_Drought.pbix`.

## 1. Load the data
1. Home > Get data > Text/CSV. Load each file in `powerbi/data` and choose Load: `County_Month`, `Counties`, `Exposure_Monthly`, `Validation`, `Warning_Model`.
2. Model view: drag `Counties[county]` onto `County_Month[county]`. Check: one (Counties) to many (County_Month), single direction.
3. Data view, `County_Month`: set `date` to Date type, `warning_prob` Percentage (0 decimals). Set `Exposure_Monthly[month]` to Date.
4. Column tools: select `County_Month[ndma_phase]` and leave blank values as blank (months with no bulletin).

## 2. Measures (Modeling > New measure; create each in `County_Month`)
```DAX
Avg Warning = AVERAGE ( County_Month[warning_prob] )

Avg DSI = AVERAGE ( County_Month[dsi] )

Counties Flagged =
CALCULATE ( DISTINCTCOUNT ( County_Month[county] ), County_Month[warning_alert] = 1 )

People Exposed =
SUMX ( FILTER ( County_Month, County_Month[warning_alert] = 1 ), RELATED ( Counties[pop_2019_census] ) )

Women 15-49 Exposed =
SUMX ( FILTER ( County_Month, County_Month[warning_alert] = 1 ), RELATED ( Counties[women_15_49_est] ) )

Children U5 Exposed =
SUMX ( FILTER ( County_Month, County_Month[warning_alert] = 1 ), RELATED ( Counties[children_u5_est] ) )

ASAL Population = SUM ( Counties[pop_2019_census] )

Share Exposed = DIVIDE ( [People Exposed], [ASAL Population] )

Share of Months Flagged =
DIVIDE ( CALCULATE ( COUNTROWS ( County_Month ), County_Month[warning_alert] = 1 ), COUNTROWS ( County_Month ) )

NDMA Counties Alert or Worse =
CALCULATE ( DISTINCTCOUNT ( County_Month[county] ), County_Month[ndma_phase] IN { "Alert", "Alarm", "Emergency" } )

Hindcast Note =
IF ( MIN ( County_Month[date] ) < DATE ( 2021, 2, 1 ), "Includes months before Feb 2021: hindcast, warning not validated against NDMA", "" )
```
Note: People Exposed adds up a county's population once for every flagged month in the filter. Use these measures with one month selected (slicer set to a single month) or in the monthly line chart, where each point is one month. For a range of months, use `Share of Months Flagged` instead.

## 3. Page 1: Overview
1. Slicer (Between style) on `County_Month[date]`. Set the range to one month to read a single month. Slicer (dropdown) on `County_Month[ndma_phase]` is optional.
2. Cards: `Counties Flagged`, `People Exposed`, `Share Exposed`. Add a text box or card with `Hindcast Note`.
3. Shape map (Visualizations): Location = `County_Month[county]`, Color saturation = `Avg Warning`.
   - Format > Map settings > Custom map > Add map type > choose `powerbi/kenya_asal_counties.topojson`. The property that matches is `county`.
   - Format > Colors > Gradient: minimum 0 `#fdeadc`, maximum 1 `#7e3108`.
   - If the map stays blank, check that the Location field is `county` and that the TopoJSON loaded.
   - Fallback if Shape map is unavailable: Filled map with Location = `county` and a column `country` = "Kenya" added in Power Query.
4. Line chart: Axis = `Exposure_Monthly[month]`, Values = `Exposure_Monthly[share_of_asal_population]` (format as %). This ignores the slicer by design (use Format > Edit interactions to turn it off).
5. Table: `county`, `Avg Warning`, `Avg DSI`, `ndma_phase`; sort descending by `Avg Warning`.

## 4. Page 2: Which counties are hit hardest
1. Clustered bar chart: Axis = `Counties[county]`, Values = `Counties[avg_people_in_alert]`, sort descending.
2. Second bar chart: Values = `Counties[pct_months_alert_2001_2026]`.
3. Slicer to switch measure: Field parameter (Modeling > New parameter > Fields) with the three Counties columns, used as the bar chart value.
4. Cross-filter the map and the bars by clicking a county.

## 5. Page 3: Validation and limits
1. Table from `Validation` (index description, Spearman, AUC with intervals) and `Warning_Model` (cross-validated AUC, hit rate, false alarms).
2. Text box with the limits from `DATA_QUALITY.md` (shared inputs with NDMA, timing better than ranking, hindcast before Feb 2021, fixed 2019 population).

## 6. Finish
1. Theme: View > Themes. Use a light background and keep text in dark grey.
2. Add titles and alt text to each visual (Format > General > Alt text).
3. File > Save as `Kenya_ASAL_Drought.pbix` in `powerbi/`. Also File > Export > PDF, and save a PNG of page 1 for LinkedIn.
4. Publishing online requires a work or school Power BI account. If you have none, the .pbix plus PDF plus screenshots in the repo is enough to show the skill.
