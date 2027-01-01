import { useRef, useState } from 'react';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Encounter, SAND, floorAt, newClock, type Clock, type EncounterData } from './encounter';
import { Choice } from './kit';
import { prefersLessMotion } from '../game/store';

const Y = floorAt({ land: SAND }, 0, 0);
const shark = (c: Clock) => ({
  x: Math.sin(c.k * 6) * 2.4,
  y: Y + 1.7 + Math.sin(c.k * 9) * 0.3,
  z: 30 - c.k * 60,
});
export default function F120({ data, finish }: ActivityProps) {
  const d = data as EncounterData & Record<'inside' | 'outside', Text>;
  const [inside, setInside] = useState(true);
  const clock = useRef(newClock(44));
  return (
    <Encounter
      data={d}
      clock={clock}
      length={44}
      finish={finish}
      land={SAND}
      flora={['staghorn', 'brain', 'table', 'soft', 'pavona', 'fan', 'sponge', 'seagrass']}
      few={1}
      water={{ depth: 9, visibility: 36, colour: '#0f86b4' }}
      view={(c) => {
        const s = shark(c);
        // With less motion the camera glides straight along the reef, without the shark's own turns.
        if (prefersLessMotion())
          return inside
            ? { at: [0.7, Y + 2.3, s.z + 2.6], look: [0.5, Y + 1.8, s.z - 5] }
            : { at: [5, Y + 2.3, s.z], look: [0, Y + 1.7, s.z] };
        return inside
          ? { at: [s.x + 0.62, s.y + 0.27, s.z + 0.55], look: [s.x + 0.35, s.y + 0.1, s.z - 5], stick: true }
          : { at: [s.x + 2.7, s.y + 0.5, s.z - 1.6], look: [s.x, s.y, s.z], stick: true };
      }}
      above={
        <Choice
          label={say(d.scene)}
          value={inside ? 'in' : 'out'}
          set={(v) => setInside(v === 'in')}
          options={[
            { value: 'in', label: say(d.inside) },
            { value: 'out', label: say(d.outside) },
          ]}
        />
      }
    >
      <Cast id="lemon-shark" size={2.7} move={(_, c) => ({ ...shark(c), yaw: Math.cos(c.k * 6) * -0.24 })} />
      <Cast
        id="remora"
        size={0.42}
        move={(_, c) => {
          const s = shark(c);
          return {
            x: s.x + 0.27,
            y: s.y + 0.05,
            z: s.z + 0.12,
            yaw: Math.cos(c.k * 6) * -0.24,
            hide: inside,
          };
        }}
      />
      <Cast
        id="bigeye-trevally"
        count={26}
        size={0.5}
        move={(i, c) => {
          const a = c.s * 0.2 + i * 0.24;
          return { x: Math.cos(a) * (5 + (i % 3)), y: Y + 2.6 + (i % 5) * 0.4, z: -8 + Math.sin(a) * 5 };
        }}
      />
      <Cast id="green-turtle" size={1} move={(_, c) => ({ x: 6 - c.k * 9, y: Y + 2.4, z: 2 - c.k * 10 })} />
    </Encounter>
  );
}
