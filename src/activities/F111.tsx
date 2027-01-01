import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { groundMaterial } from '../world/Place';
import type { ActivityProps } from './index';
import {
  Cast,
  Dots,
  Encounter,
  Prop,
  SAND,
  floorAt,
  newClock,
  useScene,
  type EncounterData,
} from './encounter';
import { say, type Text } from '../content';
import { useTick } from '../world/Stage';

const RIDGES = 26;
/** How many times he swims in and out again while we watch. */
const STROKES = 24;
/** How long the scene lasts, in seconds. */
const LENGTH = 45;
const Y = floorAt({ land: SAND }, 0, 0);
/** The height of the finished circle at a point: ridges like the spokes of a wheel round a flat middle. */
function ridge(r: number, a: number) {
  const ring = THREE.MathUtils.smoothstep(r, 0.34, 0.5) * (1 - THREE.MathUtils.smoothstep(r, 0.82, 1.02));
  const spokes = Math.pow(0.5 + 0.5 * Math.cos(a * RIDGES), 1.4);
  const heart = (1 - THREE.MathUtils.smoothstep(r, 0.18, 0.34)) * 0.12 * Math.sin(r * 60 + a * 3);
  return ring * (0.1 + spokes * 0.62) + heart * 0.5;
}
/** The height of the sand at a point, when the circle is `k` of the way to finished (from 0 to 1). */
function sand(x: number, z: number, k: number) {
  const r = Math.hypot(x, z);
  const a = Math.atan2(z, x);
  // Each ridge is shaped in turn, then the whole circle is gone over again.
  const turn = ((a / (Math.PI * 2)) * 3 + 3) % 1;
  const done = THREE.MathUtils.smoothstep(k * 1.35 - turn * 0.35, 0.05, 1);
  const rim = THREE.MathUtils.smoothstep(r, 1.05, 1.34);
  return floorAt({ land: SAND }, x, z) + ridge(r, a) * 0.2 * done + 0.012 - rim * 0.06;
}
const built = (k: number) => Math.min(1, k / 0.78);
function Circle() {
  const { mesh, fine } = useMemo(() => {
    // A disc made of rings, so that every ridge has enough points to be round.
    const rings = 54;
    const round = 260;
    const pos: number[] = [];
    const idx: number[] = [];
    for (let i = 0; i <= rings; i++)
      for (let j = 0; j <= round; j++) {
        const r = (i / rings) * 1.35;
        const a = (j / round) * Math.PI * 2;
        pos.push(Math.cos(a) * r, 0, Math.sin(a) * r);
        if (i < rings && j < round) {
          const p = i * (round + 1) + j;
          idx.push(p, p + 1, p + round + 1, p + 1, p + round + 2, p + round + 1);
        }
      }
    const b = new THREE.BufferGeometry();
    b.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    b.setIndex(idx);
    b.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(pos.length).fill(1.12), 3));
    const m = new THREE.Mesh(b, groundMaterial('reef', true));
    m.position.y = Y;
    return { mesh: m, fine: pos };
  }, []);
  const last = useRef(-1);
  useScene((c) => {
    const k = built(c.k);
    if (Math.abs(k - last.current) < 0.002) return;
    last.current = k;
    const p = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const x = fine[i * 3];
      const z = fine[i * 3 + 2];
      p.setY(i, sand(x, z, k) - Y);
    }
    p.needsUpdate = true;
    mesh.geometry.computeVertexNormals();
  });
  return <primitive object={mesh} />;
}

/** He starts in the valleys nearest to us, then works all the way round. */
const FIRST = [4, 3, 5, 4, 2, 5, 3, 6, 4];
const valley = (n: number) => (((n < FIRST.length ? FIRST[n] : n * 7) + 0.5) / RIDGES) * Math.PI * 2;
/** Where he is: he swims in along one valley, digging, and out over the ridges to another. */
function fish(k: number) {
  const t = k * STROKES;
  const n = Math.floor(t);
  const f = t - n;
  const a = valley(n);
  const b = valley(n + 1);
  const digging = f < 0.6;
  const swing = Math.max(0, (f - 0.6) / 0.4);
  const r = digging ? 1.05 - (f / 0.6) * 0.7 : 0.35 + swing * 0.7;
  const turn = a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * (3 - 2 * swing) * swing * swing;
  const x = Math.cos(turn) * r;
  const z = Math.sin(turn) * r;
  // His belly is just above the sand of the valley, and he rises over the ridges to reach the next one.
  return { x, z, y: sand(x, z, built(k)) + 0.03 + swing * (1 - swing) * 0.4, digging };
}

export default function F111({ data, finish }: ActivityProps) {
  const d = data as EncounterData & { day: Text };
  const clock = useRef(newClock(LENGTH));
  const k = useTick(clock, 0.5);
  return (
    <Encounter
      data={d}
      clock={clock}
      length={LENGTH}
      finish={finish}
      land={SAND}
      flora={[]}
      water={{ depth: 14, colour: '#1b86a5', visibility: 30 }}
      view={(c) => {
        const a = 0.5 + c.k * 0.9;
        // It starts low and close, because he is only 10 centimetres long, and draws back to show the whole circle.
        const back = THREE.MathUtils.smoothstep(c.k, 0.34, 0.75);
        const far = 1.25 + back * 0.5;
        const near = (1 - back) * 0.55;
        return {
          at: [Math.sin(a) * far, Y + 0.33 + back * 1.77, Math.cos(a) * far],
          look: [Math.sin(a) * near, Y + 0.02, Math.cos(a) * near],
        };
      }}
      above={
        <p className="big" aria-live="off">
          {say(d.day).replace('{n}', String(Math.min(9, 1 + Math.floor(k * 9))))}
        </p>
      }
    >
      <Circle />
      <Cast id="white-spotted-pufferfish" size={0.1} move={(_, c) => fish(c.k)} />
      <Dots
        count={30}
        colour="#cdbb98"
        opacity={0.5}
        move={(i, c) => {
          // Each puff of sand rises where his fins were a moment ago, spreads out and settles.
          const age = (((c.s * 0.9 + i / 30) % 1) + 1) % 1;
          const from = fish(Math.max(0, c.k - (age * 1.1) / LENGTH));
          const busy = from.digging && c.k > 0.01 && c.k < 0.98 ? 1 : 0;
          const side = Math.sin(i * 12.9);
          return {
            x: from.x + side * 0.05 * age,
            y: from.y - 0.02 + Math.sin(age * Math.PI) * 0.05,
            z: from.z + Math.cos(i * 7.7) * 0.05 * age,
            size: busy * Math.sin(age * Math.PI) * (0.004 + 0.004 * Math.abs(side)),
          };
        }}
      />
      {Array.from({ length: 26 }, (_, i) => (
        <Shell key={i} i={i} />
      ))}
    </Encounter>
  );
}
function Shell({ i }: { i: number }) {
  const ref = useRef<THREE.Group>(null);
  const a = (i / RIDGES) * Math.PI * 2;
  const r = 0.62 + ((i * 37) % 10) * 0.018;
  const x = Math.cos(a) * r;
  const z = Math.sin(a) * r;
  useScene((c) => {
    if (ref.current) ref.current.visible = c.k > 0.79 + (i / 26) * 0.17;
  });
  return (
    <group ref={ref}>
      <Prop
        name="empty-shell"
        lod={2}
        scale={0.035}
        position={[x, sand(x, z, 1) + 0.008, z]}
        rotation={[i, i * 2, 0]}
      />
    </group>
  );
}
