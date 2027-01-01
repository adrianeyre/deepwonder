import { useRef, useState } from 'react';
import { Ask, Line, blob, fill, spot, wave, type Note, type Quest, type Text } from './c-shared';
import { Button, Drawing, Good, ReadButton, Say, type ActivityProps } from './kit';
import { play } from '../audio/sound';
import { say } from '../content';

type G = CanvasRenderingContext2D;
type Tab = 'flags' | 'rip' | 'call' | 'rules';
type Move = 'shore' | 'along' | 'float';
interface Flag {
  id: string;
  name: Text;
  say: Note;
}
type Data = {
  tabs: Record<Tab, Text>;
  flags: Flag[];
  asks: { ask: Text; answer: string }[];
  ripDo: Record<Move, Text>;
  ripSay: Record<Move | 'start' | 'free' | 'home', Text>;
  ripNotes: Note[];
  call: Quest[];
  rules: Note[];
} & Record<
  | 'warn'
  | 'checked'
  | 'scene'
  | 'flagAsk'
  | 'quiz'
  | 'yes'
  | 'look'
  | 'ripScene'
  | 'ripIntro'
  | 'ripTry'
  | 'ripAgain'
  | 'ripDist'
  | 'raise'
  | 'ripModel'
  | 'callIntro'
  | 'callEnd'
  | 'ready',
  Text
>;

