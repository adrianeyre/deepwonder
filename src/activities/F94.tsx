import { useState } from 'react';
import { Cards, Line, blob, fill, sea, spot, usePictures, wave, type Note, type Text } from './c-shared';
import { Face } from './c-people';
import { Button, Drawing, Good, Pic, Say, type ActivityProps } from './kit';
import { say } from '../content';
import { play } from '../audio/sound';

type Level = 'most' | 'some' | 'few';
interface Trip {
  id: string;
  name: Text;
  creature: string;
  other: string;
  kind: 'trawl' | 'line' | 'pot' | 'gill';
  about: Note;
  options: { name: Text; level: Level; best?: boolean; say: Note }[];
}
type G = CanvasRenderingContext2D;
/** The gear in the water. `level` changes the part that the crew changed. */
function gear(g: G, s: number, w: number, h: number, kind: Trip['kind'], level: Level | null) {
  const top = 86;
  g.lineCap = 'round';
  g.strokeStyle = '#22333b';
  g.lineWidth = 3;
  if (kind === 'trawl') {
    g.beginPath();
    g.moveTo(250, top);
    g.lineTo(330, h - 120);
    g.moveTo(250, top);
    g.lineTo(330, h - 34);
    g.stroke();
    g.strokeStyle = 'rgba(12,43,56,0.65)';
    g.lineWidth = 2;
    g.beginPath();
    for (let i = 0; i <= 10; i++) {
      const x = 330 + i * 24;
      const r = 43 * (1 - i / 14);
      g.moveTo(x, h - 77 - r);
      g.lineTo(x, h - 77 + r);
      if (i < 10)
        for (let k = -2; k <= 2; k++) {
          g.moveTo(x, h - 77 + (r * k) / 2);
          g.lineTo(x + 24, h - 77 + (43 * (1 - (i + 1) / 14) * k) / 2);
        }
    }
    g.stroke();
    if (level === 'few') {
      g.strokeStyle = '#f2b632';
      g.lineWidth = 6;
      g.beginPath();
      for (let k = 0; k < 5; k++) {
        g.moveTo(446 + k * 8, h - 110 + k * 13);
        g.lineTo(434 + k * 8, h - 104 + k * 13);
      }
      g.moveTo(436, h - 112);
      g.lineTo(478, h - 46);
      g.stroke();
      g.strokeStyle = '#fff';
      g.lineWidth = 4;
      g.beginPath();
      g.moveTo(430, h - 112);
      g.lineTo(456, h - 142);
      g.stroke();
    }
  } else if (kind === 'line') {
    g.beginPath();
    g.moveTo(230, top);
    g.quadraticCurveTo(440, top + 60, w - 20, top + 24);
    g.stroke();
    for (let i = 0; i < 6; i++) {
      const x = 300 + i * 68;
      const y = top + 26 + Math.sin(i) * 5;
      g.lineWidth = 2;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x, y + 62);
      g.stroke();
      g.lineWidth = 4;
      g.beginPath();
      if (level && level !== 'most') g.arc(x - 9, y + 64, 9, 0, 4.9);
      else {
        g.moveTo(x, y + 62);
        g.lineTo(x, y + 74);
        g.arc(x - 8, y + 74, 8, 0, 2.9);
      }
      g.stroke();
      blob(g, x - 11, y + 80, 9, 4, level === 'few' ? '#8fb7cf' : '#f0b8b0');
    }
  } else if (kind === 'pot') {
    const n = level === 'few' ? 1 : 5;
    for (let i = 0; i < 5; i++) {
      const x = 270 + i * 88;
      g.fillStyle = 'rgba(120,80,40,0.85)';
      g.beginPath();
      g.roundRect(x - 26, h - 74, 52, 34, 10);
      g.fill();
      g.strokeStyle = '#f0d9a0';
      g.lineWidth = 2;
      for (let k = -1; k < 2; k++) {
        g.beginPath();
        g.moveTo(x + k * 14, h - 72);
        g.lineTo(x + k * 14, h - 42);
        g.stroke();
      }
      if (i < n) {
        g.strokeStyle = '#22333b';
        g.lineWidth = 3;
        g.beginPath();
        g.moveTo(x, h - 74);
        g.quadraticCurveTo(x + 14 + Math.sin(s + i) * 6, h / 2 + 40, x, top);
        g.stroke();
        blob(g, x, top - 2, 11, 9, '#e8503a');
        if (level && level !== 'most') {
          g.fillStyle = '#f2b632';
          g.fillRect(x, h - 128, 11, 15);
        }
      }
    }
    if (level === 'few') {
      g.beginPath();
      g.moveTo(270, h - 44);
      g.lineTo(622, h - 44);
      g.stroke();
    }
  } else {
    g.strokeStyle = 'rgba(235,250,252,0.75)';
    g.lineWidth = 1.4;
    g.beginPath();
    for (let i = 0; i <= 26; i++) {
      g.moveTo(300 + i * 15, top + 22);
      g.lineTo(300 + i * 15 + Math.sin(s * 0.7) * 6, h - 80);
    }
    for (let k = 0; k <= 9; k++) {
      g.moveTo(300, top + 22 + (k * (h - 102 - top)) / 9);
      g.lineTo(690, top + 22 + (k * (h - 102 - top)) / 9);
    }
    g.stroke();
    for (let i = 0; i < 6; i++) blob(g, 305 + i * 76, top + 20, 9, 6, '#ff9a5c');
    if (level === 'few')
      for (let i = 0; i < 3; i++) {
        const x = 360 + i * 140;
        blob(g, x, top + 60, 11, 11, '#f2b632');
        g.strokeStyle = 'rgba(255,255,255,0.8)';
        g.lineWidth = 3;
        for (let k = 0; k < 2; k++) {
          g.beginPath();
          g.arc(x, top + 60, 20 + k * 13 + ((s * 6) % 13), 0, 7);
          g.stroke();
        }
      }
  }
}

