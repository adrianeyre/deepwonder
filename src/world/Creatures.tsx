import { useFrame } from '@react-three/fiber';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import type { Dive } from '../game/dive';
import { RADIUS, type Agent } from '../sim/creatures';
import { clamp, ease, lerp, wrapAngle } from '../sim/math';
import { seabed } from '../sim/terrain';
import { drawnBed } from './ground';
import { nextLamp } from './lamps';
import { BACKDROPS, GLOWS, look } from './looks';
import { Cone } from './cone';
import { loadModel, type Part } from './models';
import { Stems } from './Stems';
import { Swarm } from './Swarm';
import { sea, wet } from './wet';
import { lifeOf } from '../content/life';

const q = new THREE.Quaternion();
const e = new THREE.Euler(0, 0, 0, 'YXZ');
const pos = new THREE.Vector3();
const scl = new THREE.Vector3();
const mat = new THREE.Matrix4();
const tint = new THREE.Color();
/** The simulation keeps bottom animals this far above the seabed. */
const RISE = 0.05;
const LODS = [0, 1, 2] as const;
/** Anything smaller than this, in metres, stands on the seabed as it is drawn. */
const SMALL = 0.35;
/** Seconds that a Creature takes to change from one level of detail to another. */
const CHANGE = 0.5;
/** An animal that looks smaller than this, as its size over its distance, would cover about one pixel. It is not drawn. */
const SPECK = 0.002;

interface Batch {
  /** The lowest point of the model, so that it can stand on the seabed. */
  base: number;
  meshes: THREE.InstancedMesh[];
  move: THREE.InstancedBufferAttribute;
  /** For camouflage: the colour that the skin takes on, and how much. */
  skin?: THREE.InstancedBufferAttribute;
  /** It has a skeleton, which has a pose of its own at rest. */
  jointed: boolean;
}

function makeBatch(id: string, parts: Part[], max: number): Batch {
  const l = look(id);
  const move = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4);
  move.setUsage(THREE.DynamicDrawUsage);
  const skin = l.camouflage
    ? new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4).setUsage(THREE.DynamicDrawUsage)
    : undefined;
  const meshes = parts.map(({ geometry, material, joints }) => {
    const g = geometry.clone();
    g.setAttribute('aMove', move);
    if (skin) g.setAttribute('aSkin', skin);
    const own = material.clone();
    if (l.colour) Object.assign(own, { map: null, color: new THREE.Color(l.colour) });
    // A slightly clear animal looks the same when its two sides are not drawn one after the other, at half the cost.
    if (l.clear)
      Object.assign(own, { transparent: true, opacity: 1 - l.clear, forceSinglePass: l.clear <= 0.4 });
    const m = wet(own, {
      motion: l.motion === 'none' ? 'none' : l.motion,
      pose: l.pose,
      joints,
      bend: l.bend,
      camouflage: l.camouflage,
      glow: l.glow,
      tips: l.tips,
      fades: true,
      glassy: (l.clear ?? 0) > 0.4,
    });
    const mesh = new THREE.InstancedMesh(g, m, max);
    mesh.frustumCulled = false;
    mesh.count = 0;
    return mesh;
  });
  let base = 0;
  for (const p of parts) {
    p.geometry.computeBoundingBox();
    base = Math.min(base, p.geometry.boundingBox!.min.y);
  }
  return { meshes, move, skin, base, jointed: parts.some((p) => p.joints) };
}

