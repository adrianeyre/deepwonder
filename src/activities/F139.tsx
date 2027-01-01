import { useState } from 'react';
import { say } from '../content';
import { Bar, Lead, arrow, mix, noise, num, sky, tag, words, type Words } from './a-shared';
import {
  Drawing,
  Fact,
  Say,
  Slider,
  Story,
  type ActivityProps,
  type Note,
  type StoryNode,
  type Text,
} from './kit';

interface Data extends Words {
  lead: Text;
  start: string;
  nodes: Record<string, StoryNode>;
  warmth: { title: Text; temp: Text; c: Text; rate: Text; x: Text; note: Note };
}
type G = CanvasRenderingContext2D;
/** Where the drop is in the picture for each part of the story, with the way it came. */
const SPOTS: Record<string, [x: number, y: number, dx: number, dy: number]> = {
  sea: [110, 316, 0, 0],
  up: [130, 215, 0, -70],
  cloud: [185, 92, 10, -80],
  rainsea: [185, 230, 0, 110],
  wind: [440, 82, 130, 0],
  rain: [425, 190, 0, 90],
  river: [335, 296, -100, 40],
  soil: [500, 300, 0, 50],
  ground: [360, 366, -120, 20],
  plant: [520, 226, 0, -70],
  cloud2: [300, 78, -90, -20],
  raintree: [225, 230, 0, 110],
  snow: [612, 122, 0, 50],
  melt: [480, 235, -90, 60],
  sublime: [640, 84, 0, -50],
};
function cloud(g: G, x: number, y: number, s: number, dark = 0) {
  g.fillStyle = `rgb(${255 - dark * 60} ${255 - dark * 50} ${255 - dark * 40})`;
  g.beginPath();
  for (const [dx, dy, r] of [
    [-46, 8, 24],
    [-20, -8, 32],
    [16, -12, 36],
    [46, 6, 26],
    [0, 12, 30],
  ]) {
    g.moveTo(x + dx * s + r * s, y + dy * s);
    g.arc(x + dx * s, y + dy * s, r * s, 0, 7);
  }
  g.fill();
}
const hill = (x: number) =>
  x < 262
    ? 330
    : 330 - 218 * Math.sin((Math.min(1, (x - 262) / 400) * Math.PI) / 2) ** 1.6 + Math.max(0, x - 662) * 0.5;
