import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { site } from '../content';
import { BOAT, thingsAt } from '../content/life';
import { prefersLessMotion, useGame } from '../game/store';
import { Gulls } from './Gulls';
import { HomeShore } from './HomeShore';
import { Prop, Surface, skyColours } from './Place';
import { PaintedSubmarine } from './Painted';
import { paintOf } from './paint';
import { keepAvatar } from '../game/offline';
import { Avatar, useLevel } from './avatar/Avatar';
import { filesFor } from './avatar/outfit';
import { texture } from './models';
import { sea } from './wet';
import { easeZoom, keyFactor, limit, listenZoom } from './zoom';

/** How far the Player has turned their head from the Boat, and how far they have zoomed in. */
interface Look {
  yaw: number;
  pitch: number;
  zoom: number;
}
const NEAR = 5;
const FAR = 0.75;

/** The parts of the page that have nothing on them, where a drag or the wheel moves the view. */
const EMPTY = '.boat, .boat-main, .boat-top, .deck, .title, .backdrop, .backdrop *';

/** Dragging, the wheel, a pinch and the keyboard all turn or zoom the view. */
function useLook() {
  const look = useRef<Look>({ yaw: 0, pitch: 0, zoom: 1 });
  useEffect(() => {
    const l = look.current;
    const root = document.documentElement;
    const empty = (e: Event) => e.target instanceof Element && e.target.matches(EMPTY);
    const turn = (x: number, y: number) => {
      l.yaw += x / l.zoom;
      l.pitch = limit(l.pitch + y / l.zoom, -0.55, 1.15);
    };
    const zoom = (f: number) => {
      const next = limit(l.zoom * f, FAR, NEAR);
      const changed = next !== l.zoom;
      l.zoom = next;
      return changed;
    };
    let from: { id: number; x: number; y: number } | null = null;
    const down = (e: PointerEvent) => {
      if (from) {
        // A second finger pinches, so the first one stops turning the view.
        if (e.pointerType === 'touch') end();
        return;
      }
      if (e.button || !e.isPrimary || !empty(e)) return;
      from = { id: e.pointerId, x: e.clientX, y: e.clientY };
      root.classList.add('looking');
    };
    const move = (e: PointerEvent) => {
      if (from?.id !== e.pointerId) return;
      const speed = 0.0032 * useGame.getState().settings.lookSpeed;
      // Dragging to the right looks to the right, as it does in a Dive.
      turn((from.x - e.clientX) * speed, (from.y - e.clientY) * speed);
      from.x = e.clientX;
      from.y = e.clientY;
    };
    const end = () => {
      from = null;
      root.classList.remove('looking');
    };
    const up = (e: PointerEvent) => {
      if (from?.id === e.pointerId) end();
    };
    const key = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
      const el = e.target as HTMLElement;
      if (el.closest?.('input, textarea, dialog, [role="listbox"]')) return;
      const f = keyFactor(e.key);
      const way = { ArrowLeft: [0.09, 0], ArrowRight: [-0.09, 0], ArrowUp: [0, 0.06], ArrowDown: [0, -0.06] }[
        e.key
      ];
      if (f) zoom(f);
      else if (way) {
        // On a page too long for the screen, the up and down keys still scroll it.
        const page = document.querySelector('.boat, .title');
        if (way[1] && page && page.scrollHeight > page.clientHeight + 1) return;
        const speed = useGame.getState().settings.lookSpeed;
        turn(way[0] * speed, way[1] * speed);
      } else return;
      e.preventDefault();
    };
    // The page lies over the picture, so both are watched from the root of the document.
    const stop = listenZoom(document.body, zoom, empty);
    window.addEventListener('pointerdown', down);
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
    window.addEventListener('pointercancel', up);
    window.addEventListener('blur', end);
    window.addEventListener('keydown', key);
    return () => {
      stop();
      end();
      window.removeEventListener('pointerdown', down);
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', up);
      window.removeEventListener('pointercancel', up);
      window.removeEventListener('blur', end);
      window.removeEventListener('keydown', key);
    };
  }, []);
  return look;
}

/** Blue sky all the way round, with slow clouds and the sun. It meets the sea in one colour. */
function Sky() {
  const material = useMemo(() => {
    const [, low] = skyColours(site('reef'), false, 0);
    return new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uTime: sea.uTime,
        uHigh: { value: new THREE.Color('#1f7cc4') },
        uMid: { value: new THREE.Color('#6fb9e2') },
        uLow: { value: new THREE.Color(low) },
      },
      vertexShader:
        'varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform float uTime; uniform vec3 uHigh, uMid, uLow; varying vec3 vDir;
        float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
        float cloud(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return v; }
        void main() {
          vec3 d = normalize(vDir); float h = max(d.y, 0.0);
          vec3 c = mix(uLow, uMid, smoothstep(0.0, 0.16, h)); c = mix(c, uHigh, smoothstep(0.1, 0.75, h));
          vec3 to = normalize(vec3(0.5, 0.62, -0.6)); float s = max(0.0, dot(d, to));
          vec2 p = d.xz / (h + 0.16) * 1.15 + uTime * vec2(0.006, 0.002);
          float n = cloud(p); float light = clamp((n - cloud(p + to.xz * 0.16)) * 2.4 + 0.72, 0.0, 1.0);
          float k = smoothstep(0.52, 0.74, n) * smoothstep(0.015, 0.16, h);
          c = mix(c, mix(vec3(0.62, 0.72, 0.82), vec3(1.0, 0.99, 0.96), light) * 1.15, k * 0.85);
          c += vec3(1.0, 0.9, 0.7) * (pow(s, 18.0) * 0.16 + pow(s, 1800.0) * 6.0 * (1.0 - k * 0.8));
          gl_FragColor = vec4(c, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }, []);
  useEffect(() => () => material.dispose(), [material]);
  return (
    <mesh material={material} renderOrder={-1} frustumCulled={false}>
      <sphereGeometry args={[700, 48, 24]} />
    </mesh>
  );
}

/** A wooden box for diving gear, as high as a seat. */
function Crate() {
  const wood = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        map: texture('planks-c', true),
        normalMap: texture('planks-n', false),
        roughness: 0.85,
      }),
    [],
  );
  useEffect(() => () => wood.dispose(), [wood]);
  return (
    <group position={[0, 0, -0.06]}>
      <mesh material={wood} position={[0, 0.18, 0]}>
        <boxGeometry args={[0.52, 0.36, 0.36]} />
      </mesh>
      <mesh material={wood} position={[0, 0.375, 0]}>
        <boxGeometry args={[0.56, 0.035, 0.4]} />
      </mesh>
      {[-0.21, 0.21].map((x) => (
        <mesh key={x} material={wood} position={[x, 0.18, 0]}>
          <boxGeometry args={[0.06, 0.36, 0.38]} />
        </mesh>
      ))}
    </group>
  );
}

