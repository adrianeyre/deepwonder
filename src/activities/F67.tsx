import { useRef, useState } from 'react';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Encounter, Prop, SAND, floorAt, newClock, useScene, type EncounterData } from './encounter';
import { Choice, Say, type Note } from './kit';

const Y = floorAt({ land: SAND }, 0, 0);
type Far = 'far' | 'mid' | 'near';
const METRES: Record<Far, number> = { far: 6, mid: 4.2, near: 1.9 };

/** How far the visitor has moved away, from 0 to 1. It leaves when somebody comes too close, and returns in its own time. */
function Shy({ far, away }: { far: Far; away: React.RefObject<number> }) {
  useScene((c, dt) => {
    // It can still be scared away after the scene has played to its end.
    if (!c.playing && c.k < 1) return;
    away.current = Math.min(1, Math.max(0, away.current + (far === 'near' ? dt / 3.5 : -dt / 7)));
  });
  return null;
}
export default function F67({ data, finish }: ActivityProps) {
  const d = data as EncounterData &
    Record<'where' | 'far' | 'mid' | 'near' | 'left' | 'stay', Text> & {
      places: { id: 'manta' | 'turtle'; name: Text; parts: (Note & { from: number })[] }[];
    };
  const [place, setPlace] = useState(d.places[0]);
  const [far, setFar] = useState<Far>('far');
  const away = useRef(0);
  const clock = useRef(newClock(40));
  const manta = place.id === 'manta';
  return (
    <Encounter
      key={place.id}
      data={{ ...d, parts: place.parts }}
      clock={clock}
      length={40}
      finish={finish}
      land={SAND}
      flora={['table', 'staghorn', 'brain', 'pavona', 'soft', 'sponge', 'organpipe']}
      few={0.45}
      water={{ depth: 11, visibility: 42, colour: '#0f86b4' }}
      view={() => {
        const r = METRES[far];
        return { at: [r * 0.55, Y + (manta ? 1.5 : 2.1), r * 0.84], look: [0, Y + (manta ? 2.9 : 1.2), 0] };
      }}
      above={
        <>
          <Choice
            label={say(d.scene)}
            value={place.id}
            set={(id) => {
              away.current = 0;
              clock.current = newClock(40);
              setPlace(d.places.find((p) => p.id === id)!);
            }}
            options={d.places.map((p) => ({ value: p.id, label: say(p.name) }))}
          />
          <Choice
            label={say(d.where)}
            value={far}
            set={setFar}
            options={(['far', 'mid', 'near'] as const).map((f) => ({ value: f, label: say(d[f]) }))}
          />
        </>
      }
      after={
        <p className="note" aria-live="polite">
          <Say text={far === 'near' ? d.left : d.stay} />
        </p>
      }
    >
      <Shy far={far} away={away} />
      <Prop name="coral-brain" position={[0, Y + 0.35, 0]} scale={2.2} />
      <Prop name="flora-table" position={[-1.4, Y + 0.5, -0.8]} scale={2} />
      <Prop name="coral-staghorn" position={[1.5, Y + 0.35, -1.4]} scale={1.2} />
      {manta ? (
        <>
          <Cast
            id="manta-ray"
            count={2}
            size={3.6}
            move={(i, c) => {
              if (i === 1) {
                const a = c.s * 0.13 + 2;
                return {
                  x: Math.cos(a) * 9 - 2,
                  y: Y + 4.6 + Math.sin(a * 2) * 0.4,
                  z: Math.sin(a) * 6 - 6,
                  size: 3,
                };
              }
              const g = away.current;
              const come = Math.max(0, 1 - c.k / 0.2);
              const s = come * come * 14 + g * g * 16;
              return {
                x: -s * 0.8,
                y: Y + 3.3 + Math.sin(c.s * 0.5) * 0.12 + s * 0.12,
                z: Math.sin(c.s * 0.3) * 0.15 - s * 0.5,
                yaw: 0.4 + g * 1.4,
                pitch: 0.14,
              };
            }}
          />
          <Cast
            id="cleaner-wrasse"
            count={9}
            size={0.13}
            move={(i, c) => {
              const on = c.k > 0.2 && away.current < 0.15;
              const a = c.s * (0.5 + i * 0.05) + i * 2.1;
              const w = on ? 1 : 0.25;
              return {
                x: Math.sin(a) * 1.1 * w,
                y: on
                  ? Y + 2.95 + Math.sin(a * 2.3) * 0.14 + (i % 3) * 0.24 * (i % 2 ? 1 : 0)
                  : Y + 1.25 + Math.sin(a * 2) * 0.12,
                z: Math.cos(a * 0.8 + i) * 0.7 * w,
              };
            }}
          />
        </>
      ) : (
        <>
          <Cast
            id="green-turtle"
            count={2}
            size={1.05}
            move={(i, c) => {
              // The second turtle waits its turn a little way off.
              if (i === 1)
                return {
                  x: 1.1 + Math.sin(c.s * 0.12) * 0.5,
                  y: Y + 1.1 + Math.sin(c.s * 0.35) * 0.05,
                  z: -4.2 + Math.cos(c.s * 0.12) * 0.4,
                  yaw: -0.9 + Math.sin(c.s * 0.1) * 0.15,
                  size: 0.9,
                };
              const g = away.current;
              const come = Math.max(0, 1 - c.k / 0.2);
              const s = come * come * 9 + g * g * 14;
              return {
                x: s * 0.7,
                y: Y + 1.5 + Math.sin(c.s * 0.4) * 0.03 + s * 0.35,
                z: -s * 0.6,
                yaw: 1 - g * 2.2,
                pitch: 0.05,
              };
            }}
          />
          <Cast
            id="yellow-tang"
            count={14}
            size={0.18}
            move={(i, c) => {
              const on = c.k > 0.2 && away.current < 0.15;
              const a = (i / 14) * Math.PI * 2 + Math.sin(c.s * 0.3 + i) * 0.5;
              const peck = Math.sin(c.s * 2 + i * 1.7) * 0.035;
              const r = on ? 0.5 + peck + (i % 3) * 0.06 : 1.2;
              return {
                x: Math.cos(a) * r,
                y: Y + 1.6 + (i % 4) * 0.09,
                z: Math.sin(a) * r,
                yaw: on ? Math.atan2(Math.cos(a), Math.sin(a)) : undefined,
                pitch: on ? -0.45 : undefined,
              };
            }}
          />
        </>
      )}
    </Encounter>
  );
}
