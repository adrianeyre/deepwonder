import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useRef, useState, type RefObject } from 'react';
import * as THREE from 'three';
import { t } from '../../content';
import type { Gear } from '../../game/avatar';
import { prefersLessMotion, useGame } from '../../game/store';
import { Adapt } from '../Adapt';
import { Cabin } from '../Cabin';
import { paintOf } from '../paint';
import { PaintedSubmarine } from '../Painted';
import { guess, type Level3d } from '../quality';
import { Zoom } from '../zoom';
import { Avatar } from './Avatar';

export type Pose = 'stand' | 'wave' | 'sit';
export type Wear = 'boat' | 'dive';
/** Takes a picture of the Avatar as it is now. */
export type Shoot = () => string;

/** The sharpest that each quality level draws. A small picture needs more than the wide view of a Dive. */
const SHARPEST: Record<Level3d, number> = { low: 1, medium: 1.5, high: 2 };
/** Photos are kept, so they are sharp on every device. */
const PHOTO_SHARPNESS = 2;

/** The Avatar, or the Submarine and its cabin, which can be turned all the way round. */
export default function Preview({
  gear,
  show,
  wear,
  pose,
  turn,
  setTurn,
  shoot,
}: {
  gear: Gear;
  show: 'avatar' | 'sub';
  wear: Wear;
  pose: Pose;
  turn: number;
  setTurn: (f: (x: number) => number) => void;
  shoot: RefObject<Shoot | null>;
}) {
  const from = useRef<number | null>(null);
  const paint = paintOf(gear.paint);
  const quality = useGame((s) => s.settings.quality);
  const [found, setFound] = useState<Level3d>(guess);
  const level = quality === 'auto' ? found : quality;
  const dpr: [number, number] = [1, SHARPEST[level]];
  const figure = (
    <div
      className="model"
      role="img"
      tabIndex={0}
      aria-label={t(show === 'sub' ? 'submarineLook' : 'avatarLook')}
      onKeyDown={(e) => {
        const d = { ArrowLeft: -0.2, ArrowRight: 0.2 }[e.key];
        if (!d) return;
        e.preventDefault();
        setTurn((x) => x + d);
      }}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        from.current = e.clientX;
      }}
      onPointerMove={(e) => {
        if (from.current === null) return;
        const d = (e.clientX - from.current) * 0.01;
        from.current = e.clientX;
        setTurn((x) => x + d);
      }}
      onPointerUp={() => (from.current = null)}
      onPointerCancel={() => (from.current = null)}
    >
      <Canvas data-level={level} dpr={dpr} camera={{ fov: 32, near: 0.05, far: 60 }}>
        <Zoom />
        {quality === 'auto' && <Adapt level={found} set={setFound} />}
        <color attach="background" args={['#cfe6ec']} />
        <hemisphereLight args={['#ffffff', '#8aa2a6', 1.7]} />
        <directionalLight position={[2.5, 4, 3.5]} intensity={2.4} color="#fff4e2" />
        <directionalLight position={[-3, 2, -2]} intensity={0.8} color="#cfe8ff" />
        <Turned turn={turn} show={show} shoot={shoot}>
          {show === 'sub' ? (
            <PaintedSubmarine paint={paint} scale={1.7} />
          ) : (
            <Avatar
              look={gear.look}
              wear={wear}
              pose={pose}
              still={prefersLessMotion()}
              level={level === 'low' ? 2 : undefined}
            />
          )}
        </Turned>
      </Canvas>
    </div>
  );
  if (show === 'avatar') return figure;
  return (
    <>
      {figure}
      <div className="model cabin" role="img" aria-label={t('cabinLook')}>
        <Canvas dpr={dpr} camera={{ fov: 78, near: 0.05, far: 10, position: [0, 0, 0.55] }}>
          <color attach="background" args={['#1d7fa6']} />
          <hemisphereLight args={['#ffffff', '#567', 1]} />
          <group position={[0, 0.02, -0.75]}>
            <Cabin interior={gear.interior} paint={paint} />
          </group>
        </Canvas>
      </div>
    </>
  );
}

function Turned({
  turn,
  show,
  shoot,
  children,
}: {
  turn: number;
  show: 'avatar' | 'sub';
  shoot: RefObject<Shoot | null>;
  children: React.ReactNode;
}) {
  const ref = useRef<THREE.Group>(null);
  const { gl, scene, camera } = useThree();
  useEffect(() => {
    shoot.current = () => {
      const usual = gl.getPixelRatio();
      gl.setPixelRatio(PHOTO_SHARPNESS);
      gl.render(scene, camera);
      // The canvas is emptied once the browser has shown it, so it is read straight away.
      const image = gl.domElement.toDataURL('image/jpeg', 0.86);
      gl.setPixelRatio(usual);
      gl.render(scene, camera);
      return image;
    };
    return () => {
      shoot.current = null;
    };
  }, [gl, scene, camera, shoot]);
  useFrame((_, dt) => {
    if (!ref.current) return;
    const k = prefersLessMotion() ? 1 : 1 - Math.exp(-Math.min(dt, 0.1) * 12);
    ref.current.rotation.y += (turn - ref.current.rotation.y) * k;
    // The whole Avatar fits, from the fins to the top of a tall hat.
    if (show === 'avatar') camera.position.set(0, 0.95, 3.15);
    else camera.position.set(0, 0.35, 3.6);
    camera.lookAt(0, show === 'avatar' ? 0.75 : 0, 0);
  });
  return <group ref={ref}>{children}</group>;
}