/** The view from the water beside the Boat. It is also the first thing a Player sees. */
function View({ look }: { look: React.RefObject<Look> }) {
  const { camera, scene } = useThree();
  const boat = useRef<THREE.Group>(null);
  // The head follows the hand smoothly.
  const aim = useRef({ yaw: 0, pitch: 0 });
  useFrame((state, dt) => {
    const still = prefersLessMotion();
    if (!still) sea.uTime.value += Math.min(dt, 0.1);
    const t = sea.uTime.value;
    sea.uUnder.value = 0;
    sea.uSense.value = 0;
    sea.uHaze.value = 0.05;
    sea.uAbsorb.value.set(0.12, 0.05, 0.04);
    sea.uWater.value.set('#0b6a92');
    sea.uCaustic.value = 0;
    scene.background = null;
    const wide = state.viewport.aspect > 1;
    camera.position.set(wide ? 8.5 : 10, 3.1, wide ? 11.5 : 17);
    camera.lookAt(wide ? -1.5 : 0, wide ? 1.5 : -1, 0);
    camera.rotation.reorder('YXZ');
    const k = still ? 1 : 1 - Math.exp(-Math.min(dt, 0.1) * 16);
    aim.current.yaw += (look.current.yaw - aim.current.yaw) * k;
    aim.current.pitch += (look.current.pitch - aim.current.pitch) * k;
    camera.rotation.y += aim.current.yaw;
    camera.rotation.x += aim.current.pitch;
    easeZoom(camera, look.current.zoom, dt);
    if (boat.current) {
      boat.current.position.y = 2.55 + Math.sin(t * 0.7) * 0.1;
      boat.current.rotation.set(Math.sin(t * 0.5) * 0.015, 0.55, Math.sin(t * 0.62) * 0.025);
    }
  });
  const sub = useRef<THREE.Group>(null);
  useFrame(() => {
    if (sub.current) sub.current.position.y = -0.35 + Math.sin(sea.uTime.value * 0.8 + 1) * 0.09;
  });
  const lod = useLevel();
  const gear = useGame((s) => s.profiles.find((p) => p.id === s.current)?.gear);
  const look3d = gear?.look;
  useEffect(() => {
    if (look3d) keepAvatar(filesFor(look3d, [lod]));
  }, [look3d, lod]);
  return (
    <>
      <hemisphereLight args={['#dff1ff', '#4b7f8c', 1.6]} />
      <directionalLight position={[8, 14, 6]} intensity={3} color="#fff1d6" />
      <Sky />
      <group ref={boat}>
        <Prop name="boat" scale={15} plain />
        {thingsAt(BOAT).map((l) => (
          // Seen from across the water, so the middle version is enough. The first page stays quick to load.
          <Prop
            key={l.id}
            name={l.model ?? l.id}
            lod={1}
            position={l.deck!.at}
            rotation={l.deck!.turn}
            scale={l.size.metres}
            plain
          />
        ))}
        {gear && (
          // The whole Avatar shows from the water: it sits on a box on the open deck, or in its own wheelchair.
          <group position={[1.15, -1.6, 3.75]} rotation={[0, -0.35, 0]}>
            {gear.look.chair === 'none' && <Crate />}
            <Avatar look={gear.look} wear="boat" pose="sit" still={prefersLessMotion()} />
          </group>
        )}
      </group>
      <group ref={sub} position={[5.2, -0.35, -4.6]} rotation={[0, 1.2, 0]}>
        <PaintedSubmarine paint={paintOf(gear?.paint)} scale={6} />
      </group>
      <Gulls />
      <HomeShore />
      <Surface site={site('reef')} night={false} wind={0.35} clear={0.5} />
    </>
  );
}
export default function BoatScene({ quiet }: { quiet: boolean }) {
  const look = useLook();
  return (
    <div className="backdrop" aria-hidden="true">
      <Canvas
        dpr={[1, 1.5]}
        frameloop={quiet ? 'demand' : 'always'}
        camera={{ fov: 45, near: 0.1, far: 900 }}
      >
        <View look={look} />
      </Canvas>
    </div>
  );
}
