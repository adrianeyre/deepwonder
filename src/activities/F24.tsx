import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type * as THREE from 'three';
import { play } from '../audio/sound';
import { captain } from '../audio/speech';
import { creature, say, t, type Text } from '../content';
import { useFrame } from '@react-three/fiber';
import type { ActivityProps } from './index';
import { Cuttlefish } from '../world/Skin';
import { Cast, Prop, SAND, Stage, floorAt, newClock } from './encounter';
import { Button, Fact, Facts, Good, ReadButton, Say, type Note } from './kit';

interface Hidden {
  creature: string;
  site: string;
  place?: Text;
  clue: Text;
  why: Note;
}
const SIDES = ['left', 'middle', 'right'] as const;
type Side = (typeof SIDES)[number];
/** Seconds of looking before each hint appears by itself. Nothing ever runs out. */
const HINTS = [12, 26, 42];
/** Which side each one is on, and what surrounds it. */
const WHERE: Record<string, { side: Side; size: number; up: number; props: [string, number][] }> = {
  octopus: {
    side: 'right',
    size: 0.95,
    up: 0.02,
    props: [
      ['rock-reef', 0.8],
      ['coral-brain', 0.7],
      ['rock-reef', 0.6],
    ],
  },
  'southern-stingray': {
    side: 'left',
    size: 1.2,
    up: -0.09,
    props: [
      ['flora-seagrass', 0.7],
      ['flora-sponge', 0.4],
    ],
  },
  'sargassum-fish': { side: 'middle', size: 0.34, up: 0, props: [['flora-sargassum', 1.4]] },
  'sargassum-crab': { side: 'right', size: 0.34, up: 0, props: [['flora-sargassum', 1.3]] },
  'shore-crab': {
    side: 'middle',
    size: 0.4,
    up: 0.02,
    props: [
      ['flora-wrack', 0.6],
      ['flora-algae', 0.5],
      ['flora-wrack', 0.5],
    ],
  },
  cuttlefish: {
    side: 'left',
    size: 0.75,
    up: 0.06,
    props: [
      ['rock-grey', 0.6],
      ['rock-grey', 0.8],
    ],
  },
};

function Ring({ at }: { at: [number, number, number] }) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame(({ camera, clock }) => {
    ref.current?.lookAt(camera.position);
    ref.current?.scale.setScalar(0.62 + Math.sin(clock.elapsedTime * 1.2) * 0.03);
  });
  return (
    <mesh ref={ref} position={at} renderOrder={5}>
      <torusGeometry args={[1, 0.03, 10, 64]} />
      <meshBasicMaterial color="#ffd24a" transparent opacity={0.95} depthTest={false} />
    </mesh>
  );
}

