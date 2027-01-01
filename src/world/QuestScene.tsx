import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import type { Dive } from '../game/dive';
import { toScene, type Place, type Step } from '../game/quest';
import { prefersLessMotion } from '../game/store';
import type { Agent } from '../sim/creatures';
import { rng } from '../sim/math';
import { Species } from './Creatures';
import { Prop } from './Place';
import { sea, wet } from './wet';

const rad = (d = 0) => (-d * Math.PI) / 180;

/** Everything that a special Dive adds to its Dive Site. */
export function QuestScene({ dive, bias }: { dive: Dive; bias: number }) {
  const c = dive.quest!.course;
  const land = dive.site.terrain;
  return (
    <>
      {c.props?.map((p, i) => {
        const o = toScene(land, p.at);
        return (
          <Prop
            key={i}
            name={p.name}
            position={[o.x, o.y, o.z]}
            rotation={[rad(p.tilt), rad(p.turn), 0]}
            scale={p.scale}
          />
        );
      })}
      {c.steps.map((s, i) => s.at && <Mark key={i} dive={dive} index={i} step={s} place={s.at} />)}
      {(c.rope || c.exit) && <Rope dive={dive} />}
      {c.sense === 'shark' && <Fields dive={dive} />}
      {c.spawning && <Spawning dive={dive} place={c.spawning} bias={bias} />}
      {c.animal && <Me dive={dive} bias={bias} />}
    </>
  );
}

const GLOW: Record<string, string> = {
  lamp: '#ffd25a',
  buoy: '#ff8a3a',
  bubbles: '#bfefff',
  smell: '#ffb347',
};
function Mark({ dive, index, step, place }: { dive: Dive; index: number; step: Step; place: Place }) {
  const ref = useRef<THREE.Group>(null);
  const ball = useRef<THREE.Mesh>(null);
  const kind = step.mark ?? (step.kind === 'go' ? 'lamp' : 'none');
  const at = toScene(dive.site.terrain, place);
  const material = useMemo(
    () => new THREE.MeshBasicMaterial({ color: GLOW[kind] ?? '#ffd25a', transparent: true, opacity: 0.9 }),
    [kind],
  );
  useFrame(() => {
    const q = dive.quest!;
    if (!ref.current) return;
    const now = q.at === index;
    // Hoops can all be seen from the start. Lamps light up one at a time, so there is only ever one place to go.
    ref.current.visible = kind === 'hoop' ? q.at <= index : now && q.guided;
    if (ball.current)
      ball.current.scale.setScalar(0.22 + (prefersLessMotion() ? 0 : Math.sin(sea.uTime.value * 1.6) * 0.03));
  });
  if (kind === 'none' || kind === 'electric' || kind === 'smell') return null;
  return (
    <group ref={ref} position={[at.x, at.y, at.z]} rotation={[0, rad(step.turn), 0]}>
      {kind === 'hoop' ? (
        <Prop name="hoop" scale={2.6} plain />
      ) : (
        <>
          <mesh ref={ball} material={material}>
            <sphereGeometry args={[1, 24, 16]} />
          </mesh>
          <pointLight color={GLOW[kind]} intensity={6} distance={9} decay={1.6} />
        </>
      )}
    </group>
  );
}

/** A bright line to follow by sight or by hand. */
function Rope({ dive }: { dive: Dive }) {
  const { geometry, material } = useMemo(() => {
    const c = dive.quest!.course;
    const land = dive.site.terrain;
    const first = dive.exit ?? (c.start ? toScene(land, c.start) : dive.body.pos);
    const pts = [new THREE.Vector3(first.x, first.y + (dive.exit ? 0.6 : 0), first.z)];
    for (const s of c.steps) {
      if (s.at) {
        const p = toScene(land, s.at);
        pts.push(new THREE.Vector3(p.x, p.y - 0.5, p.z));
      }
      if (s.to) {
        const p = toScene(land, s.to);
        pts.push(new THREE.Vector3(p.x, p.y - 0.5, p.z));
      }
    }
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.25);
    const m = new THREE.MeshStandardMaterial({
      color: '#ffe14a',
      emissive: '#ffd21a',
      emissiveIntensity: 0.35,
      roughness: 0.7,
    });
    return { geometry: new THREE.TubeGeometry(curve, pts.length * 40, 0.035, 8), material: wet(m) };
  }, [dive]);
  return <mesh geometry={geometry} material={material} />;
}

