import { useMemo, useRef, useState } from 'react';
import type * as THREE from 'three';
import { say, type Text } from '../content';
import { rng } from '../sim/math';
import type { ActivityProps } from './index';
import { Cast, SAND, Stage, newClock, useScene } from './encounter';
import { Button, Facts, Good, Say, Slider, type Note } from './kit';

/** Never lower than this, in metres. */
const LOWEST = 60;
const LONG = 52;
interface Whale {
  x: number;
  z: number;
  a: number;
  size: number;
}
/** The whales in one bay. They never overlap, so a careful count is always right. */
export function pod(seed: number): Whale[] {
  const r = rng(seed * 31 + 7);
  const n = 7 + Math.floor(r() * 7);
  const out: Whale[] = [];
  while (out.length < n) {
    const w = {
      x: (r() - 0.5) * LONG * 1.9,
      z: (r() - 0.5) * 26,
      a: 1.2 + r() * 0.8,
      size: r() > 0.25 ? 4.1 : 3,
    };
    if (out.every((o) => Math.hypot(o.x - w.x, o.z - w.z) > 6.5)) out.push(w);
  }
  return out;
}
function Marks({ whales }: { whales: Whale[] }) {
  const group = useRef<THREE.Group>(null);
  useScene((c) => {
    group.current?.position.set(drift(c.s), 0, 0);
  });
  return (
    <group ref={group}>
      {whales.map((w, i) => (
        <mesh key={i} position={[w.x, 1, w.z]} rotation={[-Math.PI / 2, 0, 0]}>
          <torusGeometry args={[3, 0.18, 8, 40]} />
          <meshBasicMaterial color="#ffd24a" />
        </mesh>
      ))}
    </group>
  );
}
const drift = (s: number) => Math.sin(s * 0.03) * 2;

export default function F141({ data, finish }: ActivityProps) {
  const d = data as Record<
    'scene' | 'how' | 'move' | 'height' | 'count' | 'check' | 'right' | 'near' | 'another',
    Text
  > & {
    notes: Note[];
  };
  const [bay, setBay] = useState(1);
  const whales = useMemo(() => pod(bay), [bay]);
  const [at, setAt] = useState(-LONG + 8);
  const [n, setN] = useState(0);
  const [checked, setChecked] = useState(false);
  const clock = useRef(newClock(10000));
  const fill = (x: Text) => say(x).replace('{n}', String(whales.length)).replace('{m}', String(n));
  return (
    <div>
      <p className="lead">
        <Say text={d.how} />
      </p>
      <Stage
        key={bay}
        clock={clock}
        label={`${say(d.scene)}. ${say(d.height).replace('{n}', String(LOWEST))}`}
        site="arctic"
        land={{ ...SAND, shallow: 39, deep: 40 }}
        flora={[]}
        water={{ depth: 1, colour: '#0f5673' }}
        turn={0}
        view={() => ({ at: [at, LOWEST, 0.02], look: [at, 0, 0] })}
      >
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.6, 0]}>
          <planeGeometry args={[400, 400]} />
          <meshStandardMaterial color="#17627d" roughness={1} />
        </mesh>
        <Ripples />
        <Cast
          id="beluga"
          count={whales.length}
          bias={0.25}
          move={(i, c) => {
            const w = whales[i];
            return {
              x: w.x + drift(c.s),
              z: w.z,
              y: 0,
              yaw: w.a + Math.sin(c.s * 0.2 + i) * 0.08,
              size: w.size,
            };
          }}
        />
        {checked && <Marks whales={whales} />}
      </Stage>
      <p>{say(d.height).replace('{n}', String(LOWEST))}</p>
      <Slider label={say(d.move)} value={at} set={setAt} min={-LONG + 8} max={LONG - 8} step={2} />
      <div className="row wrap">
        <b>
          {say(d.count)}: {n}
        </b>
        <Button aria-label={`${say(d.count)} −`} disabled={checked || n === 0} onClick={() => setN(n - 1)}>
          −
        </Button>
        <Button aria-label={`${say(d.count)} +`} kind="main" disabled={checked} onClick={() => setN(n + 1)}>
          +
        </Button>
        <Button
          disabled={checked || n === 0}
          onClick={() => {
            setChecked(true);
            finish();
          }}
        >
          {say(d.check)}
        </Button>
      </div>
      <div aria-live="polite">
        {checked && (
          <Good>
            <p>{fill(n === whales.length ? d.right : d.near)}</p>
            <Button
              icon="again"
              onClick={() => {
                setBay(bay + 1);
                setN(0);
                setChecked(false);
                setAt(-LONG + 8);
              }}
            >
              {say(d.another)}
            </Button>
          </Good>
        )}
      </div>
      <Facts notes={d.notes} />
    </div>
  );
}
/** Slow swell seen from high above. */
function Ripples() {
  const ref = useRef<THREE.InstancedMesh>(null);
  const list = useMemo(() => {
    const r = rng(3);
    return Array.from({ length: 260 }, () => [(r() - 0.5) * 180, (r() - 0.5) * 90, 2 + r() * 7, r() * 7]);
  }, []);
  const m = useMemo(() => ({ dummy: null as THREE.Object3D | null }), []);
  useScene((c) => {
    const i = ref.current;
    if (!i) return;
    m.dummy ??= i.clone() as unknown as THREE.Object3D;
    list.forEach(([x, z, w, p], n) => {
      const k = 0.5 + 0.5 * Math.sin(c.s * 0.35 + p);
      m.dummy!.position.set(x + c.s * 0.12, -0.5, z);
      m.dummy!.rotation.set(-Math.PI / 2, 0, 0.25);
      m.dummy!.scale.set(w * k + 0.01, 0.16 * k + 0.01, 1);
      m.dummy!.updateMatrix();
      i.setMatrixAt(n, m.dummy!.matrix);
    });
    i.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, 260]} frustumCulled={false}>
      <circleGeometry args={[0.5, 20]} />
      <meshBasicMaterial color="#4f9db5" transparent opacity={0.35} depthWrite={false} />
    </instancedMesh>
  );
}
