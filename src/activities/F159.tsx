import { useEffect, useRef, useState } from 'react';
import { say, t, type Text } from '../content';
import { rng } from '../sim/math';
import type { ActivityProps } from './index';
import { Cast, Dots, SAND, Stage, newClock, useScene } from './encounter';
import { Button, Facts, Good, Say, Toggle, type Note } from './kit';

const MANY = 170;
const MID = -14;
const RULES = ['close', 'line', 'space'] as const;
type Rule = (typeof RULES)[number];
export interface School {
  p: Float32Array;
  v: Float32Array;
  /** Seconds since the start. */
  t: number;
}
/** How far a fish notices its neighbours, and how close is too close, in metres. */
/** How strongly a fish keeps close, turns with the others, makes room, and wanders by itself. */
const [PULL, TURN, PUSH, WILL] = [0.9, 3, 7, 2];
/** A straggler this many metres behind swims back as hard as it can. */
const HURRY = 8;
const SEES = 3.5;
const ROOM = 0.95;
/** How far the Player's fish is noticed. It counts for as much as every other neighbour together, and the page says so. */
const BOLD = 60;
/**
 * One step of the three rules. Fish 0 is the Player, who only follows the steering.
 * Each fish also has a will of its own, which only "swim the same way" keeps in check.
 */
export function school(
  s: School,
  on: Record<Rule, boolean>,
  steer: { yaw: number; pitch: number },
  dt: number,
) {
  const { p, v } = s;
  const n = p.length / 3;
  s.t += dt;
  for (let i = 1; i < n; i++) {
    const c = [0, 0, 0];
    const a = [0, 0, 0];
    const f = [0, 0, 0];
    let near = 0;
    for (let j = 1; j < n; j++) {
      if (j === i) continue;
      const dx = p[j * 3] - p[i * 3];
      const dy = p[j * 3 + 1] - p[i * 3 + 1];
      const dz = p[j * 3 + 2] - p[i * 3 + 2];
      const d = Math.sqrt(dx * dx + dy * dy + dz * dz);
      if (d > SEES) continue;
      near++;
      c[0] += dx;
      c[1] += dy;
      c[2] += dz;
      a[0] += v[j * 3];
      a[1] += v[j * 3 + 1];
      a[2] += v[j * 3 + 2];
      if (on.space && d < ROOM) {
        const k = (PUSH * (1 - d / ROOM)) / (d + 0.02);
        f[0] -= dx * k;
        f[1] -= dy * k;
        f[2] -= dz * k;
      }
    }
    const q = [p[0] - p[i * 3], p[1] - p[i * 3 + 1], p[2] - p[i * 3 + 2]];
    const far = Math.hypot(q[0], q[1], q[2]);
    const bold = far < BOLD;
    const reach = Math.min(1, HURRY / (far || 1));
    for (let k = 0; k < 3; k++) {
      const mean = near ? c[k] / near : 0;
      const way = near ? a[k] / near : v[i * 3 + k];
      if (on.close) f[k] += (bold ? (mean + q[k] * reach) / 2 : mean) * PULL;
      if (on.line) f[k] += ((bold ? (way + v[k]) / 2 : way) - v[i * 3 + k]) * TURN;
      f[k] +=
        Math.sin(s.t * (0.7 + ((i * 7 + k * 3) % 11) * 0.09) + i * 12.9 + k * 2.1) *
        WILL *
        (k === 1 ? 0.5 : 1);
    }
    // Fish swim mostly on the level.
    f[1] -= v[i * 3 + 1] * 0.8;
    for (let k = 0; k < 3; k++) v[i * 3 + k] += f[k] * dt;
    const speed = Math.hypot(v[i * 3], v[i * 3 + 1], v[i * 3 + 2]) || 1;
    const k = Math.min(on.close && far > HURRY ? 4 : 2.1, Math.max(0.8, speed)) / speed;
    for (let m = 0; m < 3; m++) v[i * 3 + m] *= k;
  }
  v[0] = -Math.sin(steer.yaw) * Math.cos(steer.pitch) * 1.4;
  v[1] = Math.sin(steer.pitch) * 1.4;
  v[2] = -Math.cos(steer.yaw) * Math.cos(steer.pitch) * 1.4;
  for (let i = 0; i < p.length; i++) p[i] += v[i] * dt;
}
/** The seabed has an edge. Long before it, the whole scene moves back to the middle, which nobody can see from here. */
export function keepNear({ p }: School, most = 120) {
  const [x, z] = [p[0], p[2]];
  if (Math.hypot(x, z) < most) return;
  for (let i = 0; i < p.length; i += 3) {
    p[i] -= x;
    p[i + 2] -= z;
  }
}
export function newSchool(): School {
  const r = rng(4);
  const p = new Float32Array(MANY * 3);
  const v = new Float32Array(MANY * 3);
  for (let i = 1; i < MANY; i++) {
    p[i * 3] = (r() - 0.5) * 5;
    p[i * 3 + 1] = (r() - 0.5) * 2.4;
    p[i * 3 + 2] = (r() - 0.3) * 5;
    v[i * 3 + 2] = -1.3;
  }
  return { p, v, t: 0 };
}
export const together = ({ p }: School) => {
  let n = 0;
  for (let i = 1; i < p.length / 3; i++)
    if (Math.hypot(p[i * 3] - p[0], p[i * 3 + 1] - p[1], p[i * 3 + 2] - p[2]) < 5) n++;
  return n;
};

