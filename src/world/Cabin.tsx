import { useThree } from '@react-three/fiber';
import { useEffect, useMemo } from 'react';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

/** Draws a picture for a material. `colour` pictures are seen, and the others give shape or shine. */
function drawn(size: number, draw: (g: CanvasRenderingContext2D, s: number) => void, colour = true) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  draw(c.getContext('2d')!, size);
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 4;
  if (colour) map.colorSpace = THREE.SRGBColorSpace;
  return map;
}
/** The same marks every time, so that the cabin never changes between Dives. */
const dice = (seed: number) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
};
const brushed = () =>
  drawn(
    512,
    (g, s) => {
      const r = dice(7);
      g.fillStyle = '#8c8c8c';
      g.fillRect(0, 0, s, s);
      for (let i = 0; i < 2600; i++) {
        const v = 95 + r() * 110;
        g.strokeStyle = `rgba(${v},${v},${v},.35)`;
        const y = r() * s;
        const x = r() * s;
        g.beginPath();
        g.moveTo(x, y);
        g.lineTo(x + 40 + r() * 160, y);
        g.stroke();
      }
    },
    false,
  );
const grain = (step: number) =>
  drawn(
    512,
    (g, s) => {
      const r = dice(11);
      g.fillStyle = '#808080';
      g.fillRect(0, 0, s, s);
      for (let y = 0; y < s; y += step)
        for (let x = 0; x < s; x += step) {
          const v = 80 + r() * 100;
          g.fillStyle = `rgb(${v},${v},${v})`;
          g.beginPath();
          g.ellipse(x + r() * step, y + r() * step, step * 0.55, step * 0.45, r() * 3, 0, 7);
          g.fill();
        }
    },
    false,
  );

/** The face of a round instrument. The hands stay still, because the Player reads the real numbers on the screen. */
const dial = (face: string, ink: string, hand: string, angle: number) =>
  drawn(256, (g, s) => {
    const m = s / 2;
    g.fillStyle = face;
    g.fillRect(0, 0, s, s);
    g.translate(m, m);
    g.strokeStyle = g.fillStyle = ink;
    for (let i = 0; i <= 40; i++) {
      const a = ((i / 40) * 270 - 225) * (Math.PI / 180);
      const big = i % 5 === 0;
      g.lineWidth = big ? 5 : 2;
      g.beginPath();
      g.moveTo(Math.cos(a) * 108, Math.sin(a) * 108);
      g.lineTo(Math.cos(a) * (big ? 86 : 97), Math.sin(a) * (big ? 86 : 97));
      g.stroke();
      if (!big) continue;
      g.font = '600 20px sans-serif';
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText(String(i / 5), Math.cos(a) * 67, Math.sin(a) * 67);
    }
    g.rotate(angle);
    g.fillStyle = hand;
    g.beginPath();
    g.moveTo(-5, 18);
    g.lineTo(0, -88);
    g.lineTo(5, 18);
    g.fill();
    g.beginPath();
    g.arc(0, 0, 11, 0, 7);
    g.fill();
  });
/** A calm screen for the modern cabin: a depth curve, bars and rings. No words, so nothing needs translating. */
const display = (kind: number) =>
  drawn(256, (g, s) => {
    g.fillStyle = '#04161f';
    g.fillRect(0, 0, s, s);
    g.strokeStyle = 'rgba(120,200,230,.18)';
    for (let i = 16; i < s; i += 32) {
      g.strokeRect(i, 0, 0.5, s);
      g.strokeRect(0, i, s, 0.5);
    }
    g.lineWidth = 5;
    g.strokeStyle = '#7fe0f2';
    g.fillStyle = '#7fe0f2';
    if (kind === 0) {
      g.beginPath();
      for (let x = 12; x < s - 12; x += 4)
        g.lineTo(x, 90 + Math.sin(x * 0.03) * 34 + Math.sin(x * 0.081) * 12 + x * 0.25);
      g.stroke();
    } else if (kind === 1) {
      for (let i = 0; i < 7; i++) {
        const h = 40 + ((i * 53) % 110);
        g.fillStyle = i === 4 ? '#ffd25a' : '#4fb4cc';
        g.fillRect(24 + i * 31, s - 30 - h, 19, h);
      }
    } else {
      for (const r of [30, 62, 94]) {
        g.beginPath();
        g.arc(s / 2, s / 2, r, 0, 7);
        g.stroke();
      }
      g.fillStyle = '#ffd25a';
      g.beginPath();
      g.arc(s / 2 + 44, s / 2 - 38, 9, 0, 7);
      g.fill();
    }
  });