function place(g: G, W: number, H: number, at: string, t: number, w: ReturnType<typeof words>, name: string) {
  sky(g, W, H);
  g.fillStyle = '#ffd672';
  g.beginPath();
  g.arc(58, 54, 30, 0, 7);
  g.fill();
  // The ground, cut away to show the water that is held in it.
  g.fillStyle = '#8b7a4f';
  g.beginPath();
  g.moveTo(200, H);
  g.lineTo(262, 330);
  for (let x = 262; x <= W; x += 6) g.lineTo(x, hill(x));
  g.lineTo(W, H);
  g.fill();
  g.strokeStyle = '#5f8a4a';
  g.lineWidth = 9;
  g.beginPath();
  for (let x = 270; x <= 590; x += 6) g.lineTo(x, hill(x) + 3);
  g.stroke();
  g.fillStyle = 'rgba(47,139,170,.55)';
  g.beginPath();
  g.moveTo(228, 372);
  g.quadraticCurveTo(440, 330, W, 330);
  g.lineTo(W, H);
  g.lineTo(210, H);
  g.fill();
  // Ice on the top.
  g.fillStyle = '#f6fbfd';
  g.beginPath();
  g.moveTo(578, hill(578) - 3);
  for (let x = 578; x <= W; x += 6) g.lineTo(x, hill(x) - 7);
  g.lineTo(W, hill(W) + 26);
  for (let x = W; x >= 578; x -= 14) g.lineTo(x, hill(x) + 16 + noise(x) * 13);
  g.fill();
  // The river.
  g.strokeStyle = '#3fa0b8';
  g.lineWidth = 8;
  g.lineCap = 'round';
  g.beginPath();
  for (let x = 590; x >= 256; x -= 6) g.lineTo(x, hill(x) + 2);
  g.stroke();
  g.lineCap = 'butt';
  const f = g.createLinearGradient(0, 326, 0, H);
  f.addColorStop(0, '#5fc0d3');
  f.addColorStop(1, '#0b5268');
  g.fillStyle = f;
  g.beginPath();
  g.moveTo(0, H);
  for (let x = 0; x <= 268; x += 6) g.lineTo(x, 328 + Math.sin(x * 0.06 + t) * 2.5);
  g.lineTo(212, H);
  g.fill();
  // A tree, with its roots.
  g.strokeStyle = '#5b3a1c';
  g.lineWidth = 9;
  g.beginPath();
  g.moveTo(520, hill(520) + 4);
  g.lineTo(520, 178);
  g.stroke();
  g.lineWidth = 3;
  for (const dx of [-24, -8, 10, 26]) {
    g.beginPath();
    g.moveTo(520, hill(520));
    g.quadraticCurveTo(520 + dx * 0.4, hill(520) + 34, 520 + dx, hill(520) + 58);
    g.stroke();
  }
  g.fillStyle = '#3f7f3a';
  for (const [dx, dy, r] of [
    [-20, 0, 24],
    [16, -4, 26],
    [-2, -22, 25],
  ]) {
    g.beginPath();
    g.arc(520 + dx, 168 + dy, r, 0, 7);
    g.fill();
  }
  cloud(g, 190, 88, 0.95, at === 'rainsea' ? 1 : 0.2);
  cloud(g, 440, 74, 0.95, at === 'rain' ? 1 : 0.2);
  cloud(g, 650, 52, 0.7, at === 'snow' ? 1 : 0.2);
  const rain = { rainsea: 190, raintree: 190, rain: 440, snow: 650 }[at];
  if (rain) {
    g.fillStyle = at === 'snow' ? '#fff' : '#2b7c95';
    for (let i = 0; i < 26; i++) {
      const x = rain - 50 + noise(i) * 100;
      const long = (at === 'snow' ? 105 : rain === 440 ? hill(x) : 326) - 110;
      const y = 112 + ((noise(i + 30) * 200 + t * (at === 'snow' ? 24 : 130)) % Math.max(20, long));
      if (at === 'snow') {
        g.beginPath();
        g.arc(x, y - 30, 2.6, 0, 7);
        g.fill();
      } else g.fillRect(x, y, 2.2, 11);
    }
  }
  if (at === 'up' || at === 'sublime') {
    g.strokeStyle = 'rgba(60,120,140,.6)';
    g.lineWidth = 3;
    const [x, y] = at === 'up' ? [130, 320] : [640, 108];
    for (let i = -2; i <= 2; i++) {
      g.beginPath();
      for (let j = 0; j < 12; j++)
        g.lineTo(x + i * 24 + Math.sin(j * 0.8 + t * 1.6 + i) * 5, y - j * (at === 'up' ? 9 : 3));
      g.stroke();
    }
  }
  tag(g, w('sea'), 46, 390, { size: 14 });
  tag(g, w('river'), 306, 268, { size: 14 });
  tag(g, w('ground'), 620, 388, { size: 14 });
  tag(g, w('ice'), 716, 172, { size: 14 });
  // The drop itself, with an arrow that shows how it got here.
  const [x, y0, dx, dy] = SPOTS[at] ?? SPOTS.sea;
  const y = y0 + Math.sin(t * 1.6) * 4;
  if (dx || dy) arrow(g, x - dx * 1.25, y0 - dy * 1.25, dx * 0.85, dy * 0.85, '#8c2f16', 6);
  g.fillStyle = ['up', 'plant', 'sublime'].includes(at) ? 'rgba(180,225,238,.85)' : '#1580a0';
  g.strokeStyle = '#0c2b38';
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(x, y - 25);
  g.bezierCurveTo(x + 7, y - 9, x + 17, y, x + 15, y + 8);
  g.arc(x, y + 8, 15, 0, Math.PI);
  g.bezierCurveTo(x - 17, y, x - 7, y - 9, x, y - 25);
  g.fill();
  g.stroke();
  g.fillStyle = '#fff';
  g.beginPath();
  g.ellipse(x - 5, y + 4, 3, 5, 0.4, 0, 7);
  g.fill();
  tag(g, name, mix(x, W / 2, 0.2), y0 + 44 > 385 ? y0 - 44 : y0 + 44, { size: 18, dark: true });
}
/** Pressure of water vapour over water at this temperature, in kPa (Magnus formula). */
const vapour = (c: number) => 0.6112 * Math.exp((17.62 * c) / (243.12 + c));

export default function F139({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [c, setC] = useState(10);
  const fast = vapour(c) / vapour(10);
  const v = d.warmth;
  return (
    <>
      <Lead text={d.lead} />
      <Story
        id="F139"
        start={d.start}
        nodes={d.nodes}
        finish={finish}
        art={(at) => {
          const name = say(d.nodes[at].title!);
          return (
            <Drawing
              label={w('pic', { where: name })}
              width={760}
              height={410}
              draw={(g, t, W, H) => place(g, W, H, at, t, w, name)}
            />
          );
        }}
      />
      <h3>
        <Say text={v.title} />
      </h3>
      <Slider
        label={say(v.temp)}
        min={0}
        max={40}
        step={1}
        value={c}
        set={setC}
        show={say(v.c).replace('{n}', String(c))}
      />
      <Bar label={say(v.rate)} value={fast} of={6.2} text={say(v.x).replace('{n}', num(fast, 1))} />
      <Fact note={v.note} />
      {d.facts.map((f, i) => (
        <Fact key={i} note={f} />
      ))}
    </>
  );
}