/** All individuals of one species. Each is drawn at the detail level that suits its distance. */
export function Species({
  lit,
  id,
  agents,
  bias,
  range = Infinity,
  haze = Infinity,
  bed,
}: {
  /** Dark enough for its own light to show. */
  lit?: boolean;
  id: string;
  agents: Agent[];
  bias: number;
  /** Nothing further away than this is drawn, in metres. */
  range?: number;
  /** How far off the water hides everything, in metres. */
  haze?: number;
  /** How far the seabed is drawn above or below its true height. Something tiny could be lost in it. */
  bed?: (x: number, z: number) => number;
}) {
  const group = useRef<THREE.Group>(null);
  const batches = useRef<(Batch | null)[]>([null, null, null]);
  const phases = useRef(new Float32Array(agents.length));
  const levels = useRef(new Uint8Array(agents.length).fill(2));
  /** How far each penguin has stood up, from 0 to 1. */
  const stands = useRef<number[]>([]);
  /** How far each animal with a skeleton has come to rest, from 0 to 1. */
  const rests = useRef<number[]>([]);
  const yaws = useRef<number[]>([]);
  const banks = useRef<number[]>([]);
  /** The level that each one is drawn at, the one it is leaving, and how far the change has come. */
  const shown = useRef<{ lod: number; old: number; part: number }[]>([]);
  const skins = useRef<{ colour: THREE.Color; much: number }[]>([]);
  const [near, setNear] = useState(2);
  const [view] = useState(() => new Cone());

  useEffect(() => {
    // The lightest version arrives first. More detail loads only when a Creature is close enough to need it.
    let live = true;
    for (const lod of LODS) {
      if (lod < near || batches.current[lod]) continue;
      loadModel(look(id).model ?? id, lod)
        .then((parts) => {
          if (!live || !group.current || batches.current[lod]) return;
          const b = makeBatch(id, parts, lod === 0 ? Math.min(agents.length, 24) : agents.length);
          batches.current[lod] = b;
          for (const m of b.meshes) group.current.add(m);
        })
        .catch(() => undefined);
    }
    return () => {
      live = false;
    };
  }, [id, near, agents.length]);

  useEffect(
    () => () => {
      for (const b of batches.current)
        for (const m of b?.meshes ?? []) {
          m.geometry.dispose();
          (m.material as THREE.Material).dispose();
          m.dispose();
        }
      batches.current = [null, null, null];
    },
    [],
  );

  useFrame((state, dt) => {
    const cam = state.camera.position;
    const used = [0, 0, 0];
    const l = look(id);
    let want = near;
    view.look(state.camera, 0, state.gl.xr.isPresenting);
    agents.forEach((a, i) => {
      const size = a.size * a.scale;
      const d = Math.hypot(a.pos.x - cam.x, a.pos.y - cam.y, a.pos.z - cam.z);
      if (d - size > range || size < d * SPECK) return;
      const speed = Math.hypot(a.vel.x, a.vel.y, a.vel.z);
      const rate = (l.beat ?? 1) * (0.35 + Math.min(2.2, speed / Math.max(0.1, a.spec.speed)));
      if (a.beat === undefined) phases.current[i] += Math.min(dt, 0.1) * rate * Math.PI * 2;
      else phases.current[i] = a.beat;
      // Different distances for getting nearer and further away, so that a Creature never flickers between levels.
      const ratio = (d / Math.max(size, 0.12)) * bias;
      const now = levels.current[i];
      const target = ratio < 7 ? 0 : ratio < 26 ? 1 : 2;
      if (target < now || (target > now && ratio > (now === 0 ? 8.5 : 31))) levels.current[i] = target;
      let lod = levels.current[i];
      if (lod < want) want = lod;
      while (
        lod < 2 &&
        (!batches.current[lod] || used[lod] >= batches.current[lod]!.meshes[0].instanceMatrix.count)
      )
        lod++;
      let b = batches.current[lod];
      if (!b) {
        lod = 1;
        b = batches.current[1] ?? batches.current[0];
        if (!b) return;
        lod = batches.current.indexOf(b);
      }
      const show = (shown.current[i] ??= { lod, old: lod, part: 1 });
      if (show.lod !== lod) {
        // Turning back half way carries on from what can be seen.
        show.part = show.old === lod && show.part < 1 ? 1 - show.part : 0;
        show.old = show.lod;
        show.lod = lod;
      }
      show.part = Math.min(1, show.part + Math.min(dt, 0.1) / CHANGE);
      const bird = l.motion === 'penguin';
      const standing = bird && a.doing === 'haulout' ? 1 : 0;
      const stand = (stands.current[i] = ease(stands.current[i] ?? standing, standing, 5, Math.min(dt, 0.1)));
      const upright = stand * 1.45;
      const waddle = stand * Math.sin(phases.current[i] * 0.6) * 0.08;
      const flies = l.motion === 'wings' || l.motion === 'turtle' || a.spec.style === 'fly';
      if (flies) {
        // It leans into a turn, as anything with wings does.
        const step = Math.min(0.1, Math.max(dt, 1e-3));
        const turn = wrapAngle(a.yaw - (yaws.current[i] ?? a.yaw)) / step;
        yaws.current[i] = a.yaw;
        const lean = a.doing === 'rest' || a.doing === 'hide' ? 0 : clamp(turn * 0.55, -0.6, 0.6);
        banks.current[i] = ease(banks.current[i] ?? 0, lean, 2.5, step);
      }
      const level = (a.spec.style === 'bottom' || a.spec.style === 'fixed') && a.doing !== 'jet';
      e.set(level && !a.spec.clings ? 0 : a.pitch + upright, a.yaw, flies ? banks.current[i] : waddle);
      q.setFromEuler(e);
      const skin = l.camouflage ? (skins.current[i] ??= { colour: new THREE.Color(), much: -1 }) : null;
      if (skin) {
        // The colour changes in a moment. It matches fully when it keeps still, and only a little as it crawls.
        const colours = BACKDROPS[a.backdrop ?? 'coral'];
        const goal = tint.set(colours[a.id % colours.length]);
        const step = Math.min(dt, 0.1);
        if (skin.much < 0) {
          skin.colour.copy(goal);
          skin.much = 0;
        }
        skin.colour.lerp(goal, 1 - Math.exp(-3 * step));
        const hidden = a.doing === 'camouflage' || a.doing === 'rest' || a.doing === 'hide';
        skin.much = ease(skin.much, hidden ? 1 : a.doing === 'crawl' ? 0.3 : 0, 3, step);
      }
      const dives = a.doing === 'plunge' && a.spec.style === 'fly';
      const calm =
        a.doing === 'rest' || a.doing === 'haulout' || a.doing === 'hide' || a.doing === 'hold' || dives;
      rests.current[i] = ease(rests.current[i] ?? Number(calm), Number(calm), 3, Math.min(dt, 0.1));
      // Everything about it is kept up to date, so that nothing jumps when the camera turns to it.
      if (!view.sees(a.pos.x, a.pos.y, a.pos.z, size * 1.5 + 0.5)) return;
      const sunk = bed && level && size < SMALL ? bed(a.pos.x, a.pos.z) : 0;
      const draw = (b: Batch, lod: number, fade: number) => {
        const n = used[lod]++;
        if (n >= b.meshes[0].instanceMatrix.count) return;
        // It lies on its belly, never above the ground.
        const prone =
          a.doing === 'toboggan' || a.doing === 'haulout' ? size * Math.min(0.16, -b.base * 0.85) : 0;
        const lift = bird
          ? lerp(prone, size * (l.feet ?? 0.46), stand)
          : prone
            ? prone
            : level
              ? -b.base * size * 0.96 - RISE
              : a.settled && !a.spec.clings
                ? // A seal that rests on the seabed lies right on it.
                  -a.settled * Math.max(0, RADIUS(a) + b.base * size)
                : a.buried
                  ? // The simulation holds it just clear of the seabed. Under the sand, only its back shows.
                    -a.buried * Math.max(0.08, size * 0.22) * 0.9
                  : 0;
        pos.set(a.pos.x, a.pos.y + lift + sunk, a.pos.z);
        scl.setScalar(size);
        mat.compose(pos, q, scl);
        for (const m of b.meshes) m.setMatrixAt(n, mat);
        const still =
          a.doing === 'rest' ||
          a.doing === 'haulout' ||
          a.doing === 'camouflage' ||
          a.doing === 'toboggan' ||
          dives ||
          // A wading bird stands still to feed.
          (!!a.spec.wades && a.doing === 'feed');
        b.move.setXYZW(
          n,
          phases.current[i],
          still
            ? 0.12
            : Math.min(1.25, 0.55 + speed * 0.35) *
                // A ray glides between its wing beats.
                (l.motion === 'wings'
                  ? 0.65 + 0.35 * Math.sin(phases.current[i] * 0.21)
                  : a.spec.style === 'fly' && a.doing === 'glide'
                    ? // It soars on stiff wings.
                      0.05
                    : a.spec.style === 'fly'
                      ? // A seabird beats its wings in bursts, and more when it climbs. In between it glides.
                        clamp(0.45 + 0.6 * Math.sin(phases.current[i] * 0.06 + a.id) + a.vel.y * 0.5, 0.08, 1)
                      : 1),
          b.jointed ? (rests.current[i] ?? 0) : l.bend?.standing ? stand : a.pose,
          fade,
        );
        if (skin && b.skin) b.skin.setXYZW(n, skin.colour.r, skin.colour.g, skin.colour.b, skin.much);
      };
      draw(b, lod, show.part);
      const old = show.part < 1 && show.old !== lod ? batches.current[show.old] : null;
      // Until there is room for both, the change is simply made at once.
      if (old) draw(old, show.old, show.part - 1 || -1e-4);
    });
    batches.current.forEach((b, lod) => {
      if (!b) return;
      for (const m of b.meshes) {
        m.count = Math.min(used[lod], m.instanceMatrix.count);
        m.visible = m.count > 0;
        m.instanceMatrix.needsUpdate = true;
      }
      b.move.needsUpdate = true;
      if (b.skin) b.skin.needsUpdate = true;
    });
    if (want < near) setNear(want);
  });

  const glow = GLOWS[id];
  const lamps = useRef(Array.from({ length: LAMPS }, (_, i) => i));
  return (
    <group ref={group}>
      {glow && lit && look(id).lights && <Halos id={id} agents={agents} phases={phases} colour={glow} />}
      {look(id).crowd && <Swarm id={id} agents={agents} each={look(id).crowd!} range={haze} />}
      {look(id).grip && agents.some((a) => a.spec.holds) && <Stems agents={agents} grip={look(id).grip!} />}
      {glow &&
        lit &&
        Array.from({ length: Math.min(LAMPS, agents.length) }, (_, n) => (
          <Glow key={n} n={n} lamps={lamps} agents={agents} colour={glow} />
        ))}
    </group>
  );
}

