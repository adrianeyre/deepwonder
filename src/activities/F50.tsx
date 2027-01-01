import { useRef, useState } from 'react';
import { Cards, Line, blob, fill, sea, spot, usePictures, type Note, type Text } from './c-shared';
import { Button, Drawing, Good, Pic, Say, Slider, type ActivityProps } from './kit';
import { say } from '../content';

interface Topic {
  id: string;
  name: Text;
  pic: string;
  before: Text;
  after: Text;
  what: Note[];
  better: Note[];
  you: Note[];
}
type G = CanvasRenderingContext2D;
type Draw = ReturnType<typeof usePictures>;

function reef(g: G, w: number, h: number, colours: string[], bright: boolean) {
  fill(g, 0, h * 0.8, w, h * 0.2, bright ? '#e0c893' : '#d9d2be', bright ? '#b3925a' : '#aaa28c');
  for (let i = 0; i < 26; i++) {
    const x = (i / 25) * w + spot(i) * 14;
    const y = h * (0.82 + spot(i, 2) * 0.12);
    const c = colours[i % colours.length];
    const r = 26 + spot(i, 3) * 26;
    if (i % 3 === 0) {
      g.strokeStyle = c;
      g.lineCap = 'round';
      for (let k = -3; k <= 3; k++) {
        g.lineWidth = 9 - Math.abs(k);
        g.beginPath();
        g.moveTo(x, y + 10);
        g.quadraticCurveTo(x + k * 6, y - r, x + k * 13, y - r * 1.7 + Math.abs(k) * 7);
        g.stroke();
      }
    } else if (i % 3 === 1) {
      blob(g, x, y, r, r * 0.78, c);
      g.strokeStyle = 'rgba(0,0,0,0.13)';
      g.lineWidth = 3;
      for (let k = 1; k < 4; k++) {
        g.beginPath();
        g.ellipse(x, y, (r * k) / 4, r * 0.76, 0, 0, 7);
        g.stroke();
      }
    } else {
      blob(g, x, y - r * 0.6, r * 1.3, r * 0.24, c);
      g.fillStyle = c;
      g.fillRect(x - 6, y - r * 0.6, 12, r);
    }
  }
}
function rocks(g: G, w: number, h: number) {
  fill(g, 0, h * 0.86, w, h * 0.14, '#cdb98a', '#9c855a');
  for (let i = 0; i < 12; i++)
    blob(g, (i / 11) * w, h * 0.92, 60 + spot(i) * 40, 40 + spot(i, 2) * 50, i % 2 ? '#6d6a5b' : '#7f7a66');
  for (let i = 0; i < 30; i++) blob(g, spot(i) * w, h * (0.8 + spot(i, 2) * 0.14), 12, 6, '#5a8a4a');
}
function litter(g: G, s: number, w: number, h: number) {
  for (let i = 0; i < 9; i++) {
    const x = (spot(i) * w + s * 5) % w;
    const y = h * (0.12 + spot(i, 2) * 0.6);
    g.save();
    g.translate(x, y + Math.sin(s * 0.7 + i) * 6);
    g.rotate(Math.sin(s * 0.3 + i) * 0.5);
    if (i % 2) {
      g.fillStyle = 'rgba(240,248,250,0.8)';
      g.beginPath();
      g.moveTo(-22, -20);
      g.quadraticCurveTo(-34, 24, -14, 32);
      g.quadraticCurveTo(0, 22, 14, 32);
      g.quadraticCurveTo(34, 24, 22, -20);
      g.quadraticCurveTo(10, -6, 0, -8);
      g.quadraticCurveTo(-10, -6, -22, -20);
      g.fill();
    } else {
      g.fillStyle = 'rgba(214,240,235,0.85)';
      g.beginPath();
      g.roundRect(-11, -18, 22, 46, 7);
      g.fill();
      g.fillRect(-5, -28, 10, 11);
      g.fillStyle = '#c9372c';
      g.fillRect(-6, -33, 12, 7);
      g.fillStyle = '#2d6da3';
      g.fillRect(-11, 0, 22, 12);
    }
    g.restore();
  }
  for (let i = 0; i < 70; i++) {
    g.fillStyle = ['#e8604c', '#f2b632', '#ffffff', '#3b82b8'][i % 4];
    g.fillRect((spot(i, 4) * w + s * 4) % w, spot(i, 5) * h * 0.9, 4, 4);
  }
}
function side(g: G, s: number, w: number, h: number, topic: string, after: boolean, pic: Draw) {
  sea(g, s, w, h, 0, after ? '#7fb9c2' : '#58c3dc', after ? '#2c6574' : '#0b5f80');
  const swim = (id: string, i: number, size: number) =>
    pic(g, id, ((spot(i, 7) * w + s * (12 + i)) % (w + 120)) - 60, h * (0.14 + spot(i, 8) * 0.5), size);
  if (topic === 'bleaching') {
    reef(
      g,
      w,
      h,
      after ? ['#f4f2ea', '#e9e6db', '#fbfaf5'] : ['#e8737a', '#f0a13c', '#8d6bc4', '#3fa78b', '#e05d9d'],
      !after,
    );
    for (let i = 0; i < (after ? 2 : 9); i++)
      swim(['parrotfish', 'clownfish', 'king-angelfish'][i % 3], i, 70 + (i % 3) * 16);
  } else if (topic === 'plastic') {
    pic(g, 'green-turtle', w * 0.5 + Math.sin(s * 0.3) * 60, h * 0.56, 230);
    for (let i = 0; i < 4; i++) swim('sardine', i, 60);
    if (after) litter(g, s, w, h);
  } else {
    rocks(g, w, h);
    if (after) for (let i = 0; i < 3; i++) swim('sardine', i, 44);
    else {
      for (let i = 0; i < 9; i++)
        swim(['grey-snapper', 'bigeye-trevally', 'king-angelfish'][i % 3], i, 90 + (i % 4) * 22);
      pic(g, 'cuckoo-wrasse', w * 0.7, h * 0.7, 110);
    }
  }
}

