import { useEffect, useState } from 'react';
import { Cards, Line, blob, fill, spot, usePictures, wave, type Note, type Text } from './c-shared';
import {
  Button,
  Drawing,
  Good,
  Icon,
  Pic,
  ReadButton,
  Say,
  Slider,
  useCalm,
  type ActivityProps,
} from './kit';
import { creature, say } from '../content';
import { prefersLessMotion } from '../game/store';

type Act = 'rest' | 'food' | 'move' | 'home';
type Where = 'top' | 'reef' | 'deep' | 'river' | 'floor' | 'open';
interface Hour extends Note {
  from: number;
  to: number;
  act: Act;
  calm?: Text;
}
interface Animal {
  id: string;
  where: Where;
  hours: Hour[];
}
const COLOUR: Record<Act, string> = { rest: '#c9d3ea', food: '#f6cf8b', move: '#a9ddd0', home: '#e6c9dd' };
const ICON = { rest: 'pause', food: 'star', move: 'compass', home: 'flag' } as const;
const mix = (a: number[], b: number[], k: number) =>
  `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join(',')})`;
/** How much daylight there is: none before 5, full by 8, and fading from 17 to 19. */
const light = (h: number) => Math.max(0, Math.min(1, h < 12 ? (h - 5) / 3 : (19.5 - h) / 3));
/** How deep the animal is, from 0 at the surface to 1. Animals that rise at night cross over at dawn and dusk. */
function depth(a: Animal, h: number) {
  if (a.where === 'top')
    return a.hours.some((x) => h >= x.from && h < x.to && x.act === 'food') ? 0.34 : 0.06;
  if (a.where === 'deep')
    return 0.16 + 0.66 * Math.max(0, Math.min(1, h < 12 ? (h - 5) / 2 : (20 - h) / 2.5));
  return { reef: 0.52, river: 0.3, floor: 0.74, open: 0.4 }[a.where];
}
const clock = (h: number) => `${String(Math.floor(h) % 24).padStart(2, '0')}:${h % 1 >= 0.5 ? '30' : '00'}`;

