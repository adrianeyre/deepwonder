import { useFrame } from '@react-three/fiber';
import { useMemo } from 'react';
import { creaturesAt, site as findSite, type Site } from '../content';
import { behaviourAt, isHere } from '../game/presence';
import { prefersLessMotion, useGame, type DivePlan } from '../game/store';
import { bringAshore, populate, stepCreatures, type Agent, type Surroundings } from '../sim/creatures';
import { rng, v3 } from '../sim/math';
import type { Land } from '../sim/terrain';
import { Species } from './Creatures';
import { Effects } from './Effects';
import { Coast, Ground } from './Place';

/** Where the land is from the Boat, in the picture behind the menus. */
const LAND: Land = { x: -4, z: -23, radius: 11, foot: 7, face: 1.05, hill: 5 };
/** The hull, so that nobody swims through it: how far along the Boat each part is, in metres. */
const HULL = [-6, -3, 0, 3, 6];
/** Nobody is in the water to keep away from. */
const NOBODY = { pos: v3(1e4, 0, 1e4), noise: 1, calm: false, keepAway: 0 };

/**
 * The land where the next Dive will be, with the animals that come ashore there at this time of year.
 * Places where none do, such as a coral reef, have no land and give null.
 */
export function homeShore(plan: Pick<DivePlan, 'site' | 'time' | 'season' | 'tide'>) {
  const real = findSite(plan.site);
  const kinds = creaturesAt(real.id).filter((c) => c.behaviour.ashore && isHere(c, plan));
  if (!kinds.length) return null;
  const terrain = {
    kind: 'abyss' as const,
    seed: real.terrain.seed,
    half: 45,
    shallow: 6,
    deep: 8,
    land: LAND,
  };
  const site: Site = { ...real, terrain };
  const shore = { pos: v3(LAND.x, 0, LAND.z), radius: LAND.radius, height: 0.9, face: LAND.face };
  const solids = [
    ...HULL.map((d) => ({ pos: v3(Math.sin(0.55) * d, 0, Math.cos(0.55) * d), radius: 2 })),
    // The Submarine beside it.
    { pos: v3(5.2, -0.4, -4.6), radius: 2.6 },
  ];
  const env: Surroundings = { terrain, solids, floes: [], holes: [], shore };
  const all = populate(
    env,
    kinds.map((c) => ({
      creature: c.id,
      size: c.size.metres,
      // Always by day here, whatever time is chosen for the Dive.
      spec: { ...behaviourAt(c, 'day'), depth: [0.7, 5] as [number, number] },
    })),
    terrain.seed,
  );
  bringAshore(all, env, rng(terrain.seed + 311));
  return { site, env, agents: all.filter((a) => a.local) };
}

export function HomeShore() {
  const { site: id, time, season, tide } = useGame((s) => s.plan);
  const home = useMemo(() => homeShore({ site: id, time, season, tide }), [id, time, season, tide]);
  const species = useMemo(() => {
    const kinds = new Map<string, Agent[]>();
    for (const a of home?.agents ?? []) kinds.set(a.creature, [...(kinds.get(a.creature) ?? []), a]);
    return [...kinds];
  }, [home]);
  const r = useMemo(() => rng(7), []);
  useFrame((_, dt) => {
    // With reduced motion the animals simply rest on the shore.
    if (home && !prefersLessMotion()) stepCreatures(home.agents, home.env, NOBODY, Math.min(dt, 0.1), r);
  });
  if (!home) return null;
  return (
    <>
      <Ground site={home.site} detail={0.5} />
      <Coast site={home.site} />
      {species.map(([kind, agents]) => (
        <Species key={`${home.site.id}-${kind}`} id={kind} agents={agents} bias={1} />
      ))}
      <Effects key={home.site.id} dive={home} />
    </>
  );
}
