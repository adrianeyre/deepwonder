import { useRef, useState } from 'react';
import { z } from 'zod';
import {
  Ask,
  Cards,
  Line,
  blob,
  fill,
  sea,
  spot,
  usePictures,
  wave,
  type Note,
  type Quest,
  type Text,
} from './c-shared';
import { Button, Drawing, Good, Icon, Say, useMade, type ActivityProps } from './kit';
import { say } from '../content';
import { play } from '../audio/sound';

type G = CanvasRenderingContext2D;
type Draw = ReturnType<typeof usePictures>;
interface Event {
  id: string;
  months: number[];
  name: Text;
  place: Text;
  ask: Quest;
  facts: Note[];
  seen: Text;
}
type Data = { events: Event[]; months: Text[] } & Record<
  'choose' | 'when' | 'now' | 'any' | 'join' | 'watch' | 'stamp' | 'again' | 'scene',
  Text
>;
const Shape = z.array(z.string());

function crab(g: G, x: number, y: number, k: number, s: number) {
  g.save();
  g.translate(x, y);
  g.scale(k, k);
  g.strokeStyle = '#a3210f';
  g.lineWidth = 3;
  g.lineCap = 'round';
  for (const d of [-1, 1])
    for (let i = 0; i < 4; i++) {
      const step = Math.sin(s * 7 + i * 1.6 + d) * 3;
      g.beginPath();
      g.moveTo(d * 10, i * 3 - 3);
      g.lineTo(d * 20, i * 3 - 9 + step);
      g.lineTo(d * 25, i * 4 + 5 + step);
      g.stroke();
    }
  blob(g, 0, 0, 16, 11, '#d8361c');
  blob(g, -4, -4, 7, 3, 'rgba(255,255,255,0.25)');
  for (const d of [-1, 1]) {
    blob(g, d * 17, 9, 6, 4.5, '#e8553a');
    blob(g, d * 5, -11, 2.2, 3, '#1c1c1c');
  }
  g.restore();
}
/** An emperor penguin standing up, with its head bowed over its egg. */
function emperor(g: G, x: number, y: number, k: number, way: number) {
  g.save();
  g.translate(x, y);
  g.scale(k * way, k);
  blob(g, 0, 50, 27, 6, 'rgba(30,50,80,0.28)');
  blob(g, -7, 48, 9, 4, '#23282c');
  blob(g, 9, 48, 9, 4, '#23282c');
  blob(g, 0, 8, 25, 41, '#2b3942');
  blob(g, 7, 12, 18, 36, '#f4f1e4');
  blob(g, 11, -15, 11, 10, '#f6d98a');
  blob(g, -13, 12, 7, 27, '#1d272e', 0.12);
  blob(g, 6, -37, 13, 14, '#14191d');
  blob(g, 1, -29, 5, 7, '#f2b13c', 0.3);
  g.strokeStyle = '#14191d';
  g.lineWidth = 4;
  g.lineCap = 'round';
  g.beginPath();
  g.moveTo(17, -37);
  g.quadraticCurveTo(25, -35, 28, -29);
  g.stroke();
  g.restore();
}
/** `t` counts from 0 when the child joins in, and is below 0 before that. */
function scene(g: G, id: string, s: number, t: number, w: number, h: number, pic: Draw) {
  const on = t >= 0;
  const k = Math.max(0, Math.min(1, t / 8));
  if (id === 'crabs') {
    fill(g, 0, 0, w, h, '#4f8a4f', '#356b3e');
    for (let i = 0; i < 22; i++) {
      blob(g, spot(i) * w, spot(i, 2) * h, 44, 27, i % 2 ? '#2f6338' : '#5d9a56');
      blob(g, spot(i) * w - 8, spot(i, 2) * h - 8, 24, 13, 'rgba(255,255,255,0.07)');
    }
    fill(g, 0, h * 0.42, w, 92, '#565d62', '#474e53');
    g.setLineDash([34, 24]);
    g.strokeStyle = '#f2ecd8';
    g.lineWidth = 5;
    g.beginPath();
    g.moveTo(0, h * 0.42 + 46);
    g.lineTo(w, h * 0.42 + 46);
    g.stroke();
    g.setLineDash([]);
    wave(g, h * 0.9, w, h, 5, s * 0.6, '#f6fbfa', 50);
    wave(g, h * 0.93, w, h, 5, s * 0.6, '#3fa0b8', 50);
    if (on) {
      g.fillStyle = '#b98b54';
      g.fillRect(w / 2 - 74, h * 0.42 - 34, 148, 162);
      g.strokeStyle = '#7d5630';
      g.lineWidth = 3;
      for (let i = 0; i < 11; i++) {
        g.beginPath();
        g.moveTo(w / 2 - 74, h * 0.42 - 34 + i * 16);
        g.lineTo(w / 2 + 74, h * 0.42 - 34 + i * 16);
        g.stroke();
      }
      g.lineWidth = 9;
      for (const d of [-1, 1]) {
        g.beginPath();
        g.moveTo(w / 2 + d * 78, h * 0.42 - 38);
        g.lineTo(w / 2 + d * 78, h * 0.42 + 132);
        g.stroke();
      }
    }
    for (let i = 0; i < 54; i++) {
      const lane = spot(i, 3);
      const p = on ? (t * 0.055 + spot(i, 5)) % 1.25 : spot(i, 5) * 0.32;
      const y = p * h * 0.92 - 10;
      const near = Math.max(0, 1 - Math.abs(y / h - 0.52) / 0.32);
      const wide = lane * w;
      const x = on ? wide + (w / 2 + (lane - 0.5) * 118 - wide) * Math.min(1, near * 1.8) : wide;
      if (y > 4 && y < h * 0.9)
        crab(g, x + (on ? 0 : Math.sin(s + i) * 3), y, 0.72 + spot(i, 6) * 0.3, on ? s + i : 0);
    }
  } else if (id === 'coral') {
    sea(g, s, w, h, 0, '#173f63', '#07182b');
    const moon = on ? 1 : 0.35;
    const r = g.createRadialGradient(w * 0.75, 0, 8, w * 0.75, 0, 190);
    r.addColorStop(0, `rgba(250,245,215,${0.75 * moon})`);
    r.addColorStop(1, 'rgba(250,245,215,0)');
    g.fillStyle = r;
    g.fillRect(w * 0.4, 0, w * 0.6, 200);
    for (let i = 0; i < 15; i++) {
      const x = (i / 14) * w;
      const y = h - 14;
      const c = ['#8f4a63', '#7a5a96', '#9a6a3a', '#3f7a6e'][i % 4];
      if (i % 2) blob(g, x, y, 46, 40 + spot(i) * 22, c);
      else
        for (let q = -3; q <= 3; q++) {
          g.strokeStyle = c;
          g.lineWidth = 11;
          g.lineCap = 'round';
          g.beginPath();
          g.moveTo(x, y);
          g.lineTo(x + q * 14, y - 74 + Math.abs(q) * 11);
          g.stroke();
        }
    }
    if (on)
      for (let i = 0; i < 190; i++) {
        const wait = spot(i, 4) * 7;
        const up = Math.max(0, t - wait) * (15 + spot(i, 6) * 11);
        if (!up) continue;
        const y = h - 62 - (up % (h + 20));
        blob(
          g,
          spot(i, 7) * w + Math.sin(s * 0.7 + i) * 9,
          y,
          3.4,
          3.4,
          ['#ff9fb4', '#ffb9a0', '#ffd0dc'][i % 3],
        );
      }
  } else if (id === 'sardines') {
    fill(g, 0, 0, w, h * 0.3, '#a9d2e2', '#e6f1ef');
    sea(g, s, w, h, h * 0.28, '#3d9db8', '#0b4562');
    wave(g, h * 0.29, w, h * 0.33, 3, s * 0.8, '#3d9db8', 46);
    const cx = w * 0.5;
    const cy = h * 0.62;
    for (let i = 0; i < 150; i++) {
      const a = s * (0.5 + spot(i, 2) * 0.35) + i;
      const wide = on ? 330 - k * 215 : 330;
      const d = Math.sqrt(spot(i, 3));
      pic(
        g,
        'sardine',
        cx + Math.cos(a) * d * wide,
        cy + Math.sin(a) * d * (on ? 96 : 60) * (0.7 + spot(i, 5) * 0.4),
        34,
        Math.sin(a) > 0,
      );
    }
    for (let i = 0; i < 3; i++) {
      const p = (s * 0.17 + i / 3) % 1;
      const x = 120 + i * 235 + p * 40;
      const y = p < 0.72 ? 24 + p * p * h * 0.42 : h * 0.24;
      if (p < 0.72) pic(g, 'cape-gannet', x, y, 96, false, on ? p * 0.9 : 0);
      else {
        g.strokeStyle = 'rgba(255,255,255,0.85)';
        g.lineWidth = 3;
        g.beginPath();
        g.ellipse(x, h * 0.29, (p - 0.7) * 140, (p - 0.7) * 24, 0, 0, 7);
        g.stroke();
      }
    }
    if (on) {
      pic(
        g,
        'common-dolphin',
        cx + Math.cos(s * 0.5) * 285,
        cy + 34 + Math.sin(s * 0.5) * 40,
        165,
        Math.sin(s * 0.5) > 0,
      );
      pic(
        g,
        'common-dolphin',
        cx + Math.cos(s * 0.5 + 3) * 285,
        cy + Math.sin(s * 0.5 + 3) * 40,
        150,
        Math.sin(s * 0.5 + 3) > 0,
      );
    }
  } else if (id === 'emperors') {
    fill(g, 0, 0, w, h * 0.62, '#0d1a3a', '#3a4d78');
    for (let i = 0; i < 40; i++)
      blob(g, spot(i) * w, spot(i, 2) * h * 0.4, 1.3, 1.3, 'rgba(255,255,255,0.7)');
    for (let b = 0; b < 3; b++) {
      const l = g.createLinearGradient(0, 20 + b * 16, 0, 130 + b * 16);
      l.addColorStop(0, 'rgba(110,240,190,0)');
      l.addColorStop(0.6, 'rgba(110,240,190,0.2)');
      l.addColorStop(1, 'rgba(110,240,190,0)');
      g.fillStyle = l;
      g.beginPath();
      for (let x = 0; x <= w; x += 20) g.lineTo(x, 30 + b * 18 + Math.sin(x / 95 + s * 0.2 + b) * 20);
      for (let x = w; x >= 0; x -= 20) g.lineTo(x, 128 + b * 16 + Math.sin(x / 95 + s * 0.2 + b) * 20);
      g.fill();
    }
    fill(g, 0, h * 0.55, w, h * 0.45, '#b9cce0', '#8ba5c2');
    const all = Array.from({ length: 34 }, (_, i) => i).sort((a, b) => spot(a, 8) - spot(b, 8));
    for (const i of all) {
      const far = [spot(i, 3) * (w - 60) + 30, h * (0.58 + spot(i, 8) * 0.3)];
      const near = [w / 2 + (spot(i, 3) - 0.5) * 350, h * (0.6 + spot(i, 8) * 0.24)];
      const x = far[0] + (near[0] - far[0]) * k + Math.sin(s * 1.1 + i) * 1.5;
      const y = far[1] + (near[1] - far[1]) * k;
      emperor(g, x, y, 0.75 + y / h / 2, i % 2 ? 1 : -1);
      if (t > 9 && i % 5 === 0) {
        // A chick looks out from the warm.
        blob(g, x + 6, y + 41, 10, 12, '#b9c0c6');
        blob(g, x + 6, y + 32, 7.5, 7, '#2a2f33');
        blob(g, x + 6, y + 33, 5, 4, '#f4f4f0');
      }
    }
    for (let i = 0; i < 60; i++)
      blob(
        g,
        (spot(i, 5) * w + s * 26) % w,
        (spot(i, 6) * h + s * 16) % h,
        1.8,
        1.8,
        'rgba(255,255,255,0.8)',
      );
  } else if (id === 'puffins') {
    fill(g, 0, 0, w, h, '#9fd2e6', '#e7f4ee');
    fill(g, 0, h * 0.6, w, h * 0.4, '#3d93ad', '#1c6684');
    wave(g, h * 0.62, w, h, 3, s * 0.7, '#3d93ad', 50);
    g.fillStyle = '#7d8b6a';
    g.beginPath();
    g.moveTo(w * 0.36, h);
    g.lineTo(w * 0.42, h * 0.52);
    g.quadraticCurveTo(w * 0.5, h * 0.44, w, h * 0.42);
    g.lineTo(w, h);
    g.fill();
    g.fillStyle = '#5f9a4c';
    g.beginPath();
    g.moveTo(w * 0.41, h * 0.56);
    g.quadraticCurveTo(w * 0.5, h * 0.43, w, h * 0.4);
    g.lineTo(w, h * 0.72);
    g.quadraticCurveTo(w * 0.6, h * 0.72, w * 0.41, h * 0.56);
    g.fill();
    for (let i = 0; i < 6; i++)
      blob(g, w * (0.52 + (i % 3) * 0.17), h * (0.55 + Math.floor(i / 3) * 0.12), 17, 9, '#3a2a1a');
    for (let i = 0; i < 40; i++)
      blob(
        g,
        w * (0.46 + spot(i) * 0.54),
        h * (0.47 + spot(i, 2) * 0.22),
        2.6,
        2.6,
        i % 2 ? '#fff' : '#f3a6c4',
      );
    for (let i = 0; i < 9; i++) {
      const home = [
        w * (0.52 + (i % 3) * 0.17) + 26,
        h * (0.52 + (Math.floor(i / 3) % 2) * 0.12) - (i > 5 ? 26 : 0),
      ];
      const p = on ? Math.max(0, Math.min(1, (t - i * 0.8) / 4)) : 0;
      const away = [w * 0.16 + spot(i) * 190 - 60, 60 + spot(i, 2) * 90];
      const x = away[0] + (home[0] - away[0]) * p;
      const y =
        away[1] +
        (home[1] - away[1]) * p -
        Math.sin(p * Math.PI) * 60 +
        (p < 1 ? Math.sin(s * 3 + i) * 5 : 0);
      if (p < 1) {
        g.strokeStyle = '#1d2226';
        g.lineWidth = 7;
        g.lineCap = 'round';
        const f = Math.sin(s * 9 + i) * 13;
        g.beginPath();
        g.moveTo(x - 23, y - f);
        g.quadraticCurveTo(x, y - 8, x + 23, y - f);
        g.stroke();
      }
      pic(g, 'atlantic-puffin', x, y, p < 1 ? 54 : 74, false, p < 1 ? 0 : 0.95);
    }
  } else {
    sea(g, s, w, h, 0, '#62b7b8', '#1c5f6c');
    fill(g, 0, h * 0.8, w, h * 0.2, '#b39a68', '#7c6843');
    for (let i = 0; i < 20; i++)
      blob(g, spot(i) * w, h * (0.84 + spot(i, 2) * 0.14), 28, 13, i % 2 ? '#8d7a50' : '#6d7a4c');
    for (let i = 0; i < 5; i++) {
      const x = w * (0.14 + i * 0.18) + Math.sin(s * 0.4 + i) * 16;
      const y = h * (0.42 + (i % 2) * 0.24) + Math.sin(s * 0.7 + i) * 8;
      const hue = on ? (s * 26 + i * 70) % 360 : 32;
      // Soft bands of colour run along the body. They drift, and never flash.
      const glow = g.createRadialGradient(x, y, 12, x, y, 92);
      glow.addColorStop(0, `hsla(${hue},75%,62%,${on ? 0.6 : 0.1})`);
      glow.addColorStop(1, `hsla(${hue},75%,62%,0)`);
      g.fillStyle = glow;
      g.fillRect(x - 95, y - 95, 190, 190);
      pic(g, 'cuttlefish', x, y, 168, i % 2 === 0);
      if (on)
        for (let b = 0; b < 5; b++) {
          const p = (s * 0.16 + b / 5) % 1;
          g.strokeStyle = `hsla(${(hue + 60) % 360},85%,78%,${0.55 * Math.sin(p * Math.PI)})`;
          g.lineWidth = 5;
          g.beginPath();
          g.ellipse(x + (p - 0.5) * 104, y, 5, 19 * Math.sin(p * Math.PI), 0, 0, 7);
          g.stroke();
        }
    }
  }
}

