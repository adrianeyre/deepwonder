import { useFrame, useThree } from '@react-three/fiber';
import { useRef, useState } from 'react';
import * as THREE from 'three';
import type { AvatarLook } from '../game/avatar';
import type { Dive } from '../game/dive';
import { prefersLessMotion } from '../game/store';
import { PaintedSubmarine } from './Painted';
import { Prop } from './Place';
import { Avatar } from './avatar/Avatar';
import { eyesOf } from './avatar/body';

/** What the camera shows of the Player. `Rig` writes it each frame. */
export interface Seen {
  /** False in first person. */
  body: boolean;
}
/** How long the Player's body is, in metres: a diver with fins, or the Submarine. */
export const lengthOf = (dive: Dive) => (dive.isSub() ? 6 : 1.9);

/** The Player as the camera sees them from outside: their own diver, the Submarine in their own paint, or the Expedition's own vessel. */
export function You({
  dive,
  seen,
  paint,
  look,
}: {
  dive: Dive;
  seen: Seen;
  paint: string;
  look: AvatarLook;
}) {
  const ref = useRef<THREE.Group>(null);
  const roll = useRef({ pitch: 0, yaw: 0, lean: 0 });
  useFrame((_, dt) => {
    const g = ref.current;
    if (!g) return;
    g.visible = seen.body;
    const b = dive.body;
    const r = roll.current;
    // A body turns a moment after the view does.
    const k = 1 - Math.exp(-Math.min(dt, 0.1) * 9);
    const speed = Math.hypot(b.vel.x, b.vel.y, b.vel.z);
    const up = speed > 0.3 ? Math.atan2(b.vel.y, Math.hypot(b.vel.x, b.vel.z) + 0.4) : 0;
    const turned = Math.atan2(Math.sin(b.yaw - r.yaw), Math.cos(b.yaw - r.yaw));
    r.yaw += turned * k;
    r.pitch += ((dive.isSub() ? up * 0.5 : up) - r.pitch) * k * 0.5;
    r.lean += (THREE.MathUtils.clamp(turned * 0.8, -0.3, 0.3) - r.lean) * k * 0.4;
    g.position.set(b.pos.x, b.pos.y, b.pos.z);
    g.rotation.set(r.pitch, r.yaw, r.lean, 'YXZ');
  });
  return (
    <group ref={ref}>
      {dive.way === 'expedition' ? (
        <Prop name="bathyscaphe" scale={lengthOf(dive)} />
      ) : dive.isSub() ? (
        <PaintedSubmarine paint={paint} scale={6} under />
      ) : (
        <Swimmer dive={dive} look={look} />
      )}
    </group>
  );
}

/** The scooter's real length, in metres. */
const SCOOTER = 0.62;
/** The underwater scooter, with its two grips in the hands. */
const scooter = (
  <group rotation={[0, Math.PI, 0]}>
    <Prop name="scooter" scale={SCOOTER} position={[0, -0.06 * SCOOTER, -0.3 * SCOOTER]} />
  </group>
);
/** Whether the scooter is in use. The Dive changes outside React, so it is read on each frame. */
function useScooter(dive: Dive) {
  const [on, setOn] = useState(dive.scooter);
  useFrame(() => {
    if (dive.scooter !== on) setOn(dive.scooter);
  });
  return on;
}

/** The Player's Avatar in its dive gear, swimming the way that they look. */
function Swimmer({ dive, look }: { dive: Dive; look: AvatarLook }) {
  const riding = useScooter(dive);
  return (
    // An Avatar is the size of a child and faces +Z. A Dive faces -Z, and counts the fins in its length.
    <group rotation={[0, Math.PI, 0]} scale={1.15}>
      <Avatar
        look={look}
        wear="dive"
        pose="swim"
        under
        still={prefersLessMotion()}
        snorkel={dive.way === 'snorkel'}
        held={riding ? scooter : undefined}
        kick={() => kickOf(dive)}
      />
    </group>
  );
}
/** The name of what a diver sees of themselves, so that it can be left out of photos. */
export const OWN_BODY = 'own-body';
const kickOf = (dive: Dive) => {
  const v = dive.body.vel;
  // The scooter does the work, so the legs only trail behind.
  if (dive.scooter) return 0.3;
  return 0.35 + Math.min(1.4, Math.hypot(v.x, v.y, v.z) * 0.9);
};

/**
 * What a diver sees of themselves: hands and sleeves held out in front, and legs and fins when they look down.
 * No part of the mask is drawn, so no choice of gear ever hides a Creature.
 */
export function OwnBody({ dive, seen, look }: { dive: Dive; seen: Seen; look: AvatarLook }) {
  const ref = useRef<THREE.Group>(null);
  const arms = useRef<THREE.Group>(null);
  const { camera } = useThree();
  const riding = useScooter(dive);
  const eyes = eyesOf(look);
  useFrame(() => {
    const g = ref.current;
    if (!g || !arms.current) return;
    g.visible = arms.current.visible = !seen.body && !dive.robot;
    // The body turns with the eyes. A diver who looks down lets their legs swing forwards, so their fins come into view.
    const yaw = dive.body.yaw;
    const down = Math.max(0, -camera.rotation.x);
    g.position.copy(camera.position);
    g.rotation.set(0.75 - Math.min(1, down) * 0.95, yaw + Math.PI, 0, 'YXZ');
    arms.current.position.copy(camera.position);
    arms.current.rotation.set(-camera.rotation.x, yaw + Math.PI, 0, 'YXZ');
  });
  const still = prefersLessMotion();
  const body = { look, wear: 'dive', pose: 'swim', under: true, still } as const;
  return (
    <group name={OWN_BODY}>
      <group ref={ref}>
        <group position={[0, -eyes, -0.12]}>
          <Avatar {...body} view="legs" kick={() => kickOf(dive)} />
        </group>
      </group>
      <group ref={arms}>
        <group position={[0, -eyes - 0.035, 0.05]}>
          <Avatar {...body} view="arms" held={riding ? scooter : undefined} />
        </group>
      </group>
    </group>
  );
}
