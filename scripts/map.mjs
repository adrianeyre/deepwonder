// Turns the Natural Earth coastline (public domain, from world-atlas) into one SVG path for the world map.
import { readFileSync, writeFileSync } from 'node:fs';
import { feature } from 'topojson-client';

const topo = JSON.parse(readFileSync('node_modules/world-atlas/land-110m.json', 'utf8'));
const land = feature(topo, topo.objects.land);
const shapes = land.features ?? [land];
/** Land that crosses the date line is joined up beyond the edge of the map, then drawn again on the other side. */
function draw(ring) {
  let turn = 0;
  const pts = ring.map(([x, y], i) => {
    const before = ring[i - 1]?.[0];
    if (before !== undefined && Math.abs(x - before) > 180) turn += x < before ? 360 : -360;
    return [x + turn, y];
  });
  // Antarctica goes all the way round, so it is closed along the bottom of the map.
  if (Math.abs(turn) > 0) pts.push([pts.at(-1)[0], 181], [pts[0][0], 181]);
  const xs = pts.map((p) => p[0]);
  const path = (by) => 'M' + pts.map(([x, y]) => `${(x + by).toFixed(1)} ${y.toFixed(1)}`).join('L') + 'Z';
  return path(0) + (Math.min(...xs) < 0 ? path(360) : '') + (Math.max(...xs) > 360 ? path(-360) : '');
}
let d = '';
for (const f of shapes) {
  const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
  for (const p of polys) for (const ring of p) d += draw(ring.map(([x, y]) => [x + 180, 90 - y]));
}
writeFileSync(
  'content/map.json',
  JSON.stringify({ source: 'Natural Earth, public domain', viewBox: '0 0 360 180', path: d }),
);
console.log(d.length);
