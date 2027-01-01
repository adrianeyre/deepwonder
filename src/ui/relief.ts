import { MAP_CELLS } from '../game/quest';
import { seabed, type TerrainSpec } from '../sim/terrain';

const heights = new WeakMap<TerrainSpec, Float32Array>();
/** How high the seabed is at each corner of the squares, from 0 at the deepest to about 1 at the surface. */
function corners(land: TerrainSpec) {
  const old = heights.get(land);
  if (old) return old;
  const n = MAP_CELLS + 1;
  const all = Float32Array.from({ length: n * n }, (_, k) => {
    const x = ((k % n) / MAP_CELLS) * land.half * 2 - land.half;
    const z = (Math.floor(k / n) / MAP_CELLS) * land.half * 2 - land.half;
    return 1 + seabed(land, x, z) / land.deep;
  });
  heights.set(land, all);
  return all;
}

/**
 * Draws a sonar survey as a solid map. Squares that sonar has not reached are empty outlines.
 * It returns a function that finds where a place in the Dive Site is on the picture.
 */
export function drawRelief(
  g: CanvasRenderingContext2D,
  w: number,
  h: number,
  land: TerrainSpec,
  has: ReadonlySet<number>,
  /** Degrees. At 0, north is at the top. */
  turn: number,
  /** How tall the relief is, as a share of the height of the picture. */
  lift = 0.32,
) {
  g.fillStyle = '#052430';
  g.fillRect(0, 0, w, h);
  const high = corners(land);
  const a = (turn * Math.PI) / 180;
  // Turned to its widest, the map still fits.
  const k = w / (MAP_CELLS * (turn % 90 ? 1.7 : 1.12));
  const at = (i: number, j: number, y: number) => {
    const x = i - MAP_CELLS / 2;
    const z = j - MAP_CELLS / 2;
    const u = x * Math.cos(a) - z * Math.sin(a);
    const v = x * Math.sin(a) + z * Math.cos(a);
    return [w / 2 + u * k, h * 0.6 + v * k * 0.5 - y * h * lift, v] as const;
  };
  const list = Array.from({ length: MAP_CELLS * MAP_CELLS }, (_, n) => {
    const i = n % MAP_CELLS;
    const j = Math.floor(n / MAP_CELLS);
    return { i, j, n, v: at(i + 0.5, j + 0.5, 0)[2] };
  }).sort((p, q) => p.v - q.v);
  for (const { i, j, n } of list) {
    const seen = has.has(n);
    const four = [
      [i, j],
      [i + 1, j],
      [i + 1, j + 1],
      [i, j + 1],
    ].map(([p, q]) => ({ p, q, y: high[q * (MAP_CELLS + 1) + p] }));
    const y = four.reduce((s, c) => s + c.y, 0) / 4;
    g.beginPath();
    for (const c of four) {
      const [x, sy] = at(c.p, c.q, seen ? c.y : 0);
      g.lineTo(x, sy);
    }
    g.closePath();
    if (seen) {
      g.fillStyle = `hsl(${205 - y * 150} 62% ${28 + y * 36}%)`;
      g.fill();
      g.strokeStyle = 'rgb(0 0 0 / 0.25)';
    } else g.strokeStyle = 'rgb(255 255 255 / 0.16)';
    g.stroke();
  }
  return (x: number, z: number) => {
    const i = ((x + land.half) / (land.half * 2)) * MAP_CELLS;
    const j = ((z + land.half) / (land.half * 2)) * MAP_CELLS;
    // The marker stands on the seabed, just as the squares do.
    const [px, py] = at(i, j, 1 + seabed(land, x, z) / land.deep);
    return [px, py] as const;
  };
}
