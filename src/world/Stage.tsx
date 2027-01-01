import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import * as THREE from 'three';
import { CREATURES, site as siteOf, t, type Site } from '../content';
import { prefersLessMotion, useGame } from '../game/store';
import type { Agent } from '../sim/creatures';
import { brightnessAt } from '../sim/depth';
import { v3 } from '../sim/math';
import { seabed, type TerrainSpec } from '../sim/terrain';
import { Species } from './Creatures';
import { Backdrop, Beams, Flora, Ground, Specks, Surface, skyColours } from './Place';
import { Adapt } from './Adapt';
import { SCENE_LEVELS, guess, type Level3d } from './quality';
import { SceneRate } from './SceneRate';
import { sea } from './wet';
import { Zoom } from './zoom';

type V3 = [number, number, number];
/** The time in a scene. `s` is seconds, and `k` runs from 0 to 1 over the whole scene. */
export interface Clock {
  s: number;
  k: number;
  playing: boolean;
  /** 1 is normal. Slow motion is less. */
  rate: number;
  length: number;
  loop?: boolean;
}
export const newClock = (length: number, o: Partial<Clock> = {}): Clock => ({
  s: 0,
  k: 0,
  playing: true,
  rate: 1,
  length,
  ...o,
});
const Time = createContext<{ current: Clock }>({ current: newClock(1) });
export const useClock = () => useContext(Time);
/** How much detail the animals of the scene have. */
const Detail = createContext<Level3d>('high');
/** Runs something every frame with the scene's own time, which can be paused, slowed and moved. */
export function useScene(f: (c: Clock, dt: number, camera: THREE.Camera) => void) {
  const clock = useClock();
  useFrame(({ camera }, dt) => f(clock.current, Math.min(dt, 0.1), camera));
}

export interface Water {
  /** Depth in metres, for light and colour. */
  depth: number;
  colour?: string;
  visibility?: number;
  night?: boolean;
  /** 0 to 1: exactly this much light, for scenes in which the day passes. */
  light?: number;
  /** 0 to 1: extra light, used at night in Calm Mode. */
  glow?: number;
}
export interface View {
  at: V3;
  look: V3;
  /** Moves exactly with an animal, without easing. */
  stick?: boolean;
}
export interface StageProps {
  label: string;
  clock: React.RefObject<Clock>;
  /** A Dive Site to stand in, or plain sand. */
  site?: string;
  land?: Partial<TerrainSpec>;
  flora?: string[];
  few?: number;
  /** A scene whose light changes gives a function of its time. */
  water: Water | ((c: Clock) => Water);
  view: (c: Clock) => View;
  surface?: boolean;
  snow?: boolean;
  /** How far the picture can be turned by hand, in radians. */
  turn?: number;
  children?: ReactNode;
  className?: string;
  onPoint?: (x: number, y: number) => void;
}

