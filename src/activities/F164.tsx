import { useRef, useState } from 'react';
import { Ask, Line, blob, fill, spot, wave, type Note, type Quest, type Text } from './c-shared';
import { Button, Drawing, Good, Icon, ReadButton, Say, Slider, type ActivityProps } from './kit';
import { play } from '../audio/sound';
import { say } from '../content';

type G = CanvasRenderingContext2D;
type Data = { boats: Text[]; facts: Note[]; play: Quest } & Record<
  | 'intro'
  | 'turn'
  | 'left'
  | 'right'
  | 'scene'
  | 'home'
  | 'followNote'
  | 'pick'
  | 'waits'
  | 'sails'
  | 'safe'
  | 'end'
  | 'again'
  | 'how',
  Text
>;
const LAMP = [118, 112] as const;
/** Each boat's way home: where it waits, one bend, and its place in the harbour. */
const WAYS = [
  [250, 372, 330, 330, 640, 330],
  [430, 236, 560, 262, 668, 300],
  [640, 150, 700, 210, 696, 272],
] as const;
const place = (i: number, p: number): [number, number] => {
  const [x0, y0, x1, y1, x2, y2] = WAYS[i];
  const q = 1 - p;
  return [q * q * x0 + 2 * q * p * x1 + p * p * x2, q * q * y0 + 2 * q * p * y1 + p * p * y2];
};
const angle = (x: number, y: number) => (Math.atan2(y - LAMP[1], x - LAMP[0]) * 180) / Math.PI;
const WIDE = 7;

function boat(g: G, i: number, x: number, y: number, s: number, lit: boolean) {
  const k = 0.75 + y / 900;
  g.save();
  g.translate(x, y + Math.sin(s * 0.9 + i * 2) * 2.5);
  g.scale(k, k);
  g.globalAlpha = lit ? 1 : 0.5;
  g.fillStyle = ['#c2371f', '#e8e2d0', '#2f6f86'][i];
  g.beginPath();
  g.moveTo(-34, 0);
  g.lineTo(38, 0);
  g.lineTo(28, 17);
  g.lineTo(-26, 17);
  g.fill();
  g.fillStyle = '#fbf6ea';
  if (i === 1) {
    g.beginPath();
    g.moveTo(2, -58);
    g.lineTo(2, -4);
    g.lineTo(-26, -4);
    g.fill();
    g.beginPath();
    g.moveTo(6, -50);
    g.lineTo(6, -4);
    g.lineTo(28, -4);
    g.fill();
  } else if (i === 0) {
    g.fillRect(-20, -20, 24, 20);
    g.fillStyle = '#d9c59a';
    g.fillRect(14, -30, 3, 30);
  } else {
    g.fillRect(-26, -14, 54, 14);
    g.fillRect(-14, -26, 32, 12);
  }
  // A steady lamp on every boat, so that it can always be found.
  blob(g, i === 1 ? 4 : -8, i === 1 ? -62 : -32, 4, 4, '#ffd76a');
  g.restore();
}

