import { Canvas } from '@react-three/fiber';
import { useMemo } from 'react';
import * as THREE from 'three';
import { Zoom } from '../world/zoom';

/** Old and new diving gear, built from simple turned and bent shapes. */
type P3 = [number, number, number];
const BRASS = { color: '#c08a35', metalness: 0.55, roughness: 0.32 };
const COPPER = { color: '#b8653a', metalness: 0.5, roughness: 0.36 };
const STEEL = { color: '#9fb0b8', metalness: 0.5, roughness: 0.35 };
const IRON = { color: '#4a5358', metalness: 0.45, roughness: 0.55 };
const WOOD = { color: '#8a5b34', roughness: 0.8 };
const LEATHER = { color: '#6d4326', roughness: 0.75 };
const RUBBER = { color: '#262c30', roughness: 0.65 };
const CANVAS = { color: '#cdb98c', roughness: 0.95 };
const GLASS = { color: '#bfe6f0', roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.5 };
type M = THREE.MeshStandardMaterialParameters;

const Cyl = ({
  r,
  r2,
  h,
  at = [0, 0, 0],
  turn = [0, 0, 0],
  m,
  open,
}: {
  r: number;
  r2?: number;
  h: number;
  at?: P3;
  turn?: P3;
  m: M;
  open?: boolean;
}) => (
  <mesh position={at} rotation={turn}>
    <cylinderGeometry args={[r, r2 ?? r, h, 40, 1, open]} />
    <meshStandardMaterial {...m} side={open ? THREE.DoubleSide : THREE.FrontSide} />
  </mesh>
);
const Ball = ({ r, at = [0, 0, 0], size = [1, 1, 1], m }: { r: number; at?: P3; size?: P3; m: M }) => (
  <mesh position={at} scale={size}>
    <sphereGeometry args={[r, 40, 28]} />
    <meshStandardMaterial {...m} />
  </mesh>
);
const Ring = ({
  r,
  w,
  at = [0, 0, 0],
  turn = [0, 0, 0],
  m,
}: {
  r: number;
  w: number;
  at?: P3;
  turn?: P3;
  m: M;
}) => (
  <mesh position={at} rotation={turn}>
    <torusGeometry args={[r, w, 14, 44]} />
    <meshStandardMaterial {...m} />
  </mesh>
);
const Box = ({ s, at = [0, 0, 0], turn = [0, 0, 0], m }: { s: P3; at?: P3; turn?: P3; m: M }) => (
  <mesh position={at} rotation={turn}>
    <boxGeometry args={s} />
    <meshStandardMaterial {...m} />
  </mesh>
);
/** A shape turned on a wheel, from pairs of [radius, height]. */
function Turned({ pts, m }: { pts: [number, number][]; m: M }) {
  const g = useMemo(
    () =>
      new THREE.LatheGeometry(
        new THREE.SplineCurve(pts.map((p) => new THREE.Vector2(...p))).getPoints(40),
        56,
      ),
    [pts],
  );
  return (
    <mesh geometry={g}>
      <meshStandardMaterial {...m} side={THREE.DoubleSide} />
    </mesh>
  );
}
function Hose({ pts, w = 0.055, m, ribs }: { pts: P3[]; w?: number; m: M; ribs?: boolean }) {
  const { g, along } = useMemo(() => {
    const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)));
    const n = ribs ? 26 : 0;
    return {
      g: new THREE.TubeGeometry(c, 60, w, 14),
      along: Array.from({ length: n }, (_, i) => {
        const u = (i + 0.5) / n;
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), c.getTangentAt(u));
        return { p: c.getPointAt(u), r: new THREE.Euler().setFromQuaternion(q) };
      }),
    };
  }, [pts, w, ribs]);
  return (
    <>
      <mesh geometry={g}>
        <meshStandardMaterial {...m} />
      </mesh>
      {along.map((a, i) => (
        <mesh key={i} position={a.p} rotation={a.r}>
          <torusGeometry args={[w, w * 0.24, 8, 18]} />
          <meshStandardMaterial {...m} />
        </mesh>
      ))}
    </>
  );
}
/** A round window with a brass rim, facing out from a helmet. */
const Port = ({ at, turn = [0, 0, 0], r = 0.3, bars }: { at: P3; turn?: P3; r?: number; bars?: boolean }) => (
  <group position={at} rotation={turn}>
    <Ring r={r} w={0.055} m={BRASS} />
    <Cyl r={r} h={0.04} turn={[Math.PI / 2, 0, 0]} m={{ color: '#17323d', roughness: 0.1, metalness: 0.3 }} />
    {bars && [-0.12, 0, 0.12].map((x) => <Cyl key={x} r={0.017} h={r * 2} at={[x, 0, 0.09]} m={BRASS} />)}
  </group>
);