/** A small living scene for an Encounter, made from the same water, ground and animals as a Dive. */
export function Stage(p: StageProps) {
  const quality = useGame((s) => s.settings.quality);
  const [auto, setAuto] = useState<Level3d>(guess);
  const level = quality === 'auto' ? auto : quality;
  const q = SCENE_LEVELS[level];
  // Read once, because only a tester ever adds it to the address.
  const [testing] = useState(() => location.hash === '#perf');
  const rate = useRef<HTMLOutputElement>(null);
  const s = siteOf(p.site ?? 'reef');
  const land = p.land;
  const still = typeof p.water === 'function' ? p.water(newClock(1)) : p.water;
  const place = useMemo<Site>(
    () => ({
      ...s,
      terrain: { ...s.terrain, half: 60, ...land },
      flora: s.flora.filter((f) => !p.flora || p.flora.includes(f.kind)),
      water: { ...s.water, colour: still.colour ?? s.water.colour },
    }),
    // One scene keeps one place.
    // oxlint-disable-next-line react/exhaustive-deps
    [s.id],
  );
  const aim = useRef({ x: 0, y: 0 });
  const drag = useRef<{ x: number; y: number; moved: boolean } | null>(null);
  const most = p.turn ?? 0.7;
  const push = (x: number, y: number) => {
    aim.current.x = Math.max(-most, Math.min(most, aim.current.x + x));
    aim.current.y = Math.max(-0.45, Math.min(0.45, aim.current.y + y));
  };
  const zoom = useRef(1);
  const beam = useMemo(() => ({ value: 0 }), []);
  return (
    <div
      className={`model stage ${p.className ?? ''}`}
      role="img"
      tabIndex={0}
      aria-label={p.label}
      data-level={level}
      onKeyDown={(e) => {
        const d = { ArrowLeft: [0.12, 0], ArrowRight: [-0.12, 0], ArrowUp: [0, 0.08], ArrowDown: [0, -0.08] }[
          e.key
        ];
        if (!d) return;
        e.preventDefault();
        push(d[0], d[1]);
      }}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        drag.current = { x: e.clientX, y: e.clientY, moved: false };
      }}
      onPointerMove={(e) => {
        const d = drag.current;
        if (!d) return;
        if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > 4) d.moved = true;
        push((e.clientX - d.x) * 0.004, (e.clientY - d.y) * 0.003);
        d.x = e.clientX;
        d.y = e.clientY;
      }}
      onPointerUp={(e) => {
        const r = e.currentTarget.getBoundingClientRect();
        if (drag.current && !drag.current.moved)
          p.onPoint?.(
            // Games count from the whole picture, however far it is zoomed in.
            0.5 + ((e.clientX - r.left) / r.width - 0.5) / zoom.current,
            0.5 + ((e.clientY - r.top) / r.height - 0.5) / zoom.current,
          );
        drag.current = null;
      }}
    >
      <Canvas
        dpr={Math.min(q.dpr, devicePixelRatio)}
        camera={{ near: 0.02, far: 400, fov: 50 }}
        gl={{ antialias: level !== 'low', powerPreference: 'high-performance' }}
        onCreated={({ gl }) => {
          gl.toneMappingExposure = 1.25;
        }}
        aria-hidden
      >
        <Zoom level={zoom} />
        {quality === 'auto' && <Adapt level={auto} set={setAuto} />}
        {testing && <SceneRate key={level} level={level} out={rate} />}
        <Time.Provider value={p.clock}>
          <Detail.Provider value={level}>
            <Rig {...p} aim={aim} beam={beam} place={place} />
            <Backdrop />
            <Ground site={place} detail={q.ground} />
            {p.flora?.length !== 0 && (
              <Flora site={place} detail={q.ground} density={(p.few ?? 0.4) * q.plants} bias={q.bias} />
            )}
            {p.surface && <Surface site={place} night={!!still.night} wind={0.25} />}
            {p.surface && !still.night && <Beams strength={beam} count={q.beams} />}
            <Specks count={q.specks} snow={!!p.snow} />
            {p.children}
          </Detail.Provider>
        </Time.Provider>
      </Canvas>
      {testing && <output ref={rate} className="scene-rate" aria-hidden />}
    </div>
  );
}

