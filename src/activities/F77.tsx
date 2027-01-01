import { useEffect, useRef, useState } from 'react';
import { say } from '../content';
import {
  Button,
  Choice,
  Drawing,
  Good,
  Pic,
  ReadButton,
  Say,
  Source,
  thumb,
  type ActivityProps,
  type Text,
} from './kit';
import './b.css';

interface Entry {
  id: string;
  name: Text;
  v: number;
  est: boolean;
  text: Text;
  source: string;
  pic?: string;
}
interface Event {
  id: 'speed' | 'dive' | 'jump';
  name: Text;
  unit: Text;
  order: Text;
  label: Text;
  list: Entry[];
}
type Data = Record<
  | 'pickEvent'
  | 'go'
  | 'again'
  | 'pick'
  | 'ask'
  | 'est'
  | 'measured'
  | 'estNote'
  | 'results'
  | 'fair'
  | 'human'
  | 'standin',
  Text
> & { events: Event[] };

/** A person, drawn for each event. */
function person(g: CanvasRenderingContext2D, x: number, y: number, s: number, up: boolean) {
  g.save();
  g.translate(x, y);
  g.scale(s, s);
  g.rotate(up ? -Math.PI / 2.6 : 0);
  g.strokeStyle = '#0c2b38';
  g.fillStyle = '#c98a5e';
  g.lineWidth = 7;
  g.lineCap = 'round';
  g.beginPath();
  g.moveTo(-14, 0);
  g.lineTo(14, 0);
  g.lineTo(34, 7);
  g.moveTo(14, 0);
  g.lineTo(35, -5);
  g.stroke();
  g.strokeStyle = '#c98a5e';
  g.lineWidth = 5;
  g.beginPath();
  g.moveTo(-12, 0);
  g.lineTo(-38, -6);
  g.moveTo(-12, 0);
  g.lineTo(-36, 5);
  g.stroke();
  g.beginPath();
  g.arc(-22, -1, 8, 0, 7);
  g.fill();
  g.restore();
}
/** Pictures face left in the game, so they are turned round to swim to the right. */
function animal(
  g: CanvasRenderingContext2D,
  img: HTMLImageElement | undefined,
  x: number,
  y: number,
  w: number,
  turn: number,
) {
  if (!img?.complete || !img.naturalWidth) return;
  g.save();
  g.translate(x, y);
  g.rotate(turn);
  g.scale(-1, 1);
  g.drawImage(img, -w / 2, -w * 0.375, w, w * 0.75);
  g.restore();
}

