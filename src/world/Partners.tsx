import { useFrame } from '@react-three/fiber';
import { useCallback, useMemo } from 'react';
import * as THREE from 'three';
import type { Dive } from '../game/dive';
import {
  BURROW_SHY,
  GOBY,
  PARTNERS,
  SHRIMP,
  burrows,
  partnersAt as partnerIds,
  type Partner,
} from '../game/partners';
import type { Agent } from '../sim/creatures';
import { dist, v3 } from '../sim/math';
import { Species } from './Creatures';
import { drawnBed } from './ground';
import { groundMaterial } from './Place';
import { look } from './looks';
import { wet } from './wet';

/** The models that partners need. Some borrow the shape of a similar animal. */
export const partnersAt = (dive: Dive) =>
  partnerIds(dive.site.id, (id) => dive.creatures.has(id)).map((id) => look(id).model ?? id);

export function Partners({ dive, bias, detail }: { dive: Dive; bias: number; detail: number }) {
  if (dive.quest) return null;
  return (
    <>
      {(PARTNERS[dive.site.id] ?? []).map((p) => (
        <Pair key={p.id} dive={dive} bias={bias} partner={p} />
      ))}
      <Burrows dive={dive} bias={bias} detail={detail} />
    </>
  );
}

/** A partner drawn like any other animal, although it has no Creature page. */
const extra = (from: Agent, id: string, n: number, size: number, scale: number): Agent => ({
  ...from,
  id: n,
  creature: id,
  size,
  scale,
  pos: { ...from.pos },
  vel: v3(),
  pitch: 0,
  pose: 0,
  doing: 'swim',
});

function Pair({ dive, bias, partner }: { dive: Dive; bias: number; partner: Partner }) {
  const { id, host, size, each, hosts, how } = partner;
  const [with_, agents] = useMemo(() => {
    // Clownfish live in small groups, and each group has one anemone.
    const h = dive.agents
      .filter((a) => a.creature === host && (how !== 'home' || a.leader === null || !a.spec.group))
      .filter((a, i, all) => how !== 'home' || all.findIndex((b) => b.flock === a.flock) === i)
      // Nobody comes to be cleaned while they are asleep.
      .filter((a) => how !== 'clean' || !a.spec.asleep)
      .slice(0, hosts);
    const list = h.flatMap((a, n) =>
      Array.from({ length: each }, (_, i) => {
        const p = extra(a, id, n * each + i, size, 0.85 + i * 0.12);
        if (how === 'home') {
          p.pos = { ...a.home, y: a.home.y - 0.1 };
          p.spec = { ...a.spec, style: 'fixed' };
        }
        return p;
      }),
    );
    return [h, list];
  }, [dive, host, hosts, each, id, size, how]);
  useFrame(() => {
    if (how === 'home') return;
    agents.forEach((a, k) => {
      const h = with_[Math.floor(k / each)];
      const i = k % each;
      const long = h.size * h.scale;
      const s = Math.sin(h.yaw);
      const c = Math.cos(h.yaw);
      const t = dive.seconds * 0.9 + i * 2.6;
      // A cleaner darts about its client. A remora holds on underneath, and an anemone sits on the shell.
      const [side, along, up] = {
        clean: [Math.sin(t) * long * 0.32, Math.cos(t * 0.7) * long * 0.4, Math.sin(t * 1.3) * long * 0.16],
        ride: [(i - 1) * long * 0.07, -long * (0.02 + i * 0.05), -long * 0.11],
        shell: [0, long * 0.3, long * 0.32],
        home: [0, 0, 0],
      }[how];
      a.pos.x = h.pos.x + c * side + s * along;
      a.pos.z = h.pos.z - s * side + c * along;
      a.pos.y = h.pos.y + up;
      a.yaw = how === 'clean' ? h.yaw + Math.cos(t) * 0.8 : h.yaw;
      a.pitch = how === 'ride' ? h.pitch : 0;
      a.vel.x = how === 'clean' ? 0.5 : 0.1;
    });
  });
  return <Species id={id} agents={agents} bias={bias} />;
}

