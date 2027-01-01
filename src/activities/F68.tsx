import { useEffect, useMemo, useRef } from 'react';
import { z } from 'zod';
import { rng } from '../sim/math';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Dots, Prop, SAND, Stage, floorAt, newClock } from './encounter';
import { Button, Fact, Facts, useMade, type Note } from './kit';

const land = { ...SAND, seed: 9 };
const ground = (x: number, zz: number) => floorAt({ land }, x, zz);
const Y = ground(0, 0);
const LONG = 11;
/** How many of each animal come, how big they are and how they behave. */
const GUESTS: Record<string, { n: number; size: number; swim?: number; bottom?: boolean }> = {
  hagfish: { n: 9, size: 0.55, swim: 0.35 },
  'giant-isopod': { n: 5, size: 0.38, bottom: true },
  'prickly-shark': { n: 1, size: 3.2, swim: 2.4 },
  'king-crab': { n: 6, size: 0.55, bottom: true },
  'vent-snail': { n: 26, size: 0.11, bottom: true },
  'vent-mussel': { n: 44, size: 0.2, bottom: true },
  'vent-crab': { n: 7, size: 0.24, bottom: true },
  'vent-anemone': { n: 22, size: 0.3, bottom: true },
};
const shape = z.object({ stage: z.number().int().min(0).max(4) });
const NEW = { stage: 0 };

export default function F68({ data, finish }: ActivityProps) {
  const d = data as {
    scene: Text;
    visit: Text;
    first: Text;
    stages: { time: Text; creatures: string[]; note: Note }[];
    notes: Note[];
  };
  const [{ stage }, save] = useMade('F68', shape, NEW);
  const s = d.stages[stage];
  const clock = useRef(newClock(100, { loop: true }));
  const last = stage === d.stages.length - 1;
  useEffect(() => {
    if (last) finish();
  }, [last, finish]);
  const spots = useMemo(() => {
    const r = rng(8);
    return Array.from({ length: 60 }, () => {
      const zz = (r() - 0.5) * LONG * 0.95;
      const x = (r() - 0.5) * 3.8;
      return { x, z: zz, a: r() * 7, v: r() };
    });
  }, []);
  return (
    <div>
      <p className="big" aria-live="polite">
        {say(s.time)}
      </p>
      <Stage
        clock={clock}
        label={`${say(d.scene)}. ${say(s.time)}. ${say(s.note.text)}`}
        site="deep"
        land={land}
        flora={['nodule']}
        few={0.3}
        water={{ depth: 1500, visibility: 30, colour: '#0b4a6b', glow: 0.16 }}
        snow
        view={(c) => {
          const a = 0.75 + Math.sin((c.s / 100) * Math.PI * 2) * 0.35;
          return { at: [Math.sin(a) * 8.2, Y + 2.5, Math.cos(a) * 8.2], look: [0, Y + 0.7, 0] };
        }}
      >
        <pointLight position={[4, Y + 5, 5]} intensity={130} distance={26} color="#e8f4ff" />
        <pointLight position={[-5, Y + 4, -2]} intensity={60} distance={20} color="#cfe6ff" />
        <Prop
          name="whale-bones"
          position={[0, Y + 0.95 - stage * 0.12, 0]}
          rotation={[0, 0, 0]}
          scale={LONG}
          tint={['#fff4df', '#efe2c8', '#dcd2b8', '#c9c6ae', '#a9b09a'][stage]}
        />
        {s.creatures.map((id) => {
          const g = GUESTS[id];
          return (
            <Cast
              key={`${stage}-${id}`}
              id={id}
              count={g.n}
              size={g.size}
              bottom={g.bottom}
              move={(i, c) => {
                const p = spots[(i * 7 + id.length) % 60];
                if (g.bottom) {
                  const walk = id.includes('crab') || id === 'giant-isopod' ? 0.35 : 0;
                  const x = p.x + Math.sin(c.s * 0.12 + p.a) * walk;
                  const zz = p.z + Math.cos(c.s * 0.1 + p.a) * walk;
                  return {
                    x,
                    z: zz,
                    y: ground(x, zz),
                    size: g.size * (0.7 + p.v * 0.6),
                    yaw: walk ? undefined : p.a,
                  };
                }
                const a = c.s * (id === 'hagfish' ? 0.25 : 0.12) + p.a;
                const r = g.swim! * (id === 'hagfish' ? 1 : 2);
                const x = (id === 'hagfish' ? p.x * 0.6 : 0) + Math.cos(a) * r;
                const zz = (id === 'hagfish' ? p.z * 0.7 : 0) + Math.sin(a) * r;
                return {
                  x,
                  z: zz,
                  y: ground(x, zz) + (id === 'hagfish' ? 0.2 + Math.sin(a * 2) * 0.1 : 2.4),
                };
              }}
            />
          );
        })}
        {stage === 2 && (
          <Dots
            count={240}
            colour="#d8503f"
            opacity={1}
            move={(i, c) => {
              // Bone worms: small red plumes that sway on the bones.

              const side = i % 2 ? 1 : -1;
              return {
                x: side * (0.12 + (i % 7) * 0.05) + Math.sin(c.s + i) * 0.01,
                y: Y + 0.85 + (i % 5) * 0.07,
                z: -4.3 + ((i * 37) % 97) * 0.044,
                size: 0.022,
              };
            }}
          />
        )}
        {stage >= 3 && (
          <Dots
            count={420}
            colour={stage === 3 ? '#f1efe2' : '#b9c2a8'}
            opacity={1}
            move={(i) => {
              const p = spots[i % 60];
              const x = p.x * 0.55 + Math.sin(i * 2.1) * 0.35;
              const zz = p.z + Math.cos(i * 1.7) * 0.35;
              return { x, z: zz, y: ground(x, zz) + 0.012, size: 0.03 + (i % 4) * 0.008 };
            }}
          />
        )}
      </Stage>
      <div className="row wrap">
        {last ? (
          <Button icon="again" onClick={() => save({ stage: 0 })}>
            {say(d.first)}
          </Button>
        ) : (
          <Button kind="main" onClick={() => save({ stage: stage + 1 })}>
            {say(d.visit)}
          </Button>
        )}
      </div>
      <div aria-live="polite">
        <Fact note={s.note} />
      </div>
      <Facts notes={d.notes} />
    </div>
  );
}