type Kind = 'classic' | 'brass' | 'modern';
/** Real materials for each cabin. They carry their own light, so the cabin looks the same at any depth. */
function materials(kind: Kind, paint: string, light: THREE.Texture) {
  const make = (o: THREE.MeshPhysicalMaterialParameters) =>
    new THREE.MeshPhysicalMaterial({ envMap: light, envMapIntensity: 0.55, ...o });
  const lines = brushed();
  const pebble = grain(9);
  const fine = grain(4);
  const wood = () => {
    const load = new THREE.TextureLoader();
    const at = (f: string) => {
      const m = load.load(`${import.meta.env.BASE_URL}textures/${f}.webp`);
      m.wrapS = m.wrapT = THREE.RepeatWrapping;
      m.repeat.set(1.6, 0.5);
      return m;
    };
    const map = at('planks-c');
    map.colorSpace = THREE.SRGBColorSpace;
    return make({
      map,
      normalMap: at('planks-n'),
      color: '#b8714a',
      roughness: 0.38,
      clearcoat: 0.7,
      clearcoatRoughness: 0.2,
    });
  };
  const trim = make({ color: paint, roughness: 0.35, clearcoat: 0.6 });
  if (kind === 'brass') {
    const brass = make({ color: '#c79a4b', metalness: 1, roughness: 0.3, roughnessMap: lines });
    return {
      frame: brass,
      detail: make({ color: '#e0b765', metalness: 1, roughness: 0.18 }),
      desk: wood(),
      pad: make({ color: '#5b2c1c', roughness: 0.62, bumpMap: pebble, bumpScale: 1.4 }),
      faces: [0.4, -1.1, 1.3, 2].map((a) => dial('#f3e7c8', '#2e2417', '#8c1f14', a)),
      trim,
    };
  }
  if (kind === 'modern')
    return {
      frame: make({ color: '#e9eeee', roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.12 }),
      detail: make({ color: '#20292d', roughness: 0.4, metalness: 0.4 }),
      desk: make({ color: '#0a1114', roughness: 0.08, clearcoat: 1 }),
      pad: make({ color: '#6f7d84', roughness: 0.95, bumpMap: fine, bumpScale: 1.1, sheen: 0.6 }),
      faces: [0, 1, 2].map(display),
      trim,
    };
  return {
    frame: make({ color: '#74838b', metalness: 0.35, roughness: 0.5, bumpMap: pebble, bumpScale: 0.25 }),
    detail: make({ color: '#c3ccd0', metalness: 1, roughness: 0.32, roughnessMap: lines }),
    desk: make({ color: '#4d5c64', metalness: 0.25, roughness: 0.58, bumpMap: pebble, bumpScale: 0.3 }),
    pad: make({ color: '#15191b', roughness: 0.85, bumpMap: fine, bumpScale: 0.8 }),
    faces: [0.4, -1.1, 1.3, 2].map((a) => dial('#10181c', '#e6f4f2', '#ff9d3c', a)),
    trim,
  };
}

/** A tube through points, for pipes, rails and padding. */
const tube = (points: [number, number, number][], r: number) =>
  new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))), 48, r, 14);
const arc = (radius: number, from: number, to: number, r: number, z = 0) =>
  tube(
    Array.from({ length: 13 }, (_, i) => {
      const a = from + ((to - from) * i) / 12;
      return [Math.cos(a) * radius, Math.sin(a) * radius, z];
    }),
    r,
  );
const TILT = -0.75;