function Rig({
  clock,
  water: given,
  view,
  aim,
  beam,
  place,
}: StageProps & { aim: React.RefObject<{ x: number; y: number }>; beam: { value: number }; place: Site }) {
  const { scene, camera, gl } = useThree();
  const sun = useRef<THREE.DirectionalLight>(null);
  const sky = useRef<THREE.HemisphereLight>(null);
  const calm = useGame((s) => s.settings.calm);
  const base = useMemo(() => new THREE.Color(place.water.colour), [place]);
  const at = useMemo(() => new THREE.Vector3(), []);
  const look = useMemo(() => new THREE.Vector3(), []);
  const first = useRef(true);
  useFrame((_, raw) => {
    const dt = Math.min(raw, 0.1);
    const c = clock.current;
    if (c.playing) c.s += dt * c.rate;
    if (c.s > c.length) c.s = c.loop ? c.s % c.length : c.length;
    c.k = c.s / c.length;
    const still = prefersLessMotion();
    sea.uTime.value += dt * (still ? 0.35 : 1);
    sea.uSense.value = 0;
    const v = view(c);
    // In a headset the viewer's own head moves the camera, and nothing else may.
    const worn = gl.xr.isPresenting;
    // The camera eases from place to place. With reduced motion it moves much more slowly, and never swings.
    const ease = first.current || v.stick ? 1 : 1 - Math.exp(-dt * (still ? 1 : 3));
    at.set(...v.at);
    look.set(...v.look);
    if (!worn) camera.position.lerp(at, ease);
    first.current = false;
    const d = look.sub(camera.position);
    const yaw = Math.atan2(-d.x, -d.z) + aim.current.x;
    const pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)) + aim.current.y;
    if (!worn) camera.rotation.set(pitch, yaw, 0, 'YXZ');
    const water = typeof given === 'function' ? given(c) : given;
    const under = worn ? v.at[1] < 0 : camera.position.y < 0;
    const light = water.light ?? Math.max(brightnessAt(water.depth, !!water.night, calm), water.glow ?? 0);
    const haze = 2.6 / (water.visibility ?? place.water.visibility);
    sea.uUnder.value = under ? 1 : 0;
    sea.uHaze.value = haze;
    sea.uAbsorb.value.set(haze + 0.045, haze + 0.008, haze);
    const seen = water.depth > 30 ? Math.max(light, 0.05) : light;
    sea.uWater.value.copy(base).multiplyScalar(Math.max(calm ? 0.2 : 0.02, seen));
    const day = water.depth < 28 && !water.night && light > 0.35;
    sea.uCaustic.value = day ? 0.95 * Math.exp(-water.depth * 0.06) : 0;
    beam.value = day ? Math.exp(-water.depth * 0.035) : 0;
    if (sun.current) {
      sun.current.intensity = 0.4 + 3 * light;
      sun.current.position.set(camera.position.x + 8, camera.position.y + 30, camera.position.z + 6);
      sun.current.target.position.copy(camera.position);
      sun.current.target.updateMatrixWorld();
    }
    if (sky.current) {
      sky.current.intensity = 0.5 + 2.2 * light;
      sky.current.color.copy(base).lerp(new THREE.Color('#ffffff'), 0.6);
    }
    scene.background = under ? sea.uWater.value : new THREE.Color(skyColours(place, !!water.night, 0)[1]);
  }, -1);
  return (
    <>
      <directionalLight ref={sun} />
      <hemisphereLight ref={sky} groundColor="#4d5a55" />
    </>
  );
}

