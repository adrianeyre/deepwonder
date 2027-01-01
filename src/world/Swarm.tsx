import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { rng } from '../sim/math';
import type { Agent } from '../sim/creatures';
import { Cone } from './cone';
import { wet } from './wet';

/** How far from its animal each small picture can be, in metres. */
const SPREAD = 1.15;
/** Nearer than this, the full models are enough, and a flat picture would show. */
const NEAREST = 1.1;
/** Width over height of a Logbook picture. */
const SHAPE = 4 / 3;
const TILT = 0.12;
/** Never smaller on the screen than this share of its distance, so that a far swarm still shows as a cloud. */
const LEAST = 0.0055;

/**
 * Fills a swarm out to thousands. Each animal of the simulation has many more round it, and each of those is only
 * a small picture that turns to face the camera, so a cloud of them costs less than a handful of full models.
 */
export function Swarm({
  id,
  agents,
  each,
  range,
}: {
  id: string;
  agents: Agent[];
  each: number;
  /** Past this, in metres, the water hides everything. */
  range: number;
}) {
  const [view] = useState(() => new Cone());
  const ref = useRef<THREE.InstancedMesh>(null);
  const { geometry, material, offsets } = useMemo(() => {
    const map = new THREE.TextureLoader().load(`${import.meta.env.BASE_URL}thumbs/${id}.webp`);
    map.colorSpace = THREE.SRGBColorSpace;
    const r = rng(agents.length + each);
    const offsets = new Float32Array(agents.length * each * 4);
    for (let i = 0; i < offsets.length; i += 4) {
      // Thickest close to the animal, and thinner further out.
      const d = SPREAD * Math.cbrt(r());
      const turn = r() * Math.PI * 2;
      const up = r() * 2 - 1;
      const flat = Math.sqrt(1 - up * up);
      offsets.set([Math.cos(turn) * flat * d, up * d * 0.7, Math.sin(turn) * flat * d, r()], i);
    }
    const geometry = new THREE.PlaneGeometry(1, 1 / SHAPE);
    // Lit from above, like the animals themselves, whichever way the picture faces.
    geometry.setAttribute(
      'normal',
      new THREE.Float32BufferAttribute([0, 1, 0.3].concat([0, 1, 0.3], [0, 1, 0.3], [0, 1, 0.3]), 3),
    );
    // Small copies of the picture are faint, so the limit is low. Otherwise they would vanish with distance.
    const material = wet(new THREE.MeshLambertMaterial({ map, alphaTest: 0.12, side: THREE.DoubleSide }));
    // Both sides of the picture are lit from above. Without this, the ones seen from behind would be black.
    const under = material.onBeforeCompile.bind(material);
    material.onBeforeCompile = (shader, gl) => {
      under(shader, gl);
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <normal_fragment_begin>',
        '#include <normal_fragment_begin>\nnormal = normalize(vNormal);',
      );
    };
    material.customProgramCacheKey = () => 'swarm';
    return {
      geometry,
      material,
      offsets,
    };
  }, [id, agents, each]);
  useEffect(
    () => () => {
      geometry.dispose();
      (material as THREE.MeshLambertMaterial).map?.dispose();
      material.dispose();
    },
    [geometry, material],
  );
  useFrame(({ camera, clock, gl }) => {
    const mesh = ref.current;
    if (!mesh) return;
    const m = mesh.instanceMatrix.array as Float32Array;
    const c = camera.position;
    const t = clock.elapsedTime;
    let n = 0;
    view.look(camera, 0, gl.xr.isPresenting);
    agents.forEach((a, i) => {
      if (a.gone || Math.hypot(a.pos.x - c.x, a.pos.y - c.y, a.pos.z - c.z) > range + SPREAD) return;
      if (!view.sees(a.pos.x, a.pos.y, a.pos.z, SPREAD + 0.5)) return;
      // The picture faces left, so its right side points back along the way that the animal swims.
      const bx = Math.sin(a.yaw);
      const bz = Math.cos(a.yaw);
      for (let k = 0; k < each; k++) {
        const o = (i * each + k) * 4;
        const seed = offsets[o + 3];
        const x = a.pos.x + offsets[o] + Math.sin(t * 0.7 + seed * 40) * 0.09;
        const y = Math.min(-0.15, a.pos.y + offsets[o + 1] + Math.sin(t * 1.3 + seed * 90) * 0.05);
        const z = a.pos.z + offsets[o + 2] + Math.cos(t * 0.6 + seed * 60) * 0.09;
        const dx = c.x - x;
        const dy = c.y - y;
        const dz = c.z - z;
        const far = Math.hypot(dx, dy, dz);
        if (far < NEAREST) continue;
        // Its length lies along the way it swims, tilted a little, and it rolls round that line towards the camera.
        const tilt = (seed - 0.5) * 2 * TILT;
        const flat = Math.sqrt(1 - tilt * tilt);
        const rx = bx * flat;
        const rz = bz * flat;
        let ux = dy * rz - dz * tilt;
        let uy = dz * rx - dx * rz;
        let uz = dx * tilt - dy * rx;
        const l = (uy < 0 ? -1 : 1) / (Math.hypot(ux, uy, uz) || 1);
        ux *= l;
        uy *= l;
        uz *= l;
        const s = Math.max(a.size * a.scale, far * LEAST) * (0.8 + seed * 0.35);
        const e = n++ * 16;
        m[e] = rx * s;
        m[e + 1] = tilt * s;
        m[e + 2] = rz * s;
        m[e + 4] = ux * s;
        m[e + 5] = uy * s;
        m[e + 6] = uz * s;
        m[e + 8] = (tilt * uz - rz * uy) * s;
        m[e + 9] = (rz * ux - rx * uz) * s;
        m[e + 10] = (rx * uy - tilt * ux) * s;
        m[e + 12] = x;
        m[e + 13] = y;
        m[e + 14] = z;
        m[e + 15] = 1;
      }
    });
    mesh.count = n;
    mesh.visible = n > 0;
    mesh.instanceMatrix.clearUpdateRanges();
    mesh.instanceMatrix.addUpdateRange(0, n * 16);
    mesh.instanceMatrix.needsUpdate = true;
  });
  return <instancedMesh ref={ref} args={[geometry, material, agents.length * each]} frustumCulled={false} />;
}
