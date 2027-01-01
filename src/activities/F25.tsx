import { useState } from 'react';
import {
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
  Ask,
} from './c-shared';
import { Button, Drawing, Good, Pic, Say, type ActivityProps } from './kit';
import { say } from '../content';

interface Stage {
  id: string;
  name: Text;
  age: Note;
  size: Note;
  metres: number;
  /** The length is our own estimate, which the page says. */
  guess?: boolean;
  fact: Note;
  play: Quest;
}
interface Life {
  id: string;
  name: Text;
  stages: Stage[];
  survive: { note: Note; dots?: number };
}
interface Data {
  lives: Life[];
  [k: string]: unknown;
}
type G = CanvasRenderingContext2D;
type Draw = ReturnType<typeof usePictures>;

const egg = (g: G, x: number, y: number, r: number, tall = 1.25) => {
  const l = g.createRadialGradient(x - r * 0.3, y - r * 0.4, r * 0.1, x, y, r * 1.4);
  l.addColorStop(0, '#fff');
  l.addColorStop(1, '#d9cfb8');
  g.fillStyle = l;
  g.beginPath();
  g.ellipse(x, y, r, r * tall, 0, 0, 7);
  g.fill();
};
const chick = (g: G, x: number, y: number, h: number, s: number, i: number) => {
  const b = Math.sin(s * 1.4 + i) * h * 0.02;
  blob(g, x, y - h * 0.4 + b, h * 0.27, h * 0.42, '#b9c0c6');
  blob(g, x, y - h * 0.36 + b, h * 0.18, h * 0.32, '#d5dadd');
  blob(g, x, y - h * 0.86 + b, h * 0.17, h * 0.16, '#26313a');
  blob(g, x - h * 0.065, y - h * 0.85 + b, h * 0.075, h * 0.085, '#fff');
  blob(g, x + h * 0.065, y - h * 0.85 + b, h * 0.075, h * 0.085, '#fff');
  blob(g, x - h * 0.055, y - h * 0.86 + b, h * 0.022, h * 0.025, '#111');
  blob(g, x + h * 0.055, y - h * 0.86 + b, h * 0.022, h * 0.025, '#111');
  blob(g, x, y - h * 0.79 + b, h * 0.03, h * 0.045, '#26313a');
  blob(g, x - h * 0.1, y, h * 0.09, h * 0.035, '#26313a');
  blob(g, x + h * 0.1, y, h * 0.09, h * 0.035, '#26313a');
};
const night = (g: G, w: number, h: number) => {
  fill(g, 0, 0, w, h, '#0c1c3a', '#27507a');
  g.fillStyle = '#fff';
  for (let i = 0; i < 60; i++) g.fillRect(spot(i) * w, spot(i, 2) * h * 0.5, 2, 2);
};
const anemone = (g: G, x: number, y: number, r: number, s: number) => {
  for (let i = 0; i < 26; i++) {
    const a = -Math.PI * (0.05 + (0.9 * i) / 25);
    const sway = Math.sin(s * 0.9 + i * 0.6) * r * 0.1;
    g.strokeStyle = i % 2 ? '#d98fb0' : '#e9b4c9';
    g.lineWidth = r * 0.09;
    g.lineCap = 'round';
    g.beginPath();
    g.moveTo(x + Math.cos(a) * r * 0.35, y);
    g.quadraticCurveTo(
      x + Math.cos(a) * r * 0.7,
      y + Math.sin(a) * r * 0.6,
      x + Math.cos(a) * r + sway,
      y + Math.sin(a) * r * 0.85,
    );
    g.stroke();
  }
  blob(g, x, y + r * 0.08, r * 0.5, r * 0.22, '#a85a7f');
};

