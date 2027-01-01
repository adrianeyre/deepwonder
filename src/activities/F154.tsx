// A canvas has no other tag that a screen reader would call a picture.
/* oxlint-disable jsx-a11y/prefer-tag-over-role */
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Suspense, useCallback, useRef, useState } from 'react';
import * as THREE from 'three';
import { play } from '../audio/sound';
import { creature, say } from '../content';
import { prefersLessMotion } from '../game/store';
import { Clear, Model } from '../world/CreatureView';
import { Zoom } from '../world/zoom';
import { Cards, card, useSeed } from './b-shared';
import { Button, Good, ReadButton, Say, Source, shuffled, type ActivityProps, type Text } from './kit';

type Data = Record<
  'how' | 'stop' | 'move' | 'step' | 'near' | 'dist' | 'no' | 'next' | 'touch' | 'view' | 'words' | 'waiting',
  Text
> & { list: Record<string, { yaw: number; pitch: number; why: Text; source: string; look: Text }> };
/** Sixteen seconds from skin to whole animal. */
const SECONDS = 16;

function Dolly({
  yaw,
  pitch,
  backRef,
  onEnd,
}: {
  yaw: number;
  pitch: number;
  backRef: React.RefObject<{ at: number; going: boolean }>;
  onEnd: () => void;
}) {
  const { scene, camera } = useThree();
  const hit = useRef<THREE.Vector3 | null>(null);
  const seen = useRef(-1);
  useFrame((_, dt) => {
    const way = new THREE.Vector3(
      Math.sin(yaw) * Math.cos(pitch),
      Math.sin(pitch),
      Math.cos(yaw) * Math.cos(pitch),
    );
    if (!hit.current) {
      const ray = new THREE.Raycaster(way.clone().multiplyScalar(4), way.clone().negate());
      const found = ray.intersectObjects(scene.children, true).find((h) => (h.object as THREE.Mesh).isMesh);
      if (!found) return;
      hit.current = found.point.clone();
    }
    const b = backRef.current;
    if (b.going) {
      b.at = Math.min(1, b.at + Math.min(dt, 0.1) / SECONDS);
      if (b.at === 1) {
        b.going = false;
        onEnd();
      }
    }
    // Ease towards the asked place, so that a single step also moves gently.
    seen.current =
      seen.current < 0
        ? b.at
        : prefersLessMotion()
          ? b.at
          : seen.current + (b.at - seen.current) * Math.min(1, dt * 4);
    const u = seen.current;
    const near = 0.13;
    const far = 1.2;
    const from = hit.current.clone().multiplyScalar(1 - u ** 1.5);
    const d = near * (far / near) ** u;
    camera.position.copy(from).addScaledVector(way, d);
    camera.lookAt(from);
  });
  return null;
}
export default function F154({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [seed] = useSeed();
  const ids = shuffled(Object.keys(d.list), seed);
  const [n, setN] = useState(0);
  const id = ids[n % ids.length];
  const it = d.list[id];
  const back = useRef({ at: 0, going: !prefersLessMotion() });
  const [going, setGoing] = useState(() => !prefersLessMotion());
  const [ready, setReady] = useState('');
  const [won, setWon] = useState(false);
  const [tried, setTried] = useState<string[]>([]);
  const options = shuffled(
    [
      id,
      ...shuffled(
        ids.filter((x) => x !== id),
        seed + n * 3,
      ).slice(0, 3),
    ],
    seed + n,
  );
  const stop = useCallback(() => setGoing(false), []);
  const go = (on: boolean, at = back.current.at) => {
    back.current = { at, going: on };
    setGoing(on);
  };
  return (
    <>
      <p className="lead">
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <div
        style={{
          position: 'relative',
          aspectRatio: '16 / 10',
          maxWidth: '44rem',
          borderRadius: 18,
          overflow: 'hidden',
          background: 'linear-gradient(#bfe9f2,#4d9fbb)',
        }}
      >
        <Canvas
          key={id}
          role="img"
          aria-label={`${say(d.view)}. ${say(it.look)}`}
          dpr={[1, 1.75]}
          camera={{ position: [0, 0, 1.5], fov: 40, near: 0.01 }}
        >
          <Clear />
          <Zoom />
          <hemisphereLight args={['#e8f6ff', '#5a7a80', 2.1]} />
          <directionalLight position={[2, 4, 3]} intensity={2.6} />
          <Suspense fallback={null}>
            <Model id={id} animate={false} onReady={() => setReady(id)} />
          </Suspense>
          {ready === id && <Dolly yaw={it.yaw} pitch={it.pitch} backRef={back} onEnd={stop} />}
        </Canvas>
        {ready !== id && (
          <p
            style={{
              position: 'absolute',
              inset: 0,
              display: 'grid',
              placeItems: 'center',
              background: '#8ccadb',
              margin: 0,
              color: '#0c2b38',
            }}
          >
            <Say text={d.waiting} />
          </p>
        )}
      </div>
      <div className="row wrap">
        <Button
          icon={going ? 'pause' : 'play'}
          onClick={() => go(!going, back.current.at >= 1 ? 0 : back.current.at)}
        >
          <Say text={going ? d.stop : d.move} />
        </Button>
        <Button onClick={() => go(false, Math.min(1, back.current.at + 0.125))}>
          <Say text={d.step} />
        </Button>
        <Button onClick={() => go(false, 0)}>
          <Say text={d.near} />
        </Button>
      </div>
      <p>
        <b>
          <Say text={d.words} />:
        </b>{' '}
        <Say text={it.look} /> <ReadButton small text={it.look} />
      </p>
      <Cards
        list={options.map((x) => (won ? card(x) : { id: x, name: creature(x).name }))}
        tried={tried}
        right={won ? id : null}
        onPick={(x) => {
          if (x === id) {
            setWon(true);
            go(false, 1);
            play('right');
            finish();
          } else {
            setTried([...tried, x]);
            go(false, Math.min(1, back.current.at + 0.2));
            play('hint');
          }
        }}
      />
      <div aria-live="polite">
        {!won && tried.length > 0 && (
          <p className="note">
            <Say text={d.no} />
          </p>
        )}
        {won && (
          <Good>
            <b>{creature(id).name}</b>
            <p>
              <b>
                <Say text={d.touch} />:
              </b>{' '}
              <Say text={it.why} /> <ReadButton small text={it.why} />
            </p>
            <Source id={it.source} />
          </Good>
        )}
      </div>
      {won && (
        <Button
          kind="main"
          onClick={() => {
            setN(n + 1);
            setWon(false);
            setTried([]);
            go(!prefersLessMotion(), 0);
          }}
        >
          <Say text={d.next} />
        </Button>
      )}
    </>
  );
}
