import { useMemo } from 'react';
import { prefersLessMotion } from '../game/store';
import { rng } from '../sim/math';
import type { ActivityProps } from './index';
import { Cast, Encounter, SAND, type EncounterData } from './encounter';

const MANY = 170;
export interface Spot {
  x: number;
  y: number;
  z: number;
  size: number;
  start: number;
  /** Squeezes of the bell, in radians a second. */
  rate: number;
}
export const LENGTH = 48;
/** Where the Submarine's window is when the scene is this far through, from 0 to 1. */
export const windowAt = (k: number) => ({ x: 0, y: -12, z: 14 - k * 26 });
export function bloom(): Spot[] {
  const r = rng(12);
  return Array.from({ length: MANY }, () => {
    const a = r() * Math.PI * 2;
    const d = Math.pow(r(), 0.8);
    return {
      // An open lane is left for the Submarine, so that nobody is bumped.
      x: Math.cos(a) * (2.2 + d * 7.5),
      y: -12 + Math.sin(a) * (2.2 + d * 2.6),
      z: 12 - r() * 46,
      size: 0.45 + r() * 0.6,
      start: r() * 7,
      rate: 1.5 + r() * 1.1,
    };
  });
}
/** Each squeeze of the bell pushes the jellyfish up, and it sinks as the bell opens again. The current carries it too. */
export function drift(p: Spot, s: number, calm: boolean) {
  const much = calm ? 0.3 : 1;
  const beat = p.start + s * p.rate * (calm ? 0.35 : 1);
  return {
    x: p.x + Math.sin(s * 0.16 + p.start) * 0.6 * much,
    // The bell is narrowest when the sine is -1, at the end of its push.
    y: p.y + (Math.sin(s * 0.1 + p.start) * 0.4 - Math.sin(beat) * 0.12 * p.size) * much,
    z: p.z,
    beat,
  };
}
export default function F118({ data, finish }: ActivityProps) {
  const spots = useMemo(() => bloom(), []);
  return (
    <Encounter
      data={data as EncounterData}
      length={LENGTH}
      finish={finish}
      land={{ ...SAND, shallow: 39, deep: 40 }}
      flora={[]}
      water={{ depth: 9, visibility: 24, colour: '#1479a0' }}
      view={(c) => {
        const { x, y, z } = windowAt(c.k);
        return { at: [x, y, z], look: [Math.sin(c.k * 5) * 1.5, y + 0.4, z - 14] };
      }}
      className="porthole"
    >
      <Cast
        id="jellyfish"
        count={MANY}
        move={(i, c) => {
          const p = spots[i];
          return {
            ...drift(p, c.s, prefersLessMotion()),
            yaw: p.start,
            pitch: Math.sin(c.s * 0.2 + p.start) * 0.35,
            size: p.size,
          };
        }}
      />
    </Encounter>
  );
}