const Bars = ({ level }: { level: Level }) => (
  <span aria-hidden="true">{{ most: '▮▮▮', some: '▮▮▯', few: '▮▯▯' }[level]}</span>
);

export default function F94({ data, finish }: ActivityProps) {
  const d = data as unknown as { trips: Trip[]; word: Note; fair: Note } & Record<
    'intro' | 'target' | 'change' | 'compare' | Level | 'next' | 'done' | 'scene',
    Text
  >;
  const [id, setId] = useState<string | null>(null);
  const [pick, setPick] = useState<number | null>(null);
  /** The methods tried on this trip. Their results stay on show, so that they can be compared. */
  const [tried, setTried] = useState<number[]>([]);
  const [did, setDid] = useState<string[]>([]);
  const pic = usePictures(d.trips.flatMap((t) => [t.creature, t.other]));
  const t = d.trips.find((x) => x.id === id);
  const o = t && pick !== null ? t.options[pick] : null;
  const level = o?.level ?? null;
  return (
    <>
      <div className="note c-answer">
        <Face p={{ skin: '#c98e63', hair: '#2a1a14', style: 'braids', top: '#c2571a' }} size={90} />
        <p>
          <Say text={d.intro} />
        </p>
      </div>
      <h3>
        <Say text={d.target} />
      </h3>
      <Cards
        items={d.trips}
        value={id}
        label={d.target}
        seen={did}
        picture={(x) => <Pic id={x.creature} size={120} alt="" />}
        set={(x) => {
          setId(x);
          setPick(null);
          setTried([]);
        }}
      />
      {t && (
        <div key={t.id}>
          <Drawing
            height={350}
            label={say(d.scene)}
            draw={(g, s, w, h) => {
              fill(g, 0, 0, w, 90, '#bfe3ee', '#eef6f2');
              sea(g, s, w, h, 84, '#5cb9cd', '#0f5873');
              wave(g, 86, w, 104, 3, s * 0.8, '#5cb9cd', 40);
              fill(g, 0, h - 40, w, 40, '#cdb07a', '#a4854f');
              const bob = Math.sin(s * 0.9) * 2;
              g.fillStyle = '#c2371f';
              g.beginPath();
              g.moveTo(84, 62 + bob);
              g.lineTo(262, 58 + bob);
              g.lineTo(238, 96 + bob);
              g.lineTo(108, 96 + bob);
              g.fill();
              g.fillStyle = '#fbf6ea';
              g.fillRect(118, 28 + bob, 52, 34);
              g.fillStyle = '#2f6f86';
              g.fillRect(126, 35 + bob, 16, 13);
              g.fillRect(148, 35 + bob, 16, 13);
              g.fillStyle = '#22333b';
              g.fillRect(205, 8 + bob, 5, 54);
              gear(g, s, w, h, t.kind, level);
              for (let i = 0; i < 6; i++) {
                const low = t.kind === 'trawl' || t.kind === 'pot';
                pic(
                  g,
                  t.creature,
                  (low ? 300 : 320) + i * 58 + Math.sin(s * 0.8 + i) * 6,
                  low ? h - 62 + spot(i) * 14 : h * 0.55 + spot(i, 2) * 78,
                  54,
                );
              }
              // The other animal keeps clear of the gear. It is only ever shown swimming freely.
              const x = 80 + Math.sin(s * 0.22) * 46;
              const big = t.other === 'humpback-whale' ? 210 : 140;
              const rise = level === 'few' && t.kind === 'trawl';
              pic(
                g,
                t.other,
                rise ? 510 + Math.sin(s * 0.3) * 40 : x + 40,
                rise ? h - 180 : h * 0.58 + Math.sin(s * 0.7) * 8,
                big,
                Math.cos(s * 0.22) < 0,
              );
            }}
          />
          <Line note={t.about} />
          <p className="lead">
            <Say text={d.change} /> <Say text={d.compare} />
          </p>
          <ul className="options">
            {t.options.map((x, i) => (
              <li key={i}>
                <button
                  type="button"
                  aria-pressed={pick === i}
                  className={pick === i ? 'right' : ''}
                  onClick={() => {
                    setPick(i);
                    setTried([...new Set([...tried, i])]);
                    play(x.best ? 'right' : 'tap');
                    if (x.best) {
                      const now = [...new Set([...did, t.id])];
                      setDid(now);
                      if (now.length >= 3) finish();
                    }
                  }}
                >
                  <Say text={x.name} />
                  {tried.includes(i) && (
                    <small style={{ display: 'block' }}>
                      <Bars level={x.level} /> <Say text={d[x.level]} />
                    </small>
                  )}
                </button>
              </li>
            ))}
          </ul>
          <div aria-live="polite">
            {o && (
              <div className={`note ${o.best ? 'good' : ''}`}>
                <p>
                  <b>
                    <Bars level={o.level} /> <Say text={d[o.level]} />
                  </b>
                </p>
                <Line note={o.say} />
              </div>
            )}
          </div>
          {did.length >= 3 && (
            <Good>
              <Say text={d.done} />
            </Good>
          )}
          {o?.best && (
            <Button
              onClick={() => {
                setId(null);
                setPick(null);
                setTried([]);
              }}
            >
              <Say text={d.next} />
            </Button>
          )}
        </div>
      )}
      <Line note={d.word} />
      <Line note={d.fair} />
    </>
  );
}
