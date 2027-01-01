import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { CREATURES, creature, say, t, type Text } from '../content';
import { openPanel, prefersLessMotion } from '../game/store';
import { Clear, Model } from '../world/CreatureView';
import { Prop } from '../world/Place';
import { Zoom } from '../world/zoom';
import type { ActivityProps } from './index';
import { Courses, type DiveActivity } from './dives';
import { Button, Choice, Fact, Good, ReadButton, Say, Slider, shuffled, type Note } from './kit';

interface Data extends DiveActivity {
  inside: {
    text: Text;
    looks: (Note & { id: string; name: Text })[];
    air: { ask: Text; low: Text; right: Text; high: Text };
    spot: Text;
    day: { name: Text; ask: Text; times: (Note & { id: Time; name: Text })[] };
  };
}
type Time = 'morning' | 'day' | 'evening' | 'night' | 'home';
/** What to look at, and how bright the lamps and the sea outside are, at each time of day. */
const TIMES: Record<Time, { look: string; lamps: number; sea: string }> = {
  morning: { look: 'desk', lamps: 0.9, sea: '#2f9dbf' },
  day: { look: 'pool', lamps: 1, sea: '#0f79a5' },
  evening: { look: 'window', lamps: 0.75, sea: '#0b4a72' },
  night: { look: 'bunks', lamps: 0.16, sea: '#04182b' },
  home: { look: 'pool', lamps: 1, sea: '#0f79a5' },
};
const LOOK: Record<string, [number, number]> = {
  pool: [0, -0.75],
  bunks: [Math.PI, -0.1],
  window: [Math.PI / 2, 0.02],
  desk: [-Math.PI / 2, -0.2],
};
const VISITORS = ['green-turtle', 'parrotfish', 'manta-ray', 'blacktip-reef-shark', 'octopus'];

export default function F66({ data, arg, finish }: ActivityProps) {
  const d = data as Data;
  if (arg !== 'inside') return <Courses data={d} />;
  return <Inside d={d.inside} finish={finish} />;
}

