// P3-11  Kenya ASAL drought early warning: Earth Engine App
// Project 3: Kenya ASAL drought early-warning and food-security exposure
// Author: Joseph Muhoro Mwangi
//
// Assets used (both must be shared "Anyone can read" before the app is published):
//   projects/gisworld-483801/assets/kenya_counties_cod        47 counties (OCHA COD-AB), field asal = 1 for the 23 ASAL counties
//   projects/gisworld-483801/assets/kenya_asal_county_month   county x month table: pcode, county, ym, warning_prob, dsi, spi3, ndvi_z3, vci
// Public data used live: CHIRPS pentad rainfall (UCSB-CHG/CHIRPS/PENTAD)

var counties = ee.FeatureCollection('projects/gisworld-483801/assets/kenya_counties_cod')
                 .filter(ee.Filter.eq('asal', 1));
var table = ee.FeatureCollection('projects/gisworld-483801/assets/kenya_asal_county_month');
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/PENTAD');

// ---------- settings ----------
var FIRST_VALIDATED = '2021-02';   // NDMA labels start here; earlier warning values are a hindcast
var DRY_WET = ['9e1f26', 'ec4647', 'efefef', '257de0', '0e3d7e'];
var ORANGE = ['fdeadc', 'f9b98a', 'f47230', 'c24e12', '7e3108'];

var INDICATORS = {
  'Early-warning probability (Alert or worse)': {key: 'warning_prob', min: 0, max: 1, palette: ORANGE, left: '0%', right: '100%'},
  'Drought Severity Index (DSI)': {key: 'dsi', min: -2.5, max: 2.5, palette: DRY_WET, left: '-2.5 dry', right: '+2.5 wet'},
  '3-month rainfall (SPI-3)': {key: 'spi3', min: -2.5, max: 2.5, palette: DRY_WET, left: '-2.5 dry', right: '+2.5 wet'},
  'Vegetation anomaly (NDVI z-score, 3-month)': {key: 'ndvi_z3', min: -2.5, max: 2.5, palette: DRY_WET, left: '-2.5 browner', right: '+2.5 greener'},
  'Vegetation Condition Index (VCI)': {key: 'vci', min: 0, max: 100, palette: DRY_WET, left: '0 worst', right: '100 best'}
};
var indNames = Object.keys(INDICATORS);

// months list from 2001-03 to 2026-08
var months = [];
for (var y = 2001; y <= 2026; y++) {
  for (var m = 1; m <= 12; m++) {
    var s = y + '-' + (m < 10 ? '0' + m : m);
    if (s >= '2001-03' && s <= '2026-08') months.push(s);
  }
}

var state = {ind: indNames[0], ym: months[months.length - 1], pcode: null};

// ---------- map ----------
var map = ui.Map();
map.setOptions('TERRAIN');
map.setCenter(38.3, 1.6, 6);
map.setControlVisibility({layerList: true, zoomControl: true, mapTypeControl: false, fullscreenControl: true});
map.style().set('cursor', 'crosshair');

// ---------- panel ----------
var panel = ui.Panel({style: {width: '380px', padding: '10px'}});
panel.add(ui.Label('Kenya ASAL drought early warning', {fontWeight: 'bold', fontSize: '20px', margin: '0 0 4px 0'}));
panel.add(ui.Label('23 NDMA-monitored arid and semi-arid counties, monthly, 2001-2026. Rainfall (CHIRPS) and vegetation (MODIS) indices, and a warning probability calibrated against NDMA drought phases. Click a county for its history.',
  {fontSize: '12px', color: '#555555', margin: '0 0 8px 0'}));

var indSelect = ui.Select({items: indNames, value: state.ind, onChange: function(v) { state.ind = v; update(); }, style: {stretch: 'horizontal'}});
panel.add(ui.Label('Map shows', {fontSize: '12px', color: '#555555', margin: '4px 0 0 0'}));
panel.add(indSelect);

var monthSelect = ui.Select({items: months, value: state.ym, onChange: function(v) { state.ym = v; update(); }, style: {stretch: 'horizontal'}});
var prevBtn = ui.Button({label: '< Previous', onClick: function() { step(-1); }});
var nextBtn = ui.Button({label: 'Next >', onClick: function() { step(1); }});
panel.add(ui.Label('Month', {fontSize: '12px', color: '#555555', margin: '8px 0 0 0'}));
panel.add(monthSelect);
panel.add(ui.Panel([prevBtn, nextBtn], ui.Panel.Layout.flow('horizontal')));

var hindcastLabel = ui.Label('', {fontSize: '12px', color: '#c24e12', margin: '2px 0 6px 0'});
panel.add(hindcastLabel);

var legendPanel = ui.Panel();
panel.add(legendPanel);

var rainCheck = ui.Checkbox({label: 'Also show live CHIRPS 3-month rainfall, % of 1991-2020 normal', value: false, onChange: function() { update(); }, style: {fontSize: '12px'}});
panel.add(rainCheck);

var detailTitle = ui.Label('Click a county on the map', {fontWeight: 'bold', fontSize: '15px', margin: '12px 0 2px 0'});
var detailText = ui.Label('', {fontSize: '12px', color: '#555555'});
var chartPanel = ui.Panel();
panel.add(detailTitle);
panel.add(detailText);
panel.add(chartPanel);

panel.add(ui.Label('Limits: the warning is calibrated on NDMA labels from Feb 2021 onward; earlier months are a hindcast and have not been validated. NDMA phases use rainfall and vegetation too, so this shows agreement with the operational classification, not independent ground truth. County means hide local variation.',
  {fontSize: '11px', color: '#777777', margin: '12px 0 4px 0'}));
