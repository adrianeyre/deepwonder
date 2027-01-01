import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { MeshSurfaceSampler } from 'three/examples/jsm/math/MeshSurfaceSampler.js';
import { LOW_CORAL, OPENING, standsAt, underIce, type Dive } from '../game/dive';
import type { Site } from '../content';
import { thingsAt } from '../content/life';
import type { LifeThing } from '../content/schema';
import { fbm, rng, type Vec3 } from '../sim/math';
import { BAY } from '../sim/creatures';
import { GRAZED, MANGROVE, howMany, plants } from '../sim/plants';
import { Cone } from './cone';
import { drawnBed, groundGrid } from './ground';
import { mound, seabed } from '../sim/terrain';
import { loadModel, texture, type Part } from './models';
import { CLEAR, NEVER, TONE, blend, counted, sea, wet } from './wet';

const GROUND: Record<string, [string, string]> = {
  reef: ['sand', 'rubble'],
  antarctic: ['mud', 'rock'],
  deep: ['mud', 'rock'],
  kelp: ['sand', 'rock'],
  rockpools: ['sand', 'rock'],
  vents: ['mud', 'rock'],
  cretaceous: ['mud', 'mud'],
  mangrove: ['sand', 'mud'],
  sardinerun: ['sand', 'rock'],
  arctic: ['mud', 'rock'],
  galapagos: ['sand', 'rock'],
  mariana: ['mud', 'mud'],
  amazon: ['mud', 'mud'],
  baikal: ['mud', 'rock'],
  scotland: ['sand', 'rock'],
  bluewater: ['mud', 'mud'],
  sargasso: ['mud', 'mud'],
  seamount: ['rubble', 'rock'],
  cenote: ['sand', 'rock'],
};

/** What covers the land beside the Boat: its colour, and the height in metres where it starts. */
const COVER: Record<string, [string, number]> = {
  antarctic: ['#eef6fb', 0.45],
  arctic: ['#eef6fb', 0.45],
  baikal: ['#6d7a45', 1.5],
  scotland: ['#5f7f35', 1.4],
  kelp: ['#a08a4c', 1.5],
  amazon: ['#3f6d2a', 1.2],
  galapagos: ['#5b4d44', 1.3],
  cenote: ['#3f6a2c', 2.6],
};

/** Sand, mud or rock, drawn from the same pictures everywhere at a Dive Site. */
export function groundMaterial(id: string, soft = false) {
  const [flat, hard] = GROUND[id] ?? ['sand', 'rock'];
  const steep = soft ? flat : hard;
  const m = new THREE.MeshStandardMaterial({
    map: texture(`${flat}-c`, true),
    normalMap: texture(`${flat}-n`, false),
    roughness: 0.95,
    vertexColors: true,
  });
  wet(m);
  const base = m.onBeforeCompile.bind(m);
  // Projecting from three sides hides stretching on walls, and two scales hide the repeat.
  m.onBeforeCompile = (s, r) => {
    base(s, r);
    const cover = COVER[id];
    s.uniforms.uCover = { value: new THREE.Color(cover?.[0] ?? '#ffffff') };
    // Without a cover, it starts higher than any land.
    s.uniforms.uFrom = { value: cover?.[1] ?? 1e6 };
    s.uniforms.uSteep = { value: texture(`${steep}-c`, true) };
    s.uniforms.uSteepN = { value: texture(`${steep}-n`, false) };
    s.vertexShader =
      'varying vec3 vUp;\n' +
      s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvUp = normal;');
    s.fragmentShader =
      `varying vec3 vUp;\nuniform sampler2D uSteep, uSteepN; uniform vec3 uCover; uniform float uFrom;
      vec3 tri(sampler2D t, vec3 p, vec3 w) { return texture2D(t, p.zy).rgb * w.x + texture2D(t, p.xz).rgb * w.y + texture2D(t, p.xy).rgb * w.z; }
      vec3 two(sampler2D t, vec3 p, vec3 w) { return tri(t, p * 0.23, w) * 0.6 + tri(t, p.zyx * 0.071 + 3.7, w) * 0.4; }
      ` +
      s.fragmentShader
        .replace(
          '#include <map_fragment>',
          `vec3 wn = normalize(vUp); vec3 bw = pow(abs(wn), vec3(4.0)); bw /= bw.x + bw.y + bw.z;
          float steepness = smoothstep(0.86, 0.66, wn.y + 0.1 * sin(vSea.x * 0.6) * cos(vSea.z * 0.7));
          diffuseColor.rgb *= mix(two(map, vSea, bw), two(uSteep, vSea, bw), steepness);
          // Snow or grass on the land, thinner where it is steep, and wet sand or rock at the edge of the water.
          float ragged = 0.35 * sin(vSea.x * 1.7 + sin(vSea.z * 1.1)) * cos(vSea.z * 1.3);
          float covered = smoothstep(uFrom, uFrom + 0.5, vSea.y + ragged) * smoothstep(0.45, 0.72, wn.y);
          diffuseColor.rgb = mix(diffuseColor.rgb, uCover * (0.75 + 0.6 * two(map, vSea, bw).g), covered);`,
        )
        .replace(
          '#include <normal_fragment_maps>',
          `{ vec3 nt = mix(two(normalMap, vSea, bw), two(uSteepN, vSea, bw), steepness) * 2.0 - 1.0; vec3 w2 = normalize(wn + vec3(nt.x, 0.0, nt.y) * 0.75); normal = normalize((viewMatrix * vec4(w2, 0.0)).xyz); }`,
        );
  };
  m.customProgramCacheKey = () => 'ground';
  return m;
}

/** The seabed: flat areas show sand or mud, and steep areas show rock. */
export function Ground({ site, detail }: { site: Site; detail: number }) {
  const mesh = useMemo(() => {
    const t = site.terrain;
    const { n, width } = groundGrid(t, detail);
    const g = new THREE.PlaneGeometry(width, width, n, n);
    g.rotateX(-Math.PI / 2);
    const p = g.getAttribute('position');
    const tint = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i);
      const z = p.getZ(i);
      p.setY(i, seabed(t, x, z));
      const v = 0.78 + 0.42 * fbm(x * 0.05, z * 0.05, t.seed + 70, 3);
      // The rock under the coral is darker than the sand, with a thin cover of algae.
      const m = site.id === 'reef' ? mound(t, x, z) * 0.42 : 0;
      tint.set([v * (1.02 - m), v * (1 - m * 0.85), v * (0.95 - m)], i * 3);
    }
    g.setAttribute('color', new THREE.BufferAttribute(tint, 3));
    g.computeVertexNormals();
    const m = groundMaterial(site.id);
    const out = new THREE.Mesh(g, m);
    out.name = 'ground';
    return out;
  }, [site, detail]);
  useEffect(
    () => () => {
      mesh.geometry.dispose();
      (mesh.material as THREE.Material).dispose();
    },
    [mesh],
  );
  return <primitive object={mesh} />;
}

