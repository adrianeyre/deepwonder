import { useRef, useState } from 'react';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Dots, Encounter, SAND, newClock, type Clock, type EncounterData } from './encounter';
import { Choice } from './kit';
import { prefersLessMotion } from '../game/store';

/** Where the fish is: a fast run under the surface, a take-off, a long glide and a soft landing. */
function path(c: Clock) {
  const k = c.k;
  const x = k < 0.3 ? k * 40 : 12 + (k - 0.3) * 72;
  const g = Math.min(1, Math.max(0, (k - 0.3) / 0.6));
  const y =
    k < 0.3
      ? -1.6 + Math.pow(k / 0.3, 2) * 1.6
      : k < 0.9
        ? Math.sin(Math.pow(g, 0.7) * Math.PI) * 1.35
        : -(k - 0.9) * 14;
  return { x, y };
}
export default function F119({ data, finish }: ActivityProps) {
  const d = data as EncounterData & Record<'below' | 'above' | 'both', Text>;
  const [from, setFrom] = useState<'both' | 'below' | 'above'>('both');
  const clock = useRef(newClock(24));
  return (
    <Encounter
      data={d}
      clock={clock}
      length={24}
      slow={0.4}
      finish={finish}
      land={{ ...SAND, shallow: 39, deep: 40 }}
      flora={[]}
      surface
      water={{ depth: 2, visibility: 40, colour: '#0f6da6' }}
      view={(c) => {
        const p = path(c);
        // With less motion the camera keeps level and further away, and only follows along.
        if (prefersLessMotion())
          return from === 'below'
            ? { at: [p.x, -1.6, 4.5], look: [p.x, -0.6, 0] }
            : { at: [p.x, 1.3, 4.5], look: [p.x, 0.3, 0] };
        const up = from === 'above' || (from === 'both' && c.k > 0.31 && c.k < 0.9);
        return up
          ? { at: [p.x - 1.5, 0.5 + p.y + 0.55, 1.5], look: [p.x + 0.3, p.y, 0], stick: true }
          : { at: [p.x + 0.4, -1.9, 1.9], look: [p.x + 0.1, Math.min(1, p.y), 0], stick: true };
      }}
      above={
        <Choice
          label={say(d.scene)}
          value={from}
          set={setFrom}
          options={[
            { value: 'both', label: say(d.both) },
            { value: 'below', label: say(d.below) },
            { value: 'above', label: say(d.above) },
          ]}
        />
      }
    >
      <Cast id="flying-fish" size={0.45} move={(_, c) => ({ ...path(c), z: 0, yaw: -Math.PI / 2 })} />
      <Cast
        id="mahi-mahi"
        size={1.1}
        move={(_, c) => ({
          x: Math.min(c.k, 0.62) * 36 - 3.4,
          y: -2.2 + Math.min(c.k, 0.3) * 1.5,
          z: -0.7,
          yaw: -Math.PI / 2,
        })}
      />
      <Dots
        count={30}
        colour="#ffffff"
        opacity={0.8}
        move={(i, c) => {
          const start = i < 15 ? 0.3 : 0.9;
          const f = (c.k - start) / 0.07;
          const x = i < 15 ? 12 : 55.2;
          const a = i * 2.4;
          return {
            x: x + Math.cos(a) * f * 0.5,
            y: Math.max(-0.05, Math.sin(Math.min(1, Math.max(0, f)) * Math.PI) * (0.15 + (i % 5) * 0.07)),
            z: Math.sin(a) * f * 0.4,
            size: f > 0 && f < 1 ? 0.022 : 0.0001,
          };
        }}
      />
    </Encounter>
  );
}
