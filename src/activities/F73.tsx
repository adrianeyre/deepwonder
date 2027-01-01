import { useMemo, useRef } from 'react';
import { useGame } from '../game/store';
import { rng } from '../sim/math';
import type { Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Dots, Encounter, SAND, type Clock, type EncounterData } from './encounter';
import type { Note } from './kit';

const MANY = 760;
const MID = -9;
const DOLPHINS = 5;
const SHARKS = 3;
const GANNETS = 5;
type P = { x: number; y: number; z: number };

const smooth = (x: number) => {
  const u = Math.max(0, Math.min(1, x));
  return u * u * (3 - 2 * u);
};
/** The dolphins drive the ball up towards the surface. */
export const middle = (k: number) => MID + 2.6 * smooth((k - 0.08) / 0.36);

/** Each dolphin sweeps out, turns, and ploughs through the ball in its own turn. */
export const dolphin = (i: number, c: Clock): P => {
  const a = c.s * 0.1 + (i / DOLPHINS) * Math.PI;
  // They wait outside until everyone has arrived.
  const far = 1 + Math.max(0, 0.15 - c.k) * 16;
  const r = Math.sin(c.s * 0.42 + i * 1.26) * 5.6 * far;
  const side = Math.cos(c.s * 0.42 + i * 1.26) * 1.3;
  return {
    x: Math.cos(a) * r - Math.sin(a) * side,
    y: middle(c.k) - 0.3 + Math.cos(c.s * 0.42 + i * 2.1) * 1.3,
    z: Math.sin(a) * r + Math.cos(a) * side,
  };
};
/** The sharks come later, lower down and more slowly. */
export const shark = (i: number, c: Clock): P => {
  const a = -c.s * 0.07 + i * 1.05 + 0.5;
  const far = 1 + Math.max(0, 0.5 - c.k) * 14;
  const r = Math.sin(c.s * 0.27 + i * 2.1) * 6 * far;
  const side = Math.cos(c.s * 0.27 + i * 2.1) * 1.6;
  return {
    x: Math.cos(a) * r - Math.sin(a) * side,
    y: middle(c.k) - 1.1 + i * 0.5,
    z: Math.sin(a) * r + Math.cos(a) * side,
  };
};
/** Gannets drop from the air into the top of the ball, then swim back up. */
export const gannet = (i: number, c: Clock) => {
  const f = ((c.s + i * 1.7) % 7) / 7;
  const y = f < 0.3 ? -f * 20 : f < 0.45 ? -6 : -6 + ((f - 0.45) / 0.55) * 6.4;
  return {
    x: Math.cos(i * 1.9) * 1.7,
    y,
    z: Math.sin(i * 1.9) * 1.7 + f * 1.5,
    pitch: f < 0.3 ? -1.45 : f < 0.45 ? 0 : 0.9,
    yaw: i,
    hide: c.k < 0.48 || c.k > 0.88,
  };
};
/** How much open water the fish leave round a hunter, in metres. */
export const GAP = 1.15;
/** Moves a fish aside for any hunter that is close, so that a hole opens and closes again behind it. */
export function part(p: P, hunters: P[]): P {
  let { x, y, z } = p;
  for (const h of hunters) {
    const dx = x - h.x;
    const dy = y - h.y;
    const dz = z - h.z;
    const d = Math.hypot(dx, dy, dz) || 0.01;
    if (d >= GAP * 2) continue;
    // A fish at the middle goes to the edge of the gap, and one at twice that distance stays where it is.
    const k = (GAP + d / 2) / d;
    x = h.x + dx * k;
    y = h.y + dy * k;
    z = h.z + dz * k;
  }
  return { x, y, z };
}