interface Growing {
  model: string;
  size: [number, number];
  sway?: number;
  sink?: number;
  up?: 'surface' | 'ceiling';
  tilt?: number;
  tint?: string[];
  /** Far larger than any plant, so its detail lasts to a greater distance. */
  large?: boolean;
}
const FLORA: Record<string, Growing> = {
  staghorn2: { model: 'coral-staghorn', ...GRAZED.staghorn2 },
  staghorn: { model: 'flora-staghorn', sway: 0.01, ...GRAZED.staghorn },
  brain: { model: 'coral-brain', ...GRAZED.brain },
  table: { model: 'flora-table', ...GRAZED.table },
  pavona: { model: 'coral-pavona', ...GRAZED.pavona },
  organpipe: { model: 'coral-organpipe', size: [0.5, 1.2], sink: 0.2 },
  soft: {
    model: 'flora-soft',
    size: [0.4, 1.1],
    sway: 0.1,
    tint: ['#ffffff', '#ffc9a0', '#d9b8ff', '#ff9fb0'],
  },
  fan: { model: 'flora-fan', size: [0.8, 2], sway: 0.05, tint: ['#ffffff', '#ffc070', '#c9a0ff'] },
  anemone: { model: 'host-anemone', size: [0.6, 1], sway: 0.12 },
  sponge: { model: 'flora-sponge', size: [0.5, 1.3], tint: ['#ffffff', '#c9a0d9', '#e8d27a'] },
  spongecold: { model: 'flora-barrel', size: [0.5, 1.5], tint: ['#ffffff', '#f2e6c0'] },
  clamrock: { model: 'rock-reef', size: [0.8, 2.2], sink: 0.3 },
  rock: { model: 'rock-grey', size: [0.7, 3], sink: 0.3 },
  rockdark: { model: 'rock-dark', size: [0.7, 3.4], sink: 0.3 },
  seagrass: { model: 'flora-seagrass', sway: 0.28, ...GRAZED.seagrass },
  algae: { model: 'flora-algae', size: [0.2, 0.45], sway: 0.2 },
  wrack: { model: 'flora-wrack', size: [0.35, 0.8], sway: 0.2 },
  kelpcold: { model: 'flora-kelpcold', size: [0.8, 2.2], sway: 0.22 },
  kelp: { model: 'flora-kelp', size: [0, 0], sway: 0.05, up: 'surface' },
  mangrove: { model: 'mangrove', ...MANGROVE },
  flooded: { model: 'mangrove', size: [9, 16] },
  leaflitter: { model: 'flora-wrack', size: [0.3, 0.6], sway: 0.05 },
  sargassum: { model: 'flora-sargassum', size: [1.4, 3.6], up: 'surface', sway: 0.02 },
  nodule: { model: 'nodule', size: [0.08, 0.22], sink: 0.3 },
  deepcoral: { model: 'coral-deep', size: [0.8, 2.4], sink: 0.15 },
  ventmussel: { model: 'vent-mussel', size: [0.12, 0.24], sink: 0.2, tilt: 1 },
  starfishbed: { model: 'common-starfish', size: [0.16, 0.34], tint: ['#ffffff', '#ffd0c0', '#c9a8d9'] },
  urchinbed: { model: 'purple-sea-urchin', size: [0.1, 0.18] },
  anemonesmall: { model: 'beadlet-anemone', size: [0.06, 0.13], sway: 0.1 },
  barnacle: { model: 'nodule', size: [0.02, 0.05], tint: ['#e9e4d2'] },
  inoceramid: { model: 'inoceramid', size: [0.6, 1.5], sink: 0.03, tint: ['#ffffff', '#d9d2c0', '#c9bfa6'] },
  stalactite: { model: 'stalactite', size: [1.4, 5], up: 'ceiling' },
};
/** A thing of a Dive Site's Supporting Life, in the form that a patch needs. */
const thingSpec = (l: LifeThing): Growing => ({
  model: l.model ?? l.id,
  size: l.grows as [number, number],
  // What hangs from a roof moves most at its lower end.
  ...(l.sway && { sway: l.up === 'ceiling' ? -l.sway : l.sway }),
  ...(l.sink !== undefined && { sink: l.sink }),
  ...(l.tilt !== undefined && { tilt: l.tilt }),
  ...(l.tint && { tint: l.tint }),
  ...(l.up && { up: l.up }),
  ...(l.large && { large: true }),
});
export const floraModels = (s: Site) => s.flora.map((f) => FLORA[f.kind]?.model).filter(Boolean);

const m4 = new THREE.Matrix4();
const quat = new THREE.Quaternion();
const eul = new THREE.Euler();
const vp = new THREE.Vector3();
const vs = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);

/** A place that plants and corals keep away from. */
export interface Bare extends Vec3 {
  /** Metres to keep clear round it, before the size of the plant is added. */
  room?: number;
  /** Seagrass may still grow here. */
  grass?: boolean;
}
/** Animals that never move are not buried in coral: a clam lies open to the light, and a seahorse has its seagrass. */
export const settled = (dive: Dive): Bare[] =>
  dive.agents
    .filter((a) => a.spec.style === 'fixed' && (a.spec.holds || a.size > 0.8))
    .map((a) => ({ ...a.pos, room: a.spec.holds ? 0.3 : a.size * a.scale * 0.5, grass: !!a.spec.holds }));
/** Where each level of detail starts, as a distance compared with the size of the plant. */
const FAR = [0, 6, 20, NEVER];
/** Plants are sorted by distance again whenever the camera has moved this far, in metres. */
const STEP = 2;
/** Anything up to this size, in metres, can be looked at from as close as a diver likes. */
const SMALL = 0.35;

