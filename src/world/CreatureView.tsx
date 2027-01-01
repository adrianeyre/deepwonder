import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { creature, t } from '../content';
import { prefersLessMotion } from '../game/store';
import { look } from './looks';
import { loadModel, type Part } from './models';
import { sea, wet } from './wet';
import { Zoom } from './zoom';

/** One model in clear, bright water. Drag it, or use the arrow keys, to look all round. */
export function Model({
  name,
  id,
  animate = true,
  hologram,
  onReady,
}: {
  name?: string;
  id: string;
  animate?: boolean;
  hologram?: boolean;
  onReady?: () => void;
}) {
  const [parts, setParts] = useState<Part[]>([]);
  const model = name ?? look(id).model ?? id;
  const ready = useRef(onReady);
  useEffect(() => {
    let live = true;
    loadModel(model, 0)
      .then((p) => {
        if (!live) return;
        setParts(p);
        ready.current?.();
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [model]);
  const built = useMemo(() => {
    const l = look(id);
    return parts.map((p) => {
      const g = p.geometry.clone();
      const move = new THREE.BufferAttribute(new Float32Array(g.getAttribute('position').count * 4), 4);
      g.setAttribute('aMove', move);
      const m = wet(p.material.clone(), {
        motion: animate ? l.motion : 'none',
        // Without a plant to hold, a seahorse keeps the natural curl of its tail.
        bend: l.grip ? undefined : l.bend,
        glow: l.glow,
      }) as THREE.MeshStandardMaterial;
      if (hologram) {
        m.transparent = true;
        m.opacity = 0.55;
        m.depthWrite = false;
        // A few models are drawn without lighting, and those have no light of their own to set.
        if (m.isMeshStandardMaterial) {
          m.emissive = new THREE.Color('#38c8e8');
          m.emissiveMap = null;
          m.emissiveIntensity = 0.55;
        } else m.color = new THREE.Color('#7fe0f2');
      }
      return { g, m, move };
    });
  }, [parts, id, animate, hologram]);
  const t0 = useRef(0);
  useFrame((_, dt) => {
    t0.current += dt * (look(id).beat ?? 1) * 3.2;
    if (!animate) return;
    for (const b of built) {
      const a = b.move.array as Float32Array;
      for (let i = 0; i < a.length; i += 4) {
        a[i] = t0.current;
        a[i + 1] = 0.7;
      }
      b.move.needsUpdate = true;
    }
  });
  return built.map((b, i) => <mesh key={i} geometry={b.g} material={b.m} frustumCulled={false} />);
}
export function Clear() {
  const { gl } = useThree();
  useFrame(() => {
    sea.uHaze.value = 0;
    sea.uAbsorb.value.set(0, 0, 0);
    sea.uCaustic.value = 0;
    sea.uUnder.value = 1;
    sea.uSense.value = 0;
  }, -2);
  useEffect(() => {
    gl.toneMappingExposure = 1.15;
  }, [gl]);
  return null;
}
export default function CreatureView({ id }: { id: string }) {
  const c = creature(id);
  const turn = useRef({ y: 0.7, x: 0.12, spin: !prefersLessMotion() });
  const group = useRef<THREE.Group>(null);
  const drag = useRef<{ x: number; y: number } | null>(null);
  return (
    <div
      className="model"
      role="img"
      tabIndex={0}
      aria-label={t('modelOf', { name: c.name })}
      onKeyDown={(e) => {
        const d = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, -0.15], ArrowDown: [0, 0.15] }[
          e.key
        ];
        if (!d) return;
        e.preventDefault();
        turn.current.spin = false;
        turn.current.y += d[0];
        turn.current.x = Math.max(-1, Math.min(1, turn.current.x + d[1]));
      }}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        drag.current = { x: e.clientX, y: e.clientY };
        turn.current.spin = false;
      }}
      onPointerMove={(e) => {
        if (!drag.current) return;
        turn.current.y += (e.clientX - drag.current.x) * 0.01;
        turn.current.x = Math.max(-1, Math.min(1, turn.current.x + (e.clientY - drag.current.y) * 0.01));
        drag.current = { x: e.clientX, y: e.clientY };
      }}
      onPointerUp={() => {
        drag.current = null;
      }}
    >
      <Canvas camera={{ position: [0, 0.15, 1.5], fov: 40, near: 0.01 }} dpr={[1, 2]}>
        <Clear />
        <Zoom />
        <hemisphereLight args={['#e8f6ff', '#5a7a80', 2.1]} />
        <directionalLight position={[2, 4, 3]} intensity={2.6} />
        <Spin turn={turn} group={group}>
          <Model id={id} />
        </Spin>
      </Canvas>
    </div>
  );
}
function Spin({
  turn,
  group,
  children,
}: {
  turn: React.RefObject<{ x: number; y: number; spin: boolean }>;
  group: React.RefObject<THREE.Group | null>;
  children: React.ReactNode;
}) {
  useFrame((_, dt) => {
    if (turn.current.spin) turn.current.y += dt * 0.35;
    group.current?.rotation.set(turn.current.x, turn.current.y, 0, 'XYZ');
  });
  return <group ref={group}>{children}</group>;
}
