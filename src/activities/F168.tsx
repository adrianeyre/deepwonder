import { useRef, useState } from 'react';
import { Ask, Line, type Note, type Quest, type Text } from './c-shared';
import Gear from './c-gear';
import { Button, Say, type ActivityProps } from './kit';
import { say } from '../content';

interface Item {
  id: string;
  year: Text;
  name: Text;
  land: Text;
  notes: Note[];
  parts: { text: Text }[];
}
type Data = { items: Item[]; play: Quest } & Record<
  'line' | 'turn' | 'left' | 'right' | 'up' | 'down' | 'drawn' | 'next' | 'back' | 'parts' | 'model',
  Text
>;
export default function F168({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [at, setAt] = useState(0);
  const [seen, setSeen] = useState([0]);
  const [turn, setTurn] = useState(0.5);
  const [tilt, setTilt] = useState(0.15);
  const from = useRef<[number, number] | null>(null);
  const i = d.items[at];
  const go = (n: number) => {
    setAt(n);
    setTurn(0.5);
    setTilt(0.15);
    if (!seen.includes(n)) setSeen([...seen, n]);
  };
  const lean = (v: number) => setTilt((x) => Math.max(-1.2, Math.min(1.2, x + v)));
  return (
    <>
      <ol className="c-line-of-time" aria-label={say(d.line)}>
        {d.items.map((x, n) => (
          <li key={x.id}>
            <button type="button" aria-pressed={n === at} onClick={() => go(n)}>
              <b>
                <Say text={x.year} />
              </b>
              <small>
                <Say text={x.name} />
              </small>
            </button>
          </li>
        ))}
      </ol>
      <div className="c-two">
        <div>
          <button
            type="button"
            className="c-model"
            aria-label={`${say(d.model)}: ${say(i.name)}. ${say(d.turn)}`}
            onPointerDown={(e) => {
              from.current = [e.clientX, e.clientY];
              e.currentTarget.setPointerCapture(e.pointerId);
            }}
            onPointerMove={(e) => {
              if (!from.current) return;
              const [x, y] = from.current;
              setTurn((t) => t + (e.clientX - x) * 0.011);
              lean((e.clientY - y) * 0.008);
              from.current = [e.clientX, e.clientY];
            }}
            onPointerUp={() => (from.current = null)}
            onPointerCancel={() => (from.current = null)}
            onKeyDown={(e) => {
              const k = {
                ArrowLeft: [-0.25, 0],
                ArrowRight: [0.25, 0],
                ArrowUp: [0, -0.2],
                ArrowDown: [0, 0.2],
              }[e.key];
              if (!k) return;
              e.preventDefault();
              setTurn((t) => t + k[0]);
              lean(k[1]);
            }}
          >
            <Gear id={i.id} turn={turn} tilt={tilt} />
          </button>
          <div className="row c-row">
            <Button onClick={() => setTurn((t) => t - 0.5)}>
              <Say text={d.left} />
            </Button>
            <Button onClick={() => setTurn((t) => t + 0.5)}>
              <Say text={d.right} />
            </Button>
            <Button onClick={() => lean(0.35)}>
              <Say text={d.up} />
            </Button>
            <Button onClick={() => lean(-0.35)}>
              <Say text={d.down} />
            </Button>
          </div>
          <small>
            <Say text={d.turn} />
          </small>
        </div>
        <div aria-live="polite">
          <p className="eyebrow">
            <Say text={i.year} />, <Say text={i.land} />
          </p>
          <h3>
            <Say text={i.name} />
          </h3>
          {i.notes.map((n, k) => (
            <Line key={k} note={n} />
          ))}
          <h4>
            <Say text={d.parts} />
          </h4>
          <ul>
            {i.parts.map((p, k) => (
              <li key={k}>
                <Say text={p.text} />
              </li>
            ))}
          </ul>
          <div className="row c-row">
            <Button disabled={at === 0} onClick={() => go(at - 1)}>
              <Say text={d.back} />
            </Button>
            <Button kind="main" disabled={at === d.items.length - 1} onClick={() => go(at + 1)}>
              <Say text={d.next} />
            </Button>
          </div>
        </div>
      </div>
      {seen.length >= 6 && <Ask q={d.play} onDone={finish} />}
      <p>
        <small>
          <Say text={d.drawn} />
        </small>
      </p>
    </>
  );
}