/** One kind of coral, plant or rock, drawn in square patches so that only nearby ones need full detail. */
function Patch({
  kind,
  count,
  depth,
  scale,
  site,
  density,
  bias,
  bleached,
  clear,
  bare,
  thing,
  detail,
}: {
  /** One of the things of the Supporting Life here, instead of a kind from the list above. */
  thing?: LifeThing;
  /** How finely the seabed is drawn. */
  detail: number;
  kind: string;
  count: number;
  depth: [number, number];
  scale?: [number, number];
  site: Site;
  density: number;
  bias: number;
  bleached: number;
  clear?: Vec3[];
  bare?: Bare[];
}) {
  const spec = useMemo(() => (thing ? thingSpec(thing) : FLORA[kind]), [thing, kind]);
  const [parts, setParts] = useState<(Part[] | null)[]>([null, null, null]);
  useEffect(() => {
    let live = true;
    for (const lod of [2, 1, 0])
      void loadModel(spec.model, lod)
        .then((p) => live && setParts((s) => s.map((x, i) => (i === lod ? p : x))))
        .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [spec.model]);
  const places = useMemo(
    () =>
      (thing
        ? standsAt(
            site.terrain,
            thing,
            density,
            // A landmark is where the Dive put it, so that nobody swims through it.
            thing.solid
              ? undefined
              : (x, z, s) => !bare?.some((o) => Math.hypot(o.x - x, o.z - z) < (o.room ?? 0.4) + s * 0.6),
          )
        : plants(site.terrain, kind, scale ? { ...spec, size: scale } : spec, {
            count: howMany(count, density, site.id === 'reef' ? 6 : 3.4),
            many: count > 40,
            depth,
            bleached,
            // Below a hovering course the coral is low, so that nobody can drift into it.
            tallest: clear ? LOW_CORAL : undefined,
            // A path for hovering divers stays clear of tall coral, so nobody swims through it.
            keep: (x, z, s) =>
              !(clear && s > 0.4 && clear.some((q) => Math.hypot(q.x - x, q.z - z) < 1.6 + s * 0.6)) &&
              !bare?.some(
                (o) =>
                  !(o.grass && kind === 'seagrass') &&
                  Math.hypot(o.x - x, o.z - z) < (o.room ?? 0.4) + s * 0.7,
              ),
          })
      ).map((o) => {
        quat.setFromEuler(eul.set(o.tilt, o.turn, o.tilt * 0.6));
        // Something small stands on the seabed as it is drawn, or it could be lost under the sand.
        const low = o.size < SMALL && !spec.up;
        const bed = low ? drawnBed(site.terrain, detail, o.x, o.z) - seabed(site.terrain, o.x, o.z) : 0;
        vp.set(o.x, o.y + bed, o.z);
        vs.set(o.size * o.wide[0], o.size, o.size * o.wide[1]);
        const c = new THREE.Color(o.tint).multiplyScalar(o.shade);
        if (o.bleached) c.lerp(new THREE.Color('#f4f1ea').multiplyScalar(1.7), 0.85);
        return {
          m: m4.compose(vp, quat, vs).clone(),
          p: vp.clone(),
          c,
          s: o.size,
          wide: Math.max(1, ...o.wide),
          lean: Math.min(1, Math.abs(o.tilt) * 1.3),
        };
      }),
    [site, kind, count, depth, density, spec, scale, bleached, clear, bare, thing, detail],
  );

  // Everything stands on its own base, whatever shape the model is.
  const base = useMemo(() => {
    if (spec.up === 'ceiling' || (spec.up === 'surface' && kind !== 'kelp')) return 0;
    return Math.min(
      0,
      ...(parts.find(Boolean) ?? []).map(
        (p) => (p.geometry.computeBoundingBox(), p.geometry.boundingBox!.min.y),
      ),
    );
  }, [parts, spec, kind]);
  // Each level of detail is drawn twice: whole, and dissolving. Only the few plants that are changing pay for that.
  const meshes = useMemo(() => {
    const make = (p: Part[] | null, lod: number, fading: boolean) =>
      p?.map(({ geometry, material }) => {
        const mesh = new THREE.InstancedMesh(
          geometry,
          wet(material.clone(), {
            ...(spec.sway && { motion: 'plant' as const, sway: spec.sway }),
            ...(!spec.up && !spec.tilt && { foot: base }),
            ...(fading && {
              dissolve: { from: FAR[lod], to: FAR[lod + 1], bias, flat: kind === 'kelp', large: spec.large },
            }),
          }),
          Math.max(1, places.length),
        );
        mesh.instanceColor = new THREE.InstancedBufferAttribute(
          new Float32Array(Math.max(1, places.length) * 3),
          3,
        );
        mesh.count = 0;
        mesh.frustumCulled = false;
        mesh.name = kind;
        mesh.userData.places = places;
        return mesh;
      });
    return [...parts.map((p, i) => make(p, i, false)), ...parts.map((p, i) => make(p, i, true))];
  }, [parts, places, spec, base, bias, kind]);
  useEffect(
    () => () => {
      for (const l of meshes)
        for (const m of l ?? []) {
          (m.material as THREE.Material).dispose();
          m.dispose();
        }
    },
    [meshes],
  );
  const [view] = useState(() => new Cone());
  useEffect(() => view.reset(), [meshes, view]);
  // From the middle of a plant to its furthest point, for one that is 1 in size.
  const reach = useMemo(() => {
    const box = new THREE.Box3();
    for (const p of parts.find(Boolean) ?? []) {
      p.geometry.computeBoundingBox();
      box.union(p.geometry.boundingBox!);
    }
    if (box.isEmpty()) return { middle: 0, far: 1 };
    const middle = (box.min.y + box.max.y) / 2;
    const side = Math.max(-box.min.x, box.max.x, -box.min.z, box.max.z);
    return { middle: middle - base, far: Math.hypot(side * Math.SQRT2, (box.max.y - box.min.y) / 2) };
  }, [parts, base]);
  // Whatever stands out of the water can be seen from the surface at any distance.
  const range =
    thing?.up === 'surface' && (thing.rides ?? -1) > 0 ? Infinity : site.water.visibility * 1.7 + 14;
  useFrame(({ camera, gl }) => {
    if (!view.look(camera, STEP, gl.xr.isPresenting)) return;
    const n = [0, 0, 0, 0, 0, 0];
    const ready = parts.every(Boolean);
    const put = (at: number, o: (typeof places)[number]) => {
      m4.copy(o.m);
      m4.elements[13] -= base * o.s;
      for (const m of meshes[at]!) {
        m.setMatrixAt(n[at], m4);
        m.setColorAt(n[at], o.c);
      }
      n[at]++;
    };
    for (const o of places) {
      const d = Math.hypot(
        o.p.x - camera.position.x,
        (o.p.y - camera.position.y) * (kind === 'kelp' ? 0 : 1),
        o.p.z - camera.position.z,
      );
      if (d - (spec.large ? o.s / 2 : 0) > range) continue;
      const size = Math.abs(o.s);
      // With some room for a plant that leans or sways.
      const ball = size * (reach.far * o.wide + Math.abs(reach.middle) * o.lean + Math.abs(spec.sway ?? 0));
      if (!view.sees(o.p.x, o.p.y + reach.middle * o.s, o.p.z, ball + STEP)) continue;
      const each = bias / Math.max(0.5, Math.min(counted(spec.large), Math.abs(o.s)));
      const rel = d * each;
      const lod = rel < FAR[1] ? 0 : rel < FAR[2] ? 1 : 2;
      if (!ready) {
        const have = [lod, lod + 1, lod + 2, 0, 1, 2].find((i) => i < 3 && meshes[i]);
        if (have === undefined) return;
        put(have, o);
        continue;
      }
      // The camera can move this far before the plants are sorted again.
      const slack = STEP * each;
      let fading = false;
      for (const i of [1, 2])
        if (rel > FAR[i] - slack && rel < FAR[i] + blend(FAR[i]) + slack) {
          put(3 + i - 1, o);
          put(3 + i, o);
          fading = true;
          break;
        }
      if (fading) continue;
      // What stands right in front of the camera dissolves, so that it never fills the view. Small things cannot.
      const beside = kind !== 'kelp' && Math.abs(o.s) > SMALL && d < Math.abs(o.s) * 1.2 + CLEAR + STEP;
      put(beside ? 3 + lod : lod, o);
    }
    meshes.forEach((l, i) =>
      l?.forEach((m) => {
        m.count = n[i];
        m.visible = n[i] > 0;
        m.instanceMatrix.needsUpdate = true;
        if (m.instanceColor) m.instanceColor.needsUpdate = true;
      }),
    );
  });
  return meshes.flatMap((l, i) => (l ?? []).map((m, j) => <primitive key={`${i}-${j}`} object={m} />));
}

export function Flora({
  site,
  density,
  bias,
  bleached = 0,
  clear,
  bare,
  things,
  detail,
}: {
  site: Site;
  /** Supporting Life that grows or stands here, with depths as the scene has them. */
  things?: LifeThing[];
  detail: number;
  density: number;
  bias: number;
  bleached?: number;
  /** Points along a path that tall plants and corals keep away from. */
  clear?: Vec3[];
  /** Places that must stay bare, such as the sand around a burrow. */
  bare?: Bare[];
}) {
  const more = (things ?? []).map((l) => (
    <Patch
      key={l.id}
      thing={l}
      kind={l.id}
      count={l.count}
      depth={l.depth as [number, number]}
      site={site}
      density={density}
      bias={bias}
      bleached={0}
      bare={bare}
      detail={detail}
    />
  ));
  return site.flora
    .map((f, i) => (
      <Patch
        key={`${f.kind}-${i}`}
        kind={f.kind}
        count={f.count}
        depth={f.depth as [number, number]}
        scale={f.scale as [number, number] | undefined}
        site={site}
        density={density}
        bias={bias}
        bleached={bleached}
        clear={clear}
        bare={bare}
        detail={detail}
      />
    ))
    .concat(more);
}

/** A single model placed by hand. */
export function Prop({
  name,
  lod = 0,
  position,
  rotation,
  scale = 1,
  plain,
  tint,
  ice,
}: {
  name: string;
  lod?: number;
  position?: [number, number, number];
  rotation?: [number, number, number];
  scale?: number | [number, number, number];
  plain?: boolean;
  tint?: string;
  /** Sea ice, which has the breathing holes cut through it. `pack` also lets daylight through from below. */
  ice?: boolean | 'pack';
}) {
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel(name, lod)
      .then((p) => live && setParts(p))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [name, lod]);
  const mats = useMemo(
    () =>
      parts.map((p) => {
        if (plain && !tint) return p.material;
        const m = p.material.clone();
        if (tint) m.color.multiply(new THREE.Color(tint));
        return plain ? m : wet(m, { ice });
      }),
    [parts, plain, tint, ice],
  );
  return (
    <group position={position} rotation={rotation} scale={scale}>
      {parts.map((p, i) => (
        <mesh key={i} geometry={p.geometry} material={mats[i]} />
      ))}
    </group>
  );
}

/** How wide the holes in the ice are, from the middle. */
const HOLE = 1.4;
/** Length of the part of the shoal that is drawn. It repeats, so it has no end in sight. */
const RIVER = 120;
/**
 * The great shoal of the sardine run: thousands of fish that turn slowly together, and behind them a river of
 * fish that fades into the haze both ways.
 */