const BELL: [number, number][] = [
  [0.02, 1.1],
  [0.42, 1.04],
  [0.66, 0.72],
  [0.76, 0.1],
  [0.86, -0.6],
  [0.98, -0.9],
];
const POT: [number, number][] = [
  [0.02, 0.95],
  [0.5, 0.86],
  [0.86, 0.42],
  [0.95, -0.1],
  [0.84, -0.52],
  [0.92, -0.66],
];
const JACKET: [number, number][] = [
  [0.33, 0.5],
  [0.52, 0.3],
  [0.72, -0.05],
  [0.66, -0.6],
  [0.6, -1],
];

function Cauldron() {
  return (
    <group>
      <Turned pts={POT} m={{ color: '#7b4a2c', metalness: 0.4, roughness: 0.5 }} />
      <Ring r={0.92} w={0.05} at={[0, -0.66, 0]} turn={[Math.PI / 2, 0, 0]} m={IRON} />
      {[-1, 1].map((k) => (
        <Ring key={k} r={0.16} w={0.035} at={[k * 0.98, 0.1, 0]} m={IRON} />
      ))}
      <Ball r={0.62} at={[0, 0.16, 0]} size={[1.1, 0.9, 1.1]} m={{ ...GLASS, opacity: 0.35 }} />
      <Cyl
        r={0.8}
        h={0.03}
        at={[0, -0.42, 0]}
        m={{ color: '#4fb0cc', transparent: true, opacity: 0.7, roughness: 0.1 }}
      />
      <Cyl r={0.025} h={0.9} at={[0, 1.35, 0]} m={CANVAS} />
    </group>
  );
}
function OneBell() {
  return (
    <group>
      <Turned pts={BELL} m={WOOD} />
      {[0.6, 0.05, -0.5].map((y, i) => (
        <Ring key={y} r={[0.7, 0.77, 0.85][i]} w={0.035} at={[0, y, 0]} turn={[Math.PI / 2, 0, 0]} m={IRON} />
      ))}
      <Port at={[0, 0.34, 0.75]} r={0.2} />
      <Ring r={0.13} w={0.035} at={[0, 1.2, 0]} m={IRON} />
      <Hose
        pts={[
          [0, 1.3, 0],
          [0.02, 1.6, 0],
          [0, 1.95, 0],
        ]}
        w={0.035}
        m={CANVAS}
      />
      {[0, 1, 2].map((i) => {
        const a = (i * Math.PI * 2) / 3 + 0.6;
        return (
          <group key={i} position={[Math.sin(a) * 0.95, -1.15, Math.cos(a) * 0.95]}>
            <Cyl r={0.018} h={0.45} at={[0, 0.2, 0]} m={CANVAS} />
            <Cyl r={0.12} h={0.2} at={[0, -0.05, 0]} m={IRON} />
          </group>
        );
      })}
    </group>
  );
}
function Dress() {
  return (
    <group position={[0, -0.15, 0]}>
      <Cyl r={0.4} r2={0.44} h={0.3} at={[0, 0.55, 0]} m={LEATHER} />
      <Cyl r={0.42} r2={0.46} h={0.85} at={[0, 1.05, 0]} m={STEEL} />
      <Ball r={0.42} at={[0, 1.47, 0]} size={[1, 0.55, 1]} m={STEEL} />
      {[-0.16, 0.16].map((x) => (
        <Port key={x} at={[x, 1.2, 0.42]} r={0.11} />
      ))}
      <Hose
        pts={[
          [0, 0.98, 0.42],
          [0.1, 0.9, 0.75],
          [0.5, 1.3, 0.8],
          [0.6, 1.95, 0.4],
        ]}
        w={0.05}
        m={LEATHER}
        ribs
      />
      <Turned pts={JACKET} m={LEATHER} />
      <Cyl r={0.71} r2={0.69} h={0.26} at={[0, -0.32, 0]} m={STEEL} />
      {[-1, 1].map((k) => (
        <group key={k}>
          <Cyl r={0.17} r2={0.15} h={0.62} at={[k * 0.78, -0.02, 0]} turn={[0, 0, k * 0.5]} m={LEATHER} />
          <Ring r={0.15} w={0.035} at={[k * 0.93, -0.28, 0]} turn={[Math.PI / 2, k * 0.5, 0]} m={BRASS} />
          <Cyl r={0.26} r2={0.22} h={0.6} at={[k * 0.3, -1.2, 0]} m={LEATHER} />
          <Ring r={0.23} w={0.035} at={[k * 0.3, -1.48, 0]} turn={[Math.PI / 2, 0, 0]} m={BRASS} />
        </group>
      ))}
    </group>
  );
}
const COLLAR: [number, number][] = [
  [0.6, -0.42],
  [0.74, -0.5],
  [1, -0.72],
  [1.16, -1],
  [1.18, -1.08],
];
function Helmet() {
  return (
    <group position={[0, 0.15, 0]}>
      <Ball r={0.76} at={[0, 0.2, 0]} size={[1, 1.04, 1]} m={COPPER} />
      <Ring r={0.62} w={0.09} at={[0, -0.42, 0]} turn={[Math.PI / 2, 0, 0]} m={BRASS} />
      <Turned pts={COLLAR} m={COPPER} />
      <Ring r={1.17} w={0.05} at={[0, -1.08, 0]} turn={[Math.PI / 2, 0, 0]} m={BRASS} />
      {Array.from({ length: 12 }, (_, i) => {
        const a = (i / 12) * Math.PI * 2;
        return (
          <Cyl key={i} r={0.05} h={0.14} at={[Math.sin(a) * 1.06, -0.86, Math.cos(a) * 1.06]} m={BRASS} />
        );
      })}
      <Port at={[0, 0.24, 0.76]} r={0.27} />
      <Port at={[0.72, 0.24, 0.22]} turn={[0, 1.27, 0]} r={0.22} bars />
      <Port at={[-0.72, 0.24, 0.22]} turn={[0, -1.27, 0]} r={0.22} bars />
      <Port at={[0, 0.82, 0.46]} turn={[-0.92, 0, 0]} r={0.17} bars />
      <Cyl r={0.1} h={0.3} at={[0.3, 0.5, -0.72]} turn={[1.1, 0, 0]} m={BRASS} />
      <Hose
        pts={[
          [0.3, 0.6, -0.84],
          [0.5, 1, -1.1],
          [0.9, 1.5, -0.9],
        ]}
        w={0.07}
        m={RUBBER}
      />
    </group>
  );
}
function Regulator() {
  return (
    <group>
      <Cyl r={0.62} h={1.15} at={[0, -0.3, 0]} m={STEEL} />
      {[0.28, -0.3, -0.86].map((y) => (
        <Ring key={y} r={0.62} w={0.035} at={[0, y, 0]} turn={[Math.PI / 2, 0, 0]} m={BRASS} />
      ))}
      <Cyl r={0.42} h={0.22} at={[0, 0.42, 0]} m={BRASS} />
      <Cyl r={0.44} h={0.05} at={[0, 0.56, 0]} m={RUBBER} />
      <Cyl r={0.1} h={0.1} at={[0, 0.62, 0]} m={BRASS} />
      <Hose
        pts={[
          [0.4, 0.42, 0],
          [0.8, 0.6, 0.2],
          [0.8, 0.95, 0.75],
          [0.25, 0.9, 1.1],
        ]}
        w={0.055}
        m={RUBBER}
        ribs
      />
      <Box s={[0.26, 0.12, 0.09]} at={[0.12, 0.9, 1.14]} m={LEATHER} />
      {[-0.3, 0.3].map((x) => (
        <Hose
          key={x}
          pts={[
            [x, 0.2, 0.55],
            [x * 1.2, 0.3, 0.95],
            [x * 1.2, -0.6, 0.95],
            [x, -0.75, 0.5],
          ]}
          w={0.045}
          m={LEATHER}
        />
      ))}
    </group>
  );
}
function Fin({ x }: { x: number }) {
  const g = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-0.19, 0);
    s.lineTo(-0.46, 1.1);
    s.quadraticCurveTo(0, 1.32, 0.46, 1.1);
    s.lineTo(0.19, 0);
    return new THREE.ExtrudeGeometry(s, {
      depth: 0.05,
      bevelSize: 0.02,
      bevelThickness: 0.02,
      bevelSegments: 3,
    });
  }, []);
  return (
    <group position={[x, -0.5, 0]} rotation={[-0.35, 0, -x * 0.25]}>
      <mesh geometry={g}>
        <meshStandardMaterial {...RUBBER} color="#2d4a3e" />
      </mesh>
      {[-0.22, 0, 0.22].map((k) => (
        <Box key={k} s={[0.04, 0.95, 0.12]} at={[k, 0.62, 0.03]} turn={[0, 0, -k * 1.05]} m={RUBBER} />
      ))}
      <Ball r={0.23} at={[0, -0.16, 0.05]} size={[1, 1.35, 0.62]} m={{ ...RUBBER, color: '#2d4a3e' }} />
      <Ring r={0.21} w={0.035} at={[0, -0.42, 0.05]} turn={[1.1, 0, 0]} m={LEATHER} />
      <Ball r={0.035} at={[0.2, -0.4, 0.05]} m={BRASS} />
    </group>
  );
}
function Mask() {
  return (
    <group>
      <Ball r={0.55} at={[-0.3, 0.4, 0]} size={[1.05, 0.95, 0.55]} m={RUBBER} />
      <Port at={[-0.3, 0.45, 0.3]} r={0.38} />
      <Cyl r={0.09} h={0.24} at={[-0.3, -0.03, 0.3]} turn={[0.6, 0, 0]} m={BRASS} />
      <Ring r={0.55} w={0.03} at={[-0.3, 0.42, -0.28]} turn={[1.35, 0, 0]} m={LEATHER} />
      <Hose
        pts={[
          [-0.3, -0.12, 0.36],
          [-0.1, -0.7, 0.6],
          [0.5, -0.8, 0.4],
          [0.78, -0.35, 0.05],
        ]}
        w={0.05}
        m={RUBBER}
        ribs
      />
      <Cyl r={0.24} h={1.1} at={[0.8, 0.2, -0.05]} m={IRON} />
      <Ball r={0.24} at={[0.8, 0.75, -0.05]} m={IRON} />
      <Cyl r={0.07} h={0.2} at={[0.8, -0.4, -0.05]} m={BRASS} />
      <Cyl r={0.12} h={0.05} at={[0.95, -0.42, -0.05]} turn={[0, 0, Math.PI / 2]} m={BRASS} />
    </group>
  );
}
function Tank({ x, h = 1.5, r = 0.27, m }: { x: number; h?: number; r?: number; m: M }) {
  return (
    <group position={[x, -0.25, 0]}>
      <Cyl r={r} h={h} m={m} />
      <Ball r={r} at={[0, h / 2, 0]} size={[1, 0.8, 1]} m={m} />
      <Ball r={r} at={[0, -h / 2, 0]} size={[1, 0.35, 1]} m={m} />
      <Cyl r={0.07} h={0.2} at={[0, h / 2 + 0.28, 0]} m={BRASS} />
    </group>
  );
}
function Aqualung() {
  return (
    <group>
      <Tank x={-0.31} m={{ ...STEEL, color: '#c9b35c' }} />
      <Tank x={0.31} m={{ ...STEEL, color: '#c9b35c' }} />
      {[0.15, -0.65].map((y) => (
        <Box key={y} s={[1.22, 0.12, 0.6]} at={[0, y, 0]} m={LEATHER} />
      ))}
      <Cyl r={0.045} h={0.66} at={[0, 0.82, 0]} turn={[0, 0, Math.PI / 2]} m={BRASS} />
      <Cyl r={0.26} h={0.16} at={[0, 0.9, 0.24]} turn={[Math.PI / 2, 0, 0]} m={BRASS} />
      <Hose
        pts={[
          [-0.24, 0.92, 0.24],
          [-0.85, 1.05, 0.55],
          [-0.6, 0.85, 1.15],
          [-0.08, 0.78, 1.25],
        ]}
        w={0.07}
        m={RUBBER}
        ribs
      />
      <Hose
        pts={[
          [0.24, 0.92, 0.24],
          [0.85, 1.05, 0.55],
          [0.6, 0.85, 1.15],
          [0.08, 0.78, 1.25],
        ]}
        w={0.07}
        m={RUBBER}
        ribs
      />
      <Box s={[0.26, 0.15, 0.12]} at={[0, 0.78, 1.26]} m={RUBBER} />
    </group>
  );
}
function Scuba() {
  return (
    <group>
      <group position={[0, 0.1, -0.35]}>
        <Tank x={0} h={1.45} r={0.32} m={{ ...STEEL, color: '#e8b53a' }} />
      </group>
      {[-1, 1].map((k) => (
        <group key={k}>
          <Ball
            r={0.42}
            at={[k * 0.36, -0.2, 0.22]}
            size={[0.82, 1.5, 0.5]}
            m={{ color: '#17506a', roughness: 0.85 }}
          />
          <Hose
            pts={[
              [k * 0.3, 0.3, 0.3],
              [k * 0.36, 0.72, 0.15],
              [k * 0.28, 0.66, -0.1],
            ]}
            w={0.09}
            m={{ color: '#17506a', roughness: 0.85 }}
          />
          <Box s={[0.3, 0.26, 0.1]} at={[k * 0.38, -0.5, 0.45]} m={RUBBER} />
        </group>
      ))}
      <Box s={[0.3, 0.09, 0.07]} at={[0, -0.12, 0.44]} m={RUBBER} />
      <Cyl r={0.11} h={0.2} at={[0, 1.02, -0.2]} turn={[Math.PI / 2, 0, 0]} m={STEEL} />
      <Hose
        pts={[
          [0.08, 1.02, -0.15],
          [0.65, 1.15, 0.1],
          [0.6, 0.75, 0.75],
          [0.2, 0.62, 0.9],
        ]}
        w={0.04}
        m={RUBBER}
      />
      <Cyl
        r={0.15}
        h={0.12}
        at={[0.12, 0.62, 0.94]}
        turn={[Math.PI / 2, 0, 0]}
        m={{ color: '#d9532c', roughness: 0.5 }}
      />
      <Hose
        pts={[
          [-0.08, 1.02, -0.15],
          [-0.75, 0.9, 0.05],
          [-0.8, 0, 0.45],
          [-0.62, -0.62, 0.62],
        ]}
        w={0.035}
        m={RUBBER}
      />
      <Cyl r={0.15} h={0.07} at={[-0.6, -0.72, 0.64]} turn={[1.3, 0, 0]} m={RUBBER} />
      <Cyl
        r={0.12}
        h={0.08}
        at={[-0.6, -0.72, 0.645]}
        turn={[1.3, 0, 0]}
        m={{ color: '#f4f2e6', roughness: 0.6 }}
      />
    </group>
  );
}
const Fins = () => (
  <>
    <Fin x={-0.55} />
    <Fin x={0.55} />
  </>
);
const ITEMS: Record<string, () => React.ReactNode> = {
  bell: Cauldron,
  lorena: OneBell,
  dress: Dress,
  helmet: Helmet,
  regulator: Regulator,
  fins: Fins,
  mask: Mask,
  aqualung: Aqualung,
  scuba: Scuba,
};

/** One piece of gear in a bright room. The page decides how far it is turned. */
export default function Gear({ id, turn, tilt }: { id: string; turn: number; tilt: number }) {
  const Item = ITEMS[id];
  return (
    <Canvas dpr={[1, 2]} camera={{ position: [0, 0.25, 4.6], fov: 42 }} aria-hidden>
      <Zoom />
      <hemisphereLight args={['#ffffff', '#8a7a5c', 2.2]} />
      <directionalLight position={[3, 4, 5]} intensity={2.6} />
      <directionalLight position={[-4, 1, 2]} intensity={1.2} color="#bfe3f2" />
      <directionalLight position={[0, 3, -5]} intensity={1.6} />
      <group rotation={[tilt, 0, 0]}>
        <group rotation={[0, turn, 0]}>
          <Item />
        </group>
      </group>
    </Canvas>
  );
}
