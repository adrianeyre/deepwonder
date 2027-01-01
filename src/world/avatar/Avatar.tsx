import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import * as THREE from 'three';
import { colourOf, type AvatarLook } from '../../game/avatar';
import { useGame } from '../../game/store';
import { guess } from '../quality';
import { barOf, bend, bonesFor, dress, KINDS, type Kind, type Pose, snorkelPath } from './body';
import { wet } from '../wet';
import { outfit, type View, type Wear, type Without } from './outfit';
import { paintsFor, shineNow, skyFor, type Pictures } from './paint';
import { patchFor } from './patch';
import { fabric, loadPieces, picture } from './pieces';

export interface AvatarProps {
  look: AvatarLook;
  wear: Wear;
  pose: Pose;
  /** Holds one moment of the pose, for less motion and for photos. */
  still?: boolean;
  /** Seen through water. */
  under?: boolean;
  /** `arms` and `legs` show only what a diver sees of themselves. */
  view?: View;
  /** 0 is High, 1 is Medium and 2 is Low. Left out, it follows the quality setting. */
  level?: number;
  /** How hard the legs kick, from 0 to about 2. It is read on every frame. */
  kick?: () => number;
  /** Breathes through a snorkel at the surface, and carries no tank. */
  snorkel?: boolean;
  /** Something with a bar that both hands hold while swimming. Its bar is at its middle, and it faces +Z. */
  held?: ReactNode;
  /** Called once the Avatar, or a new set of clothes, can be seen. */
  onReady?: () => void;
}

/** The detail level for the quality setting. */
export function useLevel() {
  const quality = useGame((s) => s.settings.quality);
  const q = quality === 'auto' ? guess() : quality;
  return q === 'high' ? 0 : q === 'medium' ? 1 : 2;
}

interface Dressed {
  parts: Partial<Record<Kind, THREE.BufferGeometry>>;
  pictures: Pictures;
  look: AvatarLook;
  wear: Wear;
}
async function prepare(
  look: AvatarLook,
  wear: Wear,
  view: View,
  level: number,
  without: readonly Without[],
): Promise<Dressed> {
  const items = outfit(look, wear, view, without);
  const bald = look.hair === 'none' || view !== 'all';
  const [worn, weave, skin, eyes, brows, lashes, hair] = await Promise.all([
    // A piece that cannot be loaded is left out, and the rest of the Avatar still shows.
    Promise.all(
      items.map(async (item) => ({ item, pieces: await loadPieces(item.name, level).catch(() => []) })),
    ),
    fabric(),
    picture(`skin.lod${level}.webp`, true),
    picture('eyes.webp', true),
    picture('brows.webp', true),
    picture('lashes.webp', true),
    bald ? null : picture(`hair-${look.hair}.lod${level}.webp`, true),
  ]);
  return {
    parts: dress(look, wear, worn),
    pictures: {
      fabric: weave,
      skin,
      eyes,
      brows,
      lashes,
      hair,
      patch: look.patch ? patchFor(look.patch) : null,
    },
    look,
    wear,
  };
}

/** A snorkel in the colour of the mask, with a bright end that boats can see. */
function snorkelFor(look: AvatarLook, under: boolean) {
  const path = new THREE.CatmullRomCurve3(snorkelPath(look));
  const top = new THREE.CatmullRomCurve3([0.86, 0.93, 1].map((k) => path.getPointAt(k)));
  const g = new THREE.Group();
  for (const [curve, radius, colour, steps] of [
    [path, 0.0105, colourOf(look.mask.main), 48],
    [top, 0.0125, '#e8641c', 8],
  ] as const) {
    const m = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.4, side: THREE.DoubleSide });
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, steps, radius, 12), under ? wet(m) : m);
    tube.castShadow = true;
    g.add(tube);
  }
  g.name = 'snorkel';
  return g;
}

/** The Player's Avatar. It stands on the floor between its feet and faces +Z. When it swims, its chest is in the middle. */
export function Avatar({
  look,
  wear,
  pose,
  still,
  under = false,
  view = 'all',
  level,
  kick,
  snorkel = false,
  held,
  onReady,
}: AvatarProps) {
  const own = useLevel();
  const lod = level ?? own;
  const gl = useThree((s) => s.gl);
  const [now, setNow] = useState<Dressed | null>(null);
  const ready = useRef(onReady);
  useEffect(() => {
    ready.current = onReady;
  }, [onReady]);
  const key = JSON.stringify(look);
  const holding = !!held;
  useEffect(() => {
    let live = true;
    // The Avatar keeps its old clothes on until the new ones are here.
    void prepare(JSON.parse(key) as AvatarLook, wear, view, lod, [
      ...(snorkel ? (['tank'] as const) : []),
      ...(holding ? (['torch'] as const) : []),
    ])
      .then((d) => {
        if (live) setNow(d);
        else for (const g of Object.values(d.parts)) g.dispose();
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [key, wear, view, lod, snorkel, holding]);

  const made = useMemo(() => {
    if (!now) return null;
    const skeleton = bonesFor(now.look);
    const paints = paintsFor(now.pictures, under, skyFor(gl));
    const root = new THREE.Group();
    root.add(skeleton.bones[0]);
    KINDS.forEach((kind, i) => {
      const g = now.parts[kind];
      if (!g) return;
      const m = new THREE.SkinnedMesh(g, paints[kind]);
      m.name = kind;
      m.bind(skeleton, new THREE.Matrix4());
      // Its size when made says nothing about where a bent arm is.
      m.frustumCulled = false;
      m.castShadow = kind !== 'glass' && kind !== 'brows' && kind !== 'lashes';
      m.receiveShadow = kind !== 'glass';
      m.renderOrder = i;
      root.add(m);
    });
    return { root, skeleton, paints, look: now.look, wear: now.wear };
  }, [now, under, gl]);
  useEffect(() => {
    if (!made || !snorkel || view !== 'all') return;
    const tube = snorkelFor(made.look, under);
    made.skeleton.getBoneByName('head')?.add(tube);
    return () => {
      tube.removeFromParent();
      tube.traverse((o) => {
        if (!(o instanceof THREE.Mesh)) return;
        (o.geometry as THREE.BufferGeometry).dispose();
        (o.material as THREE.Material).dispose();
      });
    };
  }, [made, snorkel, view, under]);
  useEffect(() => {
    if (!made || !now) return;
    ready.current?.();
    return () => {
      for (const g of Object.values(now.parts)) g.dispose();
      for (const m of Object.values(made.paints)) m.dispose();
      made.skeleton.dispose();
    };
  }, [made, now]);

  const bar = useRef<THREE.Group>(null);
  const clock = useRef(0);
  useFrame((_, dt) => {
    if (!made) return;
    if (!still) clock.current += Math.min(dt, 0.1);
    bend(made.skeleton, made.look, made.wear, pose, view, still ? 0 : clock.current, kick?.(), holding);
    if (bar.current) barOf(made.skeleton, made.look, bar.current.position);
    if (under)
      for (const m of Object.values(made.paints))
        (m as THREE.MeshStandardMaterial).envMapIntensity = shineNow();
  });
  if (!made) return null;
  const chest = made.look.body === 'tall' ? 1.14 : 1.0;
  const flat = pose === 'swim' && view === 'all';
  return (
    <group rotation={[flat ? Math.PI / 2 : 0, 0, 0]}>
      <group position={[0, flat ? -chest : 0, 0]}>
        <primitive object={made.root} />
        {held && (
          <group ref={bar} rotation={[flat ? -Math.PI / 2 : 0, 0, 0]}>
            {held}
          </group>
        )}
      </group>
    </group>
  );
}