export function GreatShoal({ dive, density }: { dive: Dive; density: number }) {
  const group = useRef<THREE.Group>(null);
  const { ball: layers, river } = useMemo(() => {
    const r = rng(dive.site.terrain.seed + 77);
    // From this far away a fish is a silver sliver with a tail, so a few triangles are enough.
    const fish = new THREE.OctahedronGeometry(0.5, 0);
    fish.scale(0.16, 0.3, 1);
    const tail = new THREE.ConeGeometry(0.16, 0.24, 3);
    tail.rotateX(-Math.PI / 2);
    tail.scale(0.2, 1, 1);
    tail.translate(0, 0, 0.55);
    const body = mergeGeometries([fish.toNonIndexed(), tail.toNonIndexed()])!;
    body.computeVertexNormals();
    fish.dispose();
    tail.dispose();
    const material = wet(
      new THREE.MeshStandardMaterial({ color: '#e6f2f6', metalness: 0.1, roughness: 0.25 }),
    );
    const ball = [0, 1, 2].map((k) => {
      const count = Math.round((1500 + k * 900) * density);
      const mesh = new THREE.InstancedMesh(body, material, count);
      for (let i = 0; i < count; i++) {
        const a = r() * Math.PI * 2;
        const up = (r() * 2 - 1) * (0.55 + r() * 0.45);
        const out = (3 + k * 2.6 + r() * 2.4) * Math.sqrt(1 - up * up * 0.8);
        vp.set(Math.cos(a) * out, up * (2.6 + k * 1.1), Math.sin(a) * out);
        // They follow each other round, with small differences.
        quat.setFromEuler(eul.set((r() - 0.5) * 0.4, -a + (r() - 0.5) * 0.5, 0));
        mesh.setMatrixAt(i, m4.compose(vp, quat, vs.setScalar(0.24 + r() * 0.08)));
      }
      mesh.computeBoundingSphere();
      return mesh;
    });
    const count = Math.round(5200 * density);
    const river = [0, 1].map(() => new THREE.InstancedMesh(body, material, count));
    for (let i = 0; i < count; i++) {
      // The edges of the river are ragged, and most of the fish are near its middle.
      const x = (r() - 0.5) * RIVER;
      const wave = Math.sin((x / RIVER) * Math.PI * 4);
      const across = (r() + r() - 1) * 7;
      vp.set(x, (r() + r() - 1) * 5 + wave * 1.3, across + wave * 2);
      quat.setFromEuler(eul.set((r() - 0.5) * 0.3, -Math.PI / 2 + (r() - 0.5) * 0.4, 0));
      m4.compose(vp, quat, vs.setScalar(0.24 + r() * 0.08));
      for (const mesh of river) mesh.setMatrixAt(i, m4);
    }
    for (const mesh of river) mesh.computeBoundingSphere();
    return { ball, river };
  }, [dive, density]);
  useEffect(
    () => () => {
      layers[0].geometry.dispose();
      (layers[0].material as THREE.Material).dispose();
      for (const l of [...layers, ...river]) l.dispose();
    },
    [layers, river],
  );
  const at = useMemo(() => new THREE.Vector3(-7, -9, dive.startZ - 17), [dive]);
  const line = useRef(at.z - 9);
  const flow = useRef<THREE.Group>(null);
  useFrame(() => {
    const t = sea.uTime.value;
    // The shoal draws away from anyone who swims at it, as one body.
    const p = dive.active.pos;
    const x = at.x - p.x;
    const z = at.z - p.z;
    const d = Math.hypot(x, z);
    if (d < 15 && d > 0.01) {
      at.x += (x / d) * (15 - d) * 0.03;
      at.z += (z / d) * (15 - d) * 0.03;
    }
    const most = dive.site.terrain.half - 12;
    at.x = Math.max(-most, Math.min(most, at.x));
    at.z = Math.max(-most, Math.min(most, at.z));
    layers.forEach((l, i) => {
      l.rotation.y = t * (0.14 - i * 0.025);
      l.scale.setScalar(1 + Math.sin(t * 0.23 + i) * 0.05);
    });
    if (group.current) group.current.position.set(at.x, at.y + Math.sin(t * 0.11) * 1.2, at.z);
    // The river makes way too: it bends to whichever side of the Player it is already on.
    const aside = line.current - p.z;
    if (Math.abs(aside) < 13) line.current += (aside < 0 ? -1 : 1) * (13 - Math.abs(aside)) * 0.03;
    line.current = Math.max(-most, Math.min(most, line.current));
    if (flow.current) {
      flow.current.position.set(
        Math.round(p.x / RIVER) * RIVER + ((t * 0.9) % RIVER),
        at.y - 1,
        line.current,
      );
    }
  });
  return (
    <>
      <group ref={group}>
        {layers.map((l, i) => (
          <primitive key={i} object={l} />
        ))}
      </group>
      <group ref={flow}>
        {river.map((l, i) => (
          <primitive key={i} object={l} position={[-i * RIVER, 0, 0]} />
        ))}
      </group>
    </>
  );
}

/** What the animals climb out onto: Arctic pack ice, Antarctic sea ice or rocks. */
export const floeModel = (s: Site) =>
  s.props.includes('pack')
    ? 'ice-pack'
    : s.props.includes('ice') || s.id === 'baikal'
      ? 'ice-floe'
      : stoneOf(s);
export const stoneOf = (s: Site) =>
  s.id === 'reef' ? 'rock-reef' : s.id === 'galapagos' ? 'rock-dark' : 'rock-grey';
/** How far the level top of each ice model is above its middle, in metres at the height that it is drawn. */
const ICE_TOP = { 'ice-floe': 0.98, 'ice-pack': 0.47 };

/** A sheet of ice. There are many, so only the nearest are drawn in full detail. `at.y` is its level top. */
function Ice({
  name,
  at,
  turn,
  wide,
}: {
  name: 'ice-floe' | 'ice-pack';
  at: Vec3;
  turn: number;
  wide: number;
}) {
  const [lod, setLod] = useState(1);
  useFrame(({ camera }) => {
    const d = Math.hypot(at.x - camera.position.x, at.z - camera.position.z) - wide / 2;
    const next = d < 18 ? 0 : d > 26 ? 1 : lod;
    if (next !== lod) setLod(next);
  });
  return (
    <Prop
      name={name}
      lod={lod}
      ice={name === 'ice-pack' ? 'pack' : true}
      position={[at.x, at.y - ICE_TOP[name], at.z]}
      rotation={[0, turn, 0]}
      scale={[wide, 11, wide]}
    />
  );
}

/** Boulders round the land beside the Boat. The low shore, where animals go in and out, is left open. */
export function Coast({ site }: { site: Site }) {
  const rocks = useMemo(() => {
    const t = site.terrain;
    const l = t.land;
    if (!l) return [];
    const r = rng(t.seed + 401);
    const from = BAY + 0.35;
    return Array.from({ length: 18 }, (_, i) => {
      const a = l.face + from + ((i + r() * 0.7) / 18) * (Math.PI * 2 - from * 2);
      let d = l.radius * 0.7;
      while (d < l.radius * 2 && seabed(t, l.x + Math.cos(a) * d, l.z + Math.sin(a) * d) > 0.2) d += 0.25;
      const size = 1.8 + r() * 2.4;
      const x = l.x + Math.cos(a) * d;
      const z = l.z + Math.sin(a) * d;
      return { at: [x, size * 0.08, z] as [number, number, number], turn: r() * 6, size };
    });
  }, [site]);
  return rocks.map((o, i) => (
    <Prop key={i} name={stoneOf(site)} lod={1} position={o.at} rotation={[0, o.turn, 0]} scale={o.size} />
  ));
}