/** Everything that can be seen around the window from the seat. It stays at the edge and never covers the view. */
export function Cabin({ interior, paint }: { interior: string; paint: string }) {
  const kind: Kind = interior === 'brass' || interior === 'modern' ? interior : 'classic';
  const { gl } = useThree();
  const light = useMemo(() => {
    const p = new THREE.PMREMGenerator(gl);
    const room = new RoomEnvironment();
    const map = p.fromScene(room, 0.03).texture;
    room.dispose();
    p.dispose();
    return map;
  }, [gl]);
  const m = useMemo(() => materials(kind, paint, light), [kind, paint, light]);
  const faces = useMemo(
    () => m.faces.map((map) => new THREE.MeshBasicMaterial({ map, toneMapped: false, color: '#c9c9c9' })),
    [m],
  );
  const shapes = useMemo(
    () => ({
      pad: arc(1.0, Math.PI * 1.17, Math.PI * 1.83, 0.034, 0.075),
      left: arc(1.17, Math.PI * 0.72, Math.PI * 1.12, 0.022, 0.05),
      right: arc(1.17, -Math.PI * 0.12, Math.PI * 0.28, 0.022, 0.05),
      // Panels on the rim, low on each side, where they can be seen from the seat.
      low: [
        arc(1.0, -Math.PI * 0.33, -Math.PI * 0.08, 0.092, 0.02),
        arc(1.0, Math.PI * 1.08, Math.PI * 1.33, 0.092, 0.02),
      ],
      strip: arc(0.965, Math.PI * 0.2, Math.PI * 0.8, 0.007, 0.06),
    }),
    [],
  );
  useEffect(() => () => light.dispose(), [light]);
  useEffect(
    () => () => {
      for (const x of [m.frame, m.detail, m.desk, m.pad, m.trim]) {
        for (const k of ['map', 'normalMap', 'roughnessMap', 'bumpMap'] as const) x[k]?.dispose();
        x.dispose();
      }
      for (const f of faces) {
        f.map?.dispose();
        f.dispose();
      }
    },
    [m, faces],
  );
  useEffect(
    () => () =>
      Object.values(shapes)
        .flat()
        .forEach((g) => g.dispose()),
    [shapes],
  );
  const modern = kind === 'modern';
  const dials = modern ? [-0.36, 0, 0.36] : [-0.48, -0.29, 0.29, 0.48];
  return (
    <group>
      <mesh material={m.frame}>
        <torusGeometry args={[1.07, modern ? 0.1 : 0.085, 32, 128]} />
      </mesh>
      <mesh material={m.trim} position={[0, 0, 0.03]}>
        <torusGeometry args={[0.985, 0.012, 12, 128]} />
      </mesh>
      {!modern &&
        Array.from({ length: kind === 'brass' ? 16 : 24 }, (_, i, all = kind === 'brass' ? 16 : 24) => {
          const a = ((i + 0.5) / all) * Math.PI * 2;
          return (
            <mesh
              key={i}
              material={m.detail}
              position={[Math.cos(a) * 1.05, Math.sin(a) * 1.05, 0.083]}
              rotation={[Math.PI / 2, a * 3, 0]}
            >
              {/* Six-sided bolts, or the round rivets of an old brass helmet. */}
              {kind === 'brass' ? (
                <sphereGeometry args={[0.019, 18, 12]} />
              ) : (
                <cylinderGeometry args={[0.016, 0.018, 0.016, 6]} />
              )}
            </mesh>
          );
        })}
      {modern && (
        <mesh geometry={shapes.strip}>
          <meshBasicMaterial color="#8fd3ff" toneMapped={false} />
        </mesh>
      )}
      {!modern && (
        <>
          <mesh geometry={shapes.left} material={m.detail} />
          <mesh geometry={shapes.right} material={m.detail} />
        </>
      )}
      <mesh geometry={shapes.pad} material={m.pad} />
      {shapes.low.map((g, side) => (
        <group key={side}>
          <mesh geometry={g} material={m.desk} />
          <mesh
            material={m.detail}
            position={[Math.cos(Math.PI * 0.08) * (side ? -1 : 1), -Math.sin(Math.PI * 0.08), 0.02]}
          >
            <sphereGeometry args={[0.097, 32, 20]} />
          </mesh>
          {(
            [
              [0.815, -0.352],
              [0.765, -0.465],
            ] as const
          ).map(([x, y], i) => (
            <group key={x} position={[side ? -x : x, y, 0.125]}>
              <mesh material={m.detail}>
                <torusGeometry args={[0.049, 0.008, 14, 48]} />
              </mesh>
              <mesh material={faces[(side * 2 + i) % faces.length]}>
                <circleGeometry args={[0.048, 48]} />
              </mesh>
            </group>
          ))}
        </group>
      ))}
      <group position={[0, -0.98, 0.1]} rotation={[TILT, 0, 0]}>
        <mesh material={m.desk}>
          <boxGeometry args={[1.2, 0.34, 0.06]} />
        </mesh>
        <mesh material={m.detail} position={[0, 0.172, 0.022]}>
          <boxGeometry args={[1.2, 0.012, 0.03]} />
        </mesh>
        {dials.map((x, i) => (
          <group key={x} position={[x, 0.045, 0.034]}>
            {modern ? (
              <mesh material={faces[i]}>
                <planeGeometry args={[0.27, 0.15]} />
              </mesh>
            ) : (
              <>
                <mesh material={m.detail}>
                  <torusGeometry args={[0.074, 0.011, 14, 48]} />
                </mesh>
                <mesh material={faces[i]}>
                  <circleGeometry args={[0.072, 48]} />
                </mesh>
              </>
            )}
          </group>
        ))}
        {!modern &&
          [-0.12, -0.04, 0.04, 0.12].map((x, i) => (
            <group key={x} position={[x, 0.04, 0.03]}>
              <mesh material={m.detail} rotation={[Math.PI / 2, 0, 0]}>
                <cylinderGeometry args={[0.017, 0.02, 0.012, 24]} />
              </mesh>
              <mesh
                material={i === 1 ? m.trim : m.detail}
                position={[0, 0, 0.022]}
                rotation={[i % 2 ? 1.1 : 2, 0, 0]}
              >
                <capsuleGeometry args={[0.006, 0.032, 6, 12]} />
              </mesh>
            </group>
          ))}
      </group>
    </group>
  );
}
