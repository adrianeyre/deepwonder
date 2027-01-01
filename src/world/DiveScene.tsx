import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState, type RefObject } from 'react';
import { burrows } from '../game/partners';
import * as THREE from 'three';
import type { Dive } from '../game/dive';
import { session, tick } from '../game/session';
import { prefersLessMotion, useGame, useProfile } from '../game/store';
import { LITTER_GOAL, lightLevel } from '../game/progress';
import { seabed } from '../sim/terrain';
import { brightnessAt, sunlightAt } from '../sim/depth';
import { QuestScene, WayOut } from './QuestScene';
import {
  Backdrop,
  Beams,
  Flora,
  GreatShoal,
  Ground,
  Prop,
  Props,
  Specks,
  Surface,
  floeModel,
  floraModels,
  settled,
  skyColours,
  stoneOf,
} from './Place';
import { Creatures } from './Creatures';
import { CAPTAIN } from '../content';
import { thingsAt } from '../content/life';
import { Effects, ScanRing } from './Effects';
import { Partners, partnersAt } from './Partners';
import { has } from '../content';
import { AvatarLook } from '../game/avatar';
import { paintOf } from './paint';
import { look } from './looks';
import { loadModel, releaseModels, type Part } from './models';
import { Adapt } from './Adapt';
import { LEVELS, guess, type Level3d } from './quality';
import { sea, wet } from './wet';
import { RIDING, SPECS, between, place, tooClose, type Spec } from './views';
import { Cabin } from './Cabin';
import { OWN_BODY, OwnBody, You, lengthOf, type Seen } from './You';
import { WEATHER } from '../sim/weather';
import { easeZoom, listenZoom } from './zoom';

const UP = new THREE.Vector3(0, 1, 0);

