// P3-02: Monthly county means of rainfall (CHIRPS) and NDVI (MODIS)
// 23 NDMA-monitored ASAL counties, January 2001 to August 2026
var counties = ee.FeatureCollection('projects/gisworld-483801/assets/kenya_counties_cod')
  .filter(ee.Filter.eq('asal', 1))
  .select(['pcode', 'county']);

var startDate = ee.Date('2001-01-01');
var endDate = ee.Date('2026-09-01');
var nMonths = endDate.difference(startDate, 'month').round();      // 308
var monthIdx = ee.List.sequence(0, nMonths.subtract(1));

var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/PENTAD').select('precipitation');
var modis = ee.ImageCollection('MODIS/061/MOD13Q1');

var monthly = ee.ImageCollection.fromImages(monthIdx.map(function (i) {
  var s = startDate.advance(i, 'month');
  var e = s.advance(1, 'month');
  var rain = chirps.filterDate(s, e).sum().rename('rain_mm');
  var ndvi = modis.filterDate(s, e)
    .map(function (im) { return im.updateMask(im.select('SummaryQA').lte(1)); })
    .select('NDVI').mean().multiply(0.0001).rename('ndvi');
  return rain.addBands(ndvi).set('date', s.format('YYYY-MM-dd'));
}));

var table = monthly.map(function (img) {
  var d = img.get('date');
  return img.reduceRegions({
    collection: counties, reducer: ee.Reducer.mean(), scale: 1000, tileScale: 4
  }).map(function (f) { return f.set('date', d); });
}).flatten();

Export.table.toDrive({
  collection: table,
  description: 'kenya_asal_monthly_rain_ndvi',
  folder: 'gis_portfolio_p3',
  fileFormat: 'CSV',
  selectors: ['pcode', 'county', 'date', 'rain_mm', 'ndvi']
});
