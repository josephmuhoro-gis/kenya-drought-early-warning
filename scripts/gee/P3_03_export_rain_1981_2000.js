// P3-03: Monthly county rainfall (CHIRPS) January 1981 to December 2000
// Extends the rainfall record so SPI can use a 30-year baseline (1991-2020).
var counties = ee.FeatureCollection('projects/gisworld-483801/assets/kenya_counties_cod')
  .filter(ee.Filter.eq('asal', 1))
  .select(['pcode', 'county']);

var startDate = ee.Date('1981-01-01');
var endDate = ee.Date('2001-01-01');
var nMonths = endDate.difference(startDate, 'month').round();      // 240
var monthIdx = ee.List.sequence(0, nMonths.subtract(1));
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/PENTAD').select('precipitation');

var monthly = ee.ImageCollection.fromImages(monthIdx.map(function (i) {
  var s = startDate.advance(i, 'month');
  return chirps.filterDate(s, s.advance(1, 'month')).sum().rename('rain_mm')
    .set('date', s.format('YYYY-MM-dd'));
}));

var table = monthly.map(function (img) {
  var d = img.get('date');
  return img.reduceRegions({
    collection: counties, reducer: ee.Reducer.mean().setOutputs(['rain_mm']), scale: 1000, tileScale: 4
  }).map(function (f) { return f.set('date', d); });
}).flatten();

Export.table.toDrive({
  collection: table,
  description: 'kenya_asal_monthly_rain_1981_2000',
  folder: 'gis_portfolio_p3',
  fileFormat: 'CSV',
  selectors: ['pcode', 'county', 'date', 'rain_mm']
});