const BLUE = new THREE.Color('#0a5f96');
/** Runs the Dive, then places the camera and sets the light for the current depth. */
function Rig({ dive, calm, beam, seen }: { dive: Dive; calm: boolean; beam: { value: number }; seen: Seen }) {
  const { camera, scene, gl } = useThree();
  const sun = useRef<THREE.DirectionalLight>(null);
  const sky = useRef<THREE.HemisphereLight>(null);
  const lamp = useRef<THREE.SpotLight>(null);
  const aim = useRef<THREE.Object3D>(null);
  const view = useRef<{ now: Spec; from: Spec; to: Spec; k: number; far: number } | null>(null);
  const p = useProfile();
  const power = p ? lightLevel(p) : 0;
  const base = useMemo(() => new THREE.Color(dive.site.water.colour), [dive]);
  const night = dive.plan.time === 'night';
  const weather = WEATHER[dive.plan.weather];

  useEffect(() => {
    if (lamp.current && aim.current) lamp.current.target = aim.current;
  }, []);
  useEffect(() => {
    session.capture = () => {
      // The diver's own hands stay out of their photos.
      const own = scene.getObjectByName(OWN_BODY);
      if (own) own.visible = false;
      gl.render(scene, camera);
      if (own) own.visible = true;
      const from = gl.domElement;
      const c = document.createElement('canvas');
      c.width = 1120;
      c.height = 700;
      const g = c.getContext('2d');
      if (!g || !from.width) return null;
      const k = Math.max(c.width / from.width, c.height / from.height);
      g.drawImage(
        from,
        (c.width - from.width * k) / 2,
        (c.height - from.height * k) / 2,
        from.width * k,
        from.height * k,
      );
      return c.toDataURL('image/jpeg', 0.86);
    };
    session.stream = () => (gl.domElement.captureStream ? gl.domElement.captureStream(30) : null);
    return () => {
      session.stream = null;
      session.capture = null;
    };
  }, [gl, scene, camera]);

  useFrame((_, raw) => {
    const dt = Math.min(raw, 0.12);
    tick(dt);
    const b = dive.active;
    const still = prefersLessMotion();
    const sway = still ? 0 : 1;
    // The horizon always stays level: the camera has yaw and pitch, and never roll.
    const bob = dive.isSub() ? 0 : Math.sin(dive.seconds * 0.9) * 0.035 * sway;
    camera.position.set(b.pos.x, b.pos.y + bob, b.pos.z);
    camera.rotation.set(b.pitch, b.yaw, 0, 'YXZ');
    const animal = dive.animal;
    if (animal) {
      // Seen from behind and a little above. The camera never goes through the seabed or the surface.
      const back = 1.6 + animal.size.metres * 1.35;
      const f = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
      camera.position.addScaledVector(f, -back);
      camera.position.y = Math.max(
        seabed(dive.site.terrain, camera.position.x, camera.position.z) + 0.5,
        Math.min(-0.25, camera.position.y + animal.size.metres * 0.35),
      );
    }
    seen.body = false;
    session.aim = { x: 0.5, y: 0.5 };
    if (!animal) {
      const length = lengthOf(dive);
      // The robot has only the one camera.
      const chosen = dive.robot ? 'first' : useGame.getState().settings.view;
      const goal = chosen === 'behind' && dive.scooter ? RIDING : SPECS[chosen];
      const v = (view.current ??= { now: goal, from: goal, to: goal, k: 1, far: 99 });
      if (v.to !== goal) {
        v.from = v.now;
        v.to = goal;
        v.k = 0;
      }
      // With reduced motion the view changes at once, instead of flying round.
      v.k = still || dive.robot ? 1 : Math.min(1, v.k + dt / 0.7);
      const e = v.k * v.k * (3 - 2 * v.k);
      v.now = v.k >= 1 ? v.to : between(v.from, v.to, e);
      if (v.now.far > 0) {
        const eye = { pos: { ...b.pos, y: b.pos.y + bob }, yaw: b.yaw, pitch: b.pitch };
        let to = place(v.now, eye, length, dive.env);
        // It moves in at once when something is in the way, and out again slowly.
        v.far = Math.min(to.distance, v.far + dt * (still ? 99 : length * 1.6));
        if (v.far < to.distance) to = place(v.now, eye, length, dive.env, v.far);
        // From above there is sometimes no room under the surface, so the camera goes behind.
        if (v.k >= 1 && v.to.lift > 0.8 && tooClose(to.distance, length))
          to = place(SPECS.behind, eye, length, dive.env);
        if (!tooClose(to.distance, length)) {
          seen.body = true;
          camera.position.set(to.at.x, to.at.y, to.at.z);
          camera.rotation.set(to.pitch, to.yaw, 0, 'YXZ');
        }
      } else v.far = 0;
    }
    const cam = camera as THREE.PerspectiveCamera;
    const wide = cam.aspect < 1 ? 78 : dive.isSub() ? 66 : 62;
    easeZoom(cam, session.controls.zoom, raw);
    if (Math.abs(cam.fov - wide) > 0.1) {
      cam.fov = wide;
      cam.updateProjectionMatrix();
    }

    // Aiming, Scans and lights all start from the Player, wherever the camera is.
    const ahead = new THREE.Vector3(0, 0, -1).applyEuler(new THREE.Euler(b.pitch, b.yaw, 0, 'YXZ'));
    if (seen.body) {
      camera.updateMatrixWorld();
      const q = new THREE.Vector3(b.pos.x, b.pos.y, b.pos.z)
        .addScaledVector(ahead, dive.isSub() ? 16 : 7)
        .project(camera);
      const inside = q.z < 1 && Math.abs(q.x) < 0.9 && Math.abs(q.y) < 0.8;
      session.aim = inside ? { x: (q.x + 1) / 2, y: (1 - q.y) / 2 } : null;
    }
    const depth = dive.depth;
    // A sheet of winter ice lets through much less of the daylight.
    const light = brightnessAt(depth, night, calm) * (dive.winter ? 0.62 : 1);
    // Eyes adapt, so the water still looks blue long after most of the light has gone.
    const adapted = depth > 30 ? Math.max(light, Math.min(0.7, light ** 0.42 * 0.8)) : light;
    const rgb = sunlightAt(depth);
    sea.uTime.value += dt * (still ? 0.35 : 1);
    sea.uPing.value = dive.pingAge;
    const under = camera.position.y < 0;
    sea.uUnder.value = under ? 1 : 0;
    const haze = 2.6 / dive.site.water.visibility;
    sea.uHaze.value = haze;
    sea.uAbsorb.value.set(haze + 0.055, haze + 0.008, haze);
    // Even above the deepest sites, the first hundred metres are sunlit and blue.
    const shallows = night ? 0 : 1 - THREE.MathUtils.smoothstep(depth, 60, 260);
    sea.uWater.value
      .copy(base)
      .lerp(BLUE, base.r + base.g + base.b < 0.12 ? shallows : 0)
      .multiplyScalar(Math.max(calm ? 0.2 : 0.004, adapted * weather.light));
    sea.uCaustic.value =
      depth < 28 && !night && !dive.winter ? 0.95 * weather.rays * Math.exp(-depth * 0.06) : 0;
    beam.value = depth < 45 && !night ? weather.rays * Math.exp(-depth * 0.035) : 0;
    if (sun.current && sky.current) {
      const f = calm ? 0.3 : 0;
      sun.current.color.setRGB(Math.max(rgb[0], 0.12), Math.max(rgb[1], 0.4), 1);
      sun.current.intensity = 3.1 * light * weather.light;
      sun.current.position.set(b.pos.x + 12, b.pos.y + 50, b.pos.z - 18);
      sun.current.target.position.set(b.pos.x, b.pos.y, b.pos.z);
      sun.current.target.updateMatrixWorld();
      sky.current.intensity = Math.max(f * 2, 2.7 * light) + 0.02;
      sky.current.color
        .copy(sea.uWater.value)
        .multiplyScalar(1 / Math.max(0.02, light))
        .lerp(new THREE.Color('#ffffff'), under ? 0.45 : 0.8);
    }
    scene.background = under
      ? sea.uWater.value
      : new THREE.Color(skyColours(dive.site, night, weather.wind)[1]);
    if (lamp.current && aim.current) {
      const f = animal ? new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion) : ahead;
      const right = new THREE.Vector3(1, 0, 0).applyAxisAngle(UP, b.yaw);
      const eye = seen.body ? new THREE.Vector3(b.pos.x, b.pos.y, b.pos.z) : camera.position;
      // Outside the body, the light comes from its front end and not from inside it.
      const nose = seen.body ? lengthOf(dive) * 0.5 : 0;
      lamp.current.position
        .copy(eye)
        .addScaledVector(f, nose)
        .addScaledVector(f, 0.05)
        .addScaledVector(right, 0.5)
        .addScaledVector(UP, 0.35);
      aim.current.position.copy(eye).addScaledVector(f, 14 + nose);
      aim.current.updateMatrixWorld();
      // Like an eye or a camera, the view settles when something bright is close.
      let close = 12;
      for (const a of dive.agents) {
        const v = new THREE.Vector3(a.pos.x - b.pos.x, a.pos.y - b.pos.y, a.pos.z - b.pos.z);
        const d = v.length();
        if (d < close && v.dot(f) > d * 0.75) close = d;
      }
      for (let k = 1.5; k < close; k += 1.5)
        if (seabed(dive.site.terrain, b.pos.x + f.x * k, b.pos.z + f.z * k) > b.pos.y + f.y * k) close = k;
      for (const v of dive.env.vents ?? []) {
        const d = Math.hypot(v.pos.x - b.pos.x, v.pos.z - b.pos.z);
        const ahead = (v.pos.x - b.pos.x) * f.x + (v.pos.z - b.pos.z) * f.z;
        if (b.pos.y < v.pos.y + v.height + 3 && ahead > d * 0.75) close = Math.min(close, d - v.radius);
      }
      const most = dive.isSub() ? 240 + power * 110 : 90;
      const want = dive.lights ? Math.min(most, 11 * Math.max(close, dive.isSub() ? 2 : 1) ** 1.7) : 0;
      lamp.current.intensity += (want - lamp.current.intensity) * (1 - Math.exp(-5 * dt));
      sea.uLamp.value = lamp.current.intensity;
      sea.uAim.value.copy(f);
    }
  }, -1);

  return (
    <>
      <directionalLight ref={sun} />
      <hemisphereLight ref={sky} groundColor="#4d5a55" />
      <spotLight
        ref={lamp}
        angle={0.62}
        penumbra={0.75}
        decay={1.7}
        distance={dive.isSub() ? 70 : 32}
        intensity={0}
        color="#fff3dc"
      />
      <object3D ref={aim} />
    </>
  );
}