function Inside({ d, finish }: { d: Data['inside']; finish: () => void }) {
  const aim = useRef({ yaw: 0, pitch: -0.25 });
  const drag = useRef<{ x: number; y: number } | null>(null);
  const [at, setAt] = useState<string | null>(null);
  const [seen, setSeen] = useState<string[]>([]);
  const [air, setAir] = useState(2.9);
  const [time, setTime] = useState<Time | ''>('');
  const [fish, setFish] = useState(0);
  const [note, setNote] = useState<'yes' | 'no' | null>(null);
  const spot = d.looks.find((l) => l.id === at);
  const now = d.day.times.find((x) => x.id === time);
  const turn = (x: number, y: number) => {
    aim.current.yaw -= x;
    aim.current.pitch = Math.max(-1.2, Math.min(1, aim.current.pitch - y));
  };
  const water = air < 2.7 ? (2.7 - air) * 1.3 : 0;
  const names = shuffled(VISITORS, fish + 3).slice(0, 3);
  const options = names.includes(VISITORS[fish]) ? names : [VISITORS[fish], ...names.slice(1)];
  return (
    <div>
      <p className="lead">
        <Say text={d.text} /> <ReadButton small text={d.text} />
      </p>
      <div
        className="model room"
        role="img"
        tabIndex={0}
        aria-label={t('insideStation')}
        onKeyDown={(e) => {
          const k = { ArrowLeft: [-0.25, 0], ArrowRight: [0.25, 0], ArrowUp: [0, -0.2], ArrowDown: [0, 0.2] }[
            e.key
          ];
          if (!k) return;
          e.preventDefault();
          turn(k[0], k[1]);
        }}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          drag.current = { x: e.clientX, y: e.clientY };
        }}
        onPointerMove={(e) => {
          if (!drag.current) return;
          turn((drag.current.x - e.clientX) * 0.005, (drag.current.y - e.clientY) * 0.005);
          drag.current = { x: e.clientX, y: e.clientY };
        }}
        onPointerUp={() => {
          drag.current = null;
        }}
      >
        <Canvas camera={{ position: [0, 0.25, 0], fov: 68, near: 0.05 }} dpr={[1, 2]}>
          <Clear />
          <Zoom min={0.8} max={2.5} />
          <Look aim={aim} />
          <Room water={water} bubbles={air > 3.1} visitor={VISITORS[fish]} when={time || 'day'} />
        </Canvas>
      </div>
      <div className="row wrap">
        {d.looks.map((l) => (
          <button
            key={l.id}
            type="button"
            className="btn"
            aria-pressed={at === l.id}
            onClick={() => {
              aim.current = { yaw: LOOK[l.id][0], pitch: LOOK[l.id][1] };
              setAt(l.id);
              const next = seen.includes(l.id) ? seen : [...seen, l.id];
              setSeen(next);
              if (next.length === d.looks.length) finish();
            }}
          >
            <Say text={l.name} />
          </button>
        ))}
      </div>
      <div aria-live="polite">{spot && <Fact note={spot} />}</div>

      <section className="card">
        <h3>
          <Say text={d.day.name} />
        </h3>
        <p>
          <Say text={d.day.ask} /> <ReadButton small text={d.day.ask} />
        </p>
        <Choice
          label={say(d.day.name)}
          value={time}
          options={d.day.times.map((x) => ({ value: x.id, label: say(x.name) }))}
          set={(x) => {
            if (!x) return;
            setTime(x);
            const [yaw, pitch] = LOOK[TIMES[x].look];
            aim.current = { yaw, pitch };
          }}
        />
        <div aria-live="polite">{now && <Fact note={now} />}</div>
      </section>
      <section className="card">
        <h3>{t('airAndWater')}</h3>
        <p>
          <Say text={d.air.ask} /> <ReadButton small text={d.air.ask} />
        </p>
        <Slider
          label={t('airPressure')}
          value={air}
          set={(v) => {
            setAir(v);
            aim.current = { yaw: 0, pitch: -0.6 };
          }}
          min={1.6}
          max={3.6}
          step={0.1}
        />
        <p className="note" aria-live="polite">
          <Say text={air < 2.7 ? d.air.low : air > 3.1 ? d.air.high : d.air.right} />
        </p>
      </section>
      <section className="card">
        <h3>{t('whoIsOutside')}</h3>
        <p>
          <Say text={d.spot} /> <ReadButton small text={d.spot} />
        </p>
        <Button
          onClick={() => {
            aim.current = { yaw: LOOK.window[0], pitch: LOOK.window[1] };
          }}
        >
          {t('lookOut')}
        </Button>
        <ul className="options">
          {options.map((o) => (
            <li key={o}>
              <button type="button" onClick={() => setNote(o === VISITORS[fish] ? 'yes' : 'no')}>
                {creature(o).name}
              </button>
            </li>
          ))}
        </ul>
        {note === 'yes' && (
          <Good>
            <p>{t('thatIsIt', { name: creature(VISITORS[fish]).name })}</p>
            <Button
              onClick={() => {
                setFish((fish + 1) % VISITORS.length);
                setNote(null);
              }}
            >
              {t('next')}
            </Button>
          </Good>
        )}
        {note === 'no' && (
          <p className="note">
            <Say text={CREATURES.find((c) => c.id === VISITORS[fish])!.look} />
          </p>
        )}
      </section>
      <section className="card">
        <h3>{t('workOutside')}</h3>
        <Button onClick={() => openPanel('activity', 'F91')}>{t('goSurvey')}</Button>
      </section>
    </div>
  );
}

