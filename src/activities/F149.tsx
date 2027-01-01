import { useRef, useState } from 'react';
import { say, t, type Text } from '../content';
import { play } from '../audio/sound';
import type { ActivityProps } from './index';
import { Cast, Prop, SAND, Stage, newClock } from './encounter';
import { Button, Facts, Good, Icon, Say, Slider, type Note } from './kit';

interface Thing {
  id: string;
  at: number;
  text: Text;
}
const rad = (d: number) => (d * Math.PI) / 180;
const place = (deg: number, r: number) => ({ x: Math.sin(rad(deg)) * r, z: -Math.cos(rad(deg)) * r });
const apart = (a: number, b: number) => Math.abs(((((a - b) % 360) + 540) % 360) - 180);
const NAMES = ['north', 'east', 'south', 'west'] as const;

export default function F149({ data, finish }: ActivityProps) {
  const d = data as Record<
    'scene' | 'turn' | 'left' | 'right' | 'look' | 'spot' | 'nothing' | 'mirror' | 'mirrorlabel',
    Text
  > & {
    things: Thing[];
    notes: Note[];
  };
  const [face, setFace] = useState(0);
  const [seen, setSeen] = useState<string[]>([]);
  const [told, setTold] = useState<Thing | null | 'none'>(null);
  const now = useRef(0);
  const clock = useRef(newClock(100000));
  const compass = t(NAMES[Math.round(((face + 360) % 360) / 90) % 4]);
  const spot = () => {
    const th = d.things.find((x) => apart(x.at, face) < 17);
    setTold(th ?? 'none');
    play(th ? 'right' : 'hint');
    if (!th) return;
    const next = seen.includes(th.id) ? seen : [...seen, th.id];
    setSeen(next);
    if (next.length >= 3) finish();
  };
  const boat = place(-40, 30);
  const whale = place(170, 26);
  const puffin = place(-120, 4.5);
  return (
    <div>
      <Stage
        className="scope"
        clock={clock}
        label={`${say(d.scene)}. ${compass}`}
        site="bluewater"
        land={{ ...SAND, shallow: 39, deep: 40 }}
        flora={[]}
        surface
        turn={0}
        water={{ depth: 1, visibility: 40, colour: '#0f6d9e' }}
        view={() => {
          // The tube turns slowly, whatever the control asks for.
          now.current += (face - now.current) * 0.04;
          const p = place(now.current, 10);
          return { at: [0, 1.25, 0], look: [p.x, 1.05, p.z], stick: true };
        }}
      >
        <Prop name="boat" lod={1} scale={15} position={[boat.x, 2.55, boat.z]} rotation={[0, 1.2, 0]} plain />
        <Cast
          id="gull"
          count={3}
          size={1.1}
          move={(i, c) => {
            const p = place(25 + Math.sin(c.s * 0.13 + i * 2) * 8, 13 + i * 3);
            return { ...p, y: 2.6 + i * 0.7 + Math.sin(c.s * 0.5 + i) * 0.3 };
          }}
        />
        <Cast
          id="common-dolphin"
          count={4}
          size={2.1}
          move={(i, c) => {
            const f = ((c.s * 0.22 + i * 0.27) % 1) * 1;
            const p = place(84 + f * 24, 13 + i * 2);
            return { ...p, y: Math.sin(f * Math.PI * 2) * 1.5 - 0.5 };
          }}
        />
        <Cast
          id="humpback-whale"
          size={13}
          move={(_, c) => ({ ...whale, y: -1.15 + Math.sin(c.s * 0.25) * 0.45, yaw: 1.4, pitch: 0 })}
        />
        <Cast
          id="atlantic-puffin"
          size={0.5}
          move={(_, c) => ({
            ...puffin,
            y: 0.06 + Math.sin(c.s * 0.9) * 0.05,
            yaw: 2 + Math.sin(c.s * 0.2) * 0.4,
            pitch: 0,
          })}
        />
      </Stage>
      <Slider
        label={`${say(d.turn)} (${compass})`}
        value={face}
        set={setFace}
        min={-180}
        max={180}
        step={5}
      />
      <div className="row wrap">
        <Button onClick={() => setFace(Math.max(-180, face - 20))}>{say(d.left)}</Button>
        <Button kind="main" onClick={spot}>
          {say(d.spot)}
        </Button>
        <Button onClick={() => setFace(Math.min(180, face + 20))}>{say(d.right)}</Button>
      </div>
      <div aria-live="polite">
        {told && (
          <Good>
            <Say text={told === 'none' ? d.nothing : told.text} />
          </Good>
        )}
      </div>
      <p>
        {d.things.map((x) => (
          <Icon key={x.id} name={seen.includes(x.id) ? 'tick' : 'compass'} />
        ))}
      </p>
      <h3>{say(d.mirror)}</h3>
      <svg
        viewBox="0 0 420 260"
        className="drawing"
        role="img"
        aria-label={say(d.mirrorlabel)}
        style={{ maxWidth: '26rem' }}
      >
        <rect width="420" height="260" fill="#cfeef6" />
        <rect y="86" width="420" height="174" fill="#2b8fb0" />
        <path
          d="M170 30h70v36h-30v130h60v36H140v-36h30z"
          fill="#f4f1e6"
          stroke="#123"
          strokeWidth="4"
          transform="translate(0 0)"
        />
        <path d="M176 62L208 34" stroke="#5f7d8c" strokeWidth="7" />
        <path d="M176 200L208 228" stroke="#5f7d8c" strokeWidth="7" />
        <path d="M400 48H192V214H330" fill="none" stroke="#e08a00" strokeWidth="5" strokeDasharray="12 7" />
        <path d="M318 204l16 10-16 10z" fill="#e08a00" />
        <path d="M345 214q22-20 44 0q-22 20-44 0z" fill="#fff" stroke="#123" strokeWidth="3" />
        <circle cx="365" cy="214" r="7" fill="#123" />
      </svg>
      <p>
        <Say text={d.mirrorlabel} />
      </p>
      <Facts notes={d.notes} />
    </div>
  );
}
