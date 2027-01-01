import { useFrame } from '@react-three/fiber';
import { useRef } from 'react';
import { rates } from '../game/perf-route';
import type { Level3d } from './quality';

/** Seconds left out while the models load. */
const SETTLE = 3;
/**
 * The frame rate of an activity's scene since it last changed its level, for testing on real devices such as an iPad.
 * It appears only when the address ends in #perf. The one for Dives is behind the window that an activity opens in.
 */
export function SceneRate({
  level,
  out,
}: {
  level: Level3d;
  out: React.RefObject<HTMLOutputElement | null>;
}) {
  const run = useRef({ time: 0, told: 0, times: [] as number[] });
  useFrame((_, dt) => {
    const r = run.current;
    r.time += dt;
    if (r.time < SETTLE) return;
    r.times.push(dt * 1000);
    if (r.time - r.told < 1) return;
    r.told = r.time;
    const { fps, low } = rates(r.times);
    if (out.current)
      out.current.textContent = `${fps} fps, slowest 1% ${low} fps, ${level}, ${Math.round(r.time - SETTLE)} s`;
  });
  return null;
}