function Buddy({ dive, suit }: { dive: Dive; suit: string }) {
  const ref = useRef<THREE.Group>(null);
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel('buddy', 0)
      .then((p) => live && setParts(p))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);
  const mats = useMemo(
    () => parts.map((p) => wet(p.material.clone()) as THREE.MeshStandardMaterial),
    [parts],
  );
  useFrame(() => {
    const b = dive.buddy;
    if (!b || !ref.current) return;
    ref.current.position.set(b.pos.x, b.pos.y, b.pos.z);
    ref.current.rotation.set(0, b.yaw, 0, 'YXZ');
    // The Buddy never blocks the view.
    const near =
      Math.hypot(b.pos.x - dive.body.pos.x, b.pos.y - dive.body.pos.y, b.pos.z - dive.body.pos.z) < 1.3;
    ref.current.visible = !near && !dive.robot;
  });
  return (
    <group ref={ref} scale={1.9} userData={{ suit }}>
      {parts.map((p, i) => (
        <mesh key={i} geometry={p.geometry} material={mats[i]} />
      ))}
    </group>
  );
}

const LITTER_SIZE = new Map(CAPTAIN.litter.map((l) => [l.id, l.size]));
function Litter({ dive }: { dive: Dive }) {
  const refs = useRef<(THREE.Group | null)[]>([]);
  useFrame(() =>
    dive.litter.forEach((l, i) => {
      const g = refs.current[i];
      if (!g) return;
      g.visible = !l.taken;
      g.position.y = l.pos.y + Math.sin(dive.seconds * 0.8 + l.spin) * 0.05;
    }),
  );
  return dive.litter.map((l, i) => (
    <group
      key={l.id}
      ref={(g) => void (refs.current[i] = g)}
      position={[l.pos.x, l.pos.y, l.pos.z]}
      rotation={[0, l.spin, 0]}
    >
      <Prop name={`litter-${l.kind}`} scale={LITTER_SIZE.get(l.kind) ?? 0.4} />
    </group>
  ));
}