function Look({ aim }: { aim: React.RefObject<{ yaw: number; pitch: number }> }) {
  const { camera } = useThree();
  useFrame((_, dt) => {
    const k = 1 - Math.exp(-5 * dt);
    const e = camera.rotation;
    e.order = 'YXZ';
    const d = Math.atan2(Math.sin(aim.current.yaw - e.y), Math.cos(aim.current.yaw - e.y));
    e.y += d * k;
    e.x += (aim.current.pitch - e.x) * k;
  });
  return null;
}

/** The reef just outside the window: the model, metres from the middle of the room, and size. */
const REEF = [
  ['coral-staghorn', -5.6, -1.7, 1.3],
  ['coral-brain', -4.8, 0.5, 0.8],
  ['flora-table', -6.2, 1.9, 1.7],
  ['flora-soft', -4.4, -0.7, 0.6],
  ['flora-fan', -5.8, 0.2, 1.4],
  ['coral-pavona', -5.2, 2.6, 1.1],
  ['coral-brain', -6.4, -3, 1.4],
] as const;
/** The side of the room that faces the reef is flat, so that it can hold a large round window. */
const RADIUS = 1.7;
const HALF = 0.55;
const FLAT = { x: -RADIUS * Math.cos(HALF), y: RADIUS * Math.sin(HALF) };
const WINDOW = { y: 0.05, r: 0.76 };
const hole = (x: number, y: number, r: number) => {
  const p = new THREE.Path();
  p.absarc(x, y, r, 0, Math.PI * 2, true);
  return p;
};
/** A flat sheet with a round hole in it. */
const sheet = (x0: number, y0: number, x1: number, y1: number, gap: THREE.Path) => {
  const s = new THREE.Shape();
  s.moveTo(x0, y0).lineTo(x1, y0).lineTo(x1, y1).lineTo(x0, y1).closePath();
  s.holes.push(gap);
  return new THREE.ShapeGeometry(s, 64);
};