/** Corals that spawn: the model, metres east and south of the middle, and size. */
const GARDEN = [
  ['coral-staghorn', -2.4, -2, 2.1],
  ['coral-brain', 2.6, -1.4, 1.7],
  ['flora-table', -3.6, 1.6, 2.4],
  ['coral-staghorn', 3.4, 2.2, 1.8],
  ['coral-pavona', 0.4, -4.2, 2],
  ['flora-staghorn', -5.4, -3.4, 1.9],
  ['coral-brain', 5.6, -3.6, 2],
  ['flora-table', 1.4, 4.4, 2.2],
] as const;
const EGGS = 900;
/** How long a bundle takes to drift out of sight, in seconds. */
const RISE = 34;
/** Pink bundles of eggs and sperm that swell at the mouths of the polyps, let go and drift up. */
function Spawning({ dive, place, bias }: { dive: Dive; place: Place; bias: number }) {
  const land = dive.site.terrain;
  const ref = useRef<THREE.InstancedMesh>(null);
  const time = useRef(0);
  const m4 = useMemo(() => new THREE.Matrix4(), []);
  const heads = useMemo(
    () =>
      GARDEN.map(([name, x, z, s]) => ({
        name,
        s,
        at: toScene(land, [place[0] + x, s * 0.2, place[2] + z]),
      })),
    [land, place],
  );
  const eggs = useMemo(() => {
    const r = rng(43);
    return Array.from({ length: Math.round(EGGS / Math.max(1, bias)) }, (_, i) => {
      const h = heads[i % heads.length];
      const a = r() * Math.PI * 2;
      const d = Math.sqrt(r()) * h.s * 0.42;
      return {
        x: h.at.x + Math.cos(a) * d,
        y: h.at.y + h.s * 0.25,
        z: h.at.z + Math.sin(a) * d,
        // The first ones let go straight away, and the rest follow over half a minute.
        wait: r() ** 1.3 * RISE,
        up: 0.15 + r() * 0.13,
        size: 0.016 + r() * 0.012,
        turn: r() * 7,
      };
    });
  }, [heads, bias]);
  const material = useMemo(
    () =>
      wet(new THREE.MeshStandardMaterial({ color: '#ff9db4', emissive: '#ff8aa6', emissiveIntensity: 0.55 })),
    [],
  );
  useFrame((_, dt) => {
    const mesh = ref.current;
    if (!mesh) return;
    mesh.visible = dive.quest!.spawning;
    if (!mesh.visible) return;
    time.current += Math.min(dt, 0.1);
    eggs.forEach((e, i) => {
      const t = time.current - e.wait;
      const age = t > 0 ? t % RISE : 0;
      const wander = Math.min(1, age / 3) * 0.25;
      const y = Math.min(-0.05, e.y + age * e.up);
      const size = t < -2 ? 0 : e.size * Math.min(1, Math.max(0, t < 0 ? (t + 2) / 2 : 1));
      m4.makeScale(size, size, size).setPosition(
        e.x + Math.sin(age * 0.3 + e.turn) * wander,
        y,
        e.z + Math.cos(age * 0.25 + e.turn) * wander,
      );
      mesh.setMatrixAt(i, m4);
    });
    mesh.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      {heads.map((h, i) => (
        <Prop
          key={i}
          name={h.name}
          position={[h.at.x, h.at.y, h.at.z]}
          rotation={[0, i * 1.4, 0]}
          scale={h.s}
        />
      ))}
      <instancedMesh ref={ref} args={[undefined, material, eggs.length]} frustumCulled={false}>
        <sphereGeometry args={[1, 10, 8]} />
      </instancedMesh>
    </>
  );
}

const DOTS = 90;
/**
 * What a shark can sense, drawn as an interpretation: smell as a drifting trail of round dots, and
 * electric fields as rings. The two differ in shape and movement as well as colour.
 */
function Fields({ dive }: { dive: Dive }) {
  const smell = useRef<THREE.InstancedMesh>(null);
  const rings = useRef<THREE.Group>(null);
  const m4 = useMemo(() => new THREE.Matrix4(), []);
  const dot = useMemo(
    () =>
      new THREE.MeshBasicMaterial({ color: '#ffb347', transparent: true, opacity: 0.75, depthWrite: false }),
    [],
  );
  const field = useMemo(
    () =>
      new THREE.MeshBasicMaterial({ color: '#8fd8ff', transparent: true, opacity: 0.7, depthWrite: false }),
    [],
  );
  useFrame(({ camera }) => {
    const q = dive.quest!;
    const on = sea.uSense.value === 1;
    const s = q.step;
    const place = q.place;
    const time = sea.uTime.value;
    if (smell.current) {
      smell.current.visible = on && s?.mark === 'smell' && !!place;
      if (smell.current.visible && place) {
        const b = dive.body.pos;
        // The trail runs with the current, from its source to where the Player started, and winds as it goes.
        const from = q.course.start ? toScene(dive.site.terrain, q.course.start) : b;
        for (let i = 0; i < DOTS; i++) {
          const k = (i / DOTS + time * 0.012) % 1;
          const wide = 0.25 + k * 1.6;
          const x = place.x + (from.x - place.x) * k + Math.sin(k * 14 + i) * wide;
          const z = place.z + (from.z - place.z) * k + Math.cos(k * 11 + i * 1.7) * wide;
          const y = place.y + (from.y - place.y) * k + Math.sin(k * 9 + i * 2.3) * wide * 0.5;
          const size = 0.05 + (1 - k) * 0.09;
          m4.makeScale(size, size, size).setPosition(x, y, z);
          smell.current.setMatrixAt(i, m4);
        }
        smell.current.instanceMatrix.needsUpdate = true;
      }
    }
    if (rings.current) {
      rings.current.visible = on && s?.mark === 'electric' && !!place;
      if (rings.current.visible && place) {
        rings.current.position.set(place.x, place.y, place.z);
        rings.current.lookAt(camera.position);
        rings.current.children.forEach((r, i) => {
          const k = ((i + time * (prefersLessMotion() ? 0.06 : 0.22)) % 4) / 4;
          r.scale.setScalar(0.3 + k * 1.5);
        });
      }
    }
  });
  return (
    <>
      <instancedMesh ref={smell} args={[undefined, dot, DOTS]} frustumCulled={false}>
        <sphereGeometry args={[1, 10, 8]} />
      </instancedMesh>
      <group ref={rings}>
        {[0, 1, 2, 3].map((i) => (
          <mesh key={i} material={field}>
            <torusGeometry args={[1, 0.025, 8, 64]} />
          </mesh>
        ))}
      </group>
    </>
  );
}

/** The animal that the Player is swimming as, seen from behind. */
function Me({ dive, bias }: { dive: Dive; bias: number }) {
  const agents = useMemo<Agent[]>(() => {
    const c = dive.animal!;
    return [
      {
        id: -1,
        creature: c.id,
        pos: { ...dive.body.pos },
        vel: { x: 0, y: 0, z: 0 },
        yaw: 0,
        pitch: 0,
        size: c.size.metres,
        scale: 1,
        doing: 'swim',
        timer: 0,
        air: 0,
        home: { x: 0, y: 0, z: 0 },
        target: { x: 0, y: 0, z: 0 },
        leader: null,
        pose: 0,
        spec: { ...c.behaviour, style: 'roam' },
        flock: 0,
        offset: { x: 0, y: 0, z: 0 },
      },
    ];
  }, [dive]);
  useFrame(() => {
    const a = agents[0];
    const b = dive.body;
    a.pos = b.pos;
    a.vel = b.vel;
    a.yaw = b.yaw;
    const flat = Math.hypot(b.vel.x, b.vel.z);
    const want = Math.hypot(flat, b.vel.y) > 0.3 ? Math.atan2(b.vel.y, flat + 0.2) : b.pitch * 0.6;
    a.pitch += (Math.max(-1.1, Math.min(1.1, want)) - a.pitch) * 0.08;
  }, -0.5);
  return <Species id={dive.animal!.id} agents={agents} bias={bias * 0.4} />;
}

/** A calm green light that shows the way out to someone who seems lost, and to everyone in a cave or under ice. */
export function WayOut({ dive }: { dive: Dive }) {
  const ref = useRef<THREE.Group>(null);
  const m = useMemo(() => new THREE.MeshBasicMaterial({ color: '#7dffa8' }), []);
  useFrame(() => {
    if (!ref.current) return;
    // In a flooded cave, and under ice, the way out always shows.
    ref.current.visible =
      dive.lost > 0 || !!dive.exit || dive.iceAbove() || dive.site.props.includes('ceiling');
    if (!ref.current.visible) return;
    const p = dive.wayOut();
    const b = dive.active.pos;
    const d = Math.hypot(p.x - b.x, p.y - b.y, p.z - b.z);
    // It stays a few metres ahead, so it can be seen even in dark or cloudy water.
    const k = Math.min(1, 5 / Math.max(0.1, d));
    ref.current.position.set(b.x + (p.x - b.x) * k, b.y + (p.y - b.y) * k, b.z + (p.z - b.z) * k);
  });
  return (
    <group ref={ref}>
      <mesh material={m}>
        <sphereGeometry args={[0.13, 20, 14]} />
      </mesh>
      <pointLight color="#7dffa8" intensity={5} distance={8} />
    </group>
  );
}
