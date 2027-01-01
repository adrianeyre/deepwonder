import { useRef, useState } from 'react';
import * as THREE from 'three';
import { say, type Text } from '../content';
import type { ActivityProps } from './index';
import { Cast, Encounter, Prop, SAND, floorAt, newClock, useScene, type EncounterData } from './encounter';
import { Button, Good, ReadButton, Say } from './kit';

const Y = floorAt({ land: SAND }, 0, 0);
/** Where each shell lies: the new one, then the shells that the three crabs wear at the start. */
const X = [-1.1, -0.35, 0.35, 0.95];
const SIZE = [0.62, 0.5, 0.4, 0.31];
const GO = [0.2, 0.45, 0.7];

export default function F113({ data, finish }: ActivityProps) {
  const d = data as EncounterData & {
    ask: Text;
    crabs: Text[];
    shells: Text[];
    watch: Text;
    same: Text;
    other: Text;
  };
  const [pick, setPick] = useState<(number | null)[]>([null, null, null]);
  const [on, setOn] = useState(false);
  const [over, setOver] = useState(false);
  const clock = useRef(newClock(26));
  if (!on)
    return (
      <div>
        <p className="lead">
          <Say text={d.ask} /> <ReadButton small text={[d.ask, ...d.shells]} />
        </p>
        {d.crabs.map((c, i) => (
          <fieldset key={i} className="choice">
            <legend>
              <Say text={c} />
            </legend>
            <div>
              {d.shells.map((s, j) => (
                <button
                  key={j}
                  type="button"
                  aria-pressed={pick[i] === j}
                  onClick={() => setPick(pick.map((v, n) => (n === i ? j : v === j ? null : v)))}
                >
                  <Say text={s} />
                </button>
              ))}
            </div>
          </fieldset>
        ))}
        <Button kind="main" icon="play" disabled={pick.includes(null)} onClick={() => setOn(true)}>
          {say(d.watch)}
        </Button>
      </div>
    );
  return (
    <Encounter
      data={d}
      clock={clock}
      length={26}
      finish={() => {
        setOver(true);
        finish();
      }}
      land={SAND}
      flora={[]}
      water={{ depth: 5, visibility: 30, colour: '#1f93ad' }}
      view={() => ({ at: [-0.1, Y + 0.95, 2.1], look: [-0.1, Y + 0.08, 0] })}
      after={
        over && (
          <Good>
            <Say text={pick.every((v, i) => v === i) ? d.same : d.other} />
          </Good>
        )
      }
    >
      <Cast
        id="hermit-crab"
        count={3}
        size={0.5}
        bottom
        move={(i, c) => {
          const f = Math.min(1, Math.max(0, (c.k - GO[i]) / 0.13));
          const walk = walked(i, c.k);
          return {
            x: X[i + 1] + (X[i] - X[i + 1]) * walk,
            y: Y,
            z: 0.1 + Math.sin(f * Math.PI) * 0.12,
            yaw: f > 0 && f < 1 ? Math.PI / 2 : Math.PI / 2 + 0.15,
            size: SIZE[i + 1] * 1.02,
            doing: f > 0 && f < 1 ? 'swim' : 'rest',
          };
        }}
      />
      {X.map((x, i) => (
        <Shell key={x} i={i} />
      ))}
    </Encounter>
  );
}
/** Where a crab is along its walk, from 0 to 1. */
const walked = (i: number, k: number) => THREE.MathUtils.smoothstep((k - GO[i]) / 0.13, 0, 1);
/** One shell. A crab wears it, leaves it behind, and then the next crab moves in. */
function Shell({ i }: { i: number }) {
  const ref = useRef<THREE.Group>(null);
  useScene((c) => {
    const g = ref.current;
    if (!g) return;
    const s = SIZE[i];
    const owner = i > 0 && c.k < GO[i - 1] + 0.16 ? i - 1 : i < 3 && c.k > GO[i] + 0.16 ? i : -1;
    const y = Y + s * 0.24;
    if (owner >= 0) {
      const k = walked(owner, c.k);
      const f = Math.min(1, Math.max(0, (c.k - GO[owner]) / 0.13));
      g.position.set(
        X[owner + 1] + (X[owner] - X[owner + 1]) * k + s * 0.2,
        y,
        0.1 + Math.sin(f * Math.PI) * 0.12,
      );
      g.rotation.z = 0;
    } else {
      // The waves roll the new shell in. An old one stays where its crab changed.
      const roll = i === 0 ? Math.max(0, 1 - c.k / 0.12) : 0;
      g.position.set((i === 0 ? X[0] - 0.12 : X[i - 1] + 0.34) - roll * 1.4, y, i === 0 ? -0.12 : 0.02);
      g.rotation.z = roll * 5;
    }
  });
  return (
    <group ref={ref}>
      <Prop name="empty-shell" scale={SIZE[i] * 0.62} rotation={[0, 0.6, 0]} />
    </group>
  );
}