/** Ice, arches, caves, chimneys and guide lines. */
export function Props({ dive, density = 1 }: { dive: Dive; density?: number }) {
  const { site, env, caves } = dive;
  const stone = stoneOf(site);
  const model = floeModel(site);
  // The holes are cut out of the ice itself, so the sky shows through them from below.
  const iceWall = useMemo(
    () => wet(new THREE.MeshStandardMaterial({ color: '#cfe9f2', roughness: 0.35, side: THREE.BackSide })),
    [],
  );
  useEffect(() => {
    const at = sea.uHoles.value;
    at.forEach((v, i) => {
      const h = env.holes[i];
      v.set(h?.x ?? 1e6, h?.z ?? 1e6, h ? HOLE : 0);
    });
    return () => at.forEach((v) => v.set(1e6, 1e6, 0));
  }, [env]);
  /** Some holes have no ice round them, after it has moved away. */
  const inIce = (h: { x: number; z: number }) =>
    env.floes.some((f) => Math.hypot(f.pos.x - h.x, f.pos.z - h.z) < f.radius * 0.9);
  const line = useMemo(() => new THREE.CylinderGeometry(0.02, 0.02, 1, 6), []);
  return (
    <>
      <Coast site={site} />
      {env.falls?.map((f, i) => (
        <Prop
          key={`f${i}`}
          name="sunken-fish"
          // It lies on its side, a little way into the mud.
          position={[f.pos.x, f.pos.y + f.length * 0.03, f.pos.z]}
          rotation={[0, f.yaw, 0]}
          scale={f.length}
        />
      ))}
      {env.floes.map((f, i) =>
        model === 'ice-pack' || model === 'ice-floe' ? (
          // Sea ice is flat. Its top is where the animals stand, and most of it lies under the water.
          <Ice
            key={i}
            name={model}
            at={{ x: f.pos.x, y: f.height, z: f.pos.z }}
            turn={i * 1.3}
            wide={f.radius * 2.2}
          />
        ) : (
          <Prop
            key={i}
            name={stone}
            // Low and broad, so its top is close to level where the animals rest.
            position={[f.pos.x, f.height - (stone === 'rock-dark' ? 0.75 : 0.6), f.pos.z]}
            rotation={[0, i, 0]}
            scale={[f.radius * 2.7, 2.5, f.radius * 2.7]}
          />
        ),
      )}
      {/* Icebergs break off land ice. The Arctic pack is frozen sea, and has none here. */}
      {site.props.includes('ice') &&
        !site.props.includes('pack') &&
        [0, 1, 2].map((i) => (
          <Prop
            key={`b${i}`}
            name="iceberg"
            position={[
              Math.cos(i * 2.2) * site.terrain.half * 1.25,
              3,
              Math.sin(i * 2.2) * site.terrain.half * 1.25,
            ]}
            rotation={[0, i * 2, 0]}
            scale={46 + i * 14}
          />
        ))}
      {!dive.quest &&
        thingsAt(site.id)
          .filter((l) => l.place === 'holes')
          .flatMap((l) =>
            env.holes
              .filter(inIce)
              .map((h, i) => (
                <Prop
                  key={`${l.id}${i}`}
                  name={l.model ?? l.id}
                  position={[h.x, 0, h.z]}
                  rotation={[0, i * 2.1, 0]}
                  scale={l.size.metres}
                />
              )),
          )}
      {thingsAt(site.id)
        .filter((l) => l.place === 'ice')
        .flatMap((l) =>
          underIce(dive, l).map((p, i) => (
            <Prop
              key={`${l.id}${i}`}
              name={l.model ?? l.id}
              position={[p.x, p.y, p.z]}
              rotation={[0, p.turn, 0]}
              scale={p.size}
            />
          )),
        )}
      {!dive.quest &&
        thingsAt(site.id)
          .filter((l) => l.place === 'far')
          .flatMap((l) =>
            standsAt(site.terrain, l, 1).map((p, i) => (
              <Prop
                key={`${l.id}${i}`}
                name={l.model ?? l.id}
                position={[p.x, p.y, p.z]}
                rotation={[0, p.turn, 0]}
                scale={p.size}
              />
            )),
          )}
      {env.holes.map((h, i) => (
        <group key={`h${i}`} position={[h.x, 0, h.z]}>
          <mesh position={[0, -0.63, 0]} visible={inIce(h)}>
            <cylinderGeometry args={[HOLE, HOLE, 2.05, 48, 1, true]} />
            <primitive object={iceWall} attach="material" />
          </mesh>
          <mesh position={[0, -1.65, 0]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[HOLE, 0.07, 8, 40]} />
            <meshBasicMaterial color="#ffd56a" />
          </mesh>
        </group>
      ))}
      {dive.rocks.map((s, i) => (
        <Prop
          key={`s${i}`}
          name={stone}
          lod={1}
          position={[s.pos.x, s.pos.y, s.pos.z]}
          rotation={[i * 1.7, i * 2.3, i]}
          scale={s.radius * 2.5}
        />
      ))}
      {caves.map((c, i) =>
        c.points
          .filter((_, k) => k % 2 === 0)
          .map((p, k) => (
            // Every enclosed space has lights along a line that leads out.
            <group key={`c${i}-${k}`} position={[p.x, p.y + 0.9, p.z]}>
              <mesh>
                <sphereGeometry args={[0.07, 12, 8]} />
                <meshBasicMaterial color="#b8ffd0" />
              </mesh>
              {k % 2 === 0 && <pointLight color="#b8ffd0" intensity={3} distance={6} />}
            </group>
          )),
      )}
      {site.props.includes('reference') &&
        Array.from({ length: 14 }, (_, i) => (
          <group key={`r${i}`} position={[4, -i * 5, dive.startZ - 9]}>
            <mesh geometry={line} scale={[1, 5, 1]} position={[0, -2.5, 0]}>
              <meshStandardMaterial color="#ffcf5a" />
            </mesh>
            <mesh>
              <sphereGeometry args={[0.16, 14, 10]} />
              <meshStandardMaterial
                color={i % 2 ? '#ff7a3a' : '#ffe08a'}
                emissive="#ff9a3a"
                emissiveIntensity={0.3}
              />
            </mesh>
          </group>
        ))}
      {(env.vents ?? []).map((v, i) => (
        <group key={`v${i}`} position={[v.pos.x, v.pos.y, v.pos.z]}>
          <Prop
            name="vent-chimney"
            position={[0, v.height * 0.46, 0]}
            rotation={[0, i * 2.4, 0]}
            scale={v.height}
          />
          <group rotation={[0, i * 2.4, 0]}>
            <Crowd
              height={v.height}
              seed={i}
              density={density}
              model="vent-shrimp"
              size={0.055}
              from={0.08}
              to={0.5}
              each={2200}
            />
            <Crowd
              height={v.height}
              seed={i + 50}
              density={density}
              model="vent-mussel"
              size={0.1}
              from={0}
              to={0.28}
              each={150}
            />
          </group>
          <Smoke height={v.height} seed={i} count={Math.round(90 * Math.min(1, density))} />
        </group>
      ))}
      {site.props.includes('halocline') && <Shimmer y={-11} half={site.terrain.half} />}
      {site.props.includes('ceiling') && (
        <mesh position={[0, -0.25, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <ringGeometry args={[OPENING, site.terrain.half * 1.4, 48]} />
          <meshStandardMaterial color="#4a4436" side={THREE.DoubleSide} roughness={1} />
        </mesh>
      )}
      {site.props.includes('ceiling') && <Rim site={site} />}
    </>
  );
}

/** The rock wall round the open pool of a cenote, with forest floor on top and tree roots that hang down to the water. */
function Rim({ site }: { site: Site }) {
  const group = useMemo(() => {
    const { seed, half } = site.terrain;
    const ROUND = 120;
    // From under the roof, up the wall, over its edge and away: how far out, and how high, in metres.
    const line: [number, number][] = [
      [0, -0.35],
      [0.15, 0.3],
      [0.05, 1],
      [0.35, 1.7],
      [0.3, 2.4],
      [0.9, 3],
      [2, 3.4],
      [5, 3.8],
      [12, 4.4],
      [half, 6],
    ];
    const at: number[] = [];
    const tint: number[] = [];
    const faces: number[] = [];
    line.forEach(([out, up], k) => {
      for (let i = 0; i <= ROUND; i++) {
        const a = ((i % ROUND) / ROUND) * Math.PI * 2;
        const c = Math.cos(a);
        const s = Math.sin(a);
        // The foot stays where the roof begins. Higher up, the wall goes in and out.
        const rough = k ? (fbm(c * 5 + up * 0.9, s * 5 - up * 0.7, seed + 31, 3) - 0.5) * 1.5 : 0;
        const r = OPENING + out + Math.max(-0.1, rough);
        at.push(c * r, up + (k > 3 ? (fbm(c * r * 0.3, s * r * 0.3, seed + 37, 3) - 0.4) * 1.6 : 0), s * r);
        const v = 0.7 + 0.5 * fbm(c * 9, s * 9 + up, seed + 41, 3);
        tint.push(v, v * 0.97, v * 0.9);
        if (k && i < ROUND) {
          const b = k * (ROUND + 1) + i;
          const d = b - ROUND - 1;
          faces.push(d, d + 1, b, b, d + 1, b + 1);
        }
      }
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(tint, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array((at.length / 3) * 2), 2));
    g.setIndex(faces);
    g.computeVertexNormals();
    const rock = groundMaterial(site.id);
    rock.side = THREE.DoubleSide;
    const r = rng(seed + 43);
    const roots = Array.from({ length: 34 }, () => {
      const a = r() * Math.PI * 2;
      const d = OPENING - 0.15 - r() * 0.5;
      const top = 2.7 + r() * 0.8;
      const end = r() < 0.5 ? -0.6 - r() : 0.2 + r() * 1.4;
      const sway = () => (r() - 0.5) * 0.35;
      const points = [0, 0.3, 0.65, 1].map(
        (t) =>
          new THREE.Vector3(
            Math.cos(a) * d + sway() * t,
            top + (end - top) * t,
            Math.sin(a) * d + sway() * t,
          ),
      );
      points[0].multiply(new THREE.Vector3(1.05, 1, 1.05));
      return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), 10, 0.015 + r() * 0.025, 5);
    });
    const hanging = mergeGeometries(roots)!;
    for (const x of roots) x.dispose();
    const out = new THREE.Group();
    out.add(
      new THREE.Mesh(g, rock),
      new THREE.Mesh(hanging, wet(new THREE.MeshStandardMaterial({ color: '#6b5237', roughness: 1 }))),
    );
    return out;
  }, [site]);
  useEffect(
    () => () => {
      for (const m of group.children as THREE.Mesh[]) {
        m.geometry.dispose();
        (m.material as THREE.Material).dispose();
      }
    },
    [group],
  );
  return <primitive object={group} />;
}

/** How far away the animals that cover a chimney are drawn, in metres. */
const CROWD_FAR = 20;
let shrimp: Part[] | null = null;
/** A very light shrimp for crowds of hundreds, which are only a few centimetres long each. */
function lightShrimp(): Part[] {
  if (shrimp) return shrimp;
  const line: [number, number][] = [
    [0, -0.5],
    [0.05, -0.44],
    [0.095, -0.3],
    [0.11, -0.12],
    [0.085, 0.08],
    [0.06, 0.24],
    [0.028, 0.38],
    [0.06, 0.5],
    [0, 0.5],
  ];
  const g = new THREE.LatheGeometry(
    line.map(([x, y]) => new THREE.Vector2(x, y)),
    5,
  );
  g.rotateX(Math.PI / 2);
  const a = g.getAttribute('position');
  // The back is arched, and the tail hangs down.
  for (let i = 0; i < a.count; i++) a.setY(i, a.getY(i) + 0.12 - 0.75 * a.getZ(i) ** 2);
  g.computeVertexNormals();
  shrimp = [{ geometry: g, material: new THREE.MeshStandardMaterial({ color: '#e6cfc2', roughness: 0.45 }) }];
  return shrimp;
}
/** Animals packed together on the sides of a chimney. Their neighbours in the open water can be Scanned. */
function Crowd({
  height,
  seed,
  density,
  model,
  size,
  from,
  to,
  each,
}: {
  height: number;
  seed: number;
  density: number;
  model: string;
  size: number;
  /** How far up the chimney they live, from 0 to 1. */
  from: number;
  to: number;
  each: number;
}) {
  const ref = useRef<THREE.Group>(null);
  const [meshes, setMeshes] = useState<THREE.InstancedMesh[]>([]);
  useEffect(() => {
    let live = true;
    let made: THREE.InstancedMesh[] = [];
    const n = Math.round(each * Math.min(1, density));
    void Promise.all([
      loadModel('vent-chimney', 1),
      model === 'vent-shrimp' ? lightShrimp() : loadModel(model, 2),
    ])
      .then(([rock, parts]) => {
        if (!live) return;
        const r = rng(seed * 31 + 7);
        const on = new MeshSurfaceSampler(new THREE.Mesh(rock[0].geometry));
        // The same crowd every time. The types for this version leave the setting out.
        (on as unknown as { randomFunction: () => number }).randomFunction = r;
        on.build();
        const p = new THREE.Vector3();
        const out = new THREE.Vector3();
        const turn = new THREE.Quaternion();
        const all: THREE.Matrix4[] = [];
        for (let i = 0; i < n * 20 && all.length < n; i++) {
          on.sample(p, out);
          const up = p.y + 0.5;
          // They gather in patches, as they do in photographs.
          if (up < from || up > to || fbm(p.x * 11 + p.z * 7, p.y * 12, seed, 2) < 0.57) continue;
          quat.setFromUnitVectors(UP, out.normalize());
          turn.setFromAxisAngle(UP, r() * Math.PI * 2);
          const s = size * (0.8 + r() * 0.4);
          all.push(
            new THREE.Matrix4().compose(
              p
                .clone()
                .multiplyScalar(height)
                .addScaledVector(out, s * 0.18)
                .setY(p.y * height + height * 0.46),
              quat.clone().multiply(turn),
              new THREE.Vector3(s, s, s),
            ),
          );
        }
        made = parts.map((x) => {
          const m = new THREE.InstancedMesh(x.geometry, wet(x.material.clone()), all.length);
          all.forEach((t, i) => m.setMatrixAt(i, t));
          m.frustumCulled = false;
          return m;
        });
        setMeshes(made);
      })
      .catch(() => undefined);
    return () => {
      live = false;
      for (const m of made) {
        (m.material as THREE.Material).dispose();
        m.dispose();
      }
    };
  }, [height, seed, density, model, size, from, to, each]);
  useFrame(({ camera }) => {
    if (!ref.current) return;
    ref.current.getWorldPosition(at);
    ref.current.visible = Math.hypot(at.x - camera.position.x, at.z - camera.position.z) < CROWD_FAR;
  });
  return (
    <group ref={ref}>
      {meshes.map((m, i) => (
        <primitive key={i} object={m} />
      ))}
    </group>
  );
}

/** How far away smoke can still be seen, in metres. */
const SMOKE_FAR = 55;
/**
 * Mineral smoke from a black smoker. It leaves the chimney as a narrow, fast jet, then slows, spreads and
 * leans with the current. It gives no light of its own: only the lamp shows the billows.
 */
function Smoke({ height, seed, count }: { height: number; seed: number; count: number }) {
  const ref = useRef<THREE.Mesh>(null);
  const geometry = useMemo(() => {
    const g = new THREE.InstancedBufferGeometry();
    const quad = new THREE.PlaneGeometry(1, 1);
    g.index = quad.index;
    g.setAttribute('position', quad.getAttribute('position'));
    const r = rng(seed + 3);
    const a = new Float32Array(count * 4);
    for (let i = 0; i < count; i++) a.set([(i + r()) / count, r(), r(), r()], i * 4);
    g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(a, 4));
    g.instanceCount = count;
    return g;
  }, [seed, count]);
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        uniforms: { ...sea, uWide: { value: height * 0.034 } },
        vertexShader: `attribute vec4 aSeed; uniform float uTime, uWide; varying vec2 vQ; varying vec3 vW; varying vec4 vS; varying float vT;
          void main() {
            float t = fract(aSeed.x + uTime * 0.05);
            float y = 17.0 * pow(t, 0.72);
            float wide = uWide + y * 0.115;
            float a = aSeed.y * 6.2832 + uTime * 0.12 * (aSeed.z - 0.5);
            vec3 c = vec3(cos(a), 0.0, sin(a)) * wide * 0.75 * sqrt(aSeed.w);
            c.x += pow(y, 1.6) * 0.045 + sin(y * 0.55 - uTime * 0.55) * y * 0.035;
            c.z += cos(y * 0.45 - uTime * 0.45) * y * 0.03;
            c.y = y;
            float size = wide * (1.7 + aSeed.z * 0.9);
            float turn = aSeed.w * 6.2832 + uTime * 0.16 * (aSeed.y - 0.5);
            vec2 q = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * position.xy * size;
            vec4 v = modelViewMatrix * vec4(c, 1.0);
            v.xy += q;
            vQ = position.xy * 2.0; vS = vec4(aSeed.xyz * 17.0, turn); vT = t;
            vW = (modelMatrix * vec4(c, 1.0)).xyz;
            gl_Position = projectionMatrix * v;
          }`,
        fragmentShader: `uniform float uTime, uHaze, uLamp; uniform vec3 uAbsorb, uWater, uAim; varying vec2 vQ; varying vec3 vW; varying vec4 vS; varying float vT; ${TONE}
          float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
          float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
          float cloud(vec2 p) { return noise(p) * 0.62 + noise(p * 2.1 + 3.7) * 0.28 + noise(p * 4.3 + 9.1) * 0.1; }
          void main() {
            vec2 p = vQ * 1.7 + vS.xy + uTime * 0.05;
            float n = cloud(p);
            float r = length(vQ) + (n - 0.5) * 1.1;
            float body = smoothstep(0.95, 0.35, r) * smoothstep(1.0, 0.72, length(vQ));
            float a = body * smoothstep(0.0, 0.015, vT) * pow(1.0 - vT, 1.25) * mix(0.92, 0.5, smoothstep(0.0, 0.5, vT));
            if (a < 0.004) discard;
            // Each puff is shaded as a lumpy ball, lit from beside the camera and a little from above.
            float c = cos(vS.w), s = sin(vS.w);
            vec2 up = mat2(c, -s, s, c) * vQ;
            vec2 slope = vec2(cloud(p + vec2(0.12, 0.0)) - n, cloud(p + vec2(0.0, 0.12)) - n) * 3.6;
            float face = clamp(0.6 + 0.34 * up.y + 0.2 * up.x - slope.x * 0.45 - slope.y * 0.55, 0.16, 1.25) * (0.6 + 0.8 * n);
            vec3 v = vW - cameraPosition; float d = length(v);
            float cone = smoothstep(0.76, 0.93, dot(v / max(d, 0.001), uAim));
            vec3 light = vec3(1.0, 0.95, 0.86) * uLamp * cone / pow(max(d, 1.5), 1.7) * 0.45;
            vec3 dust = mix(vec3(0.045, 0.042, 0.04), vec3(0.17, 0.163, 0.15), smoothstep(0.0, 0.7, vT));
            vec3 col = dust * face * (light + uWater * 0.6);
            col = col * exp(-uAbsorb * d) + tone(uWater, v / max(d, 0.001)) * (1.0 - exp(-uHaze * d));
            gl_FragColor = vec4(col, a * smoothstep(0.4, 2.5, d));
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`,
      }),
    [height],
  );
  useEffect(() => () => geometry.dispose(), [geometry]);
  useEffect(() => () => material.dispose(), [material]);
  useFrame(({ camera }) => {
    if (!ref.current) return;
    const p = ref.current.getWorldPosition(at);
    ref.current.visible = Math.hypot(p.x - camera.position.x, p.z - camera.position.z) < SMOKE_FAR;
  });
  return (
    <mesh
      ref={ref}
      geometry={geometry}
      material={material}
      position={[0, height * 0.95, 0]}
      // Drawn after the surface of the sea, which would otherwise cover smoke in front of it.
      renderOrder={2}
      frustumCulled={false}
    />
  );
}
const at = new THREE.Vector3();