export default function F167({ data, finish }: ActivityProps) {
  const d = data as unknown as { animals: Animal[]; acts: Record<Act, Text> } & Record<
    'choose' | 'hour' | 'play' | 'stop' | 'real' | 'typical' | 'strip' | 'scene' | 'done',
    Text
  >;
  const calm = useCalm();
  const [id, setId] = useState(d.animals[0].id);
  const [hour, setHour] = useState(6);
  const [going, setGoing] = useState(false);
  const [seen, setSeen] = useState<string[]>([]);
  const a = d.animals.find((x) => x.id === id)!;
  const now = a.hours.find((x) => hour >= x.from && hour < x.to) ?? a.hours.at(-1)!;
  const pic = usePictures([id]);
  useEffect(() => {
    if (!going) return;
    const t = setInterval(() => setHour((h) => (h + 0.5) % 24), prefersLessMotion() ? 1400 : 650);
    return () => clearInterval(t);
  }, [going]);
  const key = `${id}${now.from}`;
  if (!seen.includes(key)) setSeen([...seen, key]);
  const whole = a.hours.every((x) => seen.includes(`${id}${x.from}`));
  useEffect(() => {
    if (whole) finish();
    // Once for each animal is enough.
    // oxlint-disable-next-line react/exhaustive-deps
  }, [whole, id]);
  const act = calm && now.act === 'food' && now.calm ? 'move' : now.act;
  return (
    <>
      <Cards
        items={d.animals.map((x) => ({
          id: x.id,
          name: { easy: creature(x.id).name, full: creature(x.id).name },
        }))}
        value={id}
        label={d.choose}
        picture={(x) => <Pic id={x.id} size={96} alt="" />}
        set={(x) => {
          setId(x);
          setHour(6);
          setGoing(false);
        }}
      />
      <Drawing
        height={350}
        label={`${say(d.scene)}. ${clock(hour)}`}
        draw={(g, s, w, h) => {
          const k = light(hour);
          const edge = 1 - Math.abs(k - 0.5) * 2;
          const river = a.where === 'river';
          fill(
            g,
            0,
            0,
            w,
            100,
            mix([10, 20, 44], [122, 194, 226], k),
            mix([26, 46, 78], k > 0 && k < 1 ? [246, 178, 122] : [222, 240, 244], Math.max(k, edge * 0.8)),
          );
          if (k < 0.6)
            for (let i = 0; i < 30; i++)
              blob(g, spot(i) * w, spot(i, 2) * 80, 1.4, 1.4, `rgba(255,255,255,${0.8 * (0.6 - k)})`);
          const arc = (from: number) => {
            const p = ((((hour - from) % 24) + 24) % 24) / 12;
            return p <= 1 ? ([p * w, 104 - Math.sin(p * Math.PI) * 84] as const) : null;
          };
          const sun = arc(6);
          const moon = arc(18);
          if (sun) blob(g, sun[0], sun[1], 19, 19, '#ffd76a');
          if (moon) blob(g, moon[0], moon[1], 14, 14, '#e8edf2');
          const top = river ? [96, 122, 74] : [70, 170, 200];
          fill(
            g,
            0,
            98,
            w,
            h - 98,
            mix([12, 34, 56], top, k),
            mix([3, 10, 22], river ? [52, 66, 40] : [10, 62, 92], k),
          );
          wave(g, 100, w, 110, 3, s * 0.7, mix([12, 34, 56], top, k), 44);
          if (['reef', 'floor', 'river', 'top'].includes(a.where)) {
            fill(
              g,
              0,
              h - 34,
              w,
              34,
              mix([30, 32, 40], [206, 184, 132], k),
              mix([16, 18, 26], [150, 128, 88], k),
            );
            for (let i = 0; i < 13; i++) {
              const x = (i / 12) * w + spot(i) * 22;
              const c = mix(
                [24, 28, 40],
                a.where === 'reef'
                  ? [
                      [214, 110, 120],
                      [222, 160, 80],
                      [130, 110, 180],
                    ][i % 3]
                  : [104, 108, 92],
                0.25 + k * 0.75,
              );
              if (a.where === 'top') {
                g.strokeStyle = mix([20, 30, 28], [96, 118, 48], k);
                g.lineWidth = 7;
                g.beginPath();
                g.moveTo(x, h - 20);
                g.bezierCurveTo(
                  x + 18 * Math.sin(s * 0.5 + i),
                  h - 100,
                  x - 18 * Math.sin(s * 0.5 + i),
                  190,
                  x + 14 * Math.sin(s * 0.5 + i),
                  118,
                );
                g.stroke();
              } else blob(g, x, h - 24, 30 + spot(i, 2) * 26, 16 + spot(i, 3) * 28, c);
            }
          }
          const y = 100 + depth(a, hour) * (h - 120);
          const rest = act === 'rest' || act === 'home';
          const x = rest ? w * 0.5 + Math.sin(s * 0.4) * 5 : w * 0.5 + Math.sin(s * 0.45) * 190;
          const flock =
            id === 'bigeye-trevally'
              ? now.act === 'rest'
                ? 12
                : 1
              : id === 'lanternfish' || id === 'golomyanka'
                ? 5
                : 1;
          for (let i = 0; i < flock; i++)
            pic(
              g,
              id,
              x + (flock > 1 ? (spot(i, 4) - 0.5) * 330 : 0),
              y + (flock > 1 ? (spot(i, 6) - 0.5) * 90 : 0) + Math.sin(s + i) * 4,
              flock > 1 ? 84 : 200,
              !rest && Math.cos(s * 0.45) < 0,
            );
          if (id === 'parrotfish' && act === 'rest') {
            g.strokeStyle = 'rgba(230,245,250,0.75)';
            g.fillStyle = 'rgba(200,235,245,0.16)';
            g.lineWidth = 3;
            g.beginPath();
            g.ellipse(x, y, 122, 66, 0, 0, 7);
            g.fill();
            g.stroke();
          }
          if (k < 0.5) {
            g.fillStyle = `rgba(3,10,26,${(0.5 - k) * 0.7})`;
            g.fillRect(0, 0, w, h);
          }
          g.fillStyle = '#0c2b38';
          g.beginPath();
          g.roundRect(14, 14, 92, 38, 10);
          g.fill();
          g.fillStyle = '#fff';
          g.font = '700 24px Atkinson, sans-serif';
          g.textAlign = 'center';
          g.fillText(clock(hour), 60, 41);
        }}
      />
      <fieldset className="c-hours" aria-label={say(d.strip)}>
        {a.hours.map((x) => {
          const y = calm && x.act === 'food' && x.calm ? 'move' : x.act;
          return (
            <button
              key={x.from}
              type="button"
              style={{ flex: `${x.to - x.from} 1 44px`, background: COLOUR[y] }}
              aria-pressed={x === now}
              aria-label={`${clock(x.from)} – ${clock(x.to)}: ${say(d.acts[y])}`}
              onClick={() => {
                setGoing(false);
                setHour(x.from + (x.to - x.from > 2 ? 1 : 0));
              }}
            >
              <Icon name={ICON[y]} size={18} />
            </button>
          );
        })}
      </fieldset>
      <Slider
        label={say(d.hour)}
        value={hour}
        min={0}
        max={23.5}
        step={0.5}
        set={setHour}
        show={clock(hour)}
      />
      <Button kind="main" icon={going ? 'pause' : 'play'} onClick={() => setGoing(!going)}>
        <Say text={going ? d.stop : d.play} />
      </Button>
      <div className="note" key={key}>
        <b>
          <Icon name={ICON[act]} size={18} /> {clock(now.from)} – {clock(now.to)}: <Say text={d.acts[act]} />
        </b>
        <Line note={calm && now.calm ? { ...now, text: now.calm } : now} />
      </div>
      {whole && (
        <Good>
          <Say text={d.done} />
        </Good>
      )}
      <p>
        <small>
          <Say text={d.real} /> <Say text={d.typical} /> <ReadButton small text={[d.real, d.typical]} />
        </small>
      </p>
    </>
  );
}
