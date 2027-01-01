import { useRef, useState } from 'react';
import { play } from '../audio/sound';
import { say, t } from '../content';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  ReadButton,
  Say,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import './b.css';

type Act = 'push' | 'left' | 'right' | 'slide' | 'pull';
interface Level {
  name: Text;
  steps: Act[];
  hints: Text[];
  why: Text;
}
type Data = Record<
  'watch' | 'again' | 'solve' | 'scene' | 'how' | 'good' | 'stuck' | 'tight' | 'open' | 'jar' | 'progress',
  Text
> & { stages: Text[]; facts: Note[]; levels: Level[]; acts: Record<Act, Text> };

interface Pose {
  turn: number;
  lift: number;
  down: number;
  bolt: number | null;
  reach: number;
  hold: number;
  time: number;
}
/** Paints the octopus, the jar and the fish. Both halves of the activity use it. */
function paint(g: CanvasRenderingContext2D, w: number, h: number, p: Pose) {
  const sea = g.createLinearGradient(0, 0, 0, h);
  sea.addColorStop(0, '#7fd0e0');
  sea.addColorStop(0.75, '#2c86a3');
  sea.addColorStop(0.76, '#e0cd9b');
  sea.addColorStop(1, '#bfa56a');
  g.fillStyle = sea;
  g.fillRect(0, 0, w, h);
  const jx = 460;
  const top = 170;
  const base = 345;
  g.lineCap = 'round';
  const arm = (from: [number, number], via: [number, number], to: [number, number], size: number) => {
    const at = (u: number): [number, number] => [
      (1 - u) ** 2 * from[0] + 2 * u * (1 - u) * via[0] + u * u * to[0],
      (1 - u) ** 2 * from[1] + 2 * u * (1 - u) * via[1] + u * u * to[1],
    ];
    for (let i = 0; i <= 26; i++) {
      const [x, y] = at(i / 26);
      const r = size * (1 - (i / 26) * 0.66);
      g.fillStyle = '#a8442c';
      g.beginPath();
      g.arc(x, y, r, 0, 7);
      g.fill();
    }
    for (let i = 4; i <= 26; i += 2) {
      const [x, y] = at(i / 26);
      const r = size * (1 - (i / 26) * 0.66);
      g.fillStyle = '#f1b79c';
      g.beginPath();
      g.arc(x + r * 0.2, y + r * 0.5, r * 0.32, 0, 7);
      g.fill();
    }
  };
  const sway = Math.sin(p.time * 1.4) * 6;
  // Arms behind the jar.
  arm([210, 270], [330, 390 + sway], [150 + 60, 372], 22);
  arm([200, 280], [120, 380 - sway], [60, 350], 20);
  arm([240, 280], [380, 380], [jx + 72 * p.hold + (1 - p.hold) * -80, 330], 20);
  // The fish, then the glass over it.
  const fx = jx + Math.sin(p.time) * 8 - p.reach * 150;
  const fy = 285 - p.reach * 90 + Math.max(0, p.reach - 0.5) * 60;
  g.fillStyle = '#c9d8df';
  g.strokeStyle = '#51707d';
  g.lineWidth = 2;
  g.beginPath();
  g.ellipse(fx, fy, 34, 13, 0, 0, 7);
  g.moveTo(fx + 30, fy);
  g.lineTo(fx + 52, fy - 13);
  g.lineTo(fx + 52, fy + 13);
  g.closePath();
  g.fill();
  g.stroke();
  g.fillStyle = '#0c2b38';
  g.beginPath();
  g.arc(fx - 20, fy - 3, 3, 0, 7);
  g.fill();
  const glass = g.createLinearGradient(jx - 70, 0, jx + 70, 0);
  glass.addColorStop(0, 'rgba(255,255,255,.6)');
  glass.addColorStop(0.3, 'rgba(255,255,255,.12)');
  glass.addColorStop(1, 'rgba(255,255,255,.42)');
  g.fillStyle = glass;
  g.strokeStyle = '#eefafd';
  g.lineWidth = 4;
  g.beginPath();
  g.roundRect(jx - 72, top + 22, 144, base - top - 22, 22);
  g.fill();
  g.stroke();
  for (let i = 0; i < 3; i++) {
    g.beginPath();
    g.moveTo(jx - 54, top + 4 + i * 7);
    g.lineTo(jx + 54, top + 8 + i * 7);
    g.stroke();
  }
  // The lid turns: its ridges slide round.
  const lx = jx + p.lift * 150;
  const ly = top - 14 + p.down * 7 - p.lift * 30 + Math.max(0, p.lift - 0.5) * 380;
  g.save();
  g.translate(lx, ly);
  g.rotate(p.lift * 0.9);
  const metal = g.createLinearGradient(-66, 0, 66, 0);
  metal.addColorStop(0, '#a8761c');
  metal.addColorStop(0.4, '#ffdb7d');
  metal.addColorStop(1, '#93640f');
  g.fillStyle = metal;
  g.beginPath();
  g.roundRect(-66, -20, 132, 42, 9);
  g.fill();
  g.strokeStyle = '#6d490a';
  g.lineWidth = 2;
  g.stroke();
  for (let i = 0; i < 14; i++) {
    const a = ((i / 14) * Math.PI * 2 + p.turn) % (Math.PI * 2);
    if (Math.cos(a) < 0) continue;
    g.globalAlpha = Math.cos(a);
    g.beginPath();
    g.moveTo(Math.sin(a) * 62, -14);
    g.lineTo(Math.sin(a) * 62, 16);
    g.stroke();
  }
  g.globalAlpha = 1;
  g.restore();
  if (p.bolt !== null) {
    g.fillStyle = '#5c6d75';
    g.strokeStyle = '#26343a';
    g.beginPath();
    g.roundRect(jx - 92 + p.bolt * 120, top - 50, 184, 18, 6);
    g.fill();
    g.stroke();
    g.beginPath();
    g.arc(jx - 74 + p.bolt * 120, top - 41, 13, 0, 7);
    g.fill();
    g.stroke();
  }
  // Arms in front.
  arm([240, 240], [330, 330], [jx - 70 * p.hold - (1 - p.hold) * 120, 290 + (1 - p.hold) * 40], 22);
  arm([235, 215], [340, 90], [lx - 40 + Math.sin(p.turn) * 20, ly - 14], 21);
  if (p.reach > 0) arm([240, 225], [380, 110], [fx - 24, fy - 8], 17);
  // Head and body.
  const skin = g.createRadialGradient(120, 120, 10, 160, 170, 150);
  skin.addColorStop(0, '#e07a54');
  skin.addColorStop(1, '#a8442c');
  g.fillStyle = skin;
  g.beginPath();
  g.ellipse(140, 140 + sway * 0.3, 88, 76, -0.6, 0, 7);
  g.fill();
  g.beginPath();
  g.ellipse(205, 232, 62, 52, 0, 0, 7);
  g.fill();
  g.fillStyle = 'rgba(255,220,190,.35)';
  for (const [x, y, r] of [
    [110, 110, 9],
    [150, 98, 6],
    [96, 150, 7],
    [170, 140, 5],
    [130, 165, 8],
  ]) {
    g.beginPath();
    g.arc(x, y, r, 0, 7);
    g.fill();
  }
  for (const x of [190, 236]) {
    g.fillStyle = '#ffe9c9';
    g.beginPath();
    g.ellipse(x, 208, 17, 14, 0, 0, 7);
    g.fill();
    g.fillStyle = '#1a1210';
    g.beginPath();
    g.roundRect(x - 9, 205, 20, 7, 3);
    g.fill();
  }
}
const ease = (x: number) => {
  const u = Math.max(0, Math.min(1, x));
  return u * u * (3 - 2 * u);
};
const LONG = [3, 3, 7, 5];