function scene(g: G, s: number, w: number, h: number, id: string, stage: string, pic: Draw) {
  if (id === 'green-turtle') {
    if (stage === 'egg') {
      fill(g, 0, 0, w, h * 0.3, '#ffd9a0', '#ffeccb');
      fill(g, 0, h * 0.3, w, h * 0.7, '#ecd19a', '#c39a5c');
      blob(g, w / 2, h * 0.68, 130, 88, '#8f6a3a');
      for (let i = 0; i < 26; i++)
        egg(g, w / 2 - 90 + (i % 7) * 30 + spot(i) * 8, h * 0.6 + Math.floor(i / 7) * 26, 15, 1);
    } else if (stage === 'hatchling' || stage === 'parent') {
      night(g, w, h);
      fill(g, w * 0.55, h * 0.36, w * 0.45, h * 0.2, '#cfe6f2', '#5d93b4');
      wave(g, h * 0.52, w, h, 10, 2.4, '#b99a66', 200);
      wave(g, h * 0.62, w, h, 6, 1, '#cdb07c', 160);
      if (stage === 'parent') pic(g, 'green-turtle', w * 0.42, h * 0.72, 300);
      else
        for (let i = 0; i < 7; i++) {
          const x = ((s * 14 + i * 90) % (w * 0.95)) + 10;
          pic(g, 'green-turtle', x, h * 0.68 + (i % 3) * 34, 58, false, Math.sin(s * 5 + i) * 0.08);
        }
    } else {
      sea(g, s, w, h);
      if (stage === 'drifter') {
        for (let i = 0; i < 40; i++)
          blob(
            g,
            120 + spot(i) * 480,
            26 + spot(i, 2) * 40,
            20,
            8,
            i % 2 ? '#b48a2c' : '#8f6a1c',
            spot(i, 3) * 3,
          );
        pic(g, 'green-turtle', w / 2 + Math.sin(s * 0.4) * 60, h * 0.5, 170);
      } else {
        fill(g, 0, h * 0.84, w, h * 0.16, '#d9c08a', '#b8975c');
        for (let i = 0; i < 90; i++) {
          const x = (i / 90) * w;
          g.strokeStyle = i % 3 ? '#3f8a4a' : '#5faa56';
          g.lineWidth = 5;
          g.beginPath();
          g.moveTo(x, h * 0.92);
          g.quadraticCurveTo(
            x + Math.sin(s + i) * 6,
            h * 0.8,
            x + Math.sin(s * 0.8 + i * 0.3) * 16,
            h * 0.7 - spot(i) * 30,
          );
          g.stroke();
        }
        pic(g, 'green-turtle', w / 2 + Math.sin(s * 0.3) * 50, h * 0.55, 270);
      }
    }
    return;
  }
  if (id === 'emperor-penguin') {
    fill(
      g,
      0,
      0,
      w,
      h * 0.62,
      stage === 'egg' ? '#1d2f52' : '#8fbfdc',
      stage === 'egg' ? '#6d7fa8' : '#e6f1f6',
    );
    wave(g, h * 0.56, w, h, 14, 0.4, '#c6dbe6', 140);
    wave(g, h * 0.64, w, h, 6, 2, '#eef5f8', 110);
    if (stage === 'egg') {
      for (let i = 0; i < 7; i++)
        pic(g, 'emperor-penguin', 60 + i * 100 + Math.sin(s * 0.5 + i) * 4, h * 0.52, 170);
      pic(g, 'emperor-penguin', w / 2, h * 0.56, 380);
      egg(g, w / 2, h * 0.93, 17);
    } else if (stage === 'chick') {
      pic(g, 'emperor-penguin', w * 0.44, h * 0.5, 400);
      chick(g, w * 0.6, h * 0.94, 105, s, 0);
    } else if (stage === 'creche') {
      for (let i = 0; i < 15; i++)
        chick(g, 110 + (i % 8) * 70 + (i > 7 ? 35 : 0), h * (i > 7 ? 0.95 : 0.76), 120, s, i);
    } else {
      pic(g, 'emperor-penguin', w * 0.4, h * 0.55, 390);
      if (stage === 'fledge') chick(g, w * 0.62, h * 0.93, 210, s, 1);
      else pic(g, 'emperor-penguin', w * 0.62, h * 0.55, 390, true);
    }
    if (stage !== 'fledge') {
      g.fillStyle = 'rgba(255,255,255,0.8)';
      for (let i = 0; i < 50; i++)
        g.fillRect((spot(i) * w + s * 22) % w, (spot(i, 2) * h + s * 16) % h, 3, 3);
    }
    return;
  }
  sea(g, s, w, h, 0, stage === 'larva' ? '#1b4b74' : '#5fc0d6', stage === 'larva' ? '#0a2540' : '#0b5a75');
  if (stage === 'larva') {
    for (let i = 0; i < 30; i++) blob(g, (spot(i) * w + s * 6) % w, spot(i, 2) * h, 3, 3, '#cfe7ee');
    for (let i = 0; i < 5; i++) {
      const x = 110 + i * 130 + Math.sin(s * 0.6 + i) * 20;
      const y = h * (0.35 + spot(i) * 0.35);
      blob(g, x, y, 34, 12, 'rgba(226,240,240,0.75)', 0.1);
      blob(g, x + 22, y, 8, 8, '#12202a');
      blob(g, x - 34, y, 15, 8, 'rgba(226,240,240,0.5)');
      blob(g, x + 4, y + 4, 9, 5, '#f0a25a');
    }
    return;
  }
  fill(g, 0, h * 0.82, w, h * 0.18, '#d9c08a', '#b0905a');
  if (stage === 'egg') {
    blob(g, w * 0.34, h * 0.86, 190, 90, '#7d6a5c');
    for (let i = 0; i < 60; i++)
      blob(g, w * 0.2 + (i % 15) * 13, h * 0.7 + Math.floor(i / 15) * 13 + Math.sin(i) * 2, 4, 7, '#f0843a');
    anemone(g, w * 0.76, h * 0.86, 130, s);
    pic(g, 'clownfish', w * 0.4 + Math.sin(s) * 16, h * 0.42, 210);
  } else {
    anemone(g, w / 2, h * 0.88, 190, s);
    if (stage === 'settle') pic(g, 'clownfish', w * 0.5 + Math.sin(s * 0.8) * 60, h * 0.36, 60);
    else {
      pic(g, 'clownfish', w * 0.4 + Math.sin(s * 0.7) * 20, h * 0.42, 230);
      pic(g, 'clownfish', w * 0.68 + Math.sin(s * 0.9 + 1) * 16, h * 0.55, 150, true);
    }
  }
}