export default function F100({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [seen, setSeen] = useMade('F100', Shape, []);
  const [month] = useState(() => new Date().getMonth() + 1);
  const [id, setId] = useState(() => (d.events.find((x) => x.months.includes(month)) ?? d.events[0]).id);
  const [round, setRound] = useState(0);
  const from = useRef<number | null>(null);
  const [joined, setJoined] = useState(false);
  const pic = usePictures([
    'sardine',
    'cape-gannet',
    'common-dolphin',
    'emperor-penguin',
    'atlantic-puffin',
    'cuttlefish',
  ]);
  const e = d.events.find((x) => x.id === id)!;
  const reset = (x: string) => {
    setId(x);
    setJoined(false);
    from.current = null;
    setRound(round + 1);
  };
  return (
    <>
      <p>
        <Say text={d.any} />
      </p>
      <Cards
        items={d.events}
        value={id}
        set={reset}
        label={d.choose}
        seen={seen}
        picture={(x) =>
          x.months.includes(month) && (
            <span className="c-tag">
              <Say text={d.now} />
            </span>
          )
        }
      />
      <h3>
        <Say text={e.name} />
      </h3>
      <p>
        <Say text={e.place} />. <Say text={d.when} />:{' '}
        <b>{e.months.map((m) => say(d.months[m - 1])).join(', ')}</b>{' '}
        {e.months.includes(month) && (
          <span className="c-tag">
            <Say text={d.now} />
          </span>
        )}
      </p>
      <Drawing
        height={360}
        label={`${say(d.scene)}: ${say(e.name)}`}
        draw={(g, s, w, h) => {
          if (joined) from.current ??= s;
          scene(g, id, s, from.current === null ? -1 : s - from.current, w, h, pic);
        }}
      />
      <Ask
        key={round}
        q={e.ask}
        onDone={() => {
          setJoined(true);
          play('reward');
          if (!seen.includes(id)) setSeen([...seen, id]);
          finish();
        }}
      />
      {joined && (
        <Good>
          <p>
            <Icon name="star" />{' '}
            <b>
              <Say text={d.stamp} />:
            </b>{' '}
            <Say text={e.seen} />
          </p>
          <Button icon="again" onClick={() => reset(id)}>
            <Say text={d.again} />
          </Button>
        </Good>
      )}
      {e.facts.map((f, i) => (
        <Line key={i} note={f} />
      ))}
    </>
  );
}
