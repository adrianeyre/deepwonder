import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useRef, useState, type RefObject } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { prefersLessMotion } from '../game/store';
import { awardFile, type AwardId } from '../ui/award-files';
import { Zoom } from './zoom';

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

/** Frees everything that one model put on the graphics card. */
function release(model: THREE.Object3D) {
  model.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    (o.geometry as THREE.BufferGeometry).dispose();
    const m = o.material as THREE.Material;
    for (const v of Object.values(m)) if (v instanceof THREE.Texture) v.dispose();
    m.dispose();
  });
}

/** A Badge or an Upgrade as a model. Drag it, or use the arrow keys, to look all round. */
export default function AwardView({
  id,
  label,
  turn,
  setTurn,
  low,
  onReady,
}: {
  id: AwardId;
  label: string;
  turn: number;
  setTurn: (f: (x: number) => number) => void;
  low: boolean;
  onReady: () => void;
}) {
  const [model, setModel] = useState<THREE.Group | null>(null);
  const tilt = useRef(0.1);
  const from = useRef<{ x: number; y: number } | null>(null);
  const ready = useRef(onReady);
  useEffect(() => {
    let live = true;
    let made: THREE.Group | null = null;
    const load = (kind: 'lod0.glb' | 'lod1.glb') => loader.loadAsync(awardFile(id, kind));
    // Only the light one is kept for playing without a connection.
    (low ? load('lod1.glb') : load('lod0.glb').catch(() => load('lod1.glb')))
      .then(({ scene }) => {
        if (!live) return release(scene);
        scene.traverse((o) => {
          if (!(o instanceof THREE.Mesh)) return;
          const m = o.material as THREE.MeshStandardMaterial;
          for (const x of [m.map, m.normalMap, m.roughnessMap]) if (x) x.anisotropy = 8;
        });
        made = scene;
        setModel(scene);
      })
      // The picture stays when there is no model.
      .catch(() => undefined);
    return () => {
      live = false;
      if (made) release(made);
    };
  }, [id, low]);
  const lean = (d: number) => {
    tilt.current = Math.max(-1, Math.min(1, tilt.current + d));
  };
  return (
    <div
      className="model"
      role="img"
      tabIndex={0}
      aria-label={label}
      onKeyDown={(e) => {
        const d = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, -0.15], ArrowDown: [0, 0.15] }[
          e.key
        ];
        if (!d) return;
        e.preventDefault();
        setTurn((x) => x + d[0]);
        lean(d[1]);
      }}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        from.current = { x: e.clientX, y: e.clientY };
      }}
      onPointerMove={(e) => {
        const f = from.current;
        if (!f) return;
        from.current = { x: e.clientX, y: e.clientY };
        setTurn((x) => x + (e.clientX - f.x) * 0.01);
        lean((e.clientY - f.y) * 0.01);
      }}
      onPointerUp={() => (from.current = null)}
      onPointerCancel={() => (from.current = null)}
    >
      <Canvas dpr={low ? 1 : [1, 2]} camera={{ position: [0, 0, 5.8], fov: 24, near: 0.1, far: 30 }}>
        <Studio />
        <Zoom />
        {model && (
          <Turned turn={turn} tilt={tilt} ready={ready}>
            <primitive object={model} />
          </Turned>
        )}
      </Canvas>
    </div>
  );
}

/** Where each soft light is, its width and height, and how bright it is. tools/awards/lib.py has the same ones. */
const LIGHTS: [at: [number, number, number], wide: number, tall: number, power: number, colour: string][] = [
  [[-3.2, 3.6, 4.2], 3, 3, 15, '#fff3e4'],
  [[4.2, 1.2, 3.2], 1.2, 4.5, 11, '#e2f1ff'],
  [[0, 5, -1], 5, 1.6, 10, '#ffffff'],
  [[-4.5, -0.5, -1.5], 1.2, 4, 11, '#c4e6ff'],
  [[0, -4, 3], 4, 1, 5, '#ffe9d0'],
];
/** Metal and enamel need something to reflect, so the model stands in a photographer's studio. */
function Studio() {
  const { gl, scene } = useThree();
  useEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = 0.85;
    const room = new THREE.Scene();
    room.background = new THREE.Color('#4a5a66');
    const panel = new THREE.PlaneGeometry(1, 1);
    const made = LIGHTS.map(([at, wide, tall, power, colour]) => {
      const m = new THREE.MeshBasicMaterial({
        color: new THREE.Color(colour).multiplyScalar(power),
        side: THREE.DoubleSide,
      });
      const o = new THREE.Mesh(panel, m);
      o.position.set(...at);
      o.scale.set(wide, tall, 1);
      o.lookAt(0, 0, 0);
      room.add(o);
      return m;
    });
    const maker = new THREE.PMREMGenerator(gl);
    const light = maker.fromScene(room, 0.015);
    scene.environment = light.texture;
    maker.dispose();
    panel.dispose();
    for (const m of made) m.dispose();
    return () => {
      scene.environment = null;
      light.dispose();
    };
  }, [gl, scene]);
  return <directionalLight position={[-3.2, 3.6, 4.2]} intensity={1.6} color="#fff3e4" />;
}

function Turned({
  turn,
  tilt,
  ready,
  children,
}: {
  turn: number;
  tilt: RefObject<number>;
  ready: RefObject<() => void>;
  children: React.ReactNode;
}) {
  const ref = useRef<THREE.Group>(null);
  const now = useRef({ y: turn, x: tilt.current, t: 0 });
  useEffect(() => ready.current(), [ready]);
  useFrame((_, dt) => {
    const n = now.current;
    const still = prefersLessMotion();
    const k = still ? 1 : 1 - Math.exp(-Math.min(dt, 0.1) * 12);
    n.y += (turn - n.y) * k;
    n.x += (tilt.current - n.x) * k;
    // It sways a little, so that light runs over the metal, and always comes back to its front.
    if (!still) n.t += Math.min(dt, 0.1);
    ref.current?.rotation.set(n.x, n.y + 0.22 + Math.sin(n.t * 0.7) * (still ? 0 : 0.3), 0, 'XYZ');
  });
  return <group ref={ref}>{children}</group>;
}
