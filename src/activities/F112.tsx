import { useEffect, useRef } from 'react';
import type * as THREE from 'three';
import { play } from '../audio/sound';
import { say, type Text } from '../content';
import { useTick } from '../world/Stage';
import type { ActivityProps } from './index';
import { Cast, Dots, Encounter, SAND, floorAt, newClock, useScene, type EncounterData } from './encounter';

const Y = floorAt({ land: SAND }, 0, 0);
const S = 0.9;
const MOUTH = [-0.09, Y + 0.08, -0.4] as const;

/** Soft rings that show where a push of water or a sound is going. They fade slowly and never flash. */
export function Rings({
  from,
  at,
  start,
  end,
}: {
  from?: number;
  at: readonly [number, number, number];
  start: number;
  end: number;
}) {
  const refs = useRef<(THREE.Mesh | null)[]>([]);
  useScene((c) => {
    refs.current.forEach((m, i) => {
      if (!m) return;
      const k = (c.k - start) / (end - start) - i * 0.14;
      m.visible = k > 0 && k < 1;
      m.scale.setScalar((from ?? 0.08) + k * 1.1);
      (m.material as THREE.MeshBasicMaterial).opacity = Math.sin(Math.min(1, Math.max(0, k)) * Math.PI) * 0.4;
    });
  });
  return (
    <>
      {[0, 1, 2, 3].map((i) => (
        <mesh
          key={i}
          position={[...at]}
          ref={(m) => {
            refs.current[i] = m;
          }}
        >
          <torusGeometry args={[1, 0.012, 8, 64]} />
          <meshBasicMaterial color="#d6f7ff" transparent opacity={0} depthWrite={false} />
        </mesh>
      ))}
    </>
  );
}

export default function F112({ data, finish }: ActivityProps) {
  const d = data as EncounterData & { snap: Text };
  const clock = useRef(newClock(16));
  const k = useTick(clock, 0.1);
  const heard = useRef(false);
  useEffect(() => {
    if (k < 0.55) heard.current = false;
    else if (!heard.current && k < 0.75) {
      heard.current = true;
      play('hint', 0, 0.6);
    }
  }, [k]);
  return (
    <Encounter
      data={d}
      clock={clock}
      length={16}
      slow={0.35}
      finish={finish}
      land={SAND}
      flora={[]}
      water={{ depth: 8, visibility: 30, colour: '#1786a2' }}
      view={() => ({ at: [1.0, Y + 0.5, -1.25], look: [0, Y + 0.12, -0.45] })}
      after={<p className="note">{say(d.snap)}</p>}
    >
      <Cast
        id="snapping-shrimp"
        size={S}
        bottom
        move={(_, c) => {
          // The animal is pushed back a little as the jet leaves its claw.
          const kick = Math.max(0, 1 - Math.abs(c.k - 0.42) / 0.09);
          return { x: 0, y: Y, z: kick * 0.05, yaw: 0, doing: 'rest' };
        }}
      />
      <Dots
        count={1}
        colour="#e6fbff"
        opacity={0.55}
        move={(_, c) => {
          const g = Math.min(1, Math.max(0, (c.k - 0.38) / 0.17));
          const shut = Math.min(1, Math.max(0, (c.k - 0.56) / 0.1));
          return {
            x: MOUTH[0],
            y: MOUTH[1],
            z: MOUTH[2] - g * 0.14,
            size: Math.max(0.0001, 0.1 * Math.sin((g * Math.PI) / 2) * (1 - shut)),
          };
        }}
      />
      <Dots
        count={26}
        colour="#ffffff"
        opacity={0.6}
        move={(i, c) => {
          const f = Math.max(0, (c.k - 0.62 - (i % 5) * 0.01) / 0.36);
          const a = i * 2.4;
          return {
            x: MOUTH[0] + Math.cos(a) * f * 0.25,
            y: MOUTH[1] + f * 0.5 + Math.sin(a) * f * 0.12,
            z: MOUTH[2] - 0.14 + Math.sin(a * 1.7) * f * 0.25,
            size: f > 0 && f < 1 ? 0.012 * (1 - f) + 0.003 : 0.0001,
          };
        }}
      />
      <Rings at={[MOUTH[0], MOUTH[1], MOUTH[2] - 0.14]} start={0.6} end={0.98} />
    </Encounter>
  );
}