function Watch({ d }: { d: Data }) {
  const [round, setRound] = useState(0);
  const [stage, setStage] = useState(0);
  return (
    <>
      <Drawing
        key={round}
        label={say(d.scene)}
        draw={(g, s, w, h) => {
          let left = s;
          let n = 0;
          while (n < 3 && left > LONG[n]) left -= LONG[n++];
          if (n !== stage) setStage(n);
          const u = left / LONG[n];
          paint(g, w, h, {
            time: s,
            bolt: null,
            down: 0,
            hold: n === 0 ? ease(u * 0.6) : 1,
            turn: n === 2 ? -ease(u) * 9 : n > 2 ? -9 : 0,
            lift: n > 2 ? ease(u * 2) : 0,
            reach: n > 2 ? ease((u - 0.45) * 1.6) : 0,
          });
        }}
      />
      <p className="lead" aria-live="polite">
        <Say text={d.stages[stage]} />
      </p>
      <div className="row wrap">
        <Button
          icon="again"
          onClick={() => {
            setRound(round + 1);
            setStage(0);
          }}
        >
          <Say text={d.again} />
        </Button>
        <ReadButton text={d.stages} />
      </div>
      <Facts notes={d.facts} />
    </>
  );
}
function Solve({ d, finish }: { d: Data; finish: () => void }) {
  const [n, setN] = useState(0);
  const [at, setAt] = useState(0);
  const [hints, setHints] = useState(0);
  const [msg, setMsg] = useState<Text>(d.how);
  const pose = useRef<Pose>({ turn: 0, lift: 0, down: 0, bolt: null, reach: 0, hold: 1, time: 0 });
  const lv = d.levels[n];
  const done = at === lv.steps.length;
  const did = lv.steps.slice(0, at);
  const target = {
    turn: did.filter((x) => x === 'left').length * -2,
    down: did.includes('push') && !done ? 1 : 0,
    bolt: lv.steps.includes('slide') ? (did.includes('slide') ? 1 : 0) : null,
    lift: done ? 1 : 0,
  };
  const open = (i: number) => {
    setN(i);
    setAt(0);
    setHints(0);
    setMsg(d.how);
    pose.current = {
      ...pose.current,
      turn: 0,
      lift: 0,
      down: 0,
      reach: 0,
      bolt: d.levels[i].steps.includes('slide') ? 0 : null,
    };
  };
  const press = (a: Act) => {
    if (done) return;
    if (a === lv.steps[at]) {
      setAt(at + 1);
      play(at + 1 === lv.steps.length ? 'right' : 'collect');
      setMsg(at + 1 === lv.steps.length ? d.open : d.good);
      if (at + 1 === lv.steps.length && n === d.levels.length - 1) finish();
    } else {
      play('hint');
      if (a === 'right' && did.includes('left')) setAt(at - (did.at(-1) === 'left' ? 1 : 0));
      setMsg(a === 'right' ? d.tight : d.stuck);
    }
  };
  return (
    <>
      <Choice
        label={say(d.jar)}
        value={n}
        options={d.levels.map((l, i) => ({ value: i, label: say(l.name) }))}
        set={open}
      />
      <Drawing
        label={`${say(lv.name)}. ${say(d.progress)}: ${at}/${lv.steps.length}`}
        draw={(g, s, w, h) => {
          const p = pose.current;
          const to = (a: number, b: number, k = 0.09) => a + (b - a) * k;
          p.time = s;
          p.turn = to(p.turn, target.turn);
          p.down = to(p.down, target.down);
          p.lift = to(p.lift, target.lift, 0.05);
          p.bolt = target.bolt === null ? null : to(p.bolt ?? 0, target.bolt);
          p.reach = p.lift > 0.9 ? to(p.reach, 1, 0.03) : 0;
          paint(g, w, h, p);
        }}
      />
      <div aria-live="polite">
        <p className={`note ${done ? 'good' : ''}`}>
          <Say text={msg} /> {done && <Say text={lv.why} />}{' '}
          <ReadButton small text={done ? [msg, lv.why] : msg} />
          <br />
          <b>
            <Say text={d.progress} />: {at}/{lv.steps.length}
          </b>
        </p>
        {lv.hints.slice(0, hints).map((x, i) => (
          <p key={i} className="note">
            <Say text={x} /> <ReadButton small text={x} />
          </p>
        ))}
      </div>
      <div className="row wrap">
        {(['push', 'left', 'right', 'slide', 'pull'] as const).map((a) => (
          <Button key={a} disabled={done} onClick={() => press(a)}>
            <Say text={d.acts[a]} />
          </Button>
        ))}
      </div>
      <div className="row wrap">
        {!done && hints < lv.hints.length && (
          <Button icon="star" onClick={() => setHints(hints + 1)}>
            {t('hint')}
          </Button>
        )}
        {done && n + 1 < d.levels.length && (
          <Button kind="main" onClick={() => open(n + 1)}>
            {t('next')}
          </Button>
        )}
        <Button icon="again" onClick={() => open(n)}>
          {t('startAgain')}
        </Button>
      </div>
    </>
  );
}
export default function F72({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [mine, setMine] = useState(false);
  return (
    <>
      <div className="row">
        <Button kind={mine ? 'plain' : 'main'} aria-pressed={!mine} onClick={() => setMine(false)}>
          <Say text={d.watch} />
        </Button>
        <Button kind={mine ? 'main' : 'plain'} aria-pressed={mine} onClick={() => setMine(true)}>
          <Say text={d.solve} />
        </Button>
      </div>
      {mine ? <Solve d={d} finish={finish} /> : <Watch d={d} />}
    </>
  );
}