let shine: THREE.CanvasTexture | null = null;
/** Soft cabin light on the frame, which never changes with the lights outside. */
function matcap() {
  if (shine) return shine;
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d')!;
  const f = g.createRadialGradient(48, 40, 4, 64, 64, 70);
  f.addColorStop(0, '#c9dbe0');
  f.addColorStop(0.35, '#5d717a');
  f.addColorStop(1, '#0d161b');
  g.fillStyle = f;
  g.fillRect(0, 0, 128, 128);
  shine = new THREE.CanvasTexture(c);
  shine.colorSpace = THREE.SRGBColorSpace;
  return shine;
}

/** The expedition vessel has one small, very thick window, as real vessels for the deepest dives do. */
function Cockpit({
  dive,
  paint,
  interior,
  seen,
}: {
  dive: Dive;
  paint: string;
  interior: string;
  seen: Seen;
}) {
  const deep = dive.way === 'expedition';
  const ref = useRef<THREE.Group>(null);
  const { camera } = useThree();
  const metal = useMemo(() => new THREE.MeshMatcapMaterial({ color: '#c9ced0', matcap: matcap() }), []);
  const trim = useMemo(() => new THREE.MeshMatcapMaterial({ color: paint, matcap: matcap() }), [paint]);
  const glow = useMemo(() => new THREE.MeshBasicMaterial({ color: '#ffb35c' }), []);
  useFrame(() => {
    if (!ref.current) return;
    ref.current.visible = !dive.robot && !seen.body;
    ref.current.position.copy(camera.position);
    ref.current.quaternion.copy(camera.quaternion);
    const c = camera as THREE.PerspectiveCamera;
    const h = Math.tan((c.getEffectiveFOV() * Math.PI) / 360);
    ref.current.scale.set(Math.max(1, h * c.aspect * 0.92), h * 1.55, 1);
  });
  return (
    <group ref={ref}>
      {!deep && (
        <group position={[0, 0.02, -1]}>
          <Cabin interior={interior} paint={paint} />
        </group>
      )}
      <group position={[0, 0.02, -1]} visible={deep}>
        <mesh material={metal}>
          <torusGeometry args={[1.12, 0.3, 28, 96]} />
        </mesh>
        <mesh material={trim} position={[0, 0, 0.03]}>
          <torusGeometry args={[0.83, 0.03, 12, 96]} />
        </mesh>
        {Array.from({ length: 24 }, (_, i) => (
          <mesh
            key={i}
            material={metal}
            position={[
              Math.cos((i / 24) * Math.PI * 2) * 1.05,
              Math.sin((i / 24) * Math.PI * 2) * 1.05,
              0.085,
            ]}
          >
            <sphereGeometry args={[0.014, 10, 8]} />
          </mesh>
        ))}
        <mesh material={metal} position={[0, -0.98, 0.1]} rotation={[-0.75, 0, 0]}>
          <boxGeometry args={[1.5, 0.34, 0.06]} />
        </mesh>
        {[-0.5, -0.3, 0.3, 0.5].map((x) => (
          <mesh key={x} material={glow} position={[x, -0.89, 0.2]} rotation={[-0.75, 0, 0]}>
            <ringGeometry args={[0.026, 0.032, 28]} />
          </mesh>
        ))}
      </group>
    </group>
  );
}