/** A flag that moves in the wind, drawn in strips. */
function flag(g: G, id: string, x: number, y: number, s: number, k = 1) {
  g.save();
  g.translate(x, y);
  g.scale(k, k);
  g.fillStyle = '#d9dee0';
  g.fillRect(-3, -112, 6, 116);
  const at = (i: number) => Math.sin(s * 2.4 - i * 0.55) * (1 + i * 0.32);
  if (id === 'sock') {
    for (let i = 0; i < 5; i++) {
      const r = 15 - i * 1.7;
      g.fillStyle = i % 2 ? '#fff' : '#f07818';
      g.beginPath();
      g.moveTo(3 + i * 16, -100 - r + at(i * 1.5));
      g.lineTo(19 + i * 16, -100 - r + 1.7 + at(i * 1.5 + 1.5));
      g.lineTo(19 + i * 16, -100 + r - 1.7 + at(i * 1.5 + 1.5));
      g.lineTo(3 + i * 16, -100 + r + at(i * 1.5));
      g.fill();
    }
  } else
    for (let i = 0; i < 16; i++)
      for (let j = 0; j < 4; j++) {
        g.fillStyle =
          id === 'red'
            ? '#d3202b'
            : id === 'redyellow'
              ? j < 2
                ? '#d3202b'
                : '#ffcf1f'
              : (Math.floor(i / 8) + Math.floor(j / 2)) % 2
                ? '#111'
                : '#fff';
        g.fillRect(3 + i * 4.6, -110 + j * 12 + at(i), 5.2, 12.6);
      }
  g.restore();
}
function Flags({ d, done }: { d: Data; done: () => void }) {
  const [at, setAt] = useState<string | null>(null);
  const [n, setN] = useState(0);
  const [msg, setMsg] = useState<Text | null>(null);
  const [seen, setSeen] = useState<string[]>([]);
  const f = d.flags.find((x) => x.id === at);
  const quiz = seen.length === d.flags.length ? d.asks[n] : undefined;
  return (
    <>
      <Drawing
        height={330}
        label={say(d.scene)}
        draw={(g, s, w, h) => {
          fill(g, 0, 0, w, h * 0.4, '#8ccbe6', '#e6f4f4');
          fill(g, 0, h * 0.36, w, h * 0.3, '#2d8fae', '#7cc7d0');
          wave(g, h * 0.52 + Math.sin(s * 0.5) * 5, w, h, 6, s * 0.4, '#ffffff', 62);
          wave(g, h * 0.55 + Math.sin(s * 0.5) * 5, w, h, 6, s * 0.4, '#ecd49a', 62);
          for (let i = 0; i < 30; i++)
            blob(g, spot(i) * w, h * (0.68 + spot(i, 2) * 0.3), 3, 1.6, 'rgba(140,105,50,0.35)');
          // Swimmers between the two flags, surfers beside the chequered one.
          for (let i = 0; i < 4; i++)
            blob(
              g,
              60 + i * 34,
              h * 0.44 + Math.sin(s + i) * 3,
              6,
              6,
              ['#7a4a2c', '#e2b08c', '#5b3620', '#c98e63'][i],
            );
          for (let i = 0; i < 2; i++) {
            const x = 290 + i * 66;
            const y = h * 0.44 + Math.sin(s * 0.9 + i * 2) * 3;
            blob(g, x, y + 5, 25, 4, '#f7f0dc');
            g.fillStyle = '#23424f';
            g.fillRect(x - 4, y - 15, 8, 18);
            blob(g, x, y - 20, 5.5, 5.5, '#c98e63');
          }
          const feet = h * 0.9;
          flag(g, 'redyellow', 34, feet, s, at === 'redyellow' ? 1.18 : 1);
          flag(g, 'redyellow', 178, feet, s + 1, at === 'redyellow' ? 1.18 : 1);
          flag(g, 'chequered', 300, feet, s + 2, at === 'chequered' ? 1.18 : 1);
          flag(g, 'red', 448, feet, s + 3, at === 'red' ? 1.18 : 1);
          flag(g, 'sock', 592, feet, s + 4, at === 'sock' ? 1.18 : 1);
        }}
      />
      <p className="lead">
        <Say text={quiz ? quiz.ask : d.flagAsk} /> <ReadButton small text={quiz ? quiz.ask : d.flagAsk} />
      </p>
      <ul className="c-cards">
        {d.flags.map((x) => (
          <li key={x.id}>
            <button
              type="button"
              aria-pressed={at === x.id}
              onClick={() => {
                setAt(x.id);
                if (!seen.includes(x.id)) setSeen([...seen, x.id]);
                if (!quiz) return;
                const ok = x.id === quiz.answer;
                play(ok ? 'right' : 'hint');
                setMsg(ok ? d.yes : d.look);
                if (ok) {
                  setN(n + 1);
                  if (n + 1 === d.asks.length) done();
                }
              }}
            >
              <Drawing width={110} height={96} label="" draw={(g, s) => flag(g, x.id, 16, 92, s, 0.8)} />
              <b>
                <Say text={x.name} />
              </b>
            </button>
          </li>
        ))}
      </ul>
      <div aria-live="polite">
        {msg && (
          <p>
            <b>
              <Say text={msg} />
            </b>
          </p>
        )}
        {f && (
          <div className="note">
            <b>
              <Say text={f.name} />
            </b>
            <Line note={f.say} />
          </div>
        )}
      </div>
    </>
  );
}

