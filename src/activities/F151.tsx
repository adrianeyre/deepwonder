import type { ReactNode } from 'react';
import { say } from '../content';
import { ReadButton, Rounds, Say, type ActivityProps, type Round, type Text } from './kit';
import './b.css';

interface Data {
  how: Text;
  beach: Text;
  wide: Text;
  sizes: Record<string, Text>;
  looks: Record<string, Text>;
  list: Round[];
}
const many = (n: number, f: (i: number) => ReactNode) =>
  Array.from({ length: n }, (_, i) => <g key={i}>{f(i)}</g>);
/** The middle line of each trail, from the sea at the bottom up to the dry sand. */
const mid = (y: number, bend = 20) => 240 + Math.sin(y / 70) * bend;

function Trail({ id }: { id: string }) {
  if (id === 'loggerhead')
    return (
      <>
        <path
          d={`M${mid(320)} 330 ${Array.from({ length: 34 }, (_, i) => `L${mid(320 - i * 10)} ${320 - i * 10}`).join(' ')}`}
          stroke="#d9bb7d"
          strokeWidth="44"
          fill="none"
          opacity="0.9"
        />
        {many(16, (i) => {
          const y = 312 - i * 20;
          const s = i % 2 ? 1 : -1;
          const x = mid(y);
          return (
            <>
              <path
                d={`M${x + s * 30} ${y} q${s * 46} -20 ${s * 72} 12 q${-s * 30} -6 ${-s * 70} 2z`}
                fill="url(#dip)"
              />
              <path
                d={`M${x + s * 22} ${y + 6} q${s * 14} -10 ${s * 22} 4`}
                stroke="#a8803f"
                strokeWidth="5"
                fill="none"
              />
            </>
          );
        })}
      </>
    );
  if (id === 'green' || id === 'leatherback') {
    const big = id === 'leatherback';
    const w = big ? 118 : 74;
    return (
      <>
        {many(big ? 13 : 17, (i) => {
          const y = 316 - i * (big ? 25 : 19);
          const x = mid(y, big ? 34 : 14);
          return [-1, 1].map((s) => (
            <path
              key={s}
              d={
                big
                  ? `M${x + s * 34} ${y} q${s * 60} -34 ${s * w} 16 q${-s * 40} -12 ${-s * 88} 2 M${x + s * 24} ${y + 8} q${s * 14} -10 ${s * 24} 2 l${-s * 4} 7z`
                  : `M${x + s * 22} ${y + 4} L${x + s * w} ${y - 9} l${s * 5} 9 L${x + s * 24} ${y + 12}z`
              }
              fill="url(#dip)"
            />
          ));
        })}
        <path
          d={`M${mid(330, big ? 34 : 14)} 330 ${Array.from({ length: 34 }, (_, i) => `L${mid(320 - i * 10, big ? 34 : 14)} ${320 - i * 10}`).join(' ')}`}
          stroke="#a8803f"
          strokeWidth={big ? 9 : 5}
          fill="none"
          strokeLinejoin="round"
        />
      </>
    );
  }
  if (id === 'seal')
    return (
      <>
        <path
          d={`M${mid(330)} 330 ${Array.from({ length: 34 }, (_, i) => `L${mid(320 - i * 10)} ${320 - i * 10}`).join(' ')}`}
          stroke="#c9a663"
          strokeWidth="104"
          fill="none"
        />
        <path
          d={`M${mid(330) + 8} 330 ${Array.from({ length: 34 }, (_, i) => `L${mid(320 - i * 10) + 8} ${320 - i * 10}`).join(' ')}`}
          stroke="#dcc083"
          strokeWidth="78"
          fill="none"
        />
        {many(9, (i) => {
          const y = 306 - i * 36;
          return [-1, 1]
            .map((s) =>
              many(5, (k) => (
                <path
                  d={`M${mid(y) + s * (62 + k * 7)} ${y + k * 4} l${s * 5} 17`}
                  stroke="#94703a"
                  strokeWidth="4"
                  strokeLinecap="round"
                />
              )),
            )
            .map((g, k) => <g key={k}>{g}</g>);
        })}
      </>
    );
  if (id === 'hermit') {
    const p = (i: number) => [60 + i * 7.4, 200 + Math.sin(i / 7) * 74 + Math.sin(i / 3.1) * 10];
    return (
      <>
        <path
          d={`M${Array.from({ length: 50 }, (_, i) =>
            p(i)
              .map((n) => n.toFixed(1))
              .join(' '),
          ).join('L')}`}
          stroke="#c9a663"
          strokeWidth="13"
          fill="none"
        />
        {many(50, (i) => {
          const [x, y] = p(i);
          return (
            <>
              <circle cx={x - 3} cy={y - 14} r="3" fill="#94703a" />
              <circle cx={x + 2} cy={y - 20} r="2.4" fill="#94703a" />
              <circle cx={x} cy={y + 14} r="3.4" fill="#94703a" />
              <path d={`M${x} ${y + 20} l3 8`} stroke="#94703a" strokeWidth="3" />
            </>
          );
        })}
      </>
    );
  }
  if (id === 'ghost')
    return many(11, (i) => {
      const x = 40 + i * 40;
      const y = 180 + Math.sin(i / 2) * 40;
      return [-1, 1]
        .map((s) =>
          many(4, (k) => (
            <path
              d={`M${x + k * 8} ${y + s * (22 + k * 8)} l${8 - k} ${s * 14} l3 ${-s * 11}z`}
              fill="#94703a"
            />
          )),
        )
        .map((g, k) => <g key={k}>{g}</g>);
    });
  if (id === 'gull')
    return many(8, (i) => {
      const s = i % 2 ? 1 : -1;
      return (
        <g transform={`translate(${238 + s * 28} ${300 - i * 38}) rotate(${s * 6})`}>
          <path d="M0 14 L-20 -22 Q-10 -14 0 -30 Q10 -14 20 -22z" fill="#cfae6c" />
          <path
            d="M0 14 L-20 -22 M0 14 V-30 M0 14 L20 -22 M0 14 v7"
            stroke="#94703a"
            strokeWidth="5"
            strokeLinecap="round"
          />
        </g>
      );
    });
  if (id === 'moon')
    return (
      <>
        <path
          d="M30 250 q80 -120 170 -50 t120 -50 q26 -30 50 -14"
          stroke="#a8803f"
          strokeWidth="38"
          fill="none"
          strokeLinecap="round"
        />
        <path
          d="M30 254 q80 -120 170 -50 t120 -50 q26 -30 50 -14"
          stroke="#d3b271"
          strokeWidth="26"
          fill="none"
          strokeLinecap="round"
        />
        <ellipse cx="386" cy="134" rx="40" ry="28" fill="#f3dfae" stroke="#a8803f" strokeWidth="3" />
        <path d="M362 146 q22 14 46 0" stroke="#c9a663" strokeWidth="4" fill="none" />
      </>
    );
  return many(12, (i) => {
    const s = i % 2 ? 1 : -1;
    return (
      <g transform={`translate(${240 + s * 20} ${308 - i * 26}) rotate(${-s * 12})`}>
        <path d="M0 12 L-13 -14 L-3 -6 L0 -20 L3 -6 L13 -14z" fill="#94703a" />
        <path d="M-10 -20 v-9 M0 -26 v-8 M10 -20 v-9" stroke="#94703a" strokeWidth="2.5" />
      </g>
    );
  });
}
export default function F151({ data, finish }: ActivityProps) {
  const d = data as Data;
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Rounds
        list={d.list}
        finish={finish}
        picture={(r) => (
          <>
            <svg
              className="b-pic"
              viewBox="0 0 480 320"
              role="img"
              aria-label={`${say(d.beach)}. ${say(d.looks[r.id])}`}
              style={{ maxWidth: 600 }}
            >
              <defs>
                <linearGradient id="sand" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#f3e0b0" />
                  <stop offset="1" stopColor="#dcbf84" />
                </linearGradient>
                <linearGradient id="dip" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#8f6c36" />
                  <stop offset="1" stopColor="#c6a25f" />
                </linearGradient>
              </defs>
              <rect width="480" height="320" fill="url(#sand)" />
              {Array.from({ length: 150 }, (_, i) => (
                <circle
                  key={i}
                  cx={(i * 137.5) % 480}
                  cy={(i * 89.3) % 320}
                  r={0.7 + (i % 4) * 0.4}
                  fill="#b9955a"
                  opacity="0.55"
                />
              ))}
              <Trail id={r.id} />
              <path d={`M0 306 ${'q30 -12 60 0 t60 0 '.repeat(4)} V320 H0z`} fill="#a8dbe4" />
              <path
                d={`M0 306 ${'q30 -12 60 0 t60 0 '.repeat(4)}`}
                fill="none"
                stroke="#fff"
                strokeWidth="4"
              />
            </svg>
            <p className="note">
              <Say text={d.looks[r.id]} />{' '}
              <b>
                <Say text={d.wide} />:
              </b>{' '}
              <Say text={d.sizes[r.id]} /> <ReadButton small text={[d.looks[r.id], d.wide, d.sizes[r.id]]} />
            </p>
          </>
        )}
      />
    </>
  );
}