export interface Pose {
  x: number;
  y: number;
  z: number;
  /** Left out, an animal faces the way it moves. */
  yaw?: number;
  pitch?: number;
  size?: number;
  pose?: number;
  /** The moment in its swimming movement, in radians. Left out, it follows its speed. */
  beat?: number;
  hide?: boolean;
  doing?: Agent['doing'];
}
/** A group of animals of one kind. `move` says where each one is at any moment, so a scene can run backwards too. */
export function Cast({
  id,
  count = 1,
  size,
  move,
  bias = 0.6,
  lit,
  bottom,
}: {
  id: string;
  count?: number;
  size?: number;
  move: (i: number, c: Clock) => Pose;
  bias?: number;
  lit?: boolean;
  /** Stands on the ground, whose height is then given as `y`. */
  bottom?: boolean;
}) {
  const level = useContext(Detail);
  const metres = size ?? CREATURES.find((c) => c.id === id)?.size.metres ?? 1;
  const agents = useMemo<Agent[]>(
    () =>
      Array.from({ length: count }, (_, i) => ({
        id: i,
        creature: id,
        pos: v3(0, -900, 0),
        vel: v3(),
        yaw: 0,
        pitch: 0,
        size: metres,
        scale: 1,
        doing: 'swim',
        timer: 0,
        air: 0,
        home: v3(),
        target: v3(),
        leader: null,
        pose: 0,
        spec: { style: bottom ? 'bottom' : 'roam', count: 1, depth: [0, 1], speed: 1, shy: 0 },
        flock: 0,
        offset: v3(),
      })),
    [count, id, metres, bottom],
  );
  useScene((c, dt) => {
    for (const a of agents) {
      const p = move(a.id, c);
      const last = { ...a.pos };
      a.pos = v3(p.x, p.hide ? -900 : p.y, p.z);
      a.scale = (p.size ?? metres) / metres;
      a.pose = p.pose ?? 0;
      a.beat = p.beat;
      a.doing = p.doing ?? 'swim';
      const dx = a.pos.x - last.x;
      const dy = a.pos.y - last.y;
      const dz = a.pos.z - last.z;
      const flat = Math.hypot(dx, dz);
      const jump = Math.hypot(dx, dy, dz) > 4;
      const k = 1 - Math.exp(-6 * dt);
      if (p.yaw !== undefined) a.yaw = p.yaw;
      else if (!jump && flat > 0.0004) {
        const y = Math.atan2(-dx, -dz);
        a.yaw += Math.atan2(Math.sin(y - a.yaw), Math.cos(y - a.yaw)) * k;
      }
      const want = p.pitch ?? (jump || flat + Math.abs(dy) < 0.0004 ? 0 : Math.atan2(dy, flat + 0.001));
      a.pitch += (want - a.pitch) * (p.pitch === undefined ? k : 1);
      const v = jump ? 0 : Math.min(3, Math.hypot(dx, dy, dz) / Math.max(dt, 0.001));
      a.vel = v3(v, 0, 0);
    }
  });
  return <Species id={id} agents={agents} bias={bias * SCENE_LEVELS[level].bias} lit={lit} />;
}

/** Soft round dots, for eggs, bubbles and snow. */
export function Dots({
  count,
  colour,
  move,
  opacity = 0.9,
}: {
  count: number;
  colour: string;
  opacity?: number;
  move: (i: number, c: Clock) => { x: number; y: number; z: number; size: number };
}) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const m = useMemo(() => new THREE.Matrix4(), []);
  useScene((c) => {
    if (!ref.current) return;
    for (let i = 0; i < count; i++) {
      const p = move(i, c);
      m.makeScale(p.size, p.size, p.size).setPosition(p.x, p.y, p.z);
      ref.current.setMatrixAt(i, m);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]} frustumCulled={false}>
      <sphereGeometry args={[1, 12, 9]} />
      <meshStandardMaterial
        color={colour}
        emissive={colour}
        emissiveIntensity={0.45}
        transparent
        opacity={opacity}
        depthWrite={opacity > 0.95}
      />
    </instancedMesh>
  );
}
export const floorAt = (place: { site?: string; land?: Partial<TerrainSpec> }, x: number, z: number) =>
  seabed({ ...siteOf(place.site ?? 'reef').terrain, half: 60, ...place.land }, x, z);

/** Flat sand at a chosen depth. */
export const SAND: Partial<TerrainSpec> = { kind: 'abyss', shallow: 11.4, deep: 12, half: 60, seed: 5 };

/** Steps through the parts of a scene, for buttons and captions that change with it. */
export function useTick(clock: React.RefObject<Clock>, every = 0.2) {
  const [k, set] = useState(0);
  useEffect(() => {
    const id = setInterval(() => set(clock.current.k), every * 1000);
    return () => clearInterval(id);
  }, [clock, every]);
  return k;
}
export const stageLabel = (name: string) => t('sceneOf', { name });