/** A goby keeps watch at the door while a snapping shrimp clears out the sand. */
function Burrows({ dive, bias, detail }: { dive: Dive; bias: number; detail: number }) {
  const bed = useCallback(
    (x: number, z: number) => drawnBed(dive.site.terrain, detail, x, z),
    [dive, detail],
  );
  const places = useMemo(() => burrows(dive).map((p) => ({ ...p, y: bed(p.x, p.z) })), [dive, bed]);
  // The mound lies along the slope of the sand.
  const slopes = useMemo(
    () =>
      places.map((p) => {
        const up = new THREE.Vector3(
          (bed(p.x - 0.1, p.z) - bed(p.x + 0.1, p.z)) / 0.2,
          1,
          (bed(p.x, p.z - 0.1) - bed(p.x, p.z + 0.1)) / 0.2,
        ).normalize();
        return new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), up);
      }),
    [places, bed],
  );
  const [gobies, shrimps] = useMemo(() => {
    const make = (id: string, size: number, first: number) =>
      places.map((p, i): Agent => ({
        id: first + i,
        creature: id,
        pos: { ...p },
        vel: v3(),
        yaw: i * 2.4,
        pitch: 0,
        size,
        scale: 0.9 + (i % 3) * 0.1,
        doing: 'rest',
        timer: 0,
        air: 0,
        home: p,
        target: p,
        leader: null,
        pose: 0,
        spec: { style: 'roam', count: 1, depth: [1, 30], speed: 0.3, shy: BURROW_SHY },
        flock: 0,
        offset: v3(),
      }));
    return [make(GOBY, 0.1, 0), make(SHRIMP, 0.055, 50)];
  }, [places]);
  const inside = useMemo(() => new Float32Array(places.length), [places]);
  const hole = useMemo(() => wet(new THREE.MeshStandardMaterial({ color: '#17130d', roughness: 1 })), []);
  // Freshly dug sand is the sand around it, only paler.
  const spoil = useMemo(() => {
    const m = groundMaterial(dive.site.id, true);
    m.vertexColors = false;
    m.color.setScalar(1.18);
    return m;
  }, [dive]);
  useFrame((_, dt) =>
    places.forEach((p, i) => {
      const near = dist(dive.body.pos, p) < BURROW_SHY + 0.6;
      inside[i] = Math.min(1, Math.max(0, inside[i] + (near ? dt * 4 : -dt * 0.35)));
      const k = inside[i];
      const g = gobies[i];
      const s = shrimps[i];
      const f = { x: -Math.sin(g.yaw), z: -Math.cos(g.yaw) };
      const gx = p.x + f.x * 0.1 * (1 - k);
      const gz = p.z + f.z * 0.1 * (1 - k);
      g.pos = v3(gx, bed(gx, gz) + 0.022 - k * 0.14, gz);
      g.pitch = 0.15 * (1 - k);
      // The shrimp comes and goes with its load of sand, and stays beside the goby.
      const out = (0.5 + 0.5 * Math.sin(dive.seconds * 0.5 + i * 1.9)) * (1 - k);
      const r = { x: -f.z, z: f.x };
      s.yaw = g.yaw + 0.25;
      const sx = p.x + f.x * 0.15 * out + r.x * 0.045;
      const sz = p.z + f.z * 0.15 * out + r.z * 0.045;
      s.pos = v3(sx, bed(sx, sz) + 0.014 - (1 - out) * 0.08, sz);
      s.vel.x = 0.1;
    }),
  );
  if (!places.length) return null;
  return (
    <>
      {places.map((p, i) => (
        <group key={i} position={[p.x, p.y, p.z]} quaternion={slopes[i]}>
          <group rotation={[0, i * 2.4, 0]}>
            <mesh material={spoil} position={[0, -0.005, 0.03]} scale={[0.085, 0.016, 0.075]}>
              <sphereGeometry args={[1, 24, 12]} />
            </mesh>
            <mesh material={hole} position={[0, 0.004, -0.045]} scale={[0.03, 0.012, 0.036]}>
              <sphereGeometry args={[1, 18, 10]} />
            </mesh>
          </group>
        </group>
      ))}
      <Species id={GOBY} agents={gobies} bias={bias} />
      <Species id={SHRIMP} agents={shrimps} bias={bias} />
    </>
  );
}