function Swim({
  s,
  on,
  steer,
  tell,
}: {
  s: School;
  on: Record<Rule, boolean>;
  steer: React.RefObject<{ yaw: number; pitch: number; toYaw: number; toPitch: number }>;
  tell: (n: number) => void;
}) {
  const wait = useRef(0);
  useScene((c, dt) => {
    if (!c.playing) return;
    const a = steer.current;
    a.yaw += (a.toYaw - a.yaw) * Math.min(1, dt * 1.6);
    a.pitch += (a.toPitch - a.pitch) * Math.min(1, dt * 1.6);
    // The shoal stays in the same stretch of water, between the surface and the seabed.
    if (s.p[1] > 5) a.toPitch = Math.min(0, a.toPitch);
    if (s.p[1] < -7) a.toPitch = Math.max(0, a.toPitch);
    school(s, on, a, Math.min(dt, 0.05));
    keepNear(s);
    wait.current -= dt;
    if (wait.current < 0) {
      wait.current = 0.5;
      tell(together(s));
    }
  });
  return null;
}
export default function F159({ data, finish }: ActivityProps) {
  const d = data as Record<
    'scene' | 'how' | 'left' | 'right' | 'up' | 'down' | 'rules' | 'with' | Rule,
    Text
  > & {
    say: Record<'all' | Rule, Text>;
    notes: Note[];
  };
  const [s, setS] = useState(newSchool);
  const [playing, setPlaying] = useState(true);
  const [on, setOn] = useState<Record<Rule, boolean>>({ close: true, line: true, space: true });
  const [n, setN] = useState(0);
  const tried = useRef(new Set<Rule>());
  const steer = useRef({ yaw: 0, pitch: 0, toYaw: 0, toPitch: 0 });
  const clock = useRef(newClock(100000));
  const seat = useRef({ yaw: 0 });
  const turn = (yaw: number, pitch: number) => {
    steer.current.toYaw += yaw;
    steer.current.toPitch = Math.max(-0.5, Math.min(0.5, steer.current.toPitch + pitch));
  };
  useEffect(() => {
    for (const r of RULES) if (!on[r]) tried.current.add(r);
    if (tried.current.size === RULES.length) finish();
  }, [on, finish]);
  const off = RULES.filter((r) => !on[r]);
  return (
    <div>
      <p className="lead">
        <Say text={d.how} />
      </p>
      <div
        onKeyDownCapture={(e) => {
          const k = { ArrowLeft: [0.35, 0], ArrowRight: [-0.35, 0], ArrowUp: [0, 0.2], ArrowDown: [0, -0.2] }[
            e.key
          ];
          if (!k || !(e.target as HTMLElement).classList.contains('stage')) return;
          e.preventDefault();
          e.stopPropagation();
          turn(k[0], k[1]);
        }}
      >
        <Stage
          clock={clock}
          label={`${say(d.scene)}. ${say(d.with)
            .replace('{n}', String(n))
            .replace('{all}', String(MANY - 1))}`}
          land={{ ...SAND, shallow: 39, deep: 40, half: 200 }}
          flora={[]}
          surface
          water={{ depth: 10, visibility: 32, colour: '#0f79a6' }}
          view={() => {
            const y = (seat.current.yaw += (steer.current.yaw - seat.current.yaw) * 0.03);
            return {
              at: [
                s.p[0] + Math.sin(y) * 5.5 + Math.cos(y) * 1.8,
                MID + s.p[1] + 2,
                s.p[2] + Math.cos(y) * 5.5 - Math.sin(y) * 1.8,
              ],
              look: [s.p[0], MID + s.p[1], s.p[2]],
              stick: true,
            };
          }}
        >
          <Swim s={s} on={on} steer={steer} tell={setN} />
          <Cast
            id="sardine"
            count={MANY}
            size={0.42}
            bias={0.9}
            move={(i) => ({
              x: s.p[i * 3],
              y: MID + s.p[i * 3 + 1],
              z: s.p[i * 3 + 2],
              size: i ? 0.42 : 0.6,
            })}
          />
          <Dots
            count={1}
            colour="#ffc83a"
            opacity={0.95}
            move={() => ({ x: s.p[0], y: MID + s.p[1] + 0.32, z: s.p[2], size: 0.07 })}
          />
        </Stage>
      </div>
      <div className="row wrap">
        <Button onClick={() => turn(0.5, 0)}>{say(d.left)}</Button>
        <Button onClick={() => turn(-0.5, 0)}>{say(d.right)}</Button>
        <Button onClick={() => turn(0, 0.25)}>{say(d.up)}</Button>
        <Button onClick={() => turn(0, -0.25)}>{say(d.down)}</Button>
        <Button
          icon={playing ? 'pause' : 'play'}
          onClick={() => {
            clock.current.playing = !playing;
            setPlaying(!playing);
          }}
        >
          {t(playing ? 'pause' : 'play')}
        </Button>
        <Button
          icon="again"
          onClick={() => {
            steer.current = { yaw: 0, pitch: 0, toYaw: 0, toPitch: 0 };
            seat.current.yaw = 0;
            clock.current.playing = true;
            setPlaying(true);
            setS(newSchool());
          }}
        >
          {t('startAgain')}
        </Button>
      </div>
      <p className="big">
        {say(d.with)
          .replace('{n}', String(n))
          .replace('{all}', String(MANY - 1))}
      </p>
      <h3>{say(d.rules)}</h3>
      {RULES.map((r) => (
        <Toggle key={r} label={say(d[r])} on={on[r]} set={(v) => setOn({ ...on, [r]: v })} />
      ))}
      <div aria-live="polite">
        <Good>
          {(off.length ? off : (['all'] as const)).map((r) => (
            <p key={r} style={{ margin: 0 }}>
              <Say text={d.say[r]} />
            </p>
          ))}
        </Good>
      </div>
      <Facts notes={d.notes} />
    </div>
  );
}
