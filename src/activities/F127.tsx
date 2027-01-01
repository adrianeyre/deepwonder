import type { ReactNode } from 'react';
import { useState } from 'react';
import { Fact, Sort, type ActivityProps, type Note, type SortItem, type Text } from './kit';
import { Found, Lead } from './a-shared';

interface Data {
  lead: Text;
  items: SortItem[];
  bins: { id: string; name: Text }[];
  end: Text;
  facts: Note[];
  note: Note;
}
const ink = { stroke: '#0c2b38', strokeWidth: 2, strokeLinejoin: 'round', strokeLinecap: 'round' } as const;
/** A row of the same shape, `n` times, `gap` apart. */
const row = (n: number, f: (i: number) => ReactNode) => Array.from({ length: n }, (_, i) => f(i));

/** Close-up drawings of the mouths, facing left. Each is named beside the picture. */
const MOUTHS: Record<string, ReactNode> = {
  // An arched upper jaw with long plates, and a deep lower lip.
  baleen: (
    <g {...ink}>
      <path d="M6 52C24 14 84 6 150 12V36C100 32 44 34 6 52Z" fill="#54788d" />
      {row(19, (i) => {
        const x = 22 + i * 6.6;
        const top = 45 - Math.sin((i + 2) / 9) * 11;
        const long = 20 + Math.sin((i / 18) * Math.PI) * 26;
        return (
          <g key={i} strokeWidth={0.8}>
            <path d={`M${x} ${top}h5.4l-1 ${long}h-3.4z`} fill="#3d3a33" />
            <path
              d={`M${x + 0.6} ${top + long}l-1.4 7M${x + 2.4} ${top + long}v8M${x + 4.2} ${top + long}l1.4 7`}
              stroke="#8d8064"
              fill="none"
            />
          </g>
        );
      })}
      <path d="M6 52C10 92 70 98 150 92V84C100 88 34 84 6 52Z" fill="#7f9fb0" />
    </g>
  ),
  snout: (
    <g {...ink}>
      <path
        d="M10 50C10 44 14 43 18 45L74 42C82 24 104 16 122 24C140 32 146 52 140 72C136 86 126 94 116 98H92C94 84 88 70 76 58L18 59C13 61 10 57 10 50Z"
        fill="#e2a94a"
      />
      <ellipse cx="12" cy="52" rx="3" ry="6" fill="#5a2f10" />
      <circle cx="100" cy="42" r="9" fill="#fff6dc" />
      <circle cx="98" cy="42" r="4.5" fill="#0c2b38" stroke="none" />
      <path d="M104 24l4-12 7 8 8-9 3 14M78 58c12 4 20 14 22 28M122 50c6 6 8 16 6 26" fill="none" />
    </g>
  ),
  razors: (
    <g {...ink}>
      <path d="M4 40L96 8C126 4 144 10 150 14V46H92Z" fill="#3f6f98" />
      <path d="M8 60L92 50H150V86C120 94 60 92 8 60Z" fill="#b9cbd6" />
      <path d="M12 42L92 46V52L14 58Z" fill="#6d1f24" stroke="none" />
      {row(12, (i) => (
        <path key={i} d={`M${16 + i * 6.3} ${42 + i * 0.35}l5.6 .3-2.4 7z`} fill="#fff" strokeWidth={0.9} />
      ))}
      {row(12, (i) => (
        <path key={i} d={`M${18 + i * 6.2} ${58 - i * 0.5}l5.6-.4-3.4-7z`} fill="#fff" strokeWidth={0.9} />
      ))}
      <circle cx="116" cy="28" r="7" fill="#f3e7a8" />
      <circle cx="116" cy="28" r="3.6" fill="#0c2b38" stroke="none" />
    </g>
  ),
  bill: (
    <g {...ink}>
      <path d="M88 10C120 0 150 18 150 50S124 100 92 90Z" fill="#fff" />
      <path d="M88 10C108 -2 150 2 150 24C130 12 108 14 92 24Z" fill="#22282c" />
      <path d="M12 54C22 24 54 8 88 12L92 49Z" fill="#e8622a" />
      <path d="M12 54L92 49 92 88C58 86 30 74 12 54Z" fill="#d9531f" />
      <path d="M62 17C70 26 74 38 74 50L74 84L92 88V12Z" fill="#4c6a7d" />
      <path
        d="M62 17C70 26 74 38 74 50C74 66 72 76 66 82M46 25C52 34 54 44 54 51C54 60 52 68 47 74"
        fill="none"
        stroke="#ffd9a3"
        strokeWidth={3}
      />
      <path d="M12 54L92 49" />
      <path d="M112 38l12-8 8 12-12 8z" fill="#e8622a" />
      <circle cx="121" cy="40" r="4" fill="#0c2b38" stroke="none" />
    </g>
  ),
  crusher: (
    <g {...ink}>
      <path d="M14 46C20 20 60 4 104 8C132 10 148 26 150 40V92H70C60 82 50 74 34 72Z" fill="#b9834a" />
      <path
        d="M14 46C18 34 28 26 42 24C44 36 44 44 42 52C32 50 24 54 16 62C11 58 11 52 14 46Z"
        fill="#6b4a2a"
      />
      <path d="M22 66C26 58 34 56 42 58L84 56C80 70 66 78 48 78C36 78 26 74 22 66Z" fill="#6b4a2a" />
      <path d="M42 52L92 48M42 58L84 56" fill="none" />
      <circle cx="78" cy="32" r="8" fill="#f2dfae" />
      <circle cx="77" cy="32" r="4.4" fill="#0c2b38" stroke="none" />
      <path
        d="M96 20l16 6 2 16-14 6-10-12zM112 26l18-4 10 14-26 6zM100 48l14-6 6 18-14 6z"
        fill="#cf9c63"
        strokeWidth={1.4}
      />
    </g>
  ),
  pegs: (
    <g {...ink}>
      <path d="M22 44C30 16 70 2 150 8V90C90 100 44 92 26 66Z" fill="#c4433a" />
      <path d="M96 6L150 8V90L108 93C94 70 92 34 96 6Z" fill="#23292d" />
      <path d="M26 66C44 84 74 92 96 86C80 80 60 72 48 60Z" fill="#fff" />
      <path d="M20 48L62 50L50 60L24 62Z" fill="#5c171a" />
      <path d="M20 46l9 1-5 12zM30 47l8 .4-4 11zM39 47.6l6 .3-3 8z" fill="#fffbe8" />
      <path d="M22 65l8-1-6-10zM31 64l7-1-5-9z" fill="#fffbe8" />
      <circle cx="78" cy="30" r="8" fill="#f1c84d" />
      <circle cx="78" cy="30" r="4" fill="#0c2b38" stroke="none" />
    </g>
  ),
  beak: (
    <g {...ink}>
      <path d="M26 44C40 12 84 2 150 8V92C96 100 48 90 28 62Z" fill="#2f9c97" />
      <path d="M14 48C16 32 28 24 42 24C48 34 48 44 44 52Z" fill="#d8efe2" />
      <path d="M16 58L44 55C48 64 46 74 38 80C26 78 17 70 16 58Z" fill="#c5e4d4" />
      {row(4, (r) =>
        row(5 - (r > 2 ? 1 : 0), (i) => (
          <g key={`${r}${i}`} fill="none" strokeWidth={0.8}>
            <path d={`M${18 + i * 5.4 + r * 1.4} ${47 - r * 5.6}q2.6-4.6 5.2 0`} />
            <path d={`M${19 + i * 5 + r * 1.2} ${61 + r * 4.6}q2.4 4 4.8 0`} />
          </g>
        )),
      )}
      <path d="M44 52C56 50 62 54 66 60" fill="none" stroke="#e77d6b" strokeWidth={4} />
      <circle cx="88" cy="32" r="8" fill="#f7d76d" />
      <circle cx="88" cy="32" r="4" fill="#0c2b38" stroke="none" />
      <path
        d="M104 50q8 6 0 14M118 44q9 7 0 16M118 66q9 7 0 14M134 52q9 7 0 16"
        fill="none"
        strokeWidth={1.4}
      />
    </g>
  ),
  lips: (
    <g {...ink}>
      <path
        d="M30 26C52 6 110 4 150 14V90H64C50 92 40 88 40 80C24 82 10 74 10 56C10 42 18 30 30 26Z"
        fill="#8d8f86"
      />
      <path d="M12 60C22 70 34 66 40 80C48 74 62 70 74 72" fill="#744c48" />
      <path
        d="M28 27c-4 10-3 24 4 40M42 22c-4 8-5 18-3 28M56 20c-4 6-5 12-4 20"
        fill="none"
        strokeWidth={1.4}
      />
      {row(9, (i) => (
        <path
          key={i}
          d={`M${14 + (i % 5) * 7} ${44 + Math.floor(i / 5) * 9 + (i % 5) * 1.5}l-5 4`}
          strokeWidth={1.3}
        />
      ))}
      <path d="M16 34q5-5 9 0" fill="none" strokeWidth={3} />
      <circle cx="98" cy="34" r="4.4" fill="#0c2b38" />
      <path d="M78 64h30v12H78zM85.500 64v12M93 64v12M100.500 64v12" fill="#fff7de" strokeWidth={1.4} />
    </g>
  ),
  pegsbelow: (
    <g {...ink}>
      <path d="M4 10H150V58H52C34 58 14 60 6 50C2 40 2 22 4 10Z" fill="#6d7780" />
      <path d="M52 58H150" stroke="#e9e2d2" strokeWidth={4} />
      <path d="M40 78C38 72 44 70 52 71L150 66V92C110 94 60 92 40 78Z" fill="#8b959c" />
      {row(10, (i) => (
        <path
          key={i}
          d={`M${54 + i * 9.6} ${71 - i * 0.5}c0-6 2-9 3.600-11c2 2 3 6 3.200 10.800z`}
          fill="#fff7de"
          strokeWidth={1.3}
        />
      ))}
      <path d="M18 18c30 6 60 2 110 8M20 34c26 4 50 0 90 5" fill="none" stroke="#4d565e" strokeWidth={1.4} />
      <circle cx="138" cy="50" r="3.6" fill="#0c2b38" />
    </g>
  ),
  molars: (
    <g {...ink}>
      <path d="M22 40C40 10 90 2 150 8V92C90 100 40 92 24 66Z" fill="#6a6448" />
      <path d="M22 42L82 44L78 62L24 66Z" fill="#5c171a" />
      {row(6, (i) => (
        <path
          key={i}
          d={`M${24 + i * 9} 42h8.400v7q-2 3.600-4.200 1.200q-2.200 2.400-4.200-1.200z`}
          fill="#fff7de"
          strokeWidth={1.3}
        />
      ))}
      {row(6, (i) => (
        <path
          key={i}
          d={`M${25 + i * 8.6} 65h8v-7q-2-3.600-4-1.200q-2-2.400-4 1.200z`}
          fill="#fff7de"
          strokeWidth={1.3}
        />
      ))}
      <circle cx="104" cy="32" r="8" fill="#eadca4" />
      <circle cx="104" cy="32" r="4" fill="#0c2b38" stroke="none" />
    </g>
  ),
};

export default function F127({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [done, setDone] = useState(false);
  return (
    <>
      <Lead text={d.lead} />
      <Sort
        items={d.items}
        bins={d.bins}
        picture={(i) => (
          <svg className="a-mouth" viewBox="0 0 150 100" aria-hidden="true">
            {MOUTHS[i.id]}
          </svg>
        )}
        finish={() => {
          setDone(true);
          finish();
        }}
      />
      {done && <Found text={d.end} notes={d.facts} />}
      <Fact note={d.note} />
    </>
  );
}