function Show({ e, list }: { e: Event; list: Entry[] }) {
  const imgs = useRef<Record<string, HTMLImageElement>>({});
  useEffect(() => {
    for (const x of list)
      if (x.pic && !imgs.current[x.pic]) {
        const i = new Image();
        i.src = thumb(x.pic);
        imgs.current[x.pic] = i;
      }
  }, [list]);
  const max = Math.max(...list.map((x) => x.v));
  const height = e.id === 'speed' ? 70 * list.length + 40 : 430;
  return (
    <Drawing
      height={height}
      label={`${say(e.label)} ${[...list]
        .sort((a, b) => b.v - a.v)
        .map((x) => `${say(x.name)}, ${x.v} ${say(e.unit)}`)
        .join('. ')}`}
      draw={(g, s, w, h) => {
        const sea = g.createLinearGradient(0, 0, 0, h);
        const jump = e.id === 'jump';
        const line = jump ? h * 0.82 : 34;
        sea.addColorStop(0, jump ? '#bfe4f3' : '#8fd6e6');
        sea.addColorStop(1, e.id === 'dive' ? '#062a38' : jump ? '#eaf7fa' : '#3a9cb8');
        g.fillStyle = sea;
        g.fillRect(0, 0, w, h);
        g.font = '700 15px Atkinson, sans-serif';
        g.textBaseline = 'middle';
        const label = (txt: string, x: number, y: number, mid = true) => {
          const tw = g.measureText(txt).width;
          g.fillStyle = 'rgba(255,255,255,.93)';
          g.beginPath();
          g.roundRect(x - (mid ? tw / 2 : 0) - 6, y - 11, tw + 12, 22, 6);
          g.fill();
          g.fillStyle = '#0c2b38';
          g.fillText(txt, x - (mid ? tw / 2 : 0), y);
        };
        const one = (x: Entry, px: number, py: number, size: number, turn: number) =>
          x.pic
            ? animal(g, imgs.current[x.pic], px, py, size, turn)
            : person(g, px, py, size / 80, turn < 0 && jump);
        if (e.id === 'speed') {
          // The fastest takes 6 seconds to cross. Everyone else is slower by the true amount.
          list.forEach((x, i) => {
            const y = 40 + i * 70 + 25;
            g.strokeStyle = 'rgba(255,255,255,.6)';
            g.setLineDash([10, 10]);
            g.beginPath();
            g.moveTo(0, y + 35);
            g.lineTo(w, y + 35);
            g.stroke();
            g.setLineDash([]);
            const u = Math.min(1, ((s % 14) / 6) * (x.v / max));
            const px = 60 + u * (w - 120);
            one(x, px, y + Math.sin(s * 5 + i) * 2, 92, 0);
            label(`${say(x.name)}, ${x.v} ${say(e.unit)}`, 10, y - 27, false);
          });
          g.fillStyle = '#0c2b38';
          g.fillRect(w - 16, 0, 4, h);
          return;
        }
        const colW = (w - 70) / list.length;
        g.strokeStyle = jump ? '#7a95a0' : 'rgba(255,255,255,.55)';
        const steps = 6;
        const top = jump ? 7 : 3000;
        const span = jump ? line - 50 : h - line - 50;
        for (let i = 1; i <= steps; i++) {
          const v = jump ? i : i * 500;
          const y = jump ? line - (v / top) * span : line + (v / top) * span;
          g.beginPath();
          g.moveTo(58, y);
          g.lineTo(w, y);
          g.stroke();
          label(`${v} m`, 6, y, false);
        }
        if (jump) {
          g.fillStyle = '#2b87a5';
          g.fillRect(0, line, w, h - line);
        }
        list.forEach((x, i) => {
          const cx = 74 + colW * (i + 0.5);
          if (jump) {
            const u = (s * 0.32 + i * 0.13) % 1;
            const y = line - Math.max(-0.1, Math.sin(u * Math.PI * 1.4)) * (x.v / top) * span;
            const peak = line - (x.v / top) * span;
            g.strokeStyle = '#b63d20';
            g.lineWidth = 3;
            g.beginPath();
            g.moveTo(cx - 40, peak);
            g.lineTo(cx + 40, peak);
            g.stroke();
            g.lineWidth = 1;
            one(x, cx, y, 90, u < 0.36 ? -0.7 : 0.6);
            label(`${x.v} m`, cx, peak - 16);
          } else {
            const u = Math.min(1, (s % 13) / 8);
            const y = line + Math.min((x.v / top) * span, u * (max / top) * span);
            g.strokeStyle = 'rgba(255,255,255,.8)';
            g.beginPath();
            g.moveTo(cx, line);
            g.lineTo(cx, y);
            g.stroke();
            one(x, cx, y, 84, u < 1 ? 0.5 : 0);
            label(`${x.v} m`, cx, Math.min(h - 14, y + 34));
          }
        });
      }}
    />
  );
}
export default function F77({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [n, setN] = useState(0);
  const e = d.events[n];
  const [chosen, setChosen] = useState<string[]>([]);
  const [guess, setGuess] = useState<string | null>(null);
  const [run, setRun] = useState(0);
  const list = [e.list[0], ...e.list.filter((x) => chosen.includes(x.id))];
  const sorted = [...list].sort((a, b) => b.v - a.v);
  return (
    <>
      <Choice
        label={say(d.pickEvent)}
        value={n}
        options={d.events.map((x, i) => ({ value: i, label: say(x.name) }))}
        set={(i) => {
          setN(i);
          setChosen([]);
          setGuess(null);
          setRun(0);
        }}
      />
      <p>
        <Say text={d.pick} /> <ReadButton small text={d.pick} />
      </p>
      <ul className="b-cards">
        {e.list.slice(1).map((x) => (
          <li key={x.id}>
            <button
              type="button"
              aria-pressed={chosen.includes(x.id)}
              disabled={!chosen.includes(x.id) && chosen.length > 3}
              onClick={() => {
                setRun(0);
                setGuess(null);
                setChosen(chosen.includes(x.id) ? chosen.filter((c) => c !== x.id) : [...chosen, x.id]);
              }}
            >
              <Pic id={x.pic!} size={110} alt="" />
              <span>
                <Say text={x.name} />
              </span>
            </button>
          </li>
        ))}
      </ul>
      {chosen.length > 0 && run === 0 && (
        <>
          <Choice
            label={say(d.ask)}
            value={guess ?? ''}
            options={list.map((x) => ({ value: x.id, label: say(x.name) }))}
            set={setGuess}
          />
          <Button
            kind="main"
            icon="play"
            disabled={!guess}
            onClick={() => {
              setRun(1);
              finish();
            }}
          >
            <Say text={d.go} />
          </Button>
        </>
      )}
      {run > 0 && (
        <>
          <Show key={`${n}-${run}`} e={e} list={list} />
          <Button icon="again" onClick={() => setRun(run + 1)}>
            <Say text={d.again} />
          </Button>
          <Good>
            <b>
              <Say text={sorted[0].name} />: {sorted[0].v} <Say text={e.unit} />.
            </b>{' '}
            <Say text={d.fair} />
          </Good>
          <h3>
            <Say text={d.results} />
          </h3>
          <p>
            <Say text={e.order} />
          </p>
          <ol>
            {sorted.map((x) => (
              <li key={x.id} className="entry">
                <b>
                  <Say text={x.name} />: {x.v.toLocaleString()} <Say text={e.unit} />
                </b>{' '}
                <span className="label">
                  <Say text={x.est ? d.est : d.measured} />
                </span>
                <br />
                <Say text={x.text} /> <ReadButton small text={x.text} /> <Source id={x.source} />
              </li>
            ))}
          </ol>
          <p>
            <small>
              <Say text={d.estNote} /> <Say text={d.standin} />
            </small>
          </p>
        </>
      )}
    </>
  );
}
