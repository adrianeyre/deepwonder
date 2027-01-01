import { useState } from 'react';
import {
  Found,
  Goals,
  Lead,
  Readings,
  ball,
  clamp,
  noise,
  num,
  sea,
  sky,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Drawing, Fact, Say, Slider, Toggle, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  lead: Text;
  goals: { id: string; text: Text }[];
  done: Text;
  hints: Text[];
  win: Text;
  model: Note;
}
/** Days from one new moon to the next. */
const MONTH = 29.53;
const TURN = Math.PI * 2;
/** The Sun's part of the tide, compared with the Moon's. */
const SUN = 0.46;
/** Metres of tide that the Moon alone makes on this beach, above and below the middle. */
const SIZE = 2;
const moonAt = (day: number) => (TURN * day) / MONTH;
/** The tide at an angle round the Earth. Angles are counted from the Sun. */
const bulge = (a: number, moon: number, sun: boolean) =>
  Math.cos(2 * (a - moon)) + (sun ? SUN * Math.cos(2 * a) : 0);
/** Height of the sea on the beach. At noon the beach faces the Sun. */
const tide = (day: number, hour: number, sun: boolean) =>
  SIZE * bulge((TURN * (hour - 12)) / 24, moonAt(day + hour / 24), sun);
/** Half of the difference between high and low, for the Sun and Moon this far apart. */
const swing = (day: number, sun: boolean) => {
  const a = 2 * moonAt(day);
  return SIZE * (sun ? Math.hypot(1 + SUN * Math.cos(a), SUN * Math.sin(a)) : 1);
};
const MID = [188, 205];
/** The Sun is off to the left, so an angle of 0 points left, and time runs anticlockwise from above the North Pole. */
const spot = (a: number, r: number): [number, number] => [MID[0] - Math.cos(a) * r, MID[1] + Math.sin(a) * r];

