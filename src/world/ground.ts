import { seabed, type TerrainSpec } from '../sim/terrain';

/** How many squares the drawn seabed has along each side, and how wide the whole sheet is. */
export const groundGrid = (t: TerrainSpec, detail: number) => ({
  n: Math.round(110 + 130 * detail),
  width: t.half * 2.6,
});

/**
 * The height of the seabed as it is drawn, which is flat between the corners of its grid.
 * Use it for anything a few centimetres high, which the true height could leave under the sand.
 */
export function drawnBed(t: TerrainSpec, detail: number, x: number, z: number): number {
  const { n, width } = groundGrid(t, detail);
  const cell = width / n;
  const gx = (x + width / 2) / cell;
  const gz = (z + width / 2) / cell;
  const ix = Math.floor(gx);
  const iz = Math.floor(gz);
  const at = (i: number, j: number) => seabed(t, i * cell - width / 2, j * cell - width / 2);
  const fx = gx - ix;
  const fz = gz - iz;
  const b = at(ix, iz + 1);
  const d = at(ix + 1, iz);
  // Each square is two triangles that meet along the line from b to d.
  if (fx + fz <= 1) {
    const a = at(ix, iz);
    return a + (d - a) * fx + (b - a) * fz;
  }
  const c = at(ix + 1, iz + 1);
  return c + (b - c) * (1 - fx) + (d - c) * (1 - fz);
}
