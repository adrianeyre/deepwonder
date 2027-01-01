import { useFrame } from '@react-three/fiber';
import { useRef } from 'react';
import { LEVELS, adapt, targetRate, type Level3d } from './quality';

/** Watches the frame rate, and changes the detail when the device can do better or needs a rest. */
export function Adapt({ level, set }: { level: Level3d; set: (l: Level3d) => void }) {
  const t = useRef({ frames: 0, time: 0, warm: 0, dropped: false });
  useFrame(({ gl }, dt) => {
    const s = t.current;
    // A headset has a frame rate and a sharpness of its own.
    if (dt > 0.4 || gl.xr.isPresenting) return;
    s.warm += dt;
    if (s.warm < 5) return;
    s.frames++;
    s.time += dt;
    if (s.time < 4) return;
    const fps = s.frames / s.time;
    s.frames = 0;
    s.time = 0;
    const next = adapt(level, fps, targetRate(navigator.maxTouchPoints > 1), s.dropped);
    if (next === level) return;
    if (LEVELS[next].density < LEVELS[level].density) s.dropped = true;
    set(next);
    s.warm = 0;
  });
  return null;
}