function Moored({ dive }: { dive: Dive }) {
  const ref = useRef<THREE.Group>(null);
  // A snorkeller stays at the surface, so the Boat waits far enough away to keep its propellers clear of them.
  const z = dive.startZ + (dive.way === 'snorkel' ? 14 : 7);
  const follows = !!dive.quest?.course.drift;
  useFrame((_, dt) => {
    if (!ref.current) return;
    const t = sea.uTime.value;
    // On a drift dive the Boat follows the diver's bubbles, a little behind.
    if (follows)
      ref.current.position.x += (dive.body.pos.x - ref.current.position.x) * (1 - Math.exp(-0.8 * dt));
    ref.current.position.y = 2.55 + Math.sin(t * 0.7) * 0.12;
    ref.current.rotation.z = Math.sin(t * 0.55) * 0.02;
  });
  return (
    <group ref={ref} position={[follows ? dive.body.pos.x : 3, 1.1, z]} rotation={[0, 0.5, 0]}>
      <Prop name="boat" lod={1} scale={15} />
    </group>
  );
}

/** Turns presses on the picture into looking around, or swimming to that place. */
function Pointer({ dive, ground }: { dive: Dive; ground: RefObject<THREE.Group | null> }) {
  const { gl, camera } = useThree();
  useEffect(() => {
    const el = gl.domElement;
    let id: number | null = null;
    let start = { x: 0, y: 0, t: 0 };
    let last = { x: 0, y: 0 };
    let moved = false;
    let pinch = false;
    const ray = new THREE.Raycaster();
    const down = (e: PointerEvent) => {
      if (id !== null) {
        // A second finger pinches to zoom, so the first one stops turning the view.
        moved = pinch = true;
        return;
      }
      pinch = false;
      id = e.pointerId;
      el.setPointerCapture(e.pointerId);
      start = { x: e.clientX, y: e.clientY, t: performance.now() };
      last = { x: e.clientX, y: e.clientY };
      moved = false;
    };
    const move = (e: PointerEvent) => {
      if (e.pointerId !== id) return;
      if (Math.hypot(e.clientX - start.x, e.clientY - start.y) > 9) moved = true;
      if (moved && !pinch) session.controls.turn(e.clientX - last.x, e.clientY - last.y);
      last = { x: e.clientX, y: e.clientY };
    };
    const up = (e: PointerEvent) => {
      if (e.pointerId !== id) return;
      id = null;
      if (moved || performance.now() - start.t > 600 || !useGame.getState().settings.tapToSwim) return;
      const r = el.getBoundingClientRect();
      ray.setFromCamera(
        new THREE.Vector2(
          ((e.clientX - r.left) / r.width) * 2 - 1,
          -((e.clientY - r.top) / r.height) * 2 + 1,
        ),
        camera,
      );
      let best: { d: number; p: THREE.Vector3 } | null = null;
      for (const a of [...dive.agents, ...dive.life]) {
        const p = new THREE.Vector3(a.pos.x, a.pos.y, a.pos.z);
        const size = Math.max(0.5, a.size * a.scale * 0.6);
        const d = p.distanceTo(camera.position);
        if (
          d < 70 &&
          ray.ray.distanceToPoint(p) < size + d * 0.02 &&
          ray.ray.direction.dot(p.clone().sub(camera.position)) > 0 &&
          (!best || d < best.d)
        )
          best = { d, p };
      }
      if (best) {
        const me = new THREE.Vector3(dive.active.pos.x, dive.active.pos.y, dive.active.pos.z);
        // Stops a polite distance away instead of on top of the Creature.
        const back = best.p
          .clone()
          .sub(me)
          .normalize()
          .multiplyScalar(Math.max(0, best.p.distanceTo(me) - 4));
        dive.follow = dive.quest?.step?.kind === 'with';
        dive.goTo(me.clone().add(back));
        return;
      }
      ray.far = 90;
      const hit = ground.current ? ray.intersectObject(ground.current, true)[0] : undefined;
      const point = hit
        ? hit.point.addScaledVector(UP, 1.2)
        : ray.ray.at(dive.isSub() ? 40 : 14, new THREE.Vector3());
      dive.goTo(point);
    };
    const cancel = (e: PointerEvent) => {
      if (e.pointerId === id) id = null;
    };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointermove', move);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', cancel);
    const stop = listenZoom(el, (f) => session.controls.zoomBy(f));
    return () => {
      stop();
      el.removeEventListener('pointerdown', down);
      el.removeEventListener('pointermove', move);
      el.removeEventListener('pointerup', up);
      el.removeEventListener('pointercancel', cancel);
    };
  }, [gl, camera, dive, ground]);
  return null;
}

