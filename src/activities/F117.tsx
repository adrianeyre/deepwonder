import { useMemo, useRef, useState } from 'react';
import { rng } from '../sim/math';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, SAND, Stage, floorAt, newClock, useScene } from './encounter';
import { Button, Facts, Good, Say, type Note } from './kit';

const land = { ...SAND, seed: 21 };
const ground = (x: number, z: number) => floorAt({ land }, x, z);
const MANY = 90;
const LONG = 0.9;
const FAR = 9;
const NEAR = 2;
type Pace = 'stop' | 'slow' | 'fast';
interface State {
  d: number;
  fear: number;
}
/** Moves the diver, and lets fear rise quickly and fade slowly. */
function Approach({
  pace,
  state,
  say: tell,
}: {
  pace: Pace;
  state: React.RefObject<State>;
  say: (s: State) => void;
}) {
  const next = useRef(0);
  useScene((_, dt) => {
    const s = state.current;
    const v = { stop: 0, slow: 0.42, fast: 2.2 }[pace];
    s.d = Math.max(NEAR, s.d - v * dt);
    s.fear = Math.min(1, Math.max(0, s.fear + (pace === 'fast' && s.d > NEAR ? dt * 1.6 : -dt * 0.22)));
    next.current -= dt;
    if (next.current < 0) {
      next.current = 0.25;
      tell({ ...s });
    }
  });
  return null;
}
export default function F117({ data, finish }: ActivityProps) {
  const d = data as Record<'scene' | 'how' | 'far' | 'hid' | 'calm' | 'there' | Pace, Text> & {
    notes: Note[];
  };
  const [pace, setPace] = useState<Pace>('stop');
  const state = useRef<State>({ d: FAR, fear: 0 });
  const [seen, setSeen] = useState<State>({ d: FAR, fear: 0 });
  const clock = useRef(newClock(10000));
  const eels = useMemo(() => {
    const r = rng(5);
    return Array.from({ length: MANY }, () => ({
      x: (r() - 0.5) * 9,
      z: -r() * 8,
      p: r() * 7,
      s: 0.75 + r() * 0.4,
      shy: r(),
    }));
  }, []);
  const near = seen.d <= NEAR + 0.01 && seen.fear < 0.1;
  const words = seen.fear > 0.25 ? d.hid : near ? d.there : d.calm;
  const done = useRef(false);
  return (
    <div>
      <p className="lead">
        <Say text={d.how} />
      </p>
      <Stage
        clock={clock}
        label={`${say(d.scene)}. ${say(words)}`}
        land={land}
        flora={[]}
        water={{ depth: 12, visibility: 34, colour: '#1689ad' }}
        view={() => ({ at: [0, ground(0, 0) + 0.85, state.current.d], look: [0, ground(0, 0) + 0.3, -3] })}
      >
        <Approach
          pace={pace}
          state={state}
          say={(s) => {
            setSeen(s);
            if (s.d <= NEAR && s.fear < 0.1 && !done.current) {
              done.current = true;
              finish();
            }
          }}
        />
        <Cast
          id="garden-eel"
          count={MANY}
          size={LONG}
          move={(i, c) => {
            const e = eels[i];
            const out = 1 - Math.min(1, Math.max(0, state.current.fear * 2.2 - e.shy * 0.5));
            const sway = Math.sin(c.s * 0.8 + e.p) * 0.1;
            // Head up, bending into the current. The tail end always stays in the burrow.
            return {
              x: e.x,
              z: e.z,
              y: ground(e.x, e.z) - LONG * 0.44 + out * LONG * 0.36,
              yaw: 1.2 + sway,
              pitch: 1.28 + sway * 0.7,
              size: LONG * e.s,
            };
          }}
        />
      </Stage>
      <div className="row wrap">
        {(['stop', 'slow', 'fast'] as const).map((v) => (
          <Button
            key={v}
            aria-pressed={pace === v}
            kind={v === 'slow' ? 'main' : undefined}
            onClick={() => setPace(v)}
          >
            {say(d[v])}
          </Button>
        ))}
      </div>
      <p>{say(d.far).replace('{n}', seen.d.toFixed(1))}</p>
      <Good>
        <Say text={words} />
      </Good>
      <Facts notes={d.notes} />
    </div>
  );
}
