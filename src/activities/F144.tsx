import { useRef, useState } from 'react';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Encounter, SAND, floorAt, newClock, type EncounterData } from './encounter';
import { Choice, type Note } from './kit';

const land = { ...SAND, seed: 9 };
const ground = (x: number, z: number) => floorAt({ land }, x, z);
const Y = ground(0, 0);
interface Film {
  id: 'slope' | 'trench';
  name: Text;
  depth: number;
  parts: (Note & { from: number })[];
}
/** Comes in slowly, stays by the bait, and leaves at the end. */
const visit = (k: number, from: number, to = 1.2) =>
  Math.min(1, Math.max(0, (k - from) / 0.12)) * Math.min(1, Math.max(0, (to - k) / 0.12));

export default function F144({ data, finish }: ActivityProps) {
  const d = data as EncounterData & { films: Film[]; why: Text };
  const [film, setFilm] = useState(d.films[0]);
  const clock = useRef(newClock(40));
  return (
    <Encounter
      key={film.id}
      className="film"
      data={{ ...d, parts: film.parts }}
      clock={clock}
      length={40}
      finish={finish}
      site="mariana"
      land={land}
      flora={['nodule']}
      few={0.3}
      snow
      water={{
        depth: film.depth,
        visibility: 24,
        colour: film.id === 'slope' ? '#0a4562' : '#08304a',
        glow: 0.14,
      }}
      view={() => ({ at: [0.2, Y + 1.25, 2.9], look: [0, Y + 0.35, -0.2] })}
      above={
        <Choice
          label={say(d.scene)}
          value={film.id}
          set={(id) => {
            clock.current = newClock(40);
            setFilm(d.films.find((f) => f.id === id)!);
          }}
          options={d.films.map((f) => ({ value: f.id, label: say(f.name) }))}
        />
      }
      after={<h3>{say(d.why)}</h3>}
    >
      <pointLight position={[0.4, Y + 2.2, 2.4]} intensity={16} distance={11} color="#eef8ff" />
      {/* The scientists' frame, with its small box of bait on an arm. */}
      <mesh position={[0.09, Y + 0.14, 1.4]} rotation={[Math.PI / 2, 0, -0.05]}>
        <cylinderGeometry args={[0.018, 0.018, 2.6, 12]} />
        <meshStandardMaterial color="#d8dcda" roughness={0.4} />
      </mesh>
      <mesh position={[0, Y + 0.12, 0]}>
        <boxGeometry args={[0.32, 0.16, 0.22]} />
        <meshStandardMaterial color="#c9b23a" roughness={0.6} wireframe />
      </mesh>
      <mesh position={[0, Y + 0.11, 0]}>
        <boxGeometry args={[0.26, 0.1, 0.17]} />
        <meshStandardMaterial color="#6f7f8c" roughness={0.5} />
      </mesh>
      {film.id === 'slope' ? (
        <>
          <Cast
            id="hagfish"
            count={7}
            size={0.5}
            move={(i, c) => {
              const v = visit(c.k, 0.2 + i * 0.02);
              const a = c.s * 0.35 + i * 0.9;
              const r = 0.35 + (i % 3) * 0.16 + (1 - v) * 7;
              return {
                x: Math.cos(a) * r,
                y: Y + 0.12 + (i % 3) * 0.07,
                z: Math.sin(a) * r * 0.7,
                hide: v <= 0,
              };
            }}
          />
          <Cast
            id="giant-isopod"
            count={2}
            size={0.36}
            bottom
            move={(i, c) => {
              const v = visit(c.k, 0.46 + i * 0.1);
              const x = (i ? 1 : -1) * (0.6 + (1 - v) * 4);
              return {
                x,
                z: 0.45 + i * 0.2,
                y: ground(x, 0.45),
                yaw: i ? Math.PI / 2 : -Math.PI / 2,
                hide: v <= 0,
              };
            }}
          />
          <Cast
            id="prickly-shark"
            size={2.8}
            move={(_, c) => {
              const f = (c.k - 0.72) / 0.28;
              return { x: -6 + f * 12, y: Y + 0.85, z: -1.6, hide: f < 0 };
            }}
          />
        </>
      ) : (
        <>
          <Cast
            id="hadal-amphipod"
            count={26}
            size={0.16}
            move={(i, c) => {
              const v = visit(c.k, 0.16 + i * 0.008);
              const a = c.s * (0.6 + (i % 5) * 0.1) + i * 1.3;
              const r = 0.2 + (i % 4) * 0.12 + (1 - v) * 5;
              return {
                x: Math.cos(a) * r,
                y: Y + 0.12 + Math.abs(Math.sin(a * 1.4)) * 0.3,
                z: Math.sin(a) * r,
                hide: v <= 0,
              };
            }}
          />
          <Cast
            id="mariana-snailfish"
            count={4}
            size={0.32}
            move={(i, c) => {
              const v = visit(c.k, 0.46 + i * 0.05);
              const a = c.s * 0.14 + i * 1.6;
              const r = 0.6 + (i % 2) * 0.3 + (1 - v) * 6;
              return {
                x: Math.cos(a) * r,
                y: Y + 0.3 + Math.sin(a * 2) * 0.1,
                z: Math.sin(a) * r * 0.7,
                hide: v <= 0,
              };
            }}
          />
          <Cast
            id="hadal-prawn"
            size={0.3}
            move={(_, c) => {
              const f = (c.k - 0.72) / 0.28;
              return { x: 3 - f * 4.2, y: Y + 0.75 - f * 0.35, z: 0.3, hide: f < 0 };
            }}
          />
        </>
      )}
    </Encounter>
  );
}