export default function F24({ data, finish }: ActivityProps) {
  const d = data as Record<
    'scene' | 'ask' | Side | 'no' | 'found' | 'hintleft' | 'hintmiddle' | 'hintright' | 'hintring',
    Text
  > & {
    list: Hidden[];
    notes: Note[];
  };
  const [n, setN] = useState(0);
  const [hints, setHints] = useState(0);
  const [found, setFound] = useState(false);
  const [miss, setMiss] = useState(false);
  const h = d.list[n];
  const w = WHERE[h.creature];
  const pan = SIDES.indexOf(w.side) - 1;
  const floats = h.site === 'sargasso';
  const spot = useMemo<[number, number, number]>(() => {
    const x = pan * 1.5;
    return [x, floats ? -0.75 : floorAt({ site: h.site, land: SAND }, x, 0) + w.up, 0];
  }, [pan, floats, h.site, w.up]);
  const clock = useRef(newClock(100000));
  const ring = useCallback(() => {
    // Three rising notes from the side where the animal is.
    [0, 1, 2].forEach((i) => setTimeout(() => play('echo', pan, 0.6 + i * 0.12), i * 260));
  }, [pan]);
  useEffect(() => {
    if (found) return;
    const ids = HINTS.map((s, i) => setTimeout(() => setHints((x) => Math.max(x, i + 1)), s * 1000));
    return () => ids.forEach(clearTimeout);
  }, [n, found]);
  const clues = [d[`hint${w.side}`], h.clue, d.hintring];
  const latest = clues[hints - 1];
  // Every hint is heard as well as seen: the notes come from the right side, then the words are read aloud.
  useEffect(() => {
    if (found || !latest) return;
    ring();
    const id = setTimeout(() => captain(latest, true), 900);
    return () => clearTimeout(id);
  }, [latest, found, ring]);
  const pick = (s: Side) => {
    if (found) return;
    if (s !== w.side) {
      setMiss(true);
      play('hint');
      setHints((x) => Math.min(3, x + 1));
      return;
    }
    setMiss(false);
    setFound(true);
    play('right');
    if (n + 1 === d.list.length) finish();
  };
  const name = creature(h.creature)?.name ?? t('cuttlefish');
  const y0 = floats ? -0.9 : floorAt({ site: h.site, land: SAND }, 0, 0);
  return (
    <div>
      <p className="eyebrow">{t('roundOf', { n: n + 1, all: d.list.length })}</p>
      <p className="lead">
        <Say text={d.ask} /> <ReadButton small text={d.ask} />
      </p>
      <Stage
        key={n}
        className="wide"
        clock={clock}
        label={found ? name : say(d.scene)}
        site={h.site}
        land={floats ? { ...SAND, shallow: 39, deep: 40 } : SAND}
        flora={{ reef: ['seagrass', 'sponge'], mangrove: ['seagrass'], kelp: ['urchinbed'] }[h.site] ?? []}
        few={0.5}
        surface={floats}
        water={{ depth: 6, visibility: 34 }}
        turn={0.15}
        view={() =>
          floats
            ? { at: [0, -1.05, 2.3], look: [0, -0.72, 0] }
            : { at: [0, y0 + 1.15, 2.6], look: [0, y0 + 0.15, 0] }
        }
        onPoint={(x) => pick(SIDES[Math.min(2, Math.floor(x * 3))])}
      >
        {SIDES.flatMap((s, i) =>
          Array.from({ length: 3 }, (_, j) => {
            const [prop, size] = w.props[(i + j) % w.props.length];
            const x = (i - 1) * 1.5 + [0.42, -0.45, 0.1][j];
            const z = [-0.35, -0.25, -0.75][j];
            const y = floats
              ? -0.55 - (j % 2) * 0.12
              : floorAt({ site: h.site, land: SAND }, x, z) + size * 0.2;
            return (
              <Prop
                key={`${s}${j}`}
                name={prop}
                lod={1}
                position={[x, y, z]}
                rotation={[0, i * 2 + j * 1.3, 0]}
                scale={size * (0.85 + ((i + j * 2) % 3) * 0.12)}
              />
            );
          }),
        )}
        {h.creature === 'cuttlefish' && (
          <Cuttlefish skin={found ? 'zebra' : 'mottle'} x={spot[0]} y={spot[1] + 0.08} size={w.size} />
        )}
        <Cast
          id={h.creature}
          size={w.size}
          bottom={!floats && h.creature !== 'cuttlefish'}
          move={(_, c) => ({
            x: spot[0],
            hide: h.creature === 'cuttlefish',
            y: spot[1] + (floats ? Math.sin(c.s * 0.7) * 0.02 : found && w.up < 0 ? 0.13 : 0),
            z: spot[2],
            yaw: 0.9,
            pitch: 0,
            // Once it has been found, it stops matching the background so that everyone can see it.
            doing: found ? 'swim' : 'rest',
          })}
        />
        {(hints >= 3 || found) && <Ring at={[spot[0], spot[1] + 0.1, spot[2]]} />}
      </Stage>
      <div className="row wrap">
        {SIDES.map((s) => (
          <Button key={s} disabled={found} onClick={() => pick(s)}>
            {say(d[s])}
          </Button>
        ))}
        {!found && hints < 3 && (
          <Button kind="quiet" onClick={() => setHints(hints + 1)}>
            {t('hint')}
          </Button>
        )}
        {!found && hints > 0 && (
          <Button kind="quiet" icon="speak" onClick={ring}>
            {t('hearAgain')}
          </Button>
        )}
      </div>
      <div aria-live="polite">
        {!found && miss && (
          <p className="note">
            <Say text={d.no} />
          </p>
        )}
        {!found &&
          clues.slice(0, hints).map((c, i) => (
            <p key={i} className="note">
              <Say text={c} /> <ReadButton small text={c} />
            </p>
          ))}
        {found && (
          <Good>
            <b>
              <Say text={d.found} /> {name}.
            </b>
            <Fact note={h.why} />
            <Button
              kind="main"
              onClick={() => {
                setN((n + 1) % d.list.length);
                setHints(0);
                setFound(false);
                setMiss(false);
              }}
            >
              {n + 1 === d.list.length ? t('playAgain') : t('next')}
            </Button>
          </Good>
        )}
      </div>
      <Facts notes={d.notes} />
    </div>
  );
}