export default function F73({ data, finish }: ActivityProps) {
  const d = data as EncounterData & { calm: Text; quiet: (Note & { from: number })[] };
  const calm = useGame((s) => s.settings.calm);
  const fish = useMemo(() => {
    const r = rng(77);
    return Array.from({ length: MANY }, () => ({
      a: r() * Math.PI * 2,
      u: r() * 2 - 1,
      r: 0.45 + 0.55 * Math.cbrt(r()),
      w: 0.8 + r() * 0.5,
      p: r() * 7,
    }));
  }, []);
  // Where every hunter is now, worked out once for each moment and not once for each fish.
  const hunters = useRef<{ s: number; at: P[] }>({ s: -1, at: [] });
  const ball = (i: number, c: Clock) => {
    const f = fish[i];
    // The ball tightens as the hunters arrive, then loosens as the fish slip away.
    const size = calm ? 3.6 : 3.4 - Math.min(1, c.k / 0.4) * 0.9;
    const end = calm ? 0 : Math.max(0, (c.k - 0.82) / 0.18);
    const a = f.a + c.s * f.w * (calm ? 0.22 : 0.55);
    const flat = Math.sqrt(1 - f.u * f.u);
    const r = size * f.r;
    const wave = 1 + Math.sin(a * 2 + c.s * 0.5) * 0.12;
    const p = {
      x: Math.cos(a) * flat * r * wave + end * end * (i % 2 ? 24 : -20),
      y:
        (calm ? MID : middle(c.k)) +
        f.u * r * (calm ? 0.5 : 0.85) +
        Math.sin(c.s * 0.6 + f.p) * 0.15 -
        end * 5,
      z: Math.sin(a) * flat * r * wave - end * end * 14,
    };
    if (calm) return p;
    if (hunters.current.s !== c.s)
      hunters.current = {
        s: c.s,
        at: [
          ...Array.from({ length: DOLPHINS }, (_, n) => dolphin(n, c)),
          ...Array.from({ length: SHARKS }, (_, n) => shark(n, c)),
          ...Array.from({ length: GANNETS }, (_, n) => gannet(n, c)).filter((g) => !g.hide),
        ],
      };
    return part(p, hunters.current.at);
  };
  return (
    <Encounter
      key={String(calm)}
      data={calm ? { ...d, scene: d.calm, parts: d.quiet } : d}
      length={46}
      finish={finish}
      land={{ ...SAND, shallow: 38, deep: 40 }}
      flora={[]}
      surface
      water={{ depth: 9, visibility: 34, colour: '#0c6f9c' }}
      view={(c) => {
        const a = 0.4 + c.k * 0.9;
        const y = calm ? MID : middle(c.k);
        return { at: [Math.sin(a) * 8.6, y - 0.8, Math.cos(a) * 8.6], look: [0, y + 0.5, 0] };
      }}
    >
      <Cast id="sardine" count={MANY} size={0.3} move={ball} bias={1} />
      {calm ? (
        <Cast
          id="loggerhead-turtle"
          size={1.1}
          move={(_, c) => ({ x: -16 + c.k * 34, y: MID - 1.2 + Math.sin(c.s * 0.3) * 0.4, z: 4.6 })}
        />
      ) : (
        <>
          <Cast id="common-dolphin" count={DOLPHINS} size={2.1} move={dolphin} />
          <Cast id="copper-shark" count={SHARKS} size={2.6} move={shark} />
          <Cast id="cape-gannet" count={GANNETS} size={0.9} move={gannet} />
          <Dots
            count={90}
            colour="#eafcff"
            opacity={0.5}
            move={(n, c) => {
              const i = n % 5;
              const f = ((c.s + i * 1.7) % 7) / 7;
              const back = (n / 90) * 0.28;
              const g = Math.max(0, Math.min(0.3, f - back));
              const on = c.k > 0.48 && c.k < 0.88 && f < 0.7 && f > back;
              return {
                x: Math.cos(i * 1.9) * 1.7 + Math.sin(n * 3.1) * 0.14,
                y: -g * 20 + Math.max(0, f - 0.3) * 4,
                z: Math.sin(i * 1.9) * 1.7 + g * 1.5 + Math.cos(n * 2.3) * 0.14,
                size: on ? 0.035 + (n % 4) * 0.012 : 0.0001,
              };
            }}
          />
        </>
      )}
    </Encounter>
  );
}
