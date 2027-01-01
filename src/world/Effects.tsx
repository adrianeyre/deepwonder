import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import type { Dive } from '../game/dive';
import type { Agent } from '../sim/creatures';
import { look } from './looks';
import { sea } from './wet';

type Kind = 'bubble' | 'blow' | 'sand';
const KINDS: Record<Kind, { colour: [number, number, number]; life: number; alpha: number; rise: number }> = {
  bubble: { colour: [0.86, 0.96, 1], life: 1.7, alpha: 0.75, rise: 0.55 },
  blow: { colour: [0.95, 0.98, 1], life: 2.4, alpha: 0.5, rise: 0.5 },
  // It lifts in a soft cloud, then settles slowly, and never sinks through the seabed that the fish eats from.
  sand: { colour: [1, 0.98, 0.93], life: 3.4, alpha: 0.75, rise: -0.05 },
};
const MOST = 420;
/** Seconds that bubbles follow an animal after it dives in. */
const PLUNGE = 2.5;
/** Whales, dolphins and porpoises, whose breath can be seen. */
const blows = (a: Agent) => look(a.creature).motion === 'whale' && a.size > 2;
const trails = (a: Agent) => look(a.creature).motion === 'penguin';

/** Small signs of what an animal is doing: a trail of bubbles, a whale's breath and the sand that a parrotfish makes. */
export function Effects({ dive }: { dive: Pick<Dive, 'agents'> }) {
  const s = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const at = new THREE.BufferAttribute(new Float32Array(MOST * 3), 3).setUsage(THREE.DynamicDrawUsage);
    const paint = new THREE.BufferAttribute(new Float32Array(MOST * 4), 4).setUsage(THREE.DynamicDrawUsage);
    const size = new THREE.BufferAttribute(new Float32Array(MOST), 1).setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', at);
    g.setAttribute('aPaint', paint);
    g.setAttribute('aSize', size);
    const m = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { ...sea, uHigh: { value: 700 } },
      vertexShader: `attribute vec4 aPaint; attribute float aSize; uniform float uHaze, uHigh, uUnder; varying vec4 vPaint; varying float vHard; void main() { vec4 v = viewMatrix * vec4(position, 1.0); float d = -v.z; vHard = step(aSize, 0.0); vPaint = aPaint; vPaint.a *= mix(1.0, exp(-uHaze * d), uUnder) * smoothstep(0.2, 0.9, d); gl_PointSize = min(260.0, abs(aSize) * uHigh * projectionMatrix[1][1] / max(0.2, d)); gl_Position = projectionMatrix * v; }`,
      // A bubble is a bright rim round clear air. Sand and breath are soft clouds.
      fragmentShader: `varying vec4 vPaint; varying float vHard; uniform vec3 uWater; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; if (r > 1.0) discard; float soft = (1.0 - r) * (1.0 - r); float rim = smoothstep(0.45, 0.9, r) * smoothstep(1.0, 0.92, r) + 0.18 + 0.7 * smoothstep(0.3, 0.0, length(gl_PointCoord - vec2(0.36, 0.34))); gl_FragColor = vec4(vPaint.rgb * (0.35 + 0.65 * clamp(dot(uWater, vec3(1.4)), 0.0, 1.0)), vPaint.a * mix(soft, rim, vHard)); }`,
    });
    return {
      g,
      m,
      at,
      paint,
      size,
      kind: Array.from({ length: MOST }, (): Kind => 'bubble'),
      age: new Float32Array(MOST).fill(99),
      big: new Float32Array(MOST),
      vel: new Float32Array(MOST * 3),
      next: 0,
      due: new Map<number, number>(),
      /** How high each leaping animal was a moment ago. */
      height: new Map<number, number>(),
      /** Seconds for which an animal that dived in still trails bubbles. */
      plunge: new Map<number, number>(),
    };
  }, []);
  useFrame(({ gl, camera }, raw) => {
    const dt = Math.min(raw, 0.1);
    s.m.uniforms.uHigh.value = gl.domElement.height * 0.5;
    const add = (kind: Kind, x: number, y: number, z: number, big: number, spread: number, up = 0) => {
      const i = s.next;
      s.next = (i + 1) % MOST;
      const j = () => (Math.random() - 0.5) * spread;
      s.kind[i] = kind;
      s.age[i] = 0;
      s.big[i] = big;
      s.at.setXYZ(i, x + j(), y + j() * 0.5, z + j());
      s.vel.set([j() * 0.4, up, j() * 0.4], i * 3);
    };
    for (const a of dive.agents) {
      const was = s.height.get(a.id);
      if (a.doing === 'leap') {
        s.height.set(a.id, a.pos.y);
        // It breaks the surface: spray above, and a cloud of bubbles below when it dives in.
        if (was !== undefined && was > 0 !== a.pos.y > 0) {
          const big = Math.min(3, a.size * a.scale);
          for (let n = 0; n < 7; n++)
            add('blow', a.pos.x, 0.12, a.pos.z, 0.1 + big * 0.12, 0.4 + big * 0.5, 0.8 + Math.random() * 1.6);
          if (a.pos.y <= 0) {
            for (let n = 0; n < 16; n++)
              add('bubble', a.pos.x, -0.5, a.pos.z, 0.03 + Math.random() * 0.07, 0.4 + big * 0.5, -1.4);
            s.plunge.set(a.id, PLUNGE);
          }
        }
      } else if (was !== undefined) s.height.delete(a.id);
      const plunge = (s.plunge.get(a.id) ?? 0) - dt;
      if (plunge > 0) s.plunge.set(a.id, plunge);
      else s.plunge.delete(a.id);
      const trail = (trails(a) || plunge > 0) && a.pos.y < -0.2;
      const blow = blows(a) && a.doing === 'surface' && a.timer <= 4 && a.timer > 2.6;
      const sand = a.doing === 'sand';
      // Crumbs of coral and algae round the beak of an animal that scrapes the reef.
      const bite = a.spec.eats === 'coral' && a.doing === 'feed' && a.descent === 0;
      if (!trail && !blow && !sand && !bite) continue;
      const d = Math.hypot(a.pos.x - camera.position.x, a.pos.z - camera.position.z);
      if (d > (blow ? 90 : 30)) continue;
      const left = (s.due.get(a.id) ?? 0) - dt;
      if (left > 0) {
        s.due.set(a.id, left);
        continue;
      }
      const long = a.size * a.scale;
      const sin = Math.sin(a.yaw);
      const cos = Math.cos(a.yaw);
      if (blow) {
        s.due.set(a.id, 0.05);
        // The blowhole is on top of the head. A cloud of mist stands over it, and foam lies on the water.
        const x = a.pos.x - sin * long * 0.32;
        const z = a.pos.z - cos * long * 0.32;
        add('blow', x, 0.3, z, 0.25 + long * 0.05, long * 0.03, 1.2 + long * 0.22);
        add('bubble', x, -0.25, z, 0.05 + Math.random() * 0.06, long * 0.16);
      } else if (trail) {
        s.due.set(a.id, 0.07);
        // Air squeezed out of the feathers as it swims.
        add(
          'bubble',
          a.pos.x + sin * long * 0.45,
          a.pos.y,
          a.pos.z + cos * long * 0.45,
          0.02 + Math.random() * 0.045,
          0.16,
        );
      } else if (bite) {
        s.due.set(a.id, 0.42);
        const reach = long * 0.47;
        for (let n = 0; n < 3; n++)
          add('sand', a.pos.x - sin * reach, a.pos.y - long * 0.2, a.pos.z - cos * reach, 0.035, 0.06, 0.12);
      } else {
        s.due.set(a.id, 0.07);
        // What it cannot use comes out at the other end as fine, white sand.
        add(
          'sand',
          a.pos.x + sin * long * 0.4,
          a.pos.y + long * 0.08,
          a.pos.z + cos * long * 0.4,
          0.07 + Math.random() * 0.09,
          0.08,
          0.4,
        );
      }
    }
    for (let i = 0; i < MOST; i++) {
      const k = KINDS[s.kind[i]];
      const age = (s.age[i] += dt);
      if (age > k.life) {
        s.paint.setW(i, 0);
        s.size.setX(i, 0);
        continue;
      }
      const t = age / k.life;
      const slow = Math.exp(-1.8 * dt);
      for (let n = 0; n < 3; n++) s.vel[i * 3 + n] *= slow;
      const y = s.at.getY(i) + (s.vel[i * 3 + 1] + k.rise * (s.kind[i] === 'blow' ? 1 - t * 1.6 : 1)) * dt;
      s.at.setXYZ(i, s.at.getX(i) + s.vel[i * 3] * dt, y, s.at.getZ(i) + s.vel[i * 3 + 2] * dt);
      // Bubbles end at the surface.
      const gone = s.kind[i] === 'bubble' && y > -0.03;
      s.paint.setXYZW(i, ...k.colour, gone ? 0 : k.alpha * Math.min(1, (1 - t) * 2.2));
      // A size below zero marks a clear bubble for the shader.
      s.size.setX(i, s.kind[i] === 'bubble' ? -s.big[i] : s.big[i] * (1 + t * 2.4));
    }
    s.at.needsUpdate = s.paint.needsUpdate = s.size.needsUpdate = true;
  });
  return <points geometry={s.g} material={s.m} frustumCulled={false} renderOrder={3} />;
}