/** The bright, wavering layer where fresh water sits on salt water. */
function Shimmer({ y, half }: { y: number; half: number }) {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        side: THREE.DoubleSide,
        depthWrite: false,
        uniforms: { uTime: sea.uTime },
        vertexShader: `uniform float uTime; varying vec3 vP; void main() { vec3 p = position; p.z += sin(p.x * 0.7 + uTime * 0.5) * 0.12 + cos(p.y * 0.9 + uTime * 0.4) * 0.12; vP = p; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
        fragmentShader: `uniform float uTime; varying vec3 vP; void main() { float a = sin(vP.x * 2.1 + sin(vP.y * 1.7 + uTime * 0.6) * 2.0) * cos(vP.y * 2.4 + uTime * 0.3); gl_FragColor = vec4(0.75, 0.95, 0.9, 0.1 + 0.12 * a * a); }`,
      }),
    [],
  );
  return (
    <mesh position={[0, y, 0]} rotation={[-Math.PI / 2, 0, 0]} material={material}>
      <planeGeometry args={[half * 2.4, half * 2.4, 90, 90]} />
    </mesh>
  );
}

/** Drifting specks. In the deep ocean they are marine snow and fall slowly. */
export function Specks({ count, snow }: { count: number; snow: boolean }) {
  const geometry = useMemo(() => {
    const r = rng(9);
    const g = new THREE.BufferGeometry();
    const a = new Float32Array(count * 3);
    for (let i = 0; i < a.length; i++) a[i] = r();
    g.setAttribute('position', new THREE.BufferAttribute(a, 3));
    return g;
  }, [count]);
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        uniforms: { ...sea, uFall: { value: snow ? 0.22 : 0.03 }, uLit: { value: 1 } },
        vertexShader: `uniform float uTime, uFall; varying float vA; void main() { vec3 b = vec3(26.0, 18.0, 26.0); vec3 p = position * b; p.y -= uTime * uFall; p.x += sin(uTime * 0.2 + position.y * 20.0) * 0.4; p = mod(p - cameraPosition, b) - b * 0.5 + cameraPosition; vec4 v = viewMatrix * vec4(p, 1.0); vA = smoothstep(14.0, 4.0, -v.z) * smoothstep(0.4, 1.5, -v.z) * step(p.y, -0.1); gl_PointSize = (1.2 + position.z * 2.4) * 9.0 / -v.z; gl_Position = projectionMatrix * v; }`,
        fragmentShader: `uniform float uLit; uniform vec3 uWater; varying float vA; void main() { float d = smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5)); gl_FragColor = vec4(mix(uWater * 3.0, vec3(0.8, 0.88, 0.85), 0.6) * uLit, d * vA * 0.6); }`,
      }),
    [snow],
  );
  return <points geometry={geometry} material={material} frustumCulled={false} />;
}

/** The surface, seen from below as a bright window and from above as open sea. */
export function Surface({
  site,
  night,
  wind,
  clear = 0,
}: {
  site: Site;
  night: boolean;
  wind: number;
  /** How well things under the water show from above, from 0 to 1. */
  clear?: number;
}) {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.DoubleSide,
        transparent: true,
        uniforms: {
          uTime: sea.uTime,
          uWater: sea.uWater,
          uHaze: sea.uHaze,
          uSky: { value: new THREE.Color() },
          uLow: { value: new THREE.Color() },
          uWind: { value: 1 },
          uSun: { value: 1 },
          uClear: { value: 0 },
        },
        vertexShader: `uniform float uTime, uWind; varying vec3 vP; void main() { vec3 p = (modelMatrix * vec4(position, 1.0)).xyz; p.y += (sin(p.x * 0.35 + uTime * 0.9) + cos(p.z * 0.28 + uTime * 0.7)) * 0.06 * uWind; vP = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
        fragmentShader: `uniform float uTime, uHaze, uWind, uSun, uClear; uniform vec3 uWater, uSky, uLow; varying vec3 vP; ${TONE}
          vec3 wave(vec2 p) { vec2 g = vec2(0.0); float a = 0.1 * uWind; for (int i = 0; i < 9; i++) { float f = float(i); vec2 d = vec2(cos(f * 2.4), sin(f * 2.4)); float w = 0.45 * pow(1.62, f); p += g * 1.5; g += d * cos(dot(p, d) * w + uTime * (0.8 + f * 0.35)) * a; a *= 0.8; } return normalize(vec3(-g.x, 1.0, -g.y)); }
          void main() { vec3 v = vP - cameraPosition; float d = length(v); v /= d; vec3 n = wave(vP.xz); n = normalize(mix(n, vec3(0.0, 1.0, 0.0), smoothstep(8.0, 160.0, d) * 0.85));
            if (cameraPosition.y < vP.y) {
              float c = dot(v, n); float window = smoothstep(0.6, 0.74, c); vec3 deep = tone(uWater, v) * 1.08;
              vec3 sky = mix(uLow, uSky, smoothstep(0.65, 1.0, c)); float sun = pow(max(0.0, dot(normalize(v + (vec3(n.x, 0.0, n.z)) * 0.9), normalize(vec3(0.25, 1.0, -0.35)))), 60.0) * uSun;
              vec3 col = mix(deep, sky, window) + vec3(1.0, 0.97, 0.88) * sun * 1.6; col = mix(col, tone(uWater, v), 1.0 - exp(-uHaze * d)); gl_FragColor = vec4(col, 1.0);
            } else {
              float f = 0.03 + 0.97 * pow(1.0 - max(0.0, dot(-v, n)), 5.0); vec3 r = reflect(v, n); vec3 sky = mix(uLow, uSky, clamp(r.y * 1.6, 0.0, 1.0)); float s = pow(max(0.0, dot(r, normalize(vec3(0.25, 0.7, -0.5)))), 220.0) * uSun;
              vec3 col = mix(uWater * 0.75, sky, f) + vec3(1.0, 0.95, 0.85) * s * 2.0; gl_FragColor = vec4(mix(col, uLow, smoothstep(120.0, 420.0, d)), 0.96 - uClear * (1.0 - f) * smoothstep(70.0, 25.0, d));
            }
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`,
      }),
    [],
  );
  const [high, low] = skyColours(site, night, wind);
  useEffect(() => {
    material.uniforms.uSky.value.set(high);
    material.uniforms.uLow.value.set(low);
    material.uniforms.uWind.value = 0.7 + wind;
    material.uniforms.uSun.value = night ? 0.12 : wind > 1 ? 0.15 : wind > 0.5 ? 0.5 : 1;
    material.uniforms.uClear.value = clear;
  }, [material, high, low, wind, night, clear]);
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} material={material}>
        <planeGeometry args={[900, 900, 60, 60]} />
      </mesh>
      {clear > 0 && <Depths />}
    </>
  );
}
/** How deep the eye reaches from above the water, in metres. */
const SEEN = 9;
/** The dark water below, seen from above through a clear surface. Without it, the sky would show through the sea. */
function Depths() {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        uniforms: { uWater: sea.uWater },
        vertexShader: `varying vec3 vP; void main() { vP = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
        fragmentShader: `uniform vec3 uWater; varying vec3 vP; ${TONE} void main() { gl_FragColor = vec4(tone(uWater, normalize(vP - cameraPosition)), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
      }),
    [],
  );
  useEffect(() => () => material.dispose(), [material]);
  const ref = useRef<THREE.Mesh>(null);
  useFrame(({ camera }) => {
    if (ref.current) ref.current.visible = camera.position.y > 0;
  });
  return (
    <mesh ref={ref} material={material} rotation={[-Math.PI / 2, 0, 0]} position={[0, -SEEN, 0]}>
      <planeGeometry args={[900, 900]} />
    </mesh>
  );
}
export function skyColours(site: Site, night: boolean, wind: number): [string, string] {
  if (night) return ['#0b1a38', '#233a5e'];
  if (wind > 1) return ['#6f7f8c', '#a4b0b6'];
  // Broken cloud on a windy day.
  if (wind > 0.5)
    return {
      sun: ['#6ea3c4', '#cdd9dd'],
      polar: ['#8ea9bb', '#d5dee2'],
      grey: ['#8496a1', '#c0cacd'],
      forest: ['#84a17a', '#c8d0ae'],
    }[site.water.sky] as [string, string];
  return {
    sun: ['#3f9be0', '#cfeaf5'],
    polar: ['#7fb4d9', '#e8f1f5'],
    grey: ['#8fa6b5', '#d3dcdf'],
    forest: ['#8fb87a', '#d9e2b8'],
  }[site.water.sky] as [string, string];
}