/** How far to one side a tail has swung, as the same movement in wet.ts does it. */
const swing = (id: string, z: number, phase: number) => {
  const k = look(id).motion === 'whip' ? clamp((z + 0.25) / 0.75, 0, 1) : clamp((z + 0.35) / 0.9, 0, 1);
  const e = (k * k * (3 - 2 * k)) ** 2;
  return look(id).motion === 'whip' ? Math.sin(phase - z * 9) * e * 0.1 : Math.sin(phase - z * 5.5) * e * 0.1;
};
/** The light in the water round each light organ, so that a tiny one can still be found in the dark. */
function Halos({
  id,
  agents,
  phases,
  colour,
}: {
  id: string;
  agents: Agent[];
  phases: React.RefObject<Float32Array>;
  colour: string;
}) {
  const { at, size } = look(id).lights!;
  const points = useMemo(() => {
    const n = agents.length * at.length;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    // How wide it is in metres, and how bright.
    g.setAttribute('aLight', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
    const m = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: { ...sea, uColour: { value: new THREE.Color(colour) }, uHigh: { value: 800 } },
      vertexShader: `attribute vec2 aLight; uniform float uHigh, uHaze; varying float vA; void main() { vec4 v = modelViewMatrix * vec4(position, 1.0); float d = length(v.xyz); float w = aLight.x * uHigh * projectionMatrix[1][1] * 0.5 / max(0.2, -v.z); float least = uHigh * 0.012; gl_PointSize = max(w, least); vA = aLight.y * exp(-uHaze * d * 0.6) * smoothstep(0.1, 0.6, d); gl_Position = projectionMatrix * v; }`,
      fragmentShader: `uniform vec3 uColour; varying float vA; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; float a = max(0.0, 1.0 - r); gl_FragColor = vec4(uColour * (a * a * 0.8 + smoothstep(0.4, 0.0, r) * 1.6) * vA, 1.0); }`,
    });
    const p = new THREE.Points(g, m);
    p.frustumCulled = false;
    return p;
  }, [agents.length, at.length, colour]);
  useEffect(
    () => () => {
      points.geometry.dispose();
      points.material.dispose();
    },
    [points],
  );
  const bright = useRef(new Float32Array(agents.length));
  useFrame((state, dt) => {
    const place = points.geometry.getAttribute('position') as THREE.BufferAttribute;
    const light = points.geometry.getAttribute('aLight') as THREE.BufferAttribute;
    points.material.uniforms.uHigh.value = state.gl.domElement.height;
    agents.forEach((a, i) => {
      const s = a.size * a.scale;
      // It shines a little more while it shows its light, and never flashes.
      const b = (bright.current[i] = THREE.MathUtils.damp(
        bright.current[i],
        a.doing === 'glow' ? 1 : 0.6,
        2,
        dt,
      ));
      e.set(a.pitch, a.yaw, 0);
      q.setFromEuler(e);
      at.forEach(([x, y, z], k) => {
        const n = i * at.length + k;
        pos
          .set(x + swing(id, z, phases.current[i]), y, z)
          .multiplyScalar(s)
          .applyQuaternion(q);
        place.setXYZ(n, a.pos.x + pos.x, a.pos.y + pos.y, a.pos.z + pos.z);
        light.setXY(n, size * s, b);
      });
    });
    place.needsUpdate = true;
    light.needsUpdate = true;
  });
  return <primitive object={points} />;
}