/** A ring round the animal that is being Scanned, so that it is clear which one it is when several are in view. */
export function ScanRing({ dive }: { dive: Dive }) {
  const ref = useRef<THREE.Group>(null);
  useFrame(({ camera }) => {
    const g = ref.current;
    if (!g) return;
    const a = dive.scan.progress > 0 ? dive.agents.find((x) => x.id === dive.scan.target) : undefined;
    g.visible = !!a && !dive.returning;
    if (!a) return;
    g.position.set(a.pos.x, a.pos.y, a.pos.z);
    g.quaternion.copy(camera.quaternion);
    const d = g.position.distanceTo(camera.position);
    // Never smaller than a thumb on the screen, and never larger than the view.
    g.scale.setScalar(Math.min(d * 0.42, Math.max(d * 0.045, a.size * a.scale * 0.62)));
  });
  return (
    <group ref={ref} visible={false}>
      {(
        [
          ['#06222e', 0.965, 1.035, 0.45],
          ['#ffffff', 0.985, 1.015, 0.85],
        ] as const
      ).map(([colour, from, to, opacity], i) => (
        <mesh key={colour} renderOrder={10 + i}>
          <ringGeometry args={[from, to, 64]} />
          <meshBasicMaterial
            color={colour}
            transparent
            opacity={opacity}
            depthTest={false}
            depthWrite={false}
            toneMapped={false}
          />
        </mesh>
      ))}
    </group>
  );
}