export default function F132({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [day, setDay] = useState(4);
  const [hour, setHour] = useState(12);
  const [sun, setSun] = useState(true);
  const [done, setDone] = useState<string[]>([]);
  const h = tide(day, hour, sun);
  const range = swing(day, sun);
  const near = (n: number, span: number) => Math.min(day % n, n - (day % n)) < span;
  const kind = !sun ? 'between' : near(MONTH / 2, 1.3) ? 'spring' : near(MONTH / 4, 1.3) ? 'neap' : 'between';
  const reach = (...ids: string[]) => {
    const now = [...new Set([...done, ...ids])];
    if (now.length === done.length) return;
    setDone(now);
    if (now.length === d.goals.length) finish();
  };
  const move = (v: number) => {
    const to = Math.round((((v % MONTH) + MONTH) % MONTH) * 2) / 2;
    setDay(to);
    const n = (len: number) => Math.min(to % len, len - (to % len)) < 1.3;
    if (!sun) reach('sun');
    else if (n(MONTH / 2)) reach('spring');
    else if (n(MONTH / 4)) reach('neap');
  };
  const clock = (x: number) => `${String(Math.floor(x) % 24).padStart(2, '0')}:${x % 1 ? '30' : '00'}`;
  return (
    <>
      <Lead text={d.lead} />
      <Drawing
        label={w('pic', { h: num(h, 1) })}
        width={840}
        height={440}
        onPoint={(x, y, phase) => {
          if (phase === 'up' || x > 400 || y < 10) return;
          const a = Math.atan2(y - MID[1], -(x - MID[0]));
          move((a / TURN) * MONTH);
        }}
        draw={(g, t, W, H) => {
          const moon = moonAt(day + hour / 24);
          g.fillStyle = '#071c28';
          g.fillRect(0, 0, 400, H);
          g.fillStyle = 'rgba(255,255,255,.7)';
          for (let i = 0; i < 60; i++) g.fillRect(noise(i) * 400, noise(i + 70) * H, 1.6, 1.6);
          // Sunlight comes from the left.
          const s = g.createLinearGradient(0, 0, 70, 0);
          s.addColorStop(0, 'rgba(255,214,114,.95)');
          s.addColorStop(1, 'rgba(255,214,114,0)');
          g.fillStyle = s;
          g.fillRect(0, 0, 70, H);
          g.strokeStyle = 'rgba(255,255,255,.35)';
          g.setLineDash([5, 7]);
          g.lineWidth = 1.5;
          g.beginPath();
          g.arc(MID[0], MID[1], 158, 0, 7);
          g.stroke();
          g.setLineDash([]);
          // The sea, pulled out of a round shape. The bulges are drawn far larger than they are.
          g.fillStyle = '#5fc0d3';
          g.beginPath();
          for (let i = 0; i <= 90; i++) {
            const a = (i / 90) * TURN;
            g.lineTo(...spot(a, 88 + bulge(a, moon, sun) * 13));
          }
          g.fill();
          ball(g, MID[0], MID[1], 64, '#3f7f58', '#8fc79b');
          g.fillStyle = 'rgba(4,20,30,.5)';
          g.beginPath();
          g.arc(MID[0], MID[1], 64, -Math.PI / 2, Math.PI / 2);
          g.fill();
          const beach = (TURN * (hour - 12)) / 24;
          const [bx, by] = spot(beach, 66);
          g.fillStyle = '#ffd672';
          g.strokeStyle = '#0c2b38';
          g.lineWidth = 2;
          g.beginPath();
          g.arc(bx, by, 8, 0, 7);
          g.fill();
          g.stroke();
          const [mx, my] = spot(moon, 158);
          g.fillStyle = '#e8e6dc';
          g.beginPath();
          g.arc(mx, my, 19, 0, 7);
          g.fill();
          g.fillStyle = 'rgba(6,18,26,.78)';
          g.beginPath();
          g.arc(mx, my, 19, -Math.PI / 2, Math.PI / 2);
          g.fill();
          const [lx, ly] = spot(moon, 158);
          tag(g, w('moon'), clamp(lx, 40, 350), ly + (ly > H - 70 ? -32 : 32), { size: 14 });
          tag(g, w('earth'), MID[0], MID[1], { size: 14 });
          const [sx, sy] = spot(beach, 34);
          tag(g, w('shore'), sx, Math.abs(sy - MID[1]) < 22 ? MID[1] + 26 : sy, { size: 13 });
          tag(g, w('toSun'), 8, 22, { size: 14, align: 'left' });
          tag(g, w('notscale'), 392, H - 18, { size: 13, align: 'right' });

          // The beach.
          g.save();
          g.translate(410, 0);
          const V = W - 410;
          g.beginPath();
          g.rect(0, 0, V, 262);
          g.clip();
          sky(g, V, 262);
          const mid = 150;
          const k = 22;
          const level = mid - h * k;
          sea(g, 0, level, V, 262 - level, '#6fc9dc', '#1c7188');
          g.fillStyle = 'rgba(255,255,255,.75)';
          for (let x = 0; x < V; x += 40)
            g.fillRect(x + Math.sin(t + x) * 6, level + 2 + Math.sin(t * 1.3 + x) * 1.5, 24, 2.5);
          g.fillStyle = '#e3cf9d';
          g.beginPath();
          g.moveTo(60, 262);
          g.quadraticCurveTo(230, 215, V, 40);
          g.lineTo(V, 262);
          g.fill();
          // Wet sand reaches as high as today's high tide.
          g.save();
          g.clip();
          g.fillStyle = 'rgba(120,92,48,.3)';
          g.fillRect(0, mid - range * k, V, 262);
          g.restore();
          // A post to measure the sea by.
          g.fillStyle = '#7d5527';
          g.fillRect(118, 52, 14, 200);
          for (let m = -3; m <= 3; m++) {
            g.fillStyle = '#fbf6ea';
            g.fillRect(112, mid - m * k - 1, 26, 3);
          }
          g.fillStyle = 'rgba(63,160,184,.45)';
          g.fillRect(104, level, 40, 262 - level);
          tag(g, w('m', { n: (h > 0 ? '+' : '') + num(h, 1) }), 60, clamp(level, 30, 240), { size: 16 });
          g.restore();

          // The tide through the day.
          const cx = 440;
          const cw = W - cx - 22;
          const y0 = 362;
          g.fillStyle = '#fbf6ea';
          g.fillRect(410, 268, W - 410, H - 268);
          g.strokeStyle = '#c9bd9e';
          g.lineWidth = 1;
          g.beginPath();
          g.moveTo(cx, y0);
          g.lineTo(cx + cw, y0);
          g.stroke();
          g.strokeStyle = '#0b6078';
          g.lineWidth = 3.5;
          g.beginPath();
          for (let i = 0; i <= 96; i++) g.lineTo(cx + (i / 96) * cw, y0 - tide(day, i / 4, sun) * 16);
          g.stroke();
          const px = cx + (hour / 24) * cw;
          g.fillStyle = '#ffd672';
          g.strokeStyle = '#0c2b38';
          g.lineWidth = 2.5;
          g.beginPath();
          g.arc(px, y0 - h * 16, 8, 0, 7);
          g.fill();
          g.stroke();
          for (const q of [0, 6, 12, 18, 24])
            tag(g, clock(q === 24 ? 0 : q), cx + (q / 24) * cw, H - 14, { size: 13 });
          tag(g, w('today'), cx - 18, 284, { size: 14, align: 'left' });
        }}
      />
      <Slider
        label={w('day')}
        min={0}
        max={29.5}
        step={0.5}
        value={day}
        set={move}
        show={w('dayV', { n: day })}
      />
      <div className="row wrap">
        {(['new', 'first', 'full', 'last'] as const).map((n, i) => (
          <Button key={n} onClick={() => move((MONTH * i) / 4)}>
            {w(n)}
          </Button>
        ))}
      </div>
      <Slider
        label={w('hour')}
        min={0}
        max={24}
        step={0.5}
        value={hour}
        set={(v) => {
          setHour(v);
          if (Math.abs(v - 12) >= 6) reach('day');
        }}
        show={clock(hour)}
      />
      <Toggle label={w('sun')} on={sun} set={setSun} />
      <Readings
        list={[
          [w('high'), w('m', { n: `+${num(range, 1)}` })],
          [w('low'), w('m', { n: num(-range, 1) })],
          [w('range'), w('m', { n: num(range * 2, 1) })],
          [w('state'), w(kind)],
        ]}
      />
      <Goals list={d.goals} done={done} word={d.done} />
      {done.length === d.goals.length ? (
        <Found text={d.win} />
      ) : (
        d.hints.map((q, i) => (
          <p key={i} className="note">
            <Say text={q} />
          </p>
        ))
      )}
      {d.facts.map((f, i) => (
        <Fact key={i} note={f} />
      ))}
      <Fact note={d.model} />
    </>
  );
}