panel.add(ui.Label('Data and code: github.com/josephmuhoro-gis/kenya-drought-early-warning', {fontSize: '11px', color: '#777777'}));

ui.root.clear();
ui.root.add(ui.SplitPanel(panel, map));

// ---------- functions ----------
function step(d) {
  var i = months.indexOf(state.ym) + d;
  if (i < 0 || i >= months.length) return;
  state.ym = months[i];
  monthSelect.setValue(state.ym, false);
  update();
}

function legend(cfg) {
  legendPanel.clear();
  var bar = ui.Thumbnail({
    image: ee.Image.pixelLonLat().select(0),
    params: {bbox: [0, 0, 1, 0.1], dimensions: '300x14', format: 'png', min: 0, max: 1, palette: cfg.palette},
    style: {stretch: 'horizontal', margin: '4px 0 0 0'}
  });
  legendPanel.add(bar);
  legendPanel.add(ui.Panel([
    ui.Label(cfg.left, {fontSize: '11px', color: '#555555', margin: '0'}),
    ui.Label(cfg.right, {fontSize: '11px', color: '#555555', margin: '0 0 0 auto', textAlign: 'right'})
  ], ui.Panel.Layout.flow('horizontal'), {stretch: 'horizontal'}));
}

function rain3Pct(ym) {
  var y = parseInt(ym.slice(0, 4), 10);
  var m = parseInt(ym.slice(5, 7), 10);
  var end = ee.Date.fromYMD(y, m, 1).advance(1, 'month');
  var cur = chirps.filterDate(end.advance(-3, 'month'), end).sum();
  var normals = ee.ImageCollection(ee.List.sequence(1991, 2020).map(function(yr) {
    var e = ee.Date.fromYMD(ee.Number(yr), m, 1).advance(1, 'month');
    return chirps.filterDate(e.advance(-3, 'month'), e).sum();
  })).mean();
  return cur.divide(normals).multiply(100).clipToCollection(counties);
}

function update() {
  var cfg = INDICATORS[state.ind];
  var key = cfg.key;
  var monthRows = table.filter(ee.Filter.eq('ym', state.ym));
  // join the month's values onto the county polygons
  var joined = counties.map(function(c) {
    var r = monthRows.filter(ee.Filter.eq('pcode', c.get('pcode'))).first();
    var v = ee.Number(ee.Algorithms.If(r, ee.Feature(r).get(key), -999));
    return c.set('val', v);
  });
  var img = ee.Image().float().paint(joined, 'val');
  img = img.updateMask(img.gt(-900));
  var outline = ee.Image().byte().paint(counties, 0, 1);

  map.layers().reset();
  if (rainCheck.getValue()) {
    map.addLayer(rain3Pct(state.ym), {min: 0, max: 200, palette: DRY_WET}, 'CHIRPS 3-month rainfall, % of normal', true, 0.8);
  }
  map.addLayer(img, {min: cfg.min, max: cfg.max, palette: cfg.palette}, state.ind, true, rainCheck.getValue() ? 0.55 : 0.9);
  map.addLayer(outline, {palette: '333333'}, 'County boundaries');
  if (state.pcode) {
    var sel = counties.filter(ee.Filter.eq('pcode', state.pcode));
    map.addLayer(ee.Image().byte().paint(sel, 0, 3), {palette: '000000'}, 'Selected county');
  }
  legend(cfg);
  hindcastLabel.setValue(state.ym < FIRST_VALIDATED ? 'Hindcast: this month is before NDMA labels (Feb 2021); the warning probability is not validated.' : '');
  if (state.pcode) showCounty(state.pcode);
}

function showCounty(pcode) {
  var cfg = INDICATORS[state.ind];
  var rows = table.filter(ee.Filter.eq('pcode', pcode)).sort('ym');
  counties.filter(ee.Filter.eq('pcode', pcode)).first().get('county').evaluate(function(name) {
    detailTitle.setValue(name);
  });
  monthRowsValue(pcode);
  chartPanel.clear();
  var chart = ui.Chart.feature.byFeature(rows, 'ym', cfg.key)
    .setChartType('LineChart')
    .setOptions({
      title: state.ind + ' over time',
      legend: {position: 'none'},
      lineWidth: 1.5,
      colors: ['#257de0'],
      hAxis: {showTextEvery: 36, slantedText: false, textStyle: {fontSize: 10}},
      vAxis: {viewWindow: {min: cfg.min, max: cfg.max}, textStyle: {fontSize: 10}},
      chartArea: {width: '82%'}
    });
  chartPanel.add(chart);
}

function monthRowsValue(pcode) {
  var cfg = INDICATORS[state.ind];
  var r = table.filter(ee.Filter.and(ee.Filter.eq('pcode', pcode), ee.Filter.eq('ym', state.ym))).first();
  ee.Dictionary(ee.Algorithms.If(r, ee.Feature(r).toDictionary(['warning_prob', 'dsi', 'spi3', 'ndvi_z3', 'vci']), ee.Dictionary({}))).evaluate(function(d) {
    if (!d || d.dsi === undefined) { detailText.setValue(state.ym + ': no data'); return; }
    detailText.setValue(state.ym + '  |  warning ' + Math.round(d.warning_prob * 100) + '%  |  DSI ' + d.dsi.toFixed(2) +
      '  |  SPI-3 ' + d.spi3.toFixed(2) + '  |  NDVI z3 ' + d.ndvi_z3.toFixed(2) + '  |  VCI ' + Math.round(d.vci));
  });
}

map.onClick(function(coords) {
  var pt = ee.Geometry.Point([coords.lon, coords.lat]);
  counties.filterBounds(pt).first().get('pcode').evaluate(function(pc) {
    if (!pc) return;
    state.pcode = pc;
    update();
  });
});

update();