/** A round steel room, 9 metres long, with bunks at one end and a pool in the floor. */
function Room({
  water,
  bubbles,
  visitor,
  when,
}: {
  water: number;
  bubbles: boolean;
  visitor: string;
  when: Time;
}) {
  const m = useMemo(() => {
    const std = (color: string, roughness = 0.6, metalness = 0) =>
      new THREE.MeshStandardMaterial({ color, roughness, metalness });
    const wall = std('#eef1ec', 0.55);
    wall.side = THREE.BackSide;
    return {
      wall,
      side: std('#eef1ec', 0.55),
      floor: std('#6f7f86', 0.8),
      sand: std('#7faeb0', 1),
      well: new THREE.MeshBasicMaterial({ color: '#0a4f70', side: THREE.BackSide }),
      rib: std('#d9a92b', 0.4, 0.3),
      steel: std('#9aa8ae', 0.35, 0.7),
      wood: std('#a5764a', 0.6),
      sheet: std('#2f6f9a', 0.9),
      pillow: std('#f6f2e6', 0.9),
      sea: new THREE.MeshBasicMaterial({ color: '#0f79a5' }),
      pool: new THREE.MeshPhysicalMaterial({
        color: '#1fa0c4',
        roughness: 0.08,
        transparent: true,
        opacity: 0.82,
        emissive: '#0a5f80',
        emissiveIntensity: 0.6,
      }),
      lamp: new THREE.MeshBasicMaterial({ color: '#fff3d0' }),
      screen: new THREE.MeshBasicMaterial({ color: '#7fe0d0' }),
    };
  }, []);
  useEffect(() => () => Object.values(m).forEach((x) => x.dispose()), [m]);
  const flat = useMemo(
    () => ({
      side: sheet(-4.5, -FLAT.y, 4.5, FLAT.y, hole(0, WINDOW.y, WINDOW.r)),
      floor: sheet(-1.45, -4.5, 1.45, 4.5, hole(0, 2, 0.8)),
    }),
    [],
  );
  useEffect(() => () => Object.values(flat).forEach((x) => x.dispose()), [flat]);
  const lamps = useRef<THREE.Group>(null);
  const sky = useRef<THREE.HemisphereLight>(null);
  const sun = useRef<THREE.DirectionalLight>(null);
  const flood = useRef<THREE.Mesh>(null);
  const tone = useMemo(() => new THREE.Color(), []);
  const pool = useRef<THREE.Mesh>(null);
  const swim = useRef<THREE.Group>(null);
  const pops = useRef<THREE.Group>(null);
  const time = useRef(0);
  useFrame((_, dt) => {
    time.current += dt * (prefersLessMotion() ? 0.4 : 1);
    const s = time.current;
    if (pool.current)
      pool.current.position.y += (-0.98 + water - pool.current.position.y) * Math.min(1, dt * 2);
    if (flood.current && pool.current) {
      // Once it is over the rim, the water spreads across the whole floor.
      flood.current.position.y = pool.current.position.y;
      flood.current.visible = pool.current.position.y > -0.93;
    }
    // Evening comes slowly.
    const k = Math.min(1, dt * 1.5);
    const want = TIMES[when];
    lamps.current?.children.forEach((g) => {
      const l = g.children[0] as THREE.PointLight;
      l.intensity += (want.lamps * 5 - l.intensity) * k;
    });
    if (sky.current) sky.current.intensity += (0.25 + want.lamps * 1.05 - sky.current.intensity) * k;
    const out = tone.set(want.sea).getHSL({ h: 0, s: 0, l: 0 }).l;
    if (sun.current) sun.current.intensity += (Math.min(1.6, out * 4.8) - sun.current.intensity) * k;
    m.sea.color.lerp(tone.set(want.sea), k);
    m.lamp.color.lerp(tone.set(want.lamps < 0.3 ? '#5c5138' : '#fff3d0'), k);
    if (swim.current) {
      swim.current.position.set(-3.9, 0.15 + Math.sin(s * 0.5) * 0.12, Math.sin(s * 0.22) * 1.3);
      swim.current.rotation.y = Math.cos(s * 0.22) > 0 ? Math.PI : 0;
    }
    if (pops.current) {
      pops.current.visible = bubbles;
      pops.current.children.forEach((b, i) => {
        const k = (s * 0.6 + i / 9) % 1;
        b.position.set(Math.sin(i * 2.4) * 0.5, -0.95 + k * 0.35, -2 + Math.cos(i * 3.1) * 0.5);
      });
    }
  });
  const size = creature(visitor).size.metres;
  return (
    <>
      <hemisphereLight ref={sky} args={['#fff7e2', '#55707a', 1.3]} />
      <group ref={lamps}>
        {[-2.8, 0, 2.8].map((z) => (
          <group key={z}>
            <pointLight position={[0, 1.15, z]} intensity={5} distance={6} color="#ffe9bd" />
            <mesh material={m.lamp} position={[0, 1.42, z]}>
              <boxGeometry args={[0.5, 0.05, 0.16]} />
            </mesh>
          </group>
        ))}
      </group>
      <mesh material={m.wall} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry
          args={[RADIUS, RADIUS, 9, 64, 1, true, -Math.PI / 2 + HALF, Math.PI * 2 - HALF * 2]}
        />
      </mesh>
      <mesh geometry={flat.side} material={m.side} position={[FLAT.x, 0, 0]} rotation={[0, Math.PI / 2, 0]} />
      {[-4.5, 4.5].map((z) => (
        <mesh key={z} material={m.wall} position={[0, 0, z]} rotation={[0, z > 0 ? 0 : Math.PI, 0]}>
          <circleGeometry args={[1.7, 48]} />
        </mesh>
      ))}
      {[-3.4, -1.1, 1.1, 3.4].map((z) => (
        <mesh key={z} material={m.rib} position={[0, 0, z]}>
          <torusGeometry args={[1.66, 0.045, 12, 72]} />
        </mesh>
      ))}
      <mesh geometry={flat.floor} material={m.floor} position={[0, -1, 0]} rotation={[-Math.PI / 2, 0, 0]} />
      <mesh material={m.well} position={[0, -1.6, -2]}>
        <cylinderGeometry args={[0.8, 0.8, 1.2, 48, 1, true]} />
      </mesh>
      <mesh material={m.sea} position={[0, -2.2, -2]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.8, 48]} />
      </mesh>
      <mesh ref={flood} material={m.pool} rotation={[-Math.PI / 2, 0, 0]} visible={false}>
        <planeGeometry args={[3.3, 8.98]} />
      </mesh>
      <mesh material={m.steel} position={[0, -0.98, -2]} rotation={[-Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.8, 0.05, 12, 64]} />
      </mesh>
      <mesh ref={pool} material={m.pool} position={[0, -0.98, -2]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.8, 48]} />
      </mesh>
      <group ref={pops}>
        {Array.from({ length: 9 }, (_, i) => (
          <mesh key={i}>
            <sphereGeometry args={[0.04 + (i % 3) * 0.015, 14, 10]} />
            <meshPhysicalMaterial color="#dff6ff" transparent opacity={0.6} roughness={0.05} />
          </mesh>
        ))}
      </group>
      {/* Bunks */}
      {[-0.55, 0.25].map((y) =>
        [-0.95, 0.95].map((x) => (
          <group key={`${x}${y}`} position={[x, y, 3.2]}>
            <mesh material={m.wood}>
              <boxGeometry args={[0.72, 0.07, 1.95]} />
            </mesh>
            <mesh material={m.sheet} position={[0, 0.09, -0.15]}>
              <boxGeometry args={[0.68, 0.12, 1.55]} />
            </mesh>
            <mesh material={m.pillow} position={[0, 0.12, 0.76]}>
              <boxGeometry args={[0.5, 0.12, 0.3]} />
            </mesh>
          </group>
        )),
      )}
      {/* Desk */}
      <group position={[1.15, -0.25, 0]}>
        <mesh material={m.wood}>
          <boxGeometry args={[0.6, 0.05, 1.7]} />
        </mesh>
        {[-0.5, 0.35].map((z) => (
          <group key={z} position={[0.12, 0.25, z]} rotation={[0, -Math.PI / 2, 0]}>
            <mesh material={m.steel}>
              <boxGeometry args={[0.5, 0.34, 0.04]} />
            </mesh>
            <mesh material={m.screen} position={[0, 0, 0.022]}>
              <planeGeometry args={[0.45, 0.29]} />
            </mesh>
          </group>
        ))}
        <mesh material={m.steel} position={[-0.75, -0.4, 0]}>
          <cylinderGeometry args={[0.2, 0.2, 0.06, 24]} />
        </mesh>
      </group>
      {/* The large window, with the reef beyond it */}
      <mesh material={m.sea} position={[-7.5, 0, 0]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[26, 14]} />
      </mesh>
      <mesh material={m.sand} position={[-4.5, -1.5, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[6, 14]} />
      </mesh>
      {REEF.map(([name, x, z, scale], i) => (
        <Prop
          key={i}
          name={name}
          lod={1}
          position={[x, -1.5 + scale * 0.3, z]}
          rotation={[0, i * 1.7, 0]}
          scale={scale}
          plain
        />
      ))}
      <mesh material={m.steel} position={[FLAT.x, WINDOW.y, 0]} rotation={[0, Math.PI / 2, 0]}>
        <torusGeometry args={[WINDOW.r, 0.06, 14, 64]} />
      </mesh>
      <group ref={swim} scale={Math.max(0.6, Math.min(1.5, size))}>
        <Model id={visitor} />
      </group>
      <directionalLight ref={sun} position={[-4, 5, 0]} intensity={1.6} color="#bfeaff" />
    </>
  );
}
