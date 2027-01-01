import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useState } from 'react';
import * as THREE from 'three';
import { flight, type Bird } from '../sim/gulls';
import { loadModel, type Part } from './models';
import { sea } from './wet';

/**
 * The model holds its wings straight up. This turns each wing down at the shoulder, and again at the wrist,
 * so that the tip follows the arm. `aWing` holds the angle of the arm and of the tip.
 */
const WING = `
  attribute vec2 aWing;
  vec2 turnBy(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(c * v.x - s * v.y, s * v.x + c * v.y); }
  void wing(inout vec3 p, inout vec3 n) {
    float side = p.x < 0.0 ? -1.0 : 1.0;
    vec2 q = vec2(abs(p.x), p.y), m = vec2(n.x * side, n.y);
    vec2 shoulder = vec2(0.07, -0.27), wrist = vec2(0.24, -0.02);
    float up = q.y - shoulder.y;
    float tip = smoothstep(-0.06, 0.1, q.y - wrist.y) * step(0.12, q.x);
    float arm = smoothstep(0.045, 0.13, q.x) * smoothstep(-0.03, 0.05, up);
    float bend = (aWing.y - aWing.x) * tip;
    q = wrist + turnBy(q - wrist, bend); m = turnBy(m, bend);
    float a = (aWing.x - 0.98) * arm;
    q = shoulder + turnBy(q - shoulder, a); m = turnBy(m, a);
    p.xy = vec2(q.x * side, q.y); n.xy = vec2(m.x * side, m.y);
  }`;

function flapping(material: THREE.MeshStandardMaterial) {
  const m = material.clone();
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${WING}`)
      .replace(
        '#include <beginnormal_vertex>',
        '#include <beginnormal_vertex>\nvec3 winged = position; wing(winged, objectNormal);',
      )
      .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = winged;');
  };
  m.customProgramCacheKey = () => 'gull';
  return m;
}

const at = new THREE.Object3D();
const now: Bird = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, roll: 0, arm: 0, tip: 0 };

/** Seagulls that circle the Boat, beating their wings to climb and gliding on the way down. */
export function Gulls({ count = 8 }: { count?: number }) {
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel('gull', 0)
      .then((p) => live && setParts(p))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);
  const flock = useMemo(() => {
    const wings = new THREE.InstancedBufferAttribute(new Float32Array(count * 2), 2);
    wings.setUsage(THREE.DynamicDrawUsage);
    const meshes = parts.map((p) => {
      const g = p.geometry.clone();
      g.setAttribute('aWing', wings);
      const mesh = new THREE.InstancedMesh(g, flapping(p.material), count);
      mesh.frustumCulled = false;
      return mesh;
    });
    return { wings, meshes };
  }, [parts, count]);
  useEffect(
    () => () => {
      for (const m of flock.meshes) {
        m.geometry.dispose();
        (m.material as THREE.Material).dispose();
        m.dispose();
      }
    },
    [flock],
  );
  useFrame(() => {
    if (!flock.meshes.length) return;
    for (let i = 0; i < count; i++) {
      const b = flight(i, sea.uTime.value, now);
      at.position.set(b.x, b.y, b.z);
      at.rotation.set(b.pitch, b.yaw, b.roll, 'YXZ');
      at.scale.setScalar(1.5);
      at.updateMatrix();
      for (const m of flock.meshes) m.setMatrixAt(i, at.matrix);
      flock.wings.setXY(i, b.arm, b.tip);
    }
    flock.wings.needsUpdate = true;
    for (const m of flock.meshes) m.instanceMatrix.needsUpdate = true;
  });
  return flock.meshes.map((m, i) => <primitive key={i} object={m} dispose={null} />);
}
