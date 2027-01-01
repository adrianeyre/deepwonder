import { useRef, useState } from 'react';
import { attack, bus, context } from '../audio/sound';
import {
  Found,
  Goals,
  Lead,
  Readings,
  creaturePic,
  num,
  sea,
  sky,
  step,
  tag,
  words,
  type Words,
} from './a-shared';
import { Choice, Drawing, Toggle, type ActivityProps, type Text } from './kit';

type Act = 'surface' | 'down' | 'feed' | 'up';
interface Data extends Words {
  lead: Text;
  rates: Record<Act | 'low' | 'human', number>;
  goals: { id: string; text: Text }[];
  done: Text;
  win: Text;
}
/** A soft double thump. It is made here, and is never presented as a recording. */
function thump(pitch: number) {
  const c = context();
  if (c?.state !== 'running') return;
  for (const [at, f, v] of [
    [0, pitch, 0.32],
    [0.22, pitch * 1.25, 0.2],
  ]) {
    const o = c.createOscillator();
    const g = c.createGain();
    const t = c.currentTime + at;
    o.frequency.setValueAtTime(f, t);
    o.frequency.exponentialRampToValueAtTime(f * 0.6, t + 0.2);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(v, t + attack(0.03));
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.26);
    o.connect(g).connect(bus('effects'));
    o.start(t);
    o.stop(t + 0.3);
  }
}
/** The height of an electrical heart trace, `s` seconds after a beat. */
const trace = (s: number) =>
  Math.exp(-(((s - 0.1) / 0.03) ** 2)) * 0.18 -
  Math.exp(-(((s - 0.2) / 0.012) ** 2)) * 0.2 +
  Math.exp(-(((s - 0.23) / 0.016) ** 2)) -
  Math.exp(-(((s - 0.27) / 0.014) ** 2)) * 0.3 +
  Math.exp(-(((s - 0.5) / 0.06) ** 2)) * 0.28;
const DEEP = 184;

