import { type ReactNode, useId } from 'react';
import { thumb } from './kit';

const range = (n: number) => Array.from({ length: n }, (_, i) => i);
/** A steady number from 0 to 1, so that a scene is the same each time it is drawn. */
const h = (n: number) => {
  const v = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return v - Math.floor(v);
};
const W = 740;
const H = 500;
const LIGHT: Record<string, [string, string]> = {
  open: ['#8fd9ee', '#0c4f8c'],
  coral: ['#8fe3ee', '#0b6fa4'],
  kelp: ['#a9dcb9', '#174f4a'],
  ice: ['#d6f1f6', '#0f6386'],
  roots: ['#d9d08a', '#3d5b32'],
  rock: ['#a6dbe2', '#1d5a73'],
  cave: ['#b9f3f0', '#0b4757'],
  weed: ['#8fd2ee', '#0a4f86'],
  dark: ['#0b3350', '#01060d'],
  vents: ['#0b2f47', '#020a12'],
};
function Decor({ kind }: { kind: string }): ReactNode {
  const floor = (fill: string, y = 430, k = 0) => (
    <path
      d={`M0 ${H}V${y + 20}${range(13)
        .map((i) => `L${i * 62} ${y + (h(i + k) - 0.5) * 44}`)
        .join('')}V${H}Z`}
      fill={fill}
    />
  );
  switch (kind) {
    case 'coral':
      return (
        <>
          {floor('#0a5b80', 372, 3)}
          {floor('#d9c08a', 446)}
          {range(22).map((i) => {
            const x = (i / 21) * W + (h(i) - 0.5) * 30;
            const y = 462 - h(i + 9) * 34;
            const c = ['#ff7a6b', '#f7a93b', '#c763b0', '#ffd24d', '#7f6be0', '#ff9ab0'][i % 6];
            return i % 3 === 0 ? (
              <path
                key={i}
                d={range(6)
                  .map(
                    (k) =>
                      `M${x} ${y + 34}Q${x + (k - 2.5) * 9} ${y} ${x + (k - 2.5) * 21} ${y - 44 - h(i + k) * 28}`,
                  )
                  .join('')}
                stroke={c}
                strokeWidth="10"
                strokeLinecap="round"
                fill="none"
              />
            ) : i % 3 === 1 ? (
              <g key={i} fill={c}>
                <ellipse cx={x} cy={y + 14} rx="42" ry="30" />
                <path
                  d={`M${x - 34} ${y + 10}q17 -20 34 0t34 0M${x - 26} ${y - 2}q13 -14 26 0t26 0`}
                  stroke="#0003"
                  strokeWidth="4"
                  fill="none"
                />
              </g>
            ) : (
              <path
                key={i}
                d={`M${x - 50} ${y - 8}Q${x} ${y - 30} ${x + 50} ${y - 8}Q${x + 14} ${y + 4} ${x + 8} ${y + 40}h-16Q${x - 14} ${y + 4} ${x - 50} ${y - 8}`}
                fill={c}
              />
            );
          })}
        </>
      );
    case 'kelp':
      return (
        <>
          {floor('#3c5a45', 440)}
          {range(17).map((i) => {
            const x = i * 46 + h(i) * 26;
            const back = i % 2;
            return (
              <g key={i} opacity={back ? 0.45 : 0.95} fill="none" stroke={back ? '#3f7a4d' : '#6d8a2f'}>
                <path d={`M${x} ${H}C${x - 24} 350 ${x + 30} 190 ${x - 6} -10`} strokeWidth="6" />
                {range(10).map((k) => (
                  <path
                    key={k}
                    d={`M${x + Math.sin(k) * 8} ${460 - k * 47}q${k % 2 ? 32 : -32} -24 ${k % 2 ? 50 : -50} 4q${k % 2 ? -28 : 28} 14 ${k % 2 ? -50 : 50} -4`}
                    fill={back ? '#3f7a4d' : '#7f9b35'}
                    strokeWidth="1"
                  />
                ))}
              </g>
            );
          })}
        </>
      );
    case 'ice':
      return (
        <>
          <path
            d={`M0 0H${W}V60${range(12)
              .map(
                (i) => `L${W - (i + 0.5) * 62} ${50 + h(i) * 95}L${W - (i + 1) * 62} ${28 + h(i + 5) * 30}`,
              )
              .join('')}Z`}
            fill="#f4fcff"
            stroke="#a9dbe8"
            strokeWidth="4"
          />
          <path
            d={`M0 0H${W}V26${range(12)
              .map(
                (i) => `L${W - (i + 0.5) * 62} ${20 + h(i) * 40}L${W - (i + 1) * 62} ${14 + h(i + 5) * 12}`,
              )
              .join('')}Z`}
            fill="#fff"
          />
          {floor('#1b4a5e', 450)}
          {range(9).map((i) => (
            <path key={i} d={`M${40 + i * 84} ${470 - h(i) * 20}l14 -26l22 -4l16 30z`} fill="#3d7489" />
          ))}
        </>
      );
    case 'roots':
      return (
        <>
          {floor('#6d5a2c', 440)}
          {range(9).map((i) => {
            const x = 20 + i * 88;
            return (
              <path
                key={i}
                d={`M${x} -10V120M${x} 60C${x - 46} 150 ${x - 52} 300 ${x - 60 + h(i) * 20} 480M${x} 60C${x + 46} 150 ${x + 40} 300 ${x + 60 - h(i + 3) * 20} 480M${x} 110C${x - 8} 230 ${x + 10} 340 ${x - 4} 480`}
                stroke={i % 2 ? '#4a3318' : '#6b4a22'}
                strokeWidth={i % 2 ? 11 : 16}
                fill="none"
                strokeLinecap="round"
                opacity={i % 2 ? 0.55 : 0.95}
              />
            );
          })}
          {range(26).map((i) => (
            <path
              key={i}
              d={`M${i * 29} ${H}q${(h(i) - 0.5) * 40} -40 ${(h(i + 4) - 0.5) * 50} ${-50 - h(i) * 40}`}
              stroke="#6fa04a"
              strokeWidth="6"
              fill="none"
              strokeLinecap="round"
            />
          ))}
        </>
      );
    case 'cave':
      return (
        <>
          <path
            d={`M0 0V${H}H130C70 420 150 360 96 280S180 120 210 60L240 0ZM${W} 0V${H}H${W - 150}C${W - 60} 400 ${W - 160} 320 ${W - 96} 240S${W - 190} 90 ${W - 190} 0Z`}
            fill="#4b4636"
          />
          {range(12).map((i) => (
            <path key={i} d={`M${i * 64 - 10} 0h34l-17 ${60 + h(i) * 130}z`} fill="#75694c" />
          ))}
          {floor('#5f573f', 452)}
          {range(7).map((i) => (
            <path
              key={i}
              d={`M${60 + i * 100} ${H}l17 ${-60 - h(i + 2) * 70}l19 ${70 + h(i) * 60}z`}
              fill="#8a7c58"
            />
          ))}
        </>
      );
    case 'vents':
      return (
        <>
          {floor('#1c2730', 430)}
          {[120, 330, 600].map((x, k) => (
            <g key={x}>
              {range(9).map((i) => (
                <ellipse
                  key={i}
                  cx={x + Math.sin(i * 1.3 + k) * (6 + i * 4)}
                  cy={300 - k * 26 - i * 34}
                  rx={16 + i * 6}
                  ry={18 + i * 3}
                  fill="#8fa3ab"
                  opacity={0.42 - i * 0.035}
                />
              ))}
              <path
                d={`M${x - 46} ${H}l22 -140l8 ${-44 - k * 26}h32l10 ${60 + k * 26}l22 130z`}
                fill="#4c4238"
              />
              <path d={`M${x - 14} ${316 - k * 26}h28l4 10h-36z`} fill="#f28a3a" />
            </g>
          ))}
          {range(20).map((i) => (
            <circle
              key={i}
              cx={h(i) * W}
              cy={450 + h(i + 30) * 44}
              r={7 + h(i + 7) * 9}
              fill={['#dfe6e2', '#c9b48a', '#b7c7cc'][i % 3]}
            />
          ))}
        </>
      );
    case 'dark':
      return (
        <>
          {floor('#0a1a24', 452)}
          {range(60).map((i) => (
            <circle
              key={i}
              cx={h(i) * W}
              cy={h(i + 70) * H}
              r={1 + h(i + 140) * 2.6}
              fill={i % 4 ? '#bfeef0' : '#7fd0ff'}
              opacity={0.25 + h(i + 9) * 0.6}
            />
          ))}
        </>
      );
    case 'weed':
      return range(30).map((i) => {
        const x = (i / 29) * W;
        return (
          <g key={i} fill="#c98f24" stroke="#8a5b10" strokeWidth="1.5">
            <path
              d={`M${x} -6q${(h(i) - 0.5) * 60} 40 ${(h(i + 8) - 0.5) * 60} ${50 + h(i) * 60}`}
              fill="none"
              strokeWidth="7"
              stroke="#a87418"
            />
            {range(5).map((k) => (
              <ellipse
                key={k}
                cx={x + (h(i * 5 + k) - 0.5) * 60}
                cy={8 + k * 17 + h(i + k) * 12}
                rx={k % 2 ? 7 : 19}
                ry="7"
                transform={`rotate(${(h(i + k * 3) - 0.5) * 70} ${x} ${10 + k * 16})`}
              />
            ))}
          </g>
        );
      });
    case 'rock':
      return (
        <>
          {floor('#2c5668', 380, 5)}
          {range(10).map((i) => (
            <path
              key={i}
              d={`M${i * 84 - 40} ${H}l${14 + h(i) * 16} ${-60 - h(i + 1) * 70}l44 ${-20 - h(i + 2) * 20}l46 34l24 ${90 + h(i) * 30}z`}
              fill={['#56635c', '#6d7264', '#495a58'][i % 3]}
            />
          ))}
          {range(30).map((i) => (
            <path
              key={i}
              d={`M${h(i) * W} ${478 - h(i + 3) * 50}q-10 -18 -2 -38M${h(i) * W} ${478 - h(i + 3) * 50}q8 -18 14 -30`}
              stroke={i % 2 ? '#7d9a3c' : '#9a4f5b'}
              strokeWidth="6"
              fill="none"
              strokeLinecap="round"
            />
          ))}
        </>
      );
    default:
      return range(70).map((i) => (
        <path
          key={i}
          d={`M${h(i) * W} ${250 + h(i + 50) * 220}q8 -5 17 0l7 -4v8l-7 -4q-9 5 -17 0`}
          fill="#d5eef5"
          opacity={0.3 + h(i + 5) * 0.4}
        />
      ));
  }
}
/** A postcard picture of a Dive Site, made from its colours, its kind of place and three of its Creatures. */
export function SiteScene({ kind, stars, label }: { kind: string; stars: string[]; label: string }) {
  const [top, low] = LIGHT[kind] ?? LIGHT.open;
  const id = useId();
  const sun = !['dark', 'vents'].includes(kind);
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={label}
      style={{ display: 'block', width: '100%', height: '100%' }}
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id={id} x2="0" y2="1">
          <stop offset="0" stopColor={top} />
          <stop offset="1" stopColor={low} />
        </linearGradient>
      </defs>
      <rect width={W} height={H} fill={`url(#${id})`} />
      {sun &&
        range(5).map((i) => (
          <path key={i} d={`M${150 + i * 110} 0h46l${-60 + i * 30} ${H}h-130z`} fill="#fff" opacity="0.13" />
        ))}
      <Decor kind={kind} />
      {stars.map((s, i) => {
        const [x, y, w] = [
          [250, 120, 400],
          [18, 172, 222],
          [34, 18, 196],
        ][i];
        return <image key={s} href={thumb(s)} x={x} y={y} width={w} height={w * 0.75} />;
      })}
    </svg>
  );
}