/** Lights cost a lot to draw, so each species has only this many. They belong to its animals nearest the Player. */
const LAMPS = 2;
/** A Creature's own light, which falls on whatever is close to it. */
function Glow({
  n,
  lamps,
  agents,
  colour,
}: {
  n: number;
  /** Which animal has each of the lights. */
  lamps: React.RefObject<number[]>;
  agents: Agent[];
  colour: string;
}) {
  const ref = useRef<THREE.PointLight>(null);
  useFrame(({ camera }, dt) => {
    const light = ref.current;
    if (!light) return;
    const next = nextLamp(lamps.current, n, agents, camera.position);
    // A light goes out before it moves to another animal, and comes up slowly there, so nothing flashes.
    const gone = !agents[lamps.current[n]];
    if (next !== lamps.current[n] && (gone || light.intensity < 0.02)) lamps.current[n] = next;
    const agent = agents[lamps.current[n]];
    if (!agent) return;
    const s = agent.size * agent.scale;
    // A light this close to a small animal would hide its face in glare, so it is weaker on a smaller one.
    const full = Math.min(2.2, 14 * (agent.size * 0.5) ** 1.6);
    light.intensity = THREE.MathUtils.damp(light.intensity, next === lamps.current[n] ? full : 0, 4, dt);
    // In front of its head, unless its light organs are somewhere else.
    const [, y, z] = look(agent.creature).lights?.at[0] ?? [0, 0.3, -0.62];
    light.position.set(
      agent.pos.x + Math.sin(agent.yaw) * s * z,
      agent.pos.y + s * y,
      agent.pos.z + Math.cos(agent.yaw) * s * z,
    );
  });
  return <pointLight ref={ref} color={colour} intensity={0} distance={7} decay={1.6} />;
}

export function Creatures({ dive, bias, detail }: { dive: Dive; bias: number; detail: number }) {
  const species = useMemo(() => {
    const m = new Map<string, Agent[]>();
    for (const a of [...dive.agents, ...dive.life]) m.set(a.creature, [...(m.get(a.creature) ?? []), a]);
    return [...m];
  }, [dive]);
  // Past this, the water hides everything. Supporting Life is many animals, so none is drawn for nothing.
  const range = dive.site.water.visibility * 2.2 + 12;
  const t = dive.site.terrain;
  const bed = useCallback((x: number, z: number) => drawnBed(t, detail, x, z) - seabed(t, x, z), [t, detail]);
  return species.map(([id, agents]) => (
    <Species
      key={id}
      id={id}
      agents={agents}
      lit={dive.site.needsRating > 0}
      bias={bias}
      bed={bed}
      haze={range}
      range={agents[0].spec.air || !lifeOf(id) ? undefined : range}
    />
  ));
}
