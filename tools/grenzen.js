// Erzeugt docs/data/grenzen.json (Deutschland und Nachbarländer) aus Natural Earth (Paket world-atlas).
const tj = require('topojson-client');
const w = require('world-atlas/countries-10m.json');
const fc = tj.feature(w, w.objects.countries);
const ids = {'276': 'DE', '040': 'AT', '756': 'CH', '250': 'FR', '056': 'BE', '528': 'NL', '442': 'LU', '208': 'DK', '616': 'PL', '203': 'CZ'};
const r = c => Array.isArray(c[0]) ? c.map(r) : [+c[0].toFixed(3), +c[1].toFixed(3)];
const out = {type: 'FeatureCollection', features: fc.features.filter(f => ids[f.id]).map(f => ({type: 'Feature', properties: {k: ids[f.id]}, geometry: {type: f.geometry.type, coordinates: r(f.geometry.coordinates)}}))};
require('fs').writeFileSync(process.argv[2] || 'docs/data/grenzen.json', JSON.stringify(out));
console.log('Grenzen:', out.features.length);
