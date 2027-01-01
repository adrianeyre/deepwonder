import { useRef } from 'react';
import type * as THREE from 'three';
import type { ActivityProps } from './index';
import { Cast, Dots, Encounter, Prop, SAND, floorAt, useScene, type EncounterData } from './encounter';
import { Rings } from './F112';

const Y = floorAt({ land: SAND }, 0, 0);
const HIT = 0.46;
const TARGET = [0, Y + 0.13, -0.72] as const;

/** The two clubs. They fold back, then swing out. */
function Clubs() {
  const ref = useRef<THREE.Group>(null);
  useScene((c) => {
    if (!ref.current) return;
    const back = Math.min(1, c.k / 0.35);
    const out = Math.min(1, Math.max(0, (c.k - 0.41) / (HIT - 0.41)));
    const home = Math.min(1, Math.max(0, (c.k - 0.7) / 0.15));
    ref.current.rotation.x = -0.1 - back * 0.7 + out * out * 0.95 - home * 0.25;
    ref.current.position.z = -0.3 - out * 0.1 + home * 0.06;
  });
  return (
    <group position={[0, Y + 0.09, -0.36]} scale={0.62} ref={ref}>
      {[-0.07, 0.07].map((x) => (
        <group key={x} position={[x, 0, 0]}>
          <mesh position={[0, 0, -0.17]} rotation={[Math.PI / 2, 0, 0]}>
            <capsuleGeometry args={[0.028, 0.3, 8, 16]} />
            <meshStandardMaterial color="#3f8f5a" roughness={0.35} />
          </mesh>
          <mesh position={[0, -0.02, -0.37]} scale={[0.8, 1, 1.25]}>
            <sphereGeometry args={[0.06, 24, 18]} />
            <meshStandardMaterial color="#d8472f" roughness={0.3} />
          </mesh>
        </group>
      ))}
    </group>
  );
}
function Target() {
  const ref = useRef<THREE.Group>(null);
  useScene((c) => {
    const f = Math.max(0, c.k - HIT);
    const push = 1 - Math.exp(-f * 9);
    ref.current?.position.set(
      0.03,
      Y + 0.12 + Math.sin(Math.min(1, f * 4) * Math.PI) * 0.05,
      TARGET[2] - push * 0.45,
    );
    if (ref.current) ref.current.rotation.x = -push * 1.3;
  });
  return (
    <group ref={ref}>
      <Prop name="empty-shell" scale={0.28} rotation={[0, 0.8, 0]} />
    </group>
  );
}
export default function F116({ data, finish }: ActivityProps) {
  return (
    <Encounter
      data={data as EncounterData}
      length={14}
      slow={0.35}
      finish={finish}
      land={SAND}
      flora={[]}
      water={{ depth: 8, visibility: 30, colour: '#1786a2' }}
      view={() => ({ at: [1.2, Y + 0.5, -1.25], look: [0, Y + 0.12, -0.5] })}
    >
      <Cast
        id="mantis-shrimp"
        size={1}
        bottom
        move={(_, c) => ({
          x: 0,
          y: Y,
          z: -Math.max(0, 1 - Math.abs(c.k - HIT) / 0.12) * 0.06,
          yaw: 0,
          doing: 'rest',
        })}
      />
      <Clubs />
      <Target />
      <Dots
        count={22}
        colour="#e6fbff"
        opacity={0.55}
        move={(i, c) => {
          const f = (c.k - HIT - 0.02) / 0.3;
          const a = i * 2.4;
          const on = f > 0 && f < 1;
          return {
            x: Math.cos(a) * 0.12 * (0.5 + f),
            y: TARGET[1] + Math.sin(a) * 0.12 * (0.5 + f) + f * 0.2,
            z: TARGET[2] + 0.12,
            size: on ? 0.028 * Math.sin(f * Math.PI) * (0.5 + (i % 4) / 4) + 0.0001 : 0.0001,
          };
        }}
      />
      <Rings at={[TARGET[0], TARGET[1], TARGET[2] + 0.1]} start={0.6} end={0.98} />
    </Encounter>
  );
}