export default function F25({ data, finish }: ActivityProps) {
  const d = data as Data & Record<string, Text>;
  const [id, setId] = useState<string | null>(null);
  const [at, setAt] = useState(0);
  const [ok, setOk] = useState(false);
  const [done, setDone] = useState<string[]>([]);
  const pic = usePictures(['green-turtle', 'emperor-penguin', 'clownfish']);
  const life = d.lives.find((l) => l.id === id);
  const st = life?.stages[at];
  const full = life?.stages.at(-1)!.metres ?? 1;
  const choose = (x: string | null) => {
    setId(x);
    setAt(0);
    setOk(false);
  };
  if (!life)
    return (
      <>
        <h3>
          <Say text={d.choose} />
        </h3>
        <Cards
          items={d.lives}
          value={null}
          set={choose}
          label={d.choose}
          seen={done}
          picture={(l) => <Pic id={l.id} size={170} alt="" />}
        />
      </>
    );
  if (!st)
    return (
      <>
        <h3>
          <Say text={d.few} />
        </h3>
        {life.survive.dots && (
          <>
            <svg
              viewBox="0 0 400 100"
              role="img"
              aria-label={say(life.survive.note.text)}
              style={{ width: '100%', maxWidth: '30rem' }}
            >
              {Array.from({ length: 100 }, (_, i) => (
                <circle
                  key={i}
                  cx={10 + (i % 20) * 20}
                  cy={10 + Math.floor(i / 20) * 20}
                  r="7"
                  fill={i < life.survive.dots! ? '#0b6078' : 'none'}
                  stroke="#0b6078"
                  strokeWidth="2"
                />
              ))}
            </svg>
            <p>
              <Say text={d.dots} />
            </p>
          </>
        )}
        <Good>
          <Line note={life.survive.note} />
        </Good>
        <Button kind="main" onClick={() => choose(null)}>
          <Say text={d.again} />
        </Button>
      </>
    );
  return (
    <div key={`${life.id}${st.id}`}>
      <h3>
        <Say text={life.name} />: <Say text={st.name} />
      </h3>
      <Drawing
        draw={(g, s, w, h) => scene(g, s, w, h, life.id, st.id, pic)}
        label={say(st.fact.text)}
        height={380}
      />
      <div className="c-two">
        <div>
          <b>
            <Say text={d.ageLabel} />
          </b>
          <Line note={st.age} />
        </div>
        <div>
          <b>
            <Say text={d.sizeLabel} />
          </b>
          <Line note={st.size} />
          <svg
            viewBox="0 0 300 46"
            role="img"
            aria-label={say(d.growth)}
            style={{ maxWidth: '22rem', width: '100%' }}
          >
            <rect x="0" y="4" width="300" height="14" rx="7" fill="#d8caa9" />
            <rect
              x="0"
              y="26"
              width={Math.max(3, (300 * st.metres) / full)}
              height="14"
              rx={Math.min(7, (150 * st.metres) / full)}
              fill="#0b6078"
            />
            <text x="10" y="15" fontSize="10" fill="#0c2b38">
              {say(d.adult)}
            </text>
          </svg>
          <small>
            <Say text={d.growth} />
            {st.guess && (
              <>
                . <Say text={d.guess} />
              </>
            )}
          </small>
        </div>
      </div>
      <Line note={st.fact} />
      <Ask q={st.play} onDone={() => setOk(true)} />
      <Button
        kind="main"
        disabled={!ok}
        onClick={() => {
          setOk(false);
          setAt(at + 1);
          if (at + 1 === life.stages.length) {
            setDone((x) => [...new Set([...x, life.id])]);
            finish();
          }
        }}
      >
        <Say text={at + 1 === life.stages.length ? d.few : d.next} />
      </Button>
    </div>
  );
}
