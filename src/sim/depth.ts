import { clamp, lerp } from './math';

export type ZoneId = 'sunlight' | 'twilight' | 'midnight' | 'abyssal' | 'hadal';

/** The five Zones, with the depths given in the glossary. */
export const ZONES: { id: ZoneId; from: number; to: number }[] = [
  { id: 'sunlight', from: 0, to: 200 },
  { id: 'twilight', from: 200, to: 1000 },
  { id: 'midnight', from: 1000, to: 4000 },
  { id: 'abyssal', from: 4000, to: 6000 },
  { id: 'hadal', from: 6000, to: 11000 },
];
export const zoneAt = (depth: number): ZoneId => ZONES.find((z) => depth < z.to)?.id ?? 'hadal';

export const SCUBA_LIMIT = 30;
export const SCUBA_WARNING = 25;
export const DEPTH_RATINGS = [200, 1000, 4000] as const;
export type DepthRating = (typeof DEPTH_RATINGS)[number];

/**
 * Pairs of [distance below the surface in the scene, true depth in metres].
 * Deep Dive Sites are shortened, so a descent takes under a minute while the gauge shows true depth.
 */
export type DepthScale = [number, number][];

const interpolate = (table: DepthScale, value: number, from: 0 | 1) => {
  const to = from === 0 ? 1 : 0;
  if (value <= 0) return value;
  let prev: [number, number] = [0, 0];
  for (const row of table) {
    if (value <= row[from]) {
      const t = (value - prev[from]) / (row[from] - prev[from] || 1);
      return lerp(prev[to], row[to], t);
    }
    prev = row;
  }
  return prev[to];
};
export const trueDepth = (scale: DepthScale, sceneY: number) => Math.max(0, interpolate(scale, -sceneY, 0));
export const sceneDepth = (scale: DepthScale, metres: number) => -interpolate(scale, metres, 1);

/** How much of each colour of sunlight is left at a depth. Red goes first and blue lasts longest. */
export function sunlightAt(depth: number): [number, number, number] {
  return [Math.exp(-depth * 0.09), Math.exp(-depth * 0.022), Math.exp(-depth * 0.011)];
}
/** Overall brightness from 0 to 1, with an optional floor for Calm Mode. */
export function brightnessAt(depth: number, night = false, calm = false) {
  const base = Math.exp(-depth * 0.011) * (night ? 0.16 : 1);
  return clamp(calm ? Math.max(base, 0.34) : base, 0, 1);
}
