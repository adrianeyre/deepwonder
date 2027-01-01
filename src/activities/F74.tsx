import { useMemo } from 'react';
import { useGame } from '../game/store';
import { rng } from '../sim/math';
import type { ActivityProps } from './index';
import { say, type Text } from '../content';
import { Courses, type DiveActivity } from './dives';
import { Cast, Dots, Encounter, Prop, SAND, floorAt, type EncounterData } from './encounter';

const HEADS = [
  ['coral-staghorn', 0, 0, 2.2],
  ['coral-brain', -2, 0.6, 1.8],
  ['flora-table', 1.9, -0.8, 2.6],
  ['coral-staghorn', 2.6, 1.2, 1.6],
  ['coral-pavona', -3.1, -1.6, 2.1],
  ['flora-staghorn', -0.8, -2.2, 1.9],
  ['coral-brain', 4.2, -2.4, 2.2],
] as const;
const ground = (x: number, z: number) => floorAt({ land: SAND }, x, z);
const Y = ground(0, 0);
const MANY = 620;

export default function F74({ data, finish }: ActivityProps) {
  const calm = useGame((s) => s.settings.calm);
  const eggs = useMemo(() => {
    const r = rng(31);
    return Array.from({ length: MANY }, (_, i) => {
      const [, x, z, s] = HEADS[i % HEADS.length];
      const a = r() * Math.PI * 2;
      const d = Math.sqrt(r()) * s * 0.42;
      return {
        x: x + Math.cos(a) * d,
        z: z + Math.sin(a) * d,
        y: ground(x, z) + s * 0.42,
        at: 0.22 + (i % HEADS.length) * 0.025 + Math.pow(r(), 1.4) * 0.5,
        v: 0.16 + r() * 0.12,
        p: r() * 7,
        s: 0.014 + r() * 0.011,
      };
    });
  }, []);
  const d = data as EncounterData & DiveActivity & { scenes: Text };
  return (
    <>
      <Courses data={{ courses: d.courses, notes: [] }} />
      <h3>{say(d.scenes)}</h3>
      <Encounter
        data={d}
        length={50}
        finish={finish}
        land={SAND}
        flora={['staghorn', 'brain', 'table', 'soft', 'pavona', 'fan']}
        few={1}
        water={{ depth: 7, visibility: 30, night: true, colour: '#0c5f8f', glow: calm ? 0.6 : 0.24 }}
        view={(c) => {
          const a = -0.35 + c.k * 0.6;
          return {
            at: [Math.sin(a) * 4.6, Y + 1.5 + c.k * 0.5, Math.cos(a) * 4.6],
            look: [0, Y + 1 + c.k * 0.9, 0],
          };
        }}
      >
        {/* The diver's own soft lamp. */}
        <pointLight position={[1, Y + 3.2, 3.6]} intensity={calm ? 26 : 15} distance={14} color="#ffe9cf" />
        {HEADS.map(([name, x, z, s], i) => (
          <Prop
            key={i}
            name={name}
            position={[x, ground(x, z) + s * 0.18, z]}
            rotation={[0, i * 1.4, 0]}
            scale={s}
          />
        ))}
        <Dots
          count={MANY}
          colour="#ff9db4"
          opacity={1}
          move={(i, c) => {
            const e = eggs[i];
            const t = Math.max(0, c.k - e.at) * c.length;
            return {
              x: e.x + Math.sin(t * 0.3 + e.p) * 0.12 * Math.min(1, t),
              y: e.y + t * e.v,
              z: e.z + Math.cos(t * 0.25 + e.p) * 0.12 * Math.min(1, t),
              // Each bundle swells at the mouth of its polyp before it lets go.
              size: Math.max(0.0001, e.s * Math.min(1, Math.max(0, (c.k - e.at + 0.05) / 0.05))),
            };
          }}
        />
        <Cast
          id="parrotfish"
          size={0.4}
          move={(_, c) => ({ x: -1.6 + Math.sin(c.s * 0.05) * 0.1, y: Y + 0.35, z: 1.4, yaw: 1.2 })}
        />
      </Encounter>
    </>
  );
}