export default function F50({ data, finish }: ActivityProps) {
  const d = data as { topics: Topic[] } & Record<string, Text>;
  const [id, setId] = useState(d.topics[0].id);
  const [x, setX] = useState(0);
  const [moved, setMoved] = useState(false);
  const [show, setShow] = useState(false);
  const dragging = useRef(false);
  const pic = usePictures([
    'parrotfish',
    'clownfish',
    'king-angelfish',
    'green-turtle',
    'sardine',
    'grey-snapper',
    'bigeye-trevally',
    'cuckoo-wrasse',
  ]);
  const p = d.topics.find((q) => q.id === id)!;
  const slide = (to: number) => {
    const v = Math.max(0, Math.min(1, to));
    setX(v);
    if (v > 0.9) setMoved(true);
  };
  return (
    <>
      <Cards
        items={d.topics}
        value={id}
        label={d.choose}
        picture={(q) => <Pic id={q.pic} size={120} alt="" />}
        set={(v) => {
          setId(v);
          setX(0);
          setMoved(false);
          setShow(false);
        }}
      />
      <Drawing
        height={380}
        label={say(x < 0.5 ? p.before : p.after)}
        onPoint={(px, _y, phase) => {
          if (phase === 'down') dragging.current = true;
          if (dragging.current) slide(1 - px / 720);
          if (phase === 'up') dragging.current = false;
        }}
        draw={(g, s, w, h) => {
          side(g, s, w, h, id, false, pic);
          const at = w * (1 - x);
          g.save();
          g.beginPath();
          g.rect(at, 0, w - at, h);
          g.clip();
          side(g, s, w, h, id, true, pic);
          g.restore();
          g.fillStyle = '#fbf6ea';
          g.fillRect(at - 3, 0, 6, h);
          blob(g, at, h / 2, 17, 17, '#fbf6ea');
          g.fillStyle = '#0c2b38';
          g.font = '700 20px Atkinson, sans-serif';
          g.textAlign = 'center';
          g.fillText('↔', at, h / 2 + 7);
          const label = (text: string, lx: number) => {
            const tw = g.measureText(text).width + 24;
            g.fillStyle = '#0c2b38';
            g.beginPath();
            g.roundRect(lx - tw / 2, 14, tw, 32, 9);
            g.fill();
            g.fillStyle = '#fff';
            g.fillText(text, lx, 37);
          };
          if (at > 110) label(say(d.before), Math.min(70, at / 2));
          if (w - at > 110) label(say(d.after), w - 70);
        }}
      />
      <Slider
        label={say(d.slide)}
        value={x}
        min={0}
        max={1}
        step={0.05}
        set={slide}
        show={say(x < 0.5 ? p.before : p.after)}
      />
      <small>
        <Say text={d.shows} />
      </small>
      <h3>
        <Say text={d.what} />
      </h3>
      {p.what.map((n, i) => (
        <Line key={i} note={n} />
      ))}
      <Button
        kind="main"
        disabled={!moved || show}
        onClick={() => {
          setShow(true);
          finish();
        }}
      >
        <Say text={moved ? d.see : d.look} />
      </Button>
      <div aria-live="polite">
        {show && (
          <Good>
            <h3>
              <Say text={d.better} />
            </h3>
            {p.better.map((n, i) => (
              <Line key={i} note={n} />
            ))}
            <h3>
              <Say text={d.you} />
            </h3>
            {p.you.map((n, i) => (
              <Line key={i} note={n} />
            ))}
          </Good>
        )}
      </div>
    </>
  );
}