export const modelsFor = (dive: Dive) => [
  ...new Set(
    [...dive.creatures.keys(), ...(dive.animal ? [dive.animal.id] : [])]
      .map((id) => look(id).model ?? id)
      .concat(dive.quest?.course.props?.map((p) => p.name) ?? [])
      .concat(
        dive.life.map((a) => look(a.creature).model ?? a.creature),
        dive.quest ? [] : thingsAt(dive.site.id).map((l) => l.model ?? l.id),
        dive.litter.map((l) => `litter-${l.kind}`),
      )
      .concat(dive.quest ? [] : partnersAt(dive), floraModels(dive.site), [
        'boat',
        dive.way === 'expedition' ? 'bathyscaphe' : dive.isSub() ? 'submarine' : 'buddy',
        ...(dive.way === 'scuba' && !dive.animal && has('F7') ? ['scooter'] : []),
        ...(dive.env.floes.length ? [floeModel(dive.site)] : []),
        ...(dive.env.shore ? [stoneOf(dive.site)] : []),
        ...(dive.env.falls?.length ? ['sunken-fish'] : []),
        ...(dive.env.vents?.length ? ['vent-chimney'] : []),
      ]),
  ),
];
/** Loads what a Dive needs before it starts, and reports how far it has got. */
export async function preload(dive: Dive, progress: (n: number) => void) {
  const names = modelsFor(dive);
  let done = 0;
  let failed = 0;
  await Promise.all(
    names.map((n) =>
      loadModel(n, 2)
        .catch(() => failed++)
        .finally(() => progress(++done / names.length)),
    ),
  );
  // Every animal has to be there, or a child would hear about one that cannot be seen.
  if (failed) throw new Error('download');
}

/** What a guest wears. */
const STARTER = AvatarLook.parse({});