/** Shafts of sunlight in shallow water. */
export function Beams({ strength, count }: { strength: { value: number }; count: number }) {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
        uniforms: { uTime: sea.uTime, uStrength: strength },
        vertexShader: `varying vec2 vUv; varying float vS; varying float vD; void main() { vUv = uv; vS = instanceMatrix[3].x + instanceMatrix[3].z; vec4 v = viewMatrix * modelMatrix * instanceMatrix * vec4(position, 1.0); vD = -v.z; gl_Position = projectionMatrix * v; }`,
        fragmentShader: `uniform float uTime, uStrength; varying vec2 vUv; varying float vS; varying float vD; void main() { float e = smoothstep(0.0, 0.5, vUv.x) * smoothstep(1.0, 0.5, vUv.x); float w = 0.55 + 0.45 * sin(uTime * 0.35 + vS * 1.7); gl_FragColor = vec4(vec3(0.7, 0.95, 1.0), e * e * vUv.y * vUv.y * smoothstep(1.0, 0.8, vUv.y) * w * uStrength * smoothstep(1.0, 7.0, vD) * 0.2); }`,
      }),
    [strength],
  );
  const ref = useRef<THREE.InstancedMesh>(null);
  const { camera } = useThree();
  useEffect(() => {
    const r = rng(4);
    const o = new THREE.Object3D();
    for (let i = 0; i < count; i++) {
      o.position.set((r() - 0.5) * 60, -13, (r() - 0.5) * 60);
      o.rotation.set(0.22, r() * Math.PI, 0.12);
      o.scale.set(1.2 + r() * 3.5, 27, 1);
      o.updateMatrix();
      ref.current?.setMatrixAt(i, o.matrix);
    }
    if (ref.current) ref.current.instanceMatrix.needsUpdate = true;
  }, [count]);
  useFrame(() => {
    ref.current?.position.set(
      Math.round(camera.position.x / 30) * 30,
      0,
      Math.round(camera.position.z / 30) * 30,
    );
  });
  return (
    <instancedMesh
      ref={ref}
      key={count}
      args={[undefined, undefined, count]}
      material={material}
      frustumCulled={false}
    >
      <planeGeometry args={[1, 1]} />
    </instancedMesh>
  );
}

/** The open water all around, lighter above than below. */
export function Backdrop() {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        depthTest: false,
        uniforms: { uWater: sea.uWater },
        vertexShader: `varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); }`,
        fragmentShader: `uniform vec3 uWater; varying vec3 vD; ${TONE} void main() { gl_FragColor = vec4(tone(uWater, normalize(vD)), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
      }),
    [],
  );
  const ref = useRef<THREE.Mesh>(null);
  useFrame(({ camera }) => {
    if (ref.current) ref.current.visible = camera.position.y < 0;
  });
  return (
    <mesh ref={ref} material={material} renderOrder={-10} frustumCulled={false}>
      <sphereGeometry args={[50, 48, 32]} />
    </mesh>
  );
}
