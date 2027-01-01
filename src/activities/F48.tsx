import { useRef, useState } from 'react';
import { z } from 'zod';
import { say, type Text } from '../content';
import { useProfile } from '../game/store';
import type { ActivityProps } from './index';
import { Cast, Prop, SAND, Stage, floorAt, newClock } from './encounter';
import { Button, Facts, Good, Say, Slider, useMade, type Note } from './kit';

const Y = floorAt({ land: SAND }, 0, 0);
/** Metres each year, inside the measured range of 5 to 10 centimetres. */
const YEARLY = 0.07;
const START = 0.18;
const FULL = 12;
const shape = z.object({ at: z.number().int().min(0).nullable() });
const NONE = { at: null };
const bar = <meshStandardMaterial color="#d9dcd6" roughness={0.5} />;

export default function F48({ data, finish }: ActivityProps) {
  const d = data as Record<
    'scene' | 'plant' | 'one' | 'age' | 'zero' | 'next' | 'see' | 'years' | 'size',
    Text
  > & {
    notes: Note[];
  };
  const p = useProfile();
  const [{ at }, save] = useMade<{ at: number | null }>('F48', shape, NONE);
  const real = at === null ? 0 : Math.max(0, (p?.dives ?? 0) - at);
  const [ahead, setAhead] = useState(0);
  const years = Math.min(FULL, real + ahead);
  const clock = useRef(newClock(1000));
  const tall = START + years * YEARLY;
  return (
    <div>
      <p className="big" aria-live="polite">
        {at !== null &&
          (years === 0 ? say(d.zero) : years === 1 ? say(d.one) : say(d.age).replace('{n}', String(years)))}
      </p>
      <Stage
        clock={clock}
        label={`${say(d.scene)}. ${say(d.size).replace('{n}', String(Math.round(tall * 100)))}.`}
        land={SAND}
        flora={['seagrass', 'soft', 'fan', 'sponge']}
        few={0.6}
        water={{ depth: 7, visibility: 40, colour: '#1190b8' }}
        view={() => ({ at: [1.6, Y + 1.7, 3.9], look: [0, Y + 1, 0] })}
      >
        {[-0.7, 0.7].map((zz) => (
          <group key={zz} position={[0, Y, zz]}>
            {[-1.5, 1.5].map((x) => (
              <mesh key={x} position={[x, 0.6, 0]}>
                <cylinderGeometry args={[0.035, 0.035, 1.3, 12]} />
                {bar}
              </mesh>
            ))}
            <mesh position={[0, 1.1, 0]} rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.028, 0.028, 3, 12]} />
              {bar}
            </mesh>
          </group>
        ))}
        {at !== null &&
          Array.from({ length: 10 }, (_, i) => (
            <Prop
              key={i}
              name="coral-staghorn"
              lod={1}
              tint={['#f3d9a4', '#ffe2b8', '#e9c48f'][i % 3]}
              scale={tall * (0.86 + ((i * 7) % 5) * 0.06)}
              rotation={[0, i * 1.9, 0]}
              position={[-1.2 + (i % 5) * 0.6, Y + 1.12 + tall * 0.28, i < 5 ? -0.7 : 0.7]}
            />
          ))}
        {years > 2 && (
          <Cast
            id="grey-snapper"
            count={Math.min(12, years)}
            size={0.24}
            move={(i, c) => {
              const a = c.s * 0.25 + i;
              return { x: Math.cos(a) * 1.5, y: Y + 1.5 + Math.sin(a * 2 + i) * 0.35, z: Math.sin(a) * 1.1 };
            }}
          />
        )}
      </Stage>
      {at === null ? (
        <Button
          kind="main"
          onClick={() => {
            save({ at: p?.dives ?? 0 });
            finish();
          }}
        >
          {say(d.plant)}
        </Button>
      ) : (
        <>
          <p className="lead">{say(d.size).replace('{n}', String(Math.round(tall * 100)))}</p>
          <Good>
            <Say text={d.next} />
          </Good>
          {real < FULL && (
            <Slider
              label={`${say(d.see)} (${say(d.years).toLowerCase()})`}
              value={ahead}
              set={setAhead}
              min={0}
              max={FULL - real}
              step={1}
            />
          )}
        </>
      )}
      <Facts notes={d.notes} />
    </div>
  );
}