export function DiveScene({ dive }: { dive: Dive }) {
  const { quality, calm } = useGame((s) => s.settings);
  const [auto, setAuto] = useState<Level3d>(guess);
  const level = quality === 'auto' ? auto : quality;
  const q = LEVELS[level];
  const [lost, setLost] = useState(0);
  const beam = useMemo(() => ({ value: 1 }), []);
  const seen = useMemo<Seen>(() => ({ body: false }), []);
  const ground = useRef<THREE.Group>(null);
  const p = useProfile();
  const avatar = p?.gear.look ?? STARTER;
  const site = dive.site;
  useEffect(() => session.controls.attach(), []);
  useEffect(() => () => releaseModels(new Set(['boat', 'buddy', 'submarine'])), []);
  // The hoops of the hovering course hang over the reef, so tall coral keeps out from between them.
  const clear = useMemo(() => {
    const c = dive.quest?.course;
    if (!c?.breathing) return undefined;
    const stops = [c.start, ...c.steps.map((x) => x.at)].filter((x) => !!x);
    return stops.flatMap((a, i) => {
      const b = stops[i + 1] ?? a;
      return [0, 0.25, 0.5, 0.75].map((k) => ({
        x: a[0] + (b[0] - a[0]) * k,
        y: 0,
        z: a[2] + (b[2] - a[2]) * k,
      }));
    });
  }, [dive]);
  const bare = useMemo(
    () => [
      ...burrows(dive),
      ...settled(dive),
      ...(dive.env.falls ?? []).map((f) => f.pos),
      ...dive.landmarks.flatMap((l) =>
        l.at.map((p) => ({
          x: p.x,
          y: p.y,
          z: p.z,
          room:
            p.size *
            Math.max(
              l.thing.solid!.radius,
              (l.thing.solid!.length ?? 0) / 2,
              (l.thing.solid!.across ?? 0) / 2,
            ),
        })),
      ),
    ],
    [dive],
  );
  const things = useMemo(
    () =>
      dive.quest
        ? []
        : thingsAt(dive.site.id)
            .filter((l) => l.place !== 'holes' && l.place !== 'far' && l.place !== 'ice')
            .map(dive.inScene),
    [dive],
  );
  const recovered = (p?.litter[site.id] ?? 0) >= LITTER_GOAL;
  return (
    <Canvas
      key={lost}
      data-level={level}
      flat={false}
      dpr={Math.min(q.dpr, typeof devicePixelRatio === 'number' ? devicePixelRatio : 1)}
      camera={{ near: 0.08, far: 700, fov: 62 }}
      gl={{ antialias: level !== 'low', powerPreference: 'high-performance' }}
      onCreated={({ gl }) => {
        gl.toneMapping = THREE.ACESFilmicToneMapping;
        gl.toneMappingExposure = 1.25;
        // The Dive itself lives outside the renderer, so a lost graphics context only costs a moment.
        gl.domElement.addEventListener(
          'webglcontextlost',
          (e) => {
            e.preventDefault();
            setTimeout(() => setLost((n) => n + 1), 400);
          },
          { once: true },
        );
      }}
      aria-hidden
    >
      <Rig dive={dive} calm={calm} beam={beam} seen={seen} />
      {quality === 'auto' && <Adapt level={auto} set={setAuto} />}
      <Backdrop />
      <group ref={ground}>
        <Ground site={site} detail={q.detail} />
      </group>
      <Flora
        site={site}
        density={q.density * (recovered ? 1.25 : 1)}
        bias={q.bias}
        clear={clear}
        bare={bare}
        things={things}
        detail={q.detail}
      />
      {site.props.includes('baitball') &&
        dive.creatures.has('sardine') &&
        dive.agents.some((a) => a.creature === 'sardine') && <GreatShoal dive={dive} density={q.density} />}
      <Props dive={dive} density={q.density} />
      <Creatures dive={dive} bias={q.bias} detail={q.detail} />
      <Effects dive={dive} />
      <ScanRing dive={dive} />
      <Surface
        site={site}
        night={dive.plan.time === 'night'}
        wind={WEATHER[dive.plan.weather].wind}
        clear={dive.env.shore ? 0.45 : 0}
      />
      <Beams strength={beam} count={q.beams} />
      <Specks count={q.specks} snow={site.props.includes('marinesnow')} />
      <Moored dive={dive} />
      {dive.buddy && <Buddy dive={dive} suit={p?.gear.look.suit.main ?? 'black'} />}
      <Litter dive={dive} />
      {!dive.animal && <You dive={dive} seen={seen} paint={paintOf(p?.gear.paint)} look={avatar} />}
      {!dive.animal && !dive.isSub() && <OwnBody dive={dive} seen={seen} look={avatar} />}
      {dive.isSub() && (
        <Cockpit
          dive={dive}
          paint={paintOf(p?.gear.paint)}
          interior={p?.gear.interior ?? 'classic'}
          seen={seen}
        />
      )}
      {dive.quest && <QuestScene dive={dive} bias={q.bias} />}
      <Partners dive={dive} bias={q.bias} detail={q.detail} />
      <WayOut dive={dive} />
      <Pointer dive={dive} ground={ground} />
    </Canvas>
  );
}
