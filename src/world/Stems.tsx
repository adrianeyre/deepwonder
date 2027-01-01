import { useEffect, useMemo } from 'react';
import * as THREE from 'three';
import type { Agent } from '../sim/creatures';
import { wet } from './wet';

/** One shoot of seagrass: a round, firm stem with a few flat blades. It is one unit for each unit of the animal. */
function shoot() {
  const at: number[] = [];
  const paint: number[] = [];
  const index: number[] = [];
  const put = (x: number, y: number, z: number, c: THREE.Color) => {
    at.push(x, y, z);
    paint.push(c.r, c.g, c.b);
    return at.length / 3 - 1;
  };
  const low = new THREE.Color('#8b8252');
  const high = new THREE.Color('#5f8a3c');
  const old = new THREE.Color('#8f8a4a');
  const SIDES = 8;
  const RINGS = 9;
  const [bottom, top] = [-1.15, 0.62];
  for (let i = 0; i < RINGS; i++) {
    const t = i / (RINGS - 1);
    const c = low.clone().lerp(high, t);
    for (let k = 0; k < SIDES; k++) {
      const a = (k / SIDES) * Math.PI * 2;
      const n = put(Math.cos(a) * 0.036, bottom + (top - bottom) * t, Math.sin(a) * 0.036 * (1 - 0.6 * t), c);
      const next = k === SIDES - 1 ? n - SIDES + 1 : n + 1;
      if (i < RINGS - 1) index.push(n, n + SIDES, next, next, n + SIDES, next + SIDES);
    }
  }
  for (let b = 0; b < 4; b++) {
    const a = b * 2.4;
    const long = 1.2 + 0.35 * Math.sin(b * 4.1);
    const from = 0.42 + b * 0.05;
    for (let i = 0; i < RINGS; i++) {
      const t = i / (RINGS - 1);
      const out = 0.02 + t * t * (0.22 + 0.06 * (b % 3));
      const wide = 0.028 * Math.sqrt(Math.max(0.02, 1 - t ** 4));
      const c = high.clone().lerp(old, b === 3 ? 0.7 : t * 0.35);
      for (const side of [-1, 1]) {
        const x = Math.cos(a) * out - Math.sin(a) * wide * side;
        const z = Math.sin(a) * out + Math.cos(a) * wide * side;
        const n = put(x, from + long * (t - 0.12 * t * t), z, c);
        if (i < RINGS - 1 && side < 0) index.push(n, n + 2, n + 1, n + 1, n + 2, n + 3);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(paint, 3));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

/** The plant that each animal holds with its tail. These animals stay in one place, so it does too. */
export function Stems({ agents, grip }: { agents: Agent[]; grip: [number, number] }) {
  const mesh = useMemo(() => {
    const material = wet(
      new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, side: THREE.DoubleSide }),
    );
    const m = new THREE.InstancedMesh(shoot(), material, agents.length);
    m.frustumCulled = false;
    const o = new THREE.Object3D();
    agents.forEach((a, i) => {
      const size = a.size * a.scale;
      const [x, z] = [grip[0] * size, grip[1] * size];
      const [c, s] = [Math.cos(a.yaw), Math.sin(a.yaw)];
      o.position.set(a.pos.x + x * c + z * s, a.pos.y, a.pos.z - x * s + z * c);
      o.rotation.set(0, a.id * 1.7, 0);
      o.scale.setScalar(size);
      o.updateMatrix();
      m.setMatrixAt(i, o.matrix);
    });
    return m;
  }, [agents, grip]);
  useEffect(
    () => () => {
      mesh.geometry.dispose();
      (mesh.material as THREE.Material).dispose();
      mesh.dispose();
    },
    [mesh],
  );
  return <primitive object={mesh} />;
}