export default function F164({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [turn, setTurn] = useState(12);
  const [pick, setPick] = useState<number | null>(null);
  const [home, setHome] = useState<number[]>([]);
  const [lit, setLit] = useState<number | null>(null);
  const way = useRef([0, 0, 0]);
  const beam = useRef(12);
  const last = useRef(0);
  const all = home.length === 3;
  const point = (x: number, y: number) => {
    setPick(null);
    setTurn(Math.max(-5, Math.min(75, Math.round(angle(x, y)))));
  };
  return (
    <>
      <p>
        <Say text={d.intro} /> <ReadButton small text={d.intro} />
      </p>
      <div className="c-fit">
        <Drawing
          height={420}
          label={say(d.scene)}
          onPoint={(x, y, phase) => phase !== 'up' && (phase === 'down' ? point(x, y) : undefined)}
          draw={(g, s, w, h) => {
            const dt = Math.min(0.1, Math.max(0, s - last.current));
            last.current = s;
            const want = pick !== null ? angle(...place(pick, way.current[pick])) : turn;
            // The lamp swings gently, never faster than 25 degrees in a second, and it never flashes.
            const gap = want - beam.current;
            beam.current += Math.sign(gap) * Math.min(Math.abs(gap), 25 * dt);
            let on: number | null = null;
            way.current.forEach((p, i) => {
              if (p >= 1 || on !== null) return;
              const [bx, by] = place(i, p);
              if (Math.abs(angle(bx, by) - beam.current) < WIDE) on = i;
            });
            if (on !== null) {
              const i: number = on;
              way.current[i] = Math.min(1, way.current[i] + dt * 0.085);
              if (way.current[i] >= 1) {
                play('right');
                setPick(null);
                setTurn(Math.round(beam.current));
                setHome((l) => {
                  const now = [...new Set([...l, i])];
                  return now;
                });
              }
            }
            if (on !== lit) setLit(on);
            fill(g, 0, 0, w, h, '#0b1c2e', '#17384a');
            for (let i = 0; i < 26; i++)
              blob(g, spot(i) * w, spot(i, 2) * 80, 1.3, 1.3, 'rgba(255,255,255,0.55)');
            fill(g, 0, 128, w, h - 128, '#12394b', '#0a2431');
            for (let i = 0; i < 7; i++)
              wave(
                g,
                140 + i * 42,
                w,
                h,
                3 + i,
                s * 0.35 + i * 2,
                `rgba(60,120,140,${0.1 + i * 0.012})`,
                50 + i * 12,
              );
            // The harbour, with steady lights.
            g.fillStyle = '#4a4f52';
            g.beginPath();
            g.moveTo(w, 236);
            g.lineTo(w - 26, 240);
            g.lineTo(w - 14, 356);
            g.lineTo(w, 366);
            g.fill();
            for (let i = 0; i < 4; i++) {
              g.fillStyle = ['#6b4b3c', '#7a6a50', '#59606b', '#6e5560'][i];
              g.fillRect(w - 24 - (i % 2) * 6, 206 + i * 34 - 28, 40, 30);
              g.fillStyle = '#ffd98a';
              g.fillRect(w - 16, 206 + i * 34 - 20, 9, 11);
            }
            const a = (beam.current * Math.PI) / 180;
            const wide = (WIDE * Math.PI) / 180;
            const r = g.createRadialGradient(LAMP[0], LAMP[1], 10, LAMP[0], LAMP[1], 700);
            r.addColorStop(0, 'rgba(255,240,190,0.85)');
            r.addColorStop(0.5, 'rgba(255,240,190,0.36)');
            r.addColorStop(1, 'rgba(255,240,190,0.1)');
            g.fillStyle = r;
            g.beginPath();
            g.moveTo(...LAMP);
            g.arc(LAMP[0], LAMP[1], 760, a - wide, a + wide);
            g.fill();
            way.current.forEach((p, i) => {
              const [x, y] = place(i, p);
              boat(g, i, x, y, s, i === on || p >= 1);
            });
            // Banks of fog that drift across.
            for (let i = 0; i < 9; i++) {
              const x = ((spot(i, 3) * (w + 400) + s * (5 + i)) % (w + 400)) - 200;
              const y = 150 + spot(i, 5) * 230;
              const f = g.createRadialGradient(x, y, 10, x, y, 170);
              f.addColorStop(0, 'rgba(190,210,218,0.2)');
              f.addColorStop(1, 'rgba(190,210,218,0)');
              g.save();
              g.translate(0, y * 0.6);
              g.scale(1, 0.4);
              g.fillStyle = f;
              g.fillRect(x - 170, y - 170, 340, 340);
              g.restore();
            }
            // The lighthouse on its rock.
            g.fillStyle = '#23292c';
            g.beginPath();
            g.moveTo(0, h);
            g.lineTo(0, 300);
            g.quadraticCurveTo(60, 262, 120, 268);
            g.quadraticCurveTo(190, 282, 216, h);
            g.fill();
            g.fillStyle = '#ece6d8';
            g.beginPath();
            g.moveTo(96, 134);
            g.lineTo(140, 134);
            g.lineTo(156, 280);
            g.lineTo(80, 280);
            g.fill();
            g.fillStyle = '#b63d20';
            g.beginPath();
            g.moveTo(91, 178);
            g.lineTo(145, 178);
            g.lineTo(149, 216);
            g.lineTo(87, 216);
            g.fill();
            g.fillStyle = '#22333b';
            g.fillRect(86, 128, 64, 8);
            g.fillStyle = '#ffeeb4';
            g.fillRect(100, 96, 36, 32);
            g.fillStyle = '#22333b';
            g.beginPath();
            g.moveTo(94, 96);
            g.lineTo(118, 74);
            g.lineTo(142, 96);
            g.fill();
          }}
        />
      </div>
      <Slider
        label={say(d.turn)}
        value={turn}
        min={-5}
        max={75}
        step={1}
        set={(v) => {
          setPick(null);
          setTurn(v);
        }}
        show={`${turn}°`}
      />
      <h3>
        <Say text={d.pick} />
      </h3>
      <p>
        <Say text={d.followNote} />
      </p>
      <ul className="options">
        {d.boats.map((b, i) => (
          <li key={i}>
            <button
              type="button"
              aria-pressed={pick === i}
              className={home.includes(i) ? 'right' : ''}
              disabled={home.includes(i)}
              onClick={() => {
                setPick(i);
                setTurn(Math.round(angle(...place(i, way.current[i]))));
              }}
            >
              <b>
                <Say text={b} />
              </b>
              : <Say text={home.includes(i) ? d.safe : lit === i ? d.sails : d.waits} />{' '}
              {home.includes(i) && <Icon name="tick" />}
            </button>
          </li>
        ))}
      </ul>
      <p aria-live="polite">
        <Say text={d.home} />: <b>{home.length}</b> / 3
      </p>
      {all && (
        <Good>
          <p className="lead">
            <Say text={d.end} />
          </p>
          <Ask q={d.play} onDone={finish} />
          <Button
            icon="again"
            onClick={() => {
              way.current = [0, 0, 0];
              setHome([]);
            }}
          >
            <Say text={d.again} />
          </Button>
        </Good>
      )}
      <h3>
        <Say text={d.how} />
      </h3>
      {d.facts.map((f, i) => (
        <Line key={i} note={f} />
      ))}
    </>
  );
}
