import { useMemo, useState } from 'react';
import { play } from '../audio/sound';
import { say, t } from '../content';
import { Cards, useSeed } from './b-shared';
import {
  Button,
  Facts,
  Good,
  ReadButton,
  Say,
  shuffled,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Whale {
  id: string;
  name: Text;
  white: number;
  notch: number;
  nicks: [number, number][];
  spots: [number, number][];
  rake: [number, number][];
  edge: number;
  clue: Text;
}
type Data = Record<'label' | 'how' | 'photo' | 'book' | 'check' | 'no' | 'tail' | 'yes', Text> & {
  features: Text[];
  whales: Whale[];
  facts: Note[];
};

/** The underside of a humpback's tail, drawn from a few features. */
export function Fluke({
  w,
  photo,
  tilt = 0,
  dark = 0,
  label,
}: {
  w: Whale;
  photo?: boolean;
  tilt?: number;
  dark?: number;
  label: string;
}) {
  const id = `${w.id}${photo ? 'p' : ''}`;
  // The back edge runs from the left tip to the notch and on to the right tip.
  const half = (side: 1 | -1) => {
    const pts: string[] = [];
    const n = 22;
    for (let i = 0; i <= n; i++) {
      const u = i / n;
      const x = 0.05 + 0.45 * u;
      const px = side === 1 ? x : 1 - x;
      const curve = 34 + 22 * Math.sin(u * Math.PI * 0.85) - 20 * u;
      const rough =
        Math.sin(i * 2.3 + w.edge * 9 + (side === 1 ? 0 : 2)) * w.edge * 5 * Math.sin(u * Math.PI);
      const cut = w.nicks.reduce(
        (s, [nx, deep]) => s + Math.max(0, 1 - Math.abs(px - nx) / 0.026) * deep * 22,
        0,
      );
      const mid = u > 0.86 ? ((u - 0.86) / 0.14) * w.notch * 42 : 0;
      pts.push(`${(px * 400).toFixed(1)} ${(curve + rough + cut + mid + 14).toFixed(1)}`);
    }
    return pts;
  };
  const left = half(1);
  const right = half(-1).reverse();
  const path = `M${left.join(' L')} L${right.join(' L')} Q370 118 292 148 Q236 168 226 232 L174 232 Q164 168 108 148 Q30 118 20 48z`;
  return (
    <svg className="b-pic" viewBox="0 0 400 240" role="img" aria-label={label}>
      <defs>
        <linearGradient id={`${id}s`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={dark ? '#8ba0ab' : '#a9d6e6'} />
          <stop offset="0.62" stopColor={dark ? '#b7c1c2' : '#e3f1f2'} />
          <stop offset="0.63" stopColor={dark ? '#4c6470' : '#3b8ba6'} />
          <stop offset="1" stopColor={dark ? '#24404d' : '#17627f'} />
        </linearGradient>
        <linearGradient id={`${id}b`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#39454c" />
          <stop offset="1" stopColor="#12191d" />
        </linearGradient>
        <clipPath id={`${id}c`}>
          <path d={path} />
        </clipPath>
        <filter id={`${id}f`} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="5" />
        </filter>
      </defs>
      <rect width="400" height="240" fill={photo ? `url(#${id}s)` : '#eaf4f6'} />
      <g
        transform={`rotate(${tilt} 200 150) translate(200 130) scale(${photo ? 0.9 : 0.95}) translate(-200 -122)`}
      >
        <path d={path} fill={`url(#${id}b)`} stroke="#0c1417" strokeWidth="2" strokeLinejoin="round" />
        <g clipPath={`url(#${id}c)`}>
          {w.white > 0 && (
            <g fill="#f3f4ee" filter={`url(#${id}f)`}>
              {w.white > 0.5 ? (
                <>
                  <ellipse cx="105" cy="82" rx="86" ry="44" transform="rotate(14 105 82)" />
                  <ellipse cx="295" cy="82" rx="86" ry="44" transform="rotate(-14 295 82)" />
                </>
              ) : (
                <>
                  <ellipse cx="42" cy="66" rx="44" ry="34" />
                  <ellipse cx="358" cy="66" rx="44" ry="34" />
                </>
              )}
            </g>
          )}
          {w.spots.map(([x, y]) =>
            w.white > 0.5 ? (
              <circle key={x} cx={x * 400} cy={y * 200 + 6} r="10" fill="#1b2429" />
            ) : (
              <circle
                key={x}
                cx={x * 400}
                cy={y * 200 + 20}
                r="11"
                fill="none"
                stroke="#dfe6e2"
                strokeWidth="5"
              />
            ),
          )}
          {w.rake.map(([x, y]) => (
            <path
              key={x}
              d={`M${x * 400} ${y * 200 - 12} l24 44`}
              stroke="#e8ece6"
              strokeWidth="3.4"
              strokeLinecap="round"
            />
          ))}
        </g>
        {dark > 0 && <path d={path} fill="#1a2c36" opacity={dark} />}
      </g>
      {photo && (
        <g fill="none" stroke="#fff" strokeLinecap="round">
          <path d="M140 222 q30 -14 60 0 t60 0" strokeWidth="8" opacity="0.9" />
          <path
            d="M20 200 q20 -8 40 0 M320 206 q20 -8 40 0 M70 228 q16 -6 32 0"
            strokeWidth="3"
            opacity="0.6"
          />
        </g>
      )}
    </svg>
  );
}

export default function F70({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [seed] = useSeed();
  const list = useMemo(() => shuffled(d.whales, seed).slice(0, 5), [d, seed]);
  const [at, setAt] = useState(0);
  const [tried, setTried] = useState<string[]>([]);
  const [right, setRight] = useState<string | null>(null);
  const w = list[at];
  return (
    <>
      <p className="label">
        <Say text={d.label} />
      </p>
      {w ? (
        <>
          <p className="eyebrow">{t('roundOf', { n: at + 1, all: list.length })}</p>
          <p>
            <Say text={d.how} /> <ReadButton small text={d.how} />
          </p>
          <div className="b-two">
            <figure style={{ margin: 0 }}>
              <Fluke
                w={w}
                photo
                tilt={[-5, 6, -8, 4, 8][at]}
                dark={[0, 0.25, 0, 0.35, 0.15][at]}
                label={`${say(d.photo)}. ${say(w.clue)}`}
              />
              <figcaption>
                <b>
                  <Say text={d.photo} />
                </b>
              </figcaption>
            </figure>
            <div>
              <b>
                <Say text={d.check} />:
              </b>
              <ul>
                {d.features.map((f, i) => (
                  <li key={i}>
                    <Say text={f} />
                  </li>
                ))}
              </ul>
              <ReadButton small text={d.features} />
            </div>
          </div>
          <div aria-live="polite">
            {tried.length > 0 && !right && (
              <p className="note">
                <Say text={d.no} />: <Say text={d.features[(tried.length - 1) % d.features.length]} />
              </p>
            )}
            {right && (
              <Good>
                <Say text={d.yes} />{' '}
                <b>
                  <Say text={w.name} />
                </b>
                . <Say text={w.clue} /> <ReadButton small text={[d.yes, w.clue]} />
                <br />
                <Button
                  kind="main"
                  onClick={() => {
                    if (at + 1 === list.length) finish();
                    setAt(at + 1);
                    setTried([]);
                    setRight(null);
                  }}
                >
                  {t('next')}
                </Button>
              </Good>
            )}
          </div>
          <h3>
            <Say text={d.book} />
          </h3>
          <Cards
            list={d.whales.map((x) => ({
              id: x.id,
              name: say(x.name),
              art: <Fluke w={x} label={`${say(d.tail)}. ${say(x.clue)}`} />,
            }))}
            tried={tried}
            right={right}
            onPick={(id) => {
              if (id === w.id) {
                setRight(id);
                play('right');
              } else {
                setTried([...tried, id]);
                play('hint');
              }
            }}
          />
        </>
      ) : (
        <Good>
          <p>{t('allDone')}</p>
          <Button icon="again" onClick={() => setAt(0)}>
            {t('playAgain')}
          </Button>
        </Good>
      )}
      <Facts notes={d.facts} />
    </>
  );
}
