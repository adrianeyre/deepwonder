import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { play } from '../audio/sound';
import { say, type Text } from '../content';
import { rng } from '../sim/math';
import { loadModel, type Part } from '../world/models';
import type { ActivityProps } from './index';
import { Cast, Prop, SAND, Stage, newClock, useScene } from './encounter';
import { Button, Fact, Facts, Good, ReadButton, Say, shuffled, type Note } from './kit';

const ICE = 0.5;
/** Long and short parts of each call, and how high each one is. */
const CALLS: [number, number][][] = [
  [
    [3, 1],
    [1, 1.2],
    [1, 1.2],
    [3, 0.9],
  ],
  [
    [1, 1.1],
    [1, 1.1],
    [3, 1.3],
    [1, 0.9],
    [1, 0.9],
  ],
  [
    [2, 0.9],
    [3, 1.2],
    [2, 0.9],
  ],
];
/** Visitors stay at least this far from every penguin. */
const APART = 5;
/** Where the chicks stand, and where the visitor stands behind the flags. */
const CHICKS = -APART - 0.4;
const PATH = 1.7;
const SPOTS = [-5, 0, 5];

function Ice() {
  const mesh = useMemo(() => {
    const g = new THREE.PlaneGeometry(160, 160, 110, 110).rotateX(-Math.PI / 2);
    const p = g.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const z = p.getZ(i);
      const far = THREE.MathUtils.smoothstep(Math.hypot(x, z), 26, 70);
      p.setY(
        i,
        ICE +
          Math.sin(x * 0.7 + z * 0.3) * 0.025 +
          Math.sin(z * 1.1) * 0.02 +
          far * (Math.sin(x * 0.12) + Math.sin(z * 0.17 + x * 0.05)) * 1.1,
      );
    }
    g.computeVertexNormals();
    return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: '#eef6fb', roughness: 0.85 }));
  }, []);
  return <primitive object={mesh} />;
}
/** A chick has the shape of its parents, but soft grey down in place of the black and white. */
function Chick() {
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel('emperor-penguin', 0)
      .then((p) => live && setParts(p))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);
  const mats = useMemo(
    () =>
      parts.map((p) => {
        const m = p.material.clone();
        m.onBeforeCompile = (s) => {
          s.vertexShader = s.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vAt;')
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = position;');
          // The head keeps its dark cap and pale face. Everything below it is down.
          s.fragmentShader = s.fragmentShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vAt;')
            .replace(
              '#include <map_fragment>',
              `#include <map_fragment>
              float shade = dot(diffuseColor.rgb, vec3(0.33));
              vec3 down = vec3(0.4, 0.42, 0.44) * (0.75 + 0.5 * shade);
              diffuseColor.rgb = mix(down, vec3(smoothstep(0.02, 0.3, shade) * 0.8 + 0.02), smoothstep(-0.3, -0.36, vAt.z));`,
            );
        };
        m.customProgramCacheKey = () => 'penguin-chick';
        return m;
      }),
    [parts],
  );
  useEffect(() => () => mats.forEach((m) => m.dispose()), [mats]);
  return (
    <group scale={0.6} rotation={[1.45, 0, 0]}>
      {parts.map((p, i) => (
        <mesh key={i} geometry={p.geometry} material={mats[i]} />
      ))}
    </group>
  );
}
/** Shows which chick is calling. It grows and fades slowly. */
function Voice({ at, calling }: { at: number; calling: boolean }) {
  const ref = useRef<THREE.Mesh>(null);
  useScene((c, _dt, camera) => {
    if (!ref.current) return;
    ref.current.visible = calling;
    ref.current.scale.setScalar(0.35 + (c.s % 1.4) * 0.4);
    (ref.current.material as THREE.MeshBasicMaterial).opacity = 0.9 * Math.sin(((c.s % 1.4) / 1.4) * Math.PI);
    ref.current.lookAt(camera.position);
  });
  return (
    <mesh ref={ref} position={[at, ICE + 0.75, CHICKS]}>
      <torusGeometry args={[1, 0.04, 8, 48]} />
      <meshBasicMaterial color="#f08a24" transparent />
    </mesh>
  );
}
/** A call drawn as long and short bars, for anyone who cannot hear it. */
const Bars = ({ call }: { call: [number, number][] }) => (
  <svg
    viewBox="0 0 220 60"
    width="220"
    height="60"
    role="img"
    aria-label={call.map(([l]) => (l > 2 ? 'long' : l > 1 ? 'middle' : 'short')).join(', ')}
  >
    {call.map(([l, h], i) => (
      <rect
        key={i}
        x={8 + call.slice(0, i).reduce((n, [m]) => n + m * 18 + 10, 0)}
        y={46 - h * 26}
        width={l * 18}
        height={12}
        rx={6}
        fill="currentColor"
      />
    ))}
  </svg>
);
export default function F71({ data, finish }: ActivityProps) {
  const d = data as Record<
    'scene' | 'left' | 'right' | 'listen' | 'ask' | 'parent' | 'this' | 'chick' | 'no' | 'yes' | 'away',
    Text
  > & {
    notes: Note[];
    walk: { stops: (Note & { metres: number })[]; closer: Text; back: Text };
  };
  /** How far along the path the visitor is. The last place is the line of flags. */
  const [stop, setStop] = useState(0);
  const there = stop >= d.walk.stops.length;
  const [round, setRound] = useState(0);
  const calls = useMemo(() => shuffled([0, 1, 2], round + 5), [round]);
  const want = calls[(round * 2 + 1) % 3];
  const [at, setAt] = useState(0);
  const [heard, setHeard] = useState<number[]>([]);
  const [now, setNow] = useState<number | null>(null);
  const [told, setTold] = useState<'yes' | 'no' | null>(null);
  const clock = useRef(newClock(10000));
  const timers = useRef<number[]>([]);
  useEffect(() => () => timers.current.forEach(clearTimeout), []);
  const call = (n: number, pan: number, low = 1) => {
    timers.current.forEach(clearTimeout);
    let wait = 0;
    timers.current = CALLS[n].map(([l, h]) => {
      const id = window.setTimeout(() => play('call', pan, h * low), wait);
      wait += l * 170 + 90;
      return id;
    });
    timers.current.push(window.setTimeout(() => setNow(null), wait + 600));
  };
  const colony = useMemo(() => {
    const r = rng(14);
    return Array.from({ length: 46 }, () => ({
      x: (r() - 0.5) * 26,
      z: -APART - 2.4 - r() * 14,
      a: Math.PI + (r() - 0.5) * 3.4,
      p: r() * 7,
    }));
  }, []);
  const near = calls[at];
  const metres = there ? Math.round(PATH - CHICKS) : d.walk.stops[stop].metres;
  const where = say(d.away).replace('{n}', String(metres));
  return (
    <div>
      {there && (
        <>
          <p className="lead">
            <Say text={d.ask} /> <ReadButton small text={d.ask} />
          </p>
          <div className="card">
            <b>{say(d.parent)}</b>
            <br />
            <Bars call={CALLS[want]} />
            <br />
            <Button icon="speak" onClick={() => call(want, 0, 0.8)}>
              {say(d.listen)}
            </Button>
          </div>
        </>
      )}
      <Stage
        clock={clock}
        label={`${say(d.scene)}. ${there ? `${say(d.chick).replace('{n}', String(at + 1))}. ` : ''}${where}`}
        site="antarctic"
        land={SAND}
        flora={[]}
        water={{ depth: 0, light: 0.3 }}
        view={() =>
          there
            ? { at: [SPOTS[at] * 0.92, ICE + 1.3, PATH], look: [SPOTS[at], ICE + 0.75, -APART] }
            : { at: [0, ICE + 1.6, CHICKS + metres], look: [0, ICE + 0.9, -APART - 6] }
        }
      >
        <Ice />
        <Prop name="iceberg" lod={1} position={[-24, 3, -48]} scale={22} />
        <Prop name="iceberg" lod={1} position={[26, 2, -56]} scale={17} rotation={[0, 2, 0]} />
        <Cast
          id="emperor-penguin"
          count={46}
          size={1.1}
          move={(i, c) => {
            const p = colony[i];
            // A slow shuffle. They turn to each other, and take no notice of the visitor.
            return {
              x: p.x + Math.sin(c.s * 0.06 + p.p) * 0.3,
              y: ICE,
              z: p.z + Math.cos(c.s * 0.05 + p.p) * 0.2,
              yaw: p.a + Math.sin(c.s * 0.12 + p.p) * 0.35,
              doing: 'haulout',
            };
          }}
        />
        {SPOTS.map((x, i) => (
          <group key={x}>
            <group position={[x, ICE + 0.24, CHICKS]} rotation={[0, Math.PI, 0]}>
              <Chick />
            </group>
            <Voice at={x} calling={now === i} />
          </group>
        ))}
        {told === 'yes' && (
          <Cast
            id="emperor-penguin"
            size={1.15}
            move={(_, c) => ({
              x: SPOTS[at] + 0.75,
              y: ICE,
              z: -APART - 0.5,
              yaw: Math.PI / 2 + Math.sin(c.s * 0.4) * 0.1,
              doing: 'haulout',
            })}
          />
        )}
        {Array.from({ length: 15 }, (_, i) => (
          <group key={i} position={[(i - 7) * 1.6, ICE, -0.35]}>
            <mesh position={[0, 0.3, 0]}>
              <cylinderGeometry args={[0.012, 0.012, 0.6, 8]} />
              <meshStandardMaterial color="#4a3a2a" />
            </mesh>
            <mesh position={[0.1, 0.52, 0]}>
              <boxGeometry args={[0.2, 0.13, 0.01]} />
              <meshStandardMaterial color="#ee7a1c" />
            </mesh>
          </group>
        ))}
      </Stage>
      <p aria-live="polite">{where}</p>
      {!there && (
        <div className="card">
          <div aria-live="polite">
            <Fact note={d.walk.stops[stop]} />
          </div>
          <Button kind="main" onClick={() => setStop(stop + 1)}>
            <Say text={d.walk.closer} />
          </Button>
        </div>
      )}
      {there && (
        <>
          <div className="row wrap">
            <Button disabled={at === 0} onClick={() => (setAt(at - 1), setTold(null))}>
              {say(d.left)}
            </Button>
            <Button
              kind="main"
              icon="speak"
              onClick={() => {
                setNow(at);
                setHeard((h) => (h.includes(at) ? h : [...h, at]));
                call(near, 0);
              }}
            >
              {say(d.listen)}
            </Button>
            <Button onClick={() => (setStop(0), setTold(null))}>{say(d.walk.back)}</Button>
            <Button disabled={at === 2} onClick={() => (setAt(at + 1), setTold(null))}>
              {say(d.right)}
            </Button>
          </div>
          <div className="card" aria-live="polite">
            <b>{say(d.chick).replace('{n}', String(at + 1))}</b>
            <br />
            {heard.includes(at) && (
              <>
                <Bars call={CALLS[near]} />
                <br />
                <Button
                  onClick={() => {
                    const ok = near === want;
                    setTold(ok ? 'yes' : 'no');
                    play(ok ? 'right' : 'hint');
                    if (ok) finish();
                  }}
                >
                  {say(d.this)}
                </Button>
              </>
            )}
            {told && (
              <Good>
                <Say text={d[told]} />
              </Good>
            )}
            {told === 'yes' && (
              <Button
                icon="again"
                onClick={() => {
                  setRound(round + 1);
                  setHeard([]);
                  setTold(null);
                  setAt(0);
                }}
              >
                {say({ easy: 'Another family', full: 'Help another family' })}
              </Button>
            )}
          </div>
        </>
      )}
      <Facts notes={d.notes} />
    </div>
  );
}
