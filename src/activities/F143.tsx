import { useRef, useState } from 'react';
import { say, type Text } from '../content';
import { useTick } from '../world/Stage';
import type { ActivityProps } from './index';
import { Cast, Dots, Encounter, SAND, floorAt, newClock, type Clock, type EncounterData } from './encounter';
import { Button, type Note } from './kit';

type Spot = 'coral' | 'sand' | 'edge';
const LENGTH = 40;
const ground = (x: number, z: number) => floorAt({ land: SAND }, x, z);
const Y = ground(0, 0);
/** The scene starts at 6 in the morning. */
const hour = (k: number) => (6 + k * 24) % 24;
/** Daylight from 0 to 1. Dawn and dusk each take several seconds, so nothing flickers. */
function sun(k: number) {
  const h = 6 + k * 24;
  const up = (x: number) => Math.min(1, Math.max(0, x));
  return up((h - 5.4) / 2.4) * up((19.4 - h) / 2.6) + up((h - 29.2) / 2.4);
}
/** One slow visit. It crosses the picture once between two times. */
const pass = (c: Clock, from: number, to: number) => (c.k - from) / (to - from);

export default function F143({ data, finish }: ActivityProps) {
  const d = data as EncounterData & {
    where: Text;
    clock: Text;
    change: Text;
    places: { id: Spot; name: Text }[];
  } & Record<Spot, (Note & { from: number })[]>;
  const [spot, setSpot] = useState<Spot | null>(null);
  const clock = useRef(newClock(LENGTH));
  const k = useTick(clock, 0.25);
  if (!spot)
    return (
      <div className="options">
        <p className="lead">{say(d.where)}</p>
        {d.places.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => {
              clock.current = newClock(LENGTH);
              setSpot(p.id);
            }}
          >
            {say(p.name)}
          </button>
        ))}
      </div>
    );
  const h = hour(k);
  return (
    <Encounter
      key={spot}
      data={{ ...d, parts: d[spot] }}
      clock={clock}
      length={LENGTH}
      finish={finish}
      land={SAND}
      flora={
        spot === 'sand'
          ? ['seagrass']
          : ['staghorn', 'brain', 'table', 'soft', 'pavona', 'fan', 'sponge', 'organpipe']
      }
      few={spot === 'sand' ? 0.25 : 1}
      water={(c) => ({ depth: 7, visibility: 38, colour: '#0f8fbb', light: 0.13 + 0.82 * sun(c.k) })}
      view={() =>
        spot === 'coral'
          ? { at: [0.4, Y + 1.5, 4.6], look: [0, Y + 0.9, 0] }
          : spot === 'sand'
            ? { at: [0, Y + 0.8, 3.4], look: [0, Y + 0.3, 0] }
            : { at: [0, Y + 1.7, 5], look: [0, Y + 2.7, -6] }
      }
      above={
        <>
          <p className="big" aria-live="off">
            {say(d.clock).replace('{n}', `${String(Math.floor(h)).padStart(2, '0')}:00`)}
          </p>
          <Button onClick={() => setSpot(null)}>{say(d.change)}</Button>
        </>
      }
    >
      {spot === 'coral' && (
        <>
          <Cast
            id="parrotfish"
            count={4}
            size={0.45}
            move={(i, c) => {
              const out = Math.min(1, Math.max(0, (sun(c.k) - 0.25) * 2.2));
              const a = c.s * 0.16 + i * 1.7;
              return {
                x: Math.cos(a) * 2.4 * out + (i - 1.5),
                y: Y + 0.35 + out * (0.7 + Math.sin(a * 2) * 0.25),
                z: Math.sin(a) * 1.4 * out - 1,
              };
            }}
          />
          <Cast
            id="clownfish"
            count={5}
            size={0.13}
            move={(i, c) => {
              const out = Math.min(1, sun(c.k) * 1.4);
              const a = c.s * 0.35 + i * 1.3;
              return {
                x: 1.5 + Math.cos(a) * 0.35 * out,
                y: Y + 0.45 + out * 0.35 + Math.sin(a * 1.6) * 0.1,
                z: 1.4 + Math.sin(a) * 0.3 * out,
              };
            }}
          />
          <Dots
            count={150}
            colour="#ffe7c9"
            opacity={0.85}
            move={(i, c) => {
              // Coral tentacles open after dark.
              const open = Math.max(0, 1 - sun(c.k) * 2.5);
              const a = i * 2.4;
              const r = 0.35 + (i % 9) * 0.05;
              return {
                x: -1.2 + Math.cos(a) * r,
                y: Y + 0.75 + Math.sin(i) * 0.12,
                z: 1 + Math.sin(a) * r,
                size: 0.0001 + 0.016 * open,
              };
            }}
          />
        </>
      )}
      {spot === 'sand' && (
        <>
          <Cast
            id="southern-stingray"
            size={1.2}
            move={(_, c) => {
              const f = pass(c, 0.24, 0.46);
              return { x: -6 + f * 12, y: Y + 0.32 + Math.sin(f * 9) * 0.05, z: -0.8, hide: f < 0 || f > 1 };
            }}
          />
          <Cast
            id="queen-conch"
            size={0.28}
            bottom
            move={(_, c) => ({
              x: 1.3 - c.k * 2.4,
              y: ground(1.3 - c.k * 2.4, 0.9),
              z: 0.9,
              yaw: Math.PI / 2,
            })}
          />
          <Cast
            id="octopus"
            size={0.75}
            move={(_, c) => {
              const f = pass(c, 0.68, 0.96);
              const x = 5 - f * 10;
              return { x, y: ground(x, -0.2) + 0.13, z: -0.2, hide: f < 0 || f > 1 };
            }}
          />
        </>
      )}
      {spot === 'edge' && (
        <>
          <Cast
            id="bigeye-trevally"
            count={40}
            size={0.5}
            move={(i, c) => {
              const a = c.s * 0.14 + i * 0.16;
              return {
                x: Math.cos(a) * (6 + (i % 4) * 0.5),
                y: Y + 2.6 + ((i * 7) % 9) * 0.22,
                z: -9 + Math.sin(a) * 4,
              };
            }}
          />
          <Cast
            id="green-turtle"
            size={1.05}
            move={(_, c) => {
              const f = pass(c, 0.28, 0.5);
              return { x: 7 - f * 13, y: Y + 1.6 + f * 5, z: -3, hide: f < 0 || f > 1 };
            }}
          />
          <Cast
            id="blacktip-reef-shark"
            count={3}
            size={1.4}
            move={(i, c) => {
              const f = pass(c, 0.52 + i * 0.04, 0.76 + i * 0.04);
              return { x: -9 + f * 18, y: Y + 2 + i * 0.6, z: -5 - i * 1.4, hide: f < 0 || f > 1 };
            }}
          />
          <Dots
            count={320}
            colour="#d9f3ff"
            opacity={0.8}
            move={(i, c) => {
              const f = Math.min(1, Math.max(0, (c.k - 0.72 - (i % 20) * 0.004) / 0.2));
              const a = i * 2.4;
              return {
                x: Math.cos(a) * (1 + (i % 17) * 0.4),
                y: Y - 0.5 + f * (1.5 + (i % 13) * 0.35),
                z: -6 + Math.sin(a) * (1 + (i % 11) * 0.4),
                size: f > 0 ? 0.013 : 0.0001,
              };
            }}
          />
        </>
      )}
    </Encounter>
  );
}
