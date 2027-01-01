import { type ReactNode } from 'react';
import { Source, type Note } from './kit';

/** Each source of a list of notes, once. */
export const Sources = ({ notes }: { notes: Note[] }) => (
  <>
    {[...new Set(notes.flatMap((n) => (n.source ? [n.source] : [])))].map((id) => (
      <div key={id}>
        <Source id={id} />
      </div>
    ))}
  </>
);
/** Outlined drawings of things on a beach, clear enough to match in the hand. */
export function ShoreArt({ kind }: { kind: string }) {
  const art: Record<string, ReactNode> = {
    limpet: (
      <>
        <path d="M8 66Q36 18 62 16Q92 22 112 66Q60 80 8 66Z" fill="#cbb27c" />
        <path
          d="M61 17L22 67M61 17L40 71M61 17L60 74M61 17L82 71M61 17L99 67M34 42Q60 50 92 42M22 56Q60 66 103 56"
          fill="none"
          strokeWidth="1.6"
        />
      </>
    ),
    barnacle: (
      <>
        <path d="M4 72Q30 58 116 70V84H4Z" fill="#77817f" />
        {[
          [28, 52, 1],
          [60, 42, 1.25],
          [92, 54, 0.95],
          [44, 70, 0.7],
          [78, 71, 0.75],
        ].map(([x, y, k]) => (
          <g key={x} transform={`translate(${x} ${y}) scale(${k})`}>
            <path d="M-19 14L-9 -11L0 -14L10 -11L19 14Q0 20 -19 14Z" fill="#eee9da" />
            <path d="M-9 -11Q0 -5 10 -11M-5 -8L-7 16M5 -8L7 16" fill="none" strokeWidth="1.5" />
            <path d="M-5 -10L0 -4L5 -10L0 -13Z" fill="#40484a" strokeWidth="1.2" />
          </g>
        ))}
      </>
    ),
    mussel: (
      <>
        <path d="M18 76Q14 40 58 18Q82 12 74 34Q60 66 18 76Z" fill="#3b4f74" />
        <path d="M46 80Q48 46 90 34Q112 32 102 50Q86 76 46 80Z" fill="#2c3c5c" />
        <path d="M26 68Q32 42 64 27M56 74Q62 52 94 43" fill="none" stroke="#9fb4d6" strokeWidth="2" />
      </>
    ),
    wrack: (
      <g fill="none">
        <path
          d="M60 86Q58 60 40 46Q30 34 26 12M60 86Q64 58 82 46Q94 32 92 10M50 58Q58 40 58 12M70 58Q62 46 68 24"
          stroke="#5d5a1f"
          strokeWidth="10"
        />
        <path
          d="M60 86Q58 60 40 46Q30 34 26 12M60 86Q64 58 82 46Q94 32 92 10M50 58Q58 40 58 12M70 58Q62 46 68 24"
          stroke="#8f8a35"
          strokeWidth="6"
        />
        {[
          [34, 36],
          [44, 50],
          [86, 38],
          [76, 52],
          [57, 28],
          [27, 18],
          [92, 18],
        ].map(([x, y]) => (
          <ellipse key={x} cx={x} cy={y} rx="5" ry="6.5" fill="#c2bb58" strokeWidth="1.6" />
        ))}
      </g>
    ),
    razor: (
      <>
        <path d="M10 60L96 22Q106 20 110 30Q112 38 104 42L18 80Q8 80 6 72Q6 64 10 60Z" fill="#dcc79a" />
        <path d="M9 74L108 32M30 52L36 70M48 44L54 62" fill="none" strokeWidth="1.5" />
      </>
    ),
    cockle: (
      <>
        <path d="M60 14Q104 20 106 56Q92 82 60 82T14 56Q16 20 60 14Z" fill="#efe0bd" />
        <path
          d="M60 15L20 66M60 15L34 76M60 15L50 82M60 15V82M60 15L70 82M60 15L86 76M60 15L100 66M22 38Q60 54 98 38"
          fill="none"
          strokeWidth="1.6"
        />
      </>
    ),
    worm: (
      <>
        <path d="M6 74Q60 58 114 74V86H6Z" fill="#dcc48e" />
        <path
          d="M30 68q12 -12 26 -4t30 -4M34 60q10 -14 24 -6t26 -6M40 50q12 -12 22 -4t18 -4M48 40q10 -8 20 0"
          fill="none"
          stroke="#6b5227"
          strokeWidth="8.5"
        />
        <path
          d="M30 68q12 -12 26 -4t30 -4M34 60q10 -14 24 -6t26 -6M40 50q12 -12 22 -4t18 -4M48 40q10 -8 20 0"
          fill="none"
          stroke="#c6a765"
          strokeWidth="5.5"
        />
      </>
    ),
    purse: (
      <>
        <path
          d="M34 28Q18 22 12 6M86 28Q102 22 108 6M34 62Q18 68 14 86M86 62Q102 68 106 86"
          fill="none"
          strokeWidth="5"
        />
        <path d="M34 26Q60 34 86 26Q94 45 86 64Q60 56 34 64Q26 45 34 26Z" fill="#4b3a24" />
        <path d="M44 38Q60 42 76 38" fill="none" stroke="#a98d5f" />
      </>
    ),
    cuttle: (
      <>
        <path d="M10 52Q30 22 74 24Q108 28 114 46Q104 68 66 70Q28 72 10 52Z" fill="#fff" />
        <path d="M24 52Q40 34 72 34Q98 36 104 46M30 58Q50 44 80 46" fill="none" strokeWidth="1.4" />
      </>
    ),
    feather: (
      <>
        <path d="M14 82Q36 26 104 10Q106 54 40 72Z" fill="#dfe6e8" />
        <path d="M8 88L96 18M34 64L52 32M50 52L74 20M46 56L82 50M62 42L98 32" fill="none" strokeWidth="1.6" />
      </>
    ),
    gull: (
      <>
        <path d="M46 72V84M58 72V84M40 85H50M54 85H66" stroke="#d98a1f" strokeWidth="3.4" />
        <path d="M22 28Q28 12 44 18Q52 24 54 36Q82 38 112 62Q84 76 54 74Q32 68 30 44Z" fill="#fff" />
        <path d="M54 44Q84 42 114 62Q84 68 58 60Z" fill="#a7b4ba" />
        <path d="M24 26L8 30L24 34Z" fill="#f2b632" />
        <circle cx="34" cy="25" r="2.4" fill="#062a38" />
      </>
    ),
    drift: (
      <>
        <path
          d="M6 58Q30 42 60 50L78 24L86 28L76 50Q104 46 114 56Q112 70 92 66Q50 76 14 72Q4 68 6 58Z"
          fill="#b9a384"
        />
        <path d="M18 60Q50 52 98 58M26 66Q56 62 84 62" fill="none" strokeWidth="1.5" />
      </>
    ),
  };
  return (
    <svg
      viewBox="0 0 120 90"
      aria-hidden="true"
      style={{ width: '78%', display: 'block', margin: '0 auto' }}
      stroke="#062a38"
      strokeWidth="2.4"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      {art[kind]}
    </svg>
  );
}
const GLASS = <path d="M26 14V80Q26 86 32 86H78Q84 86 84 80V14" fill="none" strokeWidth="3" />;
/** What each kitchen experiment looks like when it is set up. */
export function LabArt({ kind }: { kind: string }) {
  const art: Record<string, ReactNode> = {
    diver: (
      <>
        <path d="M48 4H72V16Q92 24 92 40V92Q92 98 86 98H34Q28 98 28 92V40Q28 24 48 16Z" fill="#cdeaf3" />
        <rect x="46" y="2" width="28" height="10" fill="#c23b22" />
        <path d="M50 58H72V80H50Z" fill="#ef8a4a" />
        <path d="M53 62H69" stroke="#fff" />
        <path d="M61 52V42M56 46L61 41L66 46M61 86V95" strokeWidth="2.4" />
        <path
          d="M4 58H22M16 52L23 58L16 64M116 58H98M104 52L97 58L104 64"
          stroke="#b63d20"
          strokeWidth="3.4"
        />
      </>
    ),
    salt: (
      <>
        {[0, 62].map((x) => (
          <g key={x} transform={`translate(${x} 0)`}>
            <path d="M8 34H50V92H8Z" fill={x ? '#a9dbe8' : '#d8eff5'} stroke="none" />
            <path d="M8 16V92H50V16" />
            <path d={`M26 ${x ? 14 : 28}V${x ? 62 : 76}H32V${x ? 14 : 28}Z`} fill="#f2b632" />
            <circle cx="29" cy={x ? 65 : 79} r="6" fill="#c23b22" />
          </g>
        ))}
        {[
          [78, 84],
          [88, 72],
          [100, 86],
          [104, 60],
          [76, 50],
        ].map(([x, y]) => (
          <rect key={x} x={x} y={y} width="3.4" height="3.4" fill="#fff" strokeWidth="1" />
        ))}
      </>
    ),
    shell: (
      <>
        <path d="M22 36H98L92 94H28Z" fill="#eef3d2" stroke="none" />
        <path d="M18 14L28 94H92L102 14" />
        <path
          d="M60 52Q84 56 84 74Q76 86 60 86T36 74Q36 56 60 52ZM60 53L46 84M60 53V86M60 53L74 84"
          fill="#f1d9c0"
        />
        {[
          [44, 46],
          [58, 40],
          [72, 47],
          [80, 38],
          [50, 32],
          [66, 30],
        ].map(([x, y]) => (
          <circle key={x} cx={x} cy={y} r="3" fill="#fff" strokeWidth="1.4" />
        ))}
      </>
    ),
    cabbage: (
      <>
        {[0, 60].map((x) => (
          <g key={x} transform={`translate(${x} 0)`}>
            <path d="M8 60H52V92H8Z" fill={x ? '#7b5bb0' : '#c969b4'} stroke="none" />
            <path d="M6 18L8 92H52L54 18" />
            <path d="M2 16H58" strokeWidth="4" />
          </g>
        ))}
        <path d="M20 58H40L37 82H23Z" fill="#fff" />
        <path d="M24 56q2 -6 6 -2q4 -6 7 2" fill="#fff" />
        <path d="M24 44q3 -4 0 -8M34 42q3 -4 0 -8" stroke="#66757c" />
      </>
    ),
    cold: (
      <>
        <path d="M18 24H102V92H18Z" fill="#dff2f7" stroke="none" />
        <path
          d="M48 34Q44 56 50 78Q30 82 20 92H100Q88 82 68 80Q74 58 70 34Z"
          fill="#5b8fd6"
          opacity=".7"
          stroke="none"
        />
        <path d="M18 8V92H102V8" />
        <path d="M46 16H72V36H46Z" fill="#2f63b8" />
        <path d="M84 40V66M79 60L84 67L89 60" stroke="#b63d20" strokeWidth="3" />
      </>
    ),
    still: (
      <>
        <circle cx="102" cy="12" r="9" fill="#f2b632" />
        <path d="M14 74Q60 90 106 74L100 90Q60 102 20 90Z" fill="#8ccbe0" stroke="none" />
        <path d="M6 40Q10 98 60 98T114 40" />
        <path d="M48 66H72L69 92H51Z" fill="#fff" />
        <path d="M6 40Q58 40 60 54Q62 40 114 40" stroke="#4aa3bd" strokeWidth="3" />
        <circle cx="60" cy="48" r="6" fill="#8a7c58" />
        <path d="M60 58V63M60 70V74" stroke="#2f86ab" strokeWidth="4" />
        <path d="M30 70V56M26 60L30 55L34 60M90 70V56M86 60L90 55L94 60" stroke="#66757c" />
      </>
    ),
    blubber: (
      <>
        <path d="M6 50H114L104 96H16Z" fill="#bfe4ee" />
        <path d="M14 58L30 54L34 68L18 72ZM88 60L102 56L104 70L92 74Z" fill="#fff" />
        <path d="M38 8V52Q32 74 44 82Q58 86 62 74V8Z" fill="#f6e08a" />
        <path d="M44 6V54Q40 70 47 74Q54 76 56 68V6Z" fill="#e2b48c" />
        <path d="M74 6V56Q70 72 78 78Q86 78 86 68V6Z" fill="#e2b48c" />
      </>
    ),
  };
  return (
    <svg
      viewBox="0 0 120 104"
      aria-hidden="true"
      style={{ width: '100%', display: 'block' }}
      fill="none"
      stroke="#062a38"
      strokeWidth="2.4"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      {art[kind] ?? GLASS}
    </svg>
  );
}
