import { useRef, useState } from 'react';
import { attack, bus, context } from '../audio/sound';
import {
  Found,
  Guess,
  Readings,
  Reply,
  clamp,
  creaturePic,
  noise,
  num,
  step,
  tag,
  words,
  type Words,
} from './a-shared';
import {
  Button,
  Drawing,
  Fact,
  Facts,
  Slider,
  Toggle,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Data extends Words {
  win: Text;
  ships: Note[];
  model: Note;
}
const SPEED = { sea: 1500, air: 343 };
/** How far a blue whale's call carries in a quiet sea, in kilometres. */
const QUIET = 1600;
/** Sound spreads out in all directions, so 6 decibels more noise halves the distance. */
const reach = (db: number) => QUIET * 10 ** (-db / 20);
const WHALES = Array.from({ length: 12 }, (_, i) => ({
  km: 90 + (i / 11) ** 1.4 * 1450,
  a: i * 2.4 + 0.5,
}));
/** One soft bell note, the same for air and sea. */
function bell(after: number) {
  const c = context();
  if (!c) return;
  const at = c.currentTime + after;
  for (const [f, v] of [
    [523, 0.12],
    [1046, 0.05],
    [1570, 0.02],
  ]) {
    const o = c.createOscillator();
    const g = c.createGain();
    o.frequency.value = f;
    g.gain.setValueAtTime(0, at);
    g.gain.linearRampToValueAtTime(v, at + attack(0.02));
    g.gain.exponentialRampToValueAtTime(0.0001, at + 0.9);
    o.connect(g).connect(bus('effects'));
    o.start(at);
    o.stop(at + 1);
  }
}

function Race({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [km, setKm] = useState(2);
  const [run, setRun] = useState(false);
  const [heard, setHeard] = useState(0);
  const [hear, setHear] = useState(true);
  const [db, setDb] = useState(0);
  const [done, setDone] = useState(false);
  const clock = useRef({ t: 0, s: 0, rang: 0 });
  const time = { sea: (km * 1000) / SPEED.sea, air: (km * 1000) / SPEED.air };
  const said = (k: 'sea' | 'air', n: number) => (heard >= n ? w('got', { n: num(time[k], 1) }) : w('wait'));
  const range = reach(db);
  const inside = WHALES.filter((q) => q.km <= range).length;
  return (
    <>
      <Reply d={d} picked={picked} />
      <Drawing
        label={w('pic', { n: km, s: said('sea', 1), a: said('air', 2) })}
        width={760}
        height={360}
        draw={(g, t, W, H) => {
          const c = clock.current;
          // Real seconds, also when pictures are slowed down for less motion.
          const now = performance.now() / 1000;
          step(c, t);
          if (run) c.s = now - c.rang;
          const lanes = [
            { k: 'air', y: 0, from: '#cfe9f4', to: '#eef8fa', name: 'lane1' },
            { k: 'sea', y: H / 2, from: '#5fc0d3', to: '#0b5268', name: 'lane2' },
          ] as const;
          const [x0, x1] = [96, W - 96];
          for (const l of lanes) {
            const f = g.createLinearGradient(0, l.y, 0, l.y + H / 2);
            f.addColorStop(0, l.from);
            f.addColorStop(1, l.to);
            g.fillStyle = f;
            g.fillRect(0, l.y, W, H / 2);
            const y = l.y + 100;
            const far = Math.min(1, (c.s * SPEED[l.k]) / (km * 1000));
            const front = x0 + (x1 - x0) * far;
            // Tiny parts of air or water. They are pushed together where the sound is, and they do not travel with it.
            const gap = l.k === 'air' ? 17 : 9;
            g.fillStyle = l.k === 'air' ? 'rgba(12,43,56,.5)' : 'rgba(255,255,255,.75)';
            for (let x = x0; x <= x1; x += gap)
              for (let j = 0; j < (l.k === 'air' ? 4 : 7); j++) {
                const behind = front - x;
                const push =
                  run && behind > 0 && behind < 90 && far < 1
                    ? Math.sin(behind / 7) * 5 * (1 - behind / 90)
                    : 0;
                g.beginPath();
                g.arc(x + noise(x + j) * 6 + push, y - 27 + j * (l.k === 'air' ? 18 : 9), 1.9, 0, 7);
                g.fill();
              }
            if (run && far < 1) {
              g.strokeStyle = l.k === 'air' ? '#8c2f16' : '#ffd672';
              g.lineWidth = 4;
              for (let i = 0; i < 3; i++) {
                const r = front - i * 13;
                if (r < x0 + 4) continue;
                g.globalAlpha = 1 - i * 0.28;
                g.beginPath();
                g.arc(r - 60, y, 60, -0.55, 0.55);
                g.stroke();
              }
              g.globalAlpha = 1;
            }
            // The bell.
            const swing = run && c.s < 1 ? Math.sin(c.s * 30) * 0.2 * (1 - c.s) : 0;
            g.save();
            g.translate(56, y - 24);
            g.rotate(swing);
            g.fillStyle = '#f2b632';
            g.strokeStyle = '#0c2b38';
            g.lineWidth = 3;
            g.beginPath();
            g.moveTo(-23, 40);
            g.quadraticCurveTo(-15, 30, -15, 12);
            g.quadraticCurveTo(-13, -6, 0, -6);
            g.quadraticCurveTo(13, -6, 15, 12);
            g.quadraticCurveTo(15, 30, 23, 40);
            g.closePath();
            g.fill();
            g.stroke();
            g.beginPath();
            g.arc(0, 45, 6, 0, 7);
            g.fill();
            g.stroke();
            g.restore();
            // The listener: a microphone, the same in both.
            const got = run && far >= 1;
            g.fillStyle = got ? '#2c7a3f' : '#5c6a70';
            g.strokeStyle = '#0c2b38';
            g.lineWidth = 3;
            g.beginPath();
            g.roundRect(W - 68, y - 26, 26, 44, 13);
            g.fill();
            g.stroke();
            g.beginPath();
            g.arc(W - 55, y + 4, 21, 0.2, Math.PI - 0.2);
            g.moveTo(W - 55, y + 25);
            g.lineTo(W - 55, y + 38);
            g.stroke();
            tag(g, w(l.name), W / 2, l.y + 26, { size: 16 });
            if (got) tag(g, w('secs', { n: num(time[l.k], 1) }), W - 56, y - 48, { size: 17 });
          }
          if (!run) return;
          const n = c.s >= time.air ? 2 : c.s >= time.sea ? 1 : 0;
          if (n === heard) return;
          setHeard(n);
          if (n === 2 && !done) {
            setDone(true);
            finish();
          }
        }}
      />
      <Slider
        label={w('dist')}
        min={0.5}
        max={5}
        step={0.5}
        value={km}
        set={(v) => {
          setKm(v);
          setRun(false);
          setHeard(0);
          clock.current.s = 0;
        }}
        show={w('km', { n: km })}
      />
      <Button
        kind="main"
        icon="play"
        onClick={() => {
          clock.current.s = 0;
          clock.current.rang = performance.now() / 1000;
          setHeard(0);
          setRun(true);
          if (hear) {
            bell(time.sea);
            bell(time.air);
          }
        }}
      >
        {w('make')}
      </Button>
      <Toggle label={w('hear')} note={w('hearNote')} on={hear} set={setHear} />
      <Readings
        list={[
          [w('timeS'), heard >= 1 ? w('secs', { n: num(time.sea, 1) }) : w('wait')],
          [w('timeA'), heard >= 2 ? w('secs', { n: num(time.air, 1) }) : w('wait')],
        ]}
      />
      {done && <Found text={d.win} />}
      <Facts notes={d.facts} />
      <h3>{w('noiseH')}</h3>
      <Drawing
        label={w('noisePic', { n: num(range), k: inside, all: WHALES.length })}
        width={760}
        height={400}
        draw={(g, t, W, H) => {
          g.fillStyle = '#0f5f78';
          g.fillRect(0, 0, W, H);
          const [cx, cy] = [W / 2, H / 2];
          // The map is wider than it is high, so distances are measured along an oval.
          const [kx, ky] = [350 / QUIET, 180 / QUIET];
          const loud = clamp(db / 24, 0, 1);
          g.strokeStyle = `rgba(255,255,255,${loud * 0.4})`;
          g.lineWidth = 1.5;
          for (let i = 0; i < 14; i++) {
            const y = 14 + i * 29;
            g.beginPath();
            for (let x = 0; x <= W; x += 7)
              g.lineTo(
                x,
                y + (noise(x + i * 31) - 0.5) * 24 * loud + Math.sin(x * 0.05 + t * 2 + i) * 3 * loud,
              );
            g.stroke();
          }
          g.fillStyle = 'rgba(255,224,138,.26)';
          g.strokeStyle = '#ffe08a';
          g.lineWidth = 4;
          g.beginPath();
          g.ellipse(cx, cy, range * kx, range * ky, 0, 0, 7);
          g.fill();
          g.stroke();
          g.lineWidth = 2;
          for (let i = 0; i < 3; i++) {
            const k = (t * 0.16 + i / 3) % 1;
            g.globalAlpha = 1 - k;
            g.beginPath();
            g.ellipse(cx, cy, range * kx * k, range * ky * k, 0, 0, 7);
            g.stroke();
          }
          g.globalAlpha = 1;
          for (const q of WHALES) {
            const [x, y] = [cx + Math.cos(q.a) * q.km * kx, cy + Math.sin(q.a) * q.km * ky];
            const on = q.km <= range;
            g.globalAlpha = on ? 1 : 0.75;
            creaturePic(g, 'blue-whale', x, y, 84, Math.cos(q.a) < 0);
            g.globalAlpha = 1;
            // A tick marks each whale that can hear, so that this does not depend on colour.
            if (on) tag(g, '✓', x, y - 20, { size: 13 });
          }
          creaturePic(g, 'blue-whale', cx, cy, 112);
          for (let i = 0; i < Math.round(db / 6); i++) {
            const x = ((i * 190 + t * 12) % (W + 80)) - 40;
            const y = 48 + ((i * 137) % (H - 90));
            g.fillStyle = '#b63d20';
            g.beginPath();
            g.moveTo(x - 32, y);
            g.lineTo(x + 38, y);
            g.lineTo(x + 26, y + 15);
            g.lineTo(x - 26, y + 15);
            g.fill();
            g.fillStyle = '#fbf6ea';
            g.fillRect(x - 24, y - 15, 14, 15);
            g.fillStyle = '#d98145';
            g.fillRect(x - 6, y - 9, 28, 9);
          }
          tag(g, w('km', { n: num(range) }), cx, clamp(cy + range * ky + 18, 0, H - 18), { size: 17 });
        }}
      />
      <Slider label={w('noise')} min={0} max={24} step={3} value={db} set={setDb} show={w('db', { n: db })} />
      <Readings
        list={[
          [w('range'), w('km', { n: num(range) })],
          [w('hearN'), w('of', { n: inside, all: WHALES.length })],
        ]}
      />
      <Facts notes={d.ships} />
      <Fact note={d.model} />
    </>
  );
}
export default function F140({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Race d={d} picked={n} finish={finish} />}</Guess>;
}