export default function F126({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [act, setAct] = useState<Act>('surface');
  const [human, setHuman] = useState(false);
  const [sound, setSound] = useState(false);
  const [fast, setFast] = useState(1);
  const [done, setDone] = useState<string[]>([]);
  const [beats, setBeats] = useState(0);
  const [depth, setDepth] = useState(0);
  const [rate, setRate] = useState(d.rates.surface);
  const sim = useRef({
    t: 0,
    y: 0,
    bpm: d.rates.surface,
    at: 0,
    phase: 0,
    human: 0,
    whale: [0] as number[],
    person: [0] as number[],
  });
  const reach = (id: string) => {
    if (done.includes(id)) return;
    setDone([...done, id]);
    if (id === 'again') finish();
  };
  return (
    <>
      <Lead text={d.lead} />
      <Drawing
        label={w('pic', { what: w(act), n: rate, d: depth })}
        height={430}
        draw={(g, t, W, H) => {
          const s = sim.current;
          const dt = step(s, t) * fast;
          s.at += dt;
          const goalY = act === 'surface' || act === 'up' ? 0 : DEEP;
          s.y += Math.sign(goalY - s.y) * Math.min(Math.abs(goalY - s.y), dt * 9);
          if (act === 'down' && s.y >= DEEP) setAct('feed');
          if (act === 'up' && s.y <= 0) setAct('surface');
          s.bpm += (d.rates[act] - s.bpm) * Math.min(1, dt * 0.35);
          if (Math.round(s.bpm) !== rate) setRate(Math.round(s.bpm));
          if (Math.round(s.y) !== depth) setDepth(Math.round(s.y));
          s.phase += (dt * s.bpm) / 60;
          if (s.phase >= 1) {
            s.phase %= 1;
            s.whale = [...s.whale.slice(-60), s.at];
            setBeats((n) => n + 1);
            if (sound) thump(62);
            if (act === 'feed') reach('feed');
            else if (act === 'surface' && done.includes('feed') && s.bpm > 24) reach('again');
            else if (act === 'surface') reach('surface');
          }
          s.human += (dt * d.rates.human) / 60;
          if (s.human >= 1) {
            s.human %= 1;
            s.person = [...s.person.slice(-90), s.at];
            if (sound && human) thump(118);
          }
          const top = 34;
          const low = 236;
          sky(g, W, top);
          sea(g, 0, top, W, low - top + 20, '#6fc9dc', '#052a3a');
          const y = top + 20 + (s.y / DEEP) * (low - top - 62);
          const lean = act === 'down' ? -0.3 : act === 'up' ? 0.3 : 0;
          creaturePic(g, 'blue-whale', 330, y, 280, false, lean);
          if (act === 'feed') creaturePic(g, 'krill', 130 + Math.sin(t) * 12, y + 10, 50);
          // The heart, drawn over the chest. It swells as it beats.
          const since = s.at - s.whale[s.whale.length - 1];
          const big = 1 + 0.35 * Math.exp(-(((since - 0.25) / 0.16) ** 2));
          g.save();
          g.translate(268, y + 8 - lean * 60);
          g.scale(big, big);
          g.fillStyle = '#d8343a';
          g.strokeStyle = '#fff';
          g.lineWidth = 2.5;
          g.beginPath();
          g.moveTo(0, 13);
          g.bezierCurveTo(-24, -4, -13, -20, 0, -8);
          g.bezierCurveTo(13, -20, 24, -4, 0, 13);
          g.fill();
          g.stroke();
          g.restore();
          tag(g, w('m', { n: Math.round(s.y) }), 60, y);
          const rows: [string, number[], string, number][] = [
            [w('whale'), s.whale, '#ffd672', Math.round(s.bpm)],
          ];
          if (human) rows.push([w('human'), s.person, '#9fe6f2', d.rates.human]);
          g.fillStyle = '#04202c';
          g.fillRect(0, low + 14, W, H - low - 14);
          rows.forEach(([name, list, colour, bpm], i) => {
            const each = (H - low - 14) / rows.length;
            const base = low + 14 + each * (i + 0.78);
            g.strokeStyle = colour;
            g.lineWidth = 3;
            g.lineJoin = 'round';
            g.beginPath();
            const span = 12 * fast;
            let k = 0;
            for (let x = 0; x <= W; x += 1.5) {
              const when = s.at - span + (x / W) * span;
              while (k + 1 < list.length && list[k + 1] <= when) k++;
              const h = when >= list[k] ? trace((when - list[k]) / Math.max(1, fast * 0.6)) : 0;
              g.lineTo(x, base - h * each * 0.5);
            }
            g.stroke();
            tag(g, `${name}: ${w('bpm', { n: bpm })}`, 12, low + 32 + each * i, { align: 'left', size: 15 });
          });
        }}
      />
      <Choice
        label={w('act')}
        value={act}
        set={(v) => setAct(v === 'surface' && depth > 0 ? 'up' : v === 'feed' && depth < DEEP ? 'down' : v)}
        options={(['surface', 'down', 'feed', 'up'] as const).map((v) => ({ value: v, label: w(v) }))}
      />
      <Choice
        label={w('speed')}
        value={fast}
        set={setFast}
        options={[
          { value: 1, label: w('x1') },
          { value: 5, label: w('x5') },
        ]}
      />
      <p className="small">{w('quick')}</p>
      <Toggle label={w('person')} on={human} set={setHuman} />
      <Toggle label={w('sound')} note={w('soundNote')} on={sound} set={setSound} />
      <Readings
        list={[
          [w('whale'), w('bpm', { n: rate })],
          [w('human'), w('bpm', { n: d.rates.human })],
          [w('depth'), w('m', { n: depth })],
          [w('beats'), num(beats)],
        ]}
      />
      <Goals list={d.goals} done={done} word={d.done} />
      {done.includes('again') && <Found text={d.win} notes={d.facts} />}
    </>
  );
}