// Metres and seconds, seen from above. The rip runs straight out in the middle and fades beyond the breaking waves.
const RIP = 1;
const SWIM = 0.6;
const WIDTH = 9;
const start = { x: 0, y: 22 };
const flow = (x: number, y: number) => (y > 60 ? 0 : RIP * Math.exp(-((x / WIDTH) ** 4)));
function Rip({ d, done }: { d: Data; done: () => void }) {
  const p = useRef({ ...start, move: null as Move | null, last: 0, help: 0 });
  const [move, setMove] = useState<Move | null>(null);
  const [state, setState] = useState<'start' | 'free' | 'home' | 'go'>('start');
  const [dist, setDist] = useState(start.y);
  const [worked, setWorked] = useState<string[]>([]);
  const text =
    state === 'home'
      ? d.ripSay.home
      : state === 'free'
        ? d.ripSay.free
        : move
          ? d.ripSay[move]
          : d.ripSay.start;
  const px = (x: number) => 360 + x * 9;
  const py = (y: number) => 366 - y * 5;
  return (
    <>
      <p>
        <Say text={d.ripIntro} /> <ReadButton small text={d.ripIntro} />
      </p>
      <div className="c-fit">
        <Drawing
          height={420}
          label={say(d.ripScene)}
          draw={(g, s, w, h) => {
            const q = p.current;
            const dt = Math.min(0.1, Math.max(0, s - q.last)) * 4;
            q.last = s;
            if (q.move && q.y > 0) {
              const out = Math.abs(q.x) > WIDTH * 1.35;
              if (q.move === 'along' && !out) q.x += SWIM * dt;
              if ((q.move === 'shore' && q.y > 0) || (q.move === 'along' && out)) q.y -= SWIM * dt;
              q.y = Math.min(62, q.y + flow(q.x, q.y) * dt);
              if (q.move === 'float') {
                q.help = Math.min(1, q.help + dt / 60);
                if (q.help === 1) {
                  q.y = Math.max(0, q.y - 1.6 * dt);
                  q.x += 0.5 * dt;
                }
              }
              if (Math.round(q.y) !== dist) setDist(Math.round(q.y));
              if (q.y <= 0) {
                if (state !== 'home') {
                  setState('home');
                  play('right');
                  const now = [...new Set([...worked, q.move])];
                  setWorked(now);
                  done();
                }
              } else if (out && state !== 'free' && q.move === 'along') setState('free');
            }
            fill(g, 0, 0, w, h, '#14607e', '#5fbccb');
            // White water breaks on both sides. The rip is the calm, darker lane between.
            for (let r = 0; r < 4; r++)
              for (const side of [-1, 1]) {
                g.strokeStyle = `rgba(255,255,255,${0.85 - r * 0.14})`;
                g.lineWidth = 9 - r;
                g.lineCap = 'round';
                g.beginPath();
                for (let i = 0; i <= 12; i++) {
                  const x = 360 + side * (118 + i * 24);
                  const y = 330 - r * 54 + Math.sin(i * 0.9 + s * 0.8 + r) * 6 + (((s * 9) % 54) - 27) * 0.5;
                  if (i) g.lineTo(x, y);
                  else g.moveTo(x, y);
                }
                g.stroke();
              }
            const l = g.createLinearGradient(260, 0, 460, 0);
            l.addColorStop(0, 'rgba(8,58,84,0)');
            l.addColorStop(0.5, 'rgba(8,58,84,0.62)');
            l.addColorStop(1, 'rgba(8,58,84,0)');
            g.fillStyle = l;
            g.fillRect(250, 66, 220, 300);
            for (let i = 0; i < 9; i++) {
              const y = 360 - ((s * 20 + i * 34) % 300);
              const x = 360 + (spot(i) - 0.5) * 110;
              g.strokeStyle = 'rgba(255,255,255,0.75)';
              g.lineWidth = 3;
              g.beginPath();
              g.moveTo(x, y + 13);
              g.lineTo(x, y - 9);
              g.moveTo(x - 6, y - 2);
              g.lineTo(x, y - 10);
              g.lineTo(x + 6, y - 2);
              g.stroke();
            }
            g.fillStyle = '#fff';
            g.beginPath();
            g.moveTo(0, h);
            for (let x = 0; x <= w; x += 10) g.lineTo(x, 366 + Math.sin(x / 45 + s * 0.6) * 5);
            g.lineTo(w, h);
            g.fill();
            wave(g, 375, w, h, 5, s * 0.6, '#ecd49a', 45);
            flag(g, 'redyellow', 590, 410, s, 0.45);
            flag(g, 'redyellow', 690, 410, s + 1, 0.45);
            const x = px(q.x);
            const y = py(q.y);
            if (q.move === 'float') {
              // The lifeguard paddles out on a board from the flags.
              const k = Math.min(1, q.help * 1.05);
              const lx = 620 + (x + 34 - 620) * k;
              const ly = 372 + (y - 372) * k;
              blob(g, lx, ly, 9, 25, '#ffcf1f', -0.3);
              blob(g, lx, ly, 7, 9, '#d3202b');
              blob(g, lx, ly - 10, 5, 5, '#7a4a2c');
            }
            const swim = q.move && q.move !== 'float' ? Math.sin(s * 5) * 7 : 0;
            blob(g, x, y, 21, 9, 'rgba(255,255,255,0.35)');
            blob(g, x, y + 4, 7, 11, '#e85d2a');
            g.strokeStyle = '#c98e63';
            g.lineWidth = 5;
            g.beginPath();
            g.moveTo(x - 6, y + 1);
            g.lineTo(x - 15, y - 5 + swim);
            g.moveTo(x + 6, y + 1);
            if (q.move === 'float') g.lineTo(x + 13, y - 23 + Math.sin(s * 2) * 3);
            else g.lineTo(x + 15, y - 5 - swim);
            g.stroke();
            blob(g, x, y - 8, 7.5, 7.5, '#3a2418');
          }}
        />
      </div>
      <div className="note" aria-live="polite">
        <Say text={text} /> <ReadButton small text={text} />
        <br />
        <Say text={d.ripDist} />: <b>{dist} m</b>
        {move === 'float' && state !== 'home' && (
          <>
            {' '}
            <Say text={d.raise} />
          </>
        )}
      </div>
      <p className="lead">
        <Say text={d.ripTry} />
      </p>
      <div className="row c-row">
        {(['shore', 'along', 'float'] as const).map((m) => (
          <Button
            key={m}
            aria-pressed={move === m}
            icon={worked.includes(m) ? 'tick' : undefined}
            onClick={() => {
              if (state === 'home') Object.assign(p.current, start, { help: 0 });
              p.current.move = m;
              setMove(m);
              setState('go');
            }}
          >
            <Say text={d.ripDo[m]} />
          </Button>
        ))}
        <Button
          icon="again"
          onClick={() => {
            Object.assign(p.current, start, { move: null, help: 0 });
            setMove(null);
            setState('start');
            setDist(start.y);
          }}
        >
          <Say text={d.ripAgain} />
        </Button>
      </div>
      <small>
        <Say text={d.ripModel} />
      </small>
      {d.ripNotes.map((n, i) => (
        <Line key={i} note={n} />
      ))}
    </>
  );
}
function Calling({ d, done }: { d: Data; done: () => void }) {
  const [n, setN] = useState(1);
  return (
    <>
      <p className="lead">
        <Say text={d.callIntro} /> <ReadButton small text={d.callIntro} />
      </p>
      {d.call.slice(0, n).map((q, i) => (
        <Ask
          key={i}
          q={q}
          onDone={() => {
            setN(n + 1);
            if (i + 1 === d.call.length) done();
          }}
        />
      ))}
      {n > d.call.length && (
        <Good>
          <Say text={d.callEnd} /> <ReadButton small text={d.callEnd} />
        </Good>
      )}
    </>
  );
}
export default function F185({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [tab, setTab] = useState<Tab>('flags');
  const [ready, setReady] = useState<number[]>([]);
  return (
    <>
      <p className="note">
        <b>
          <Say text={d.warn} />
        </b>{' '}
        <ReadButton small text={d.warn} />
      </p>
      <div className="row c-row">
        {(Object.keys(d.tabs) as Tab[]).map((t) => (
          <Button
            key={t}
            kind={tab === t ? 'main' : 'plain'}
            aria-pressed={tab === t}
            onClick={() => setTab(t)}
          >
            <Say text={d.tabs[t]} />
          </Button>
        ))}
      </div>
      {tab === 'flags' && <Flags d={d} done={finish} />}
      {tab === 'rip' && <Rip d={d} done={finish} />}
      {tab === 'call' && <Calling d={d} done={finish} />}
      {tab === 'rules' && (
        <>
          <h3>
            <Say text={d.ready} />
          </h3>
          <ul className="c-path">
            {d.rules.map((r, i) => (
              <li key={i}>
                <Button
                  icon={ready.includes(i) ? 'tick' : undefined}
                  aria-pressed={ready.includes(i)}
                  onClick={() => setReady(ready.includes(i) ? ready.filter((x) => x !== i) : [...ready, i])}
                >
                  {i + 1}
                </Button>{' '}
                <Line note={r} />
              </li>
            ))}
          </ul>
        </>
      )}
      <p>
        <small>
          <Say text={d.checked} />
        </small>
      </p>
    </>
  );
}
