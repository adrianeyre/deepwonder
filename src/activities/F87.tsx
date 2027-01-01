import { useState } from 'react';
import { Button, Icon, ReadButton, Rounds, Say, Source, type ActivityProps, type Text } from './kit';
import type { Round } from './kit';
import './b.css';

interface Legend extends Round {
  legend: Text;
  verdict: 'myth' | 'fact' | 'part';
  real: Text;
  place: Text;
}
type Data = Record<'myth' | 'fact' | 'part' | 'legend' | 'behind' | 'intro' | 'respect' | 'all', Text> & {
  list: Legend[];
};

/** A picture in the style of an old sea chart. After the answer, it shows the real thing. */
function Chart({ id, solved }: { id: string; solved: boolean }) {
  const ink = {
    fill: 'none',
    stroke: '#4a3418',
    strokeWidth: 3,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
  };
  const pic = {
    kraken: 'giant-squid',
    mermaid: 'west-indian-manatee',
    unicorn: 'narwhal',
    hafgufa: 'humpback-whale',
  }[id];
  const wave = (y: number) => (
    <path {...ink} strokeWidth={2} opacity={0.6} d={`M14 ${y} ${'q12 -10 24 0 t24 0 '.repeat(8)}`} />
  );
  const ship = (x: number, y: number) => (
    <g transform={`translate(${x} ${y})`}>
      <path d="M0 0 h64 l-10 18 h-44z" fill="#8a5a2c" stroke="#4a3418" strokeWidth="2" />
      <path
        d="M32 0 V-46 M32 -44 Q58 -30 32 -10z M28 -40 Q6 -26 28 -8z"
        fill="#f7ecd0"
        stroke="#4a3418"
        strokeWidth="2"
      />
    </g>
  );
  return (
    <svg className="b-pic" viewBox="0 0 420 210" aria-hidden="true" style={{ maxWidth: 520 }}>
      <defs>
        <radialGradient id="old" cx="0.5" cy="0.45" r="0.75">
          <stop offset="0" stopColor="#f6e7c1" />
          <stop offset="1" stopColor="#d6b57a" />
        </radialGradient>
      </defs>
      <rect width="420" height="210" fill="url(#old)" />
      <rect x="6" y="6" width="408" height="198" {...ink} strokeWidth={2} strokeDasharray="10 5" />
      {solved && pic ? (
        <image
          href={`${import.meta.env.BASE_URL}thumbs/${pic}.webp`}
          x="90"
          y="14"
          width="240"
          height="180"
        />
      ) : id === 'kraken' ? (
        <>
          {ship(178, 86)}
          {[
            [60, -1],
            [120, -1],
            [290, 1],
            [350, 1],
          ].map(([x, s]) => (
            <path
              key={x}
              {...ink}
              strokeWidth={11}
              stroke="#a14d2b"
              d={`M${x} 190 q${-22 * s} -60 ${10 * s} -100 q${26 * s} -40 ${40 * s} -4 q${2 * s} 20 ${-16 * s} 14`}
            />
          ))}
          {wave(150)}
          {wave(176)}
        </>
      ) : id === 'mermaid' ? (
        <>
          <circle cx="200" cy="58" r="20" fill="#d99c6c" stroke="#4a3418" strokeWidth="2" />
          <path d="M184 86 q-34 10 -44 44 M214 86 q30 -6 40 -38" {...ink} stroke="#d99c6c" strokeWidth={9} />
          <path d="M193 58 h.1 M207 58 h.1" {...ink} strokeWidth={5} />
          <path d="M194 67 q6 5 12 0" {...ink} strokeWidth={2} />
          <path
            d="M182 54 q-14 50 -4 74 q10 -34 12 -60z M218 54 q14 50 4 74 q-10 -34 -12 -60z"
            fill="#6b3f1d"
          />
          <path
            d="M186 80 h28 l8 44 q-20 56 40 58 l24 -20 l-4 36 l-34 -6 q-74 4 -66 -68z"
            fill="#5f9c86"
            stroke="#4a3418"
            strokeWidth="2"
          />
          {wave(140)}
        </>
      ) : id === 'serpent' ? (
        solved ? (
          <>
            <path
              d="M30 120 Q110 86 200 116 T392 104 Q300 146 200 136 T30 120z"
              fill="#c9d6dc"
              stroke="#4a3418"
              strokeWidth="2"
            />
            <path
              {...ink}
              stroke="#c2402a"
              strokeWidth={7}
              strokeDasharray="3 5"
              strokeLinecap="butt"
              d="M44 108 Q110 78 200 106 T388 97"
            />
            <path
              {...ink}
              stroke="#c2402a"
              d="M46 112 q-10 -40 16 -56 M54 110 q-2 -30 24 -44 M70 132 q30 30 60 26"
            />
            <circle cx="50" cy="118" r="4" fill="#111" />
          </>
        ) : (
          <>
            <path
              {...ink}
              strokeWidth={17}
              stroke="#4f7f5b"
              d="M60 150 q10 -90 46 -84 q34 4 38 84 M190 150 q14 -66 40 -66 q26 0 34 66 M300 150 q10 -44 30 -44 q20 0 26 44"
            />
            <path
              d="M36 150 q-8 -60 14 -82 q-26 4 -34 -6 q14 -22 44 -24 q26 2 22 26 q-22 20 -18 86z"
              fill="#4f7f5b"
            />
            <path d="M16 62 l-12 6 l6 -2 l-3 7" {...ink} stroke="#c2402a" />
            <path d="M52 40 l4 -14 l8 12 l8 -8 l2 14z" fill="#3a6146" />
            <circle cx="44" cy="52" r="5" fill="#fff" />
            <circle cx="42" cy="52" r="2.5" fill="#111" />
            {wave(150)}
            {wave(178)}
          </>
        )
      ) : id === 'unicorn' ? (
        <>
          <path
            d="M150 186 q-8 -70 46 -92 l34 -26 q34 4 40 34 l26 22 q-4 22 -30 16 l-30 -4 q-14 26 6 50z"
            fill="#fbf6ea"
            stroke="#4a3418"
            strokeWidth="2.5"
          />
          <path d="M238 70 L282 8 L256 78z" fill="#f2d48a" stroke="#4a3418" strokeWidth="2" />
          <path {...ink} strokeWidth={2} d="M246 62 l12 10 M254 48 l10 9 M264 34 l7 7" />
          <circle cx="250" cy="98" r="4" fill="#311" />
          <path d="M196 94 q-40 20 -52 70 M210 84 q-46 10 -72 54" {...ink} strokeWidth={8} stroke="#b98d5a" />
        </>
      ) : id === 'hafgufa' ? (
        <>
          <path
            d="M90 170 L150 40 Q200 120 210 170z M330 170 L270 40 Q220 120 210 170z"
            fill="#46606b"
            stroke="#4a3418"
            strokeWidth="3"
          />
          <path
            {...ink}
            strokeWidth={2}
            d="M120 150 l24 -80 M140 156 l20 -70 M300 150 l-24 -80 M280 156 l-20 -70"
          />
          {[
            [196, 120],
            [216, 96],
            [230, 128],
            [206, 146],
          ].map(([x, y]) => (
            <path
              key={x}
              d={`M${x} ${y} q10 -8 20 0 l8 -5 v10 l-8 -5 q-10 8 -20 0z`}
              fill="#d8a24a"
              stroke="#4a3418"
            />
          ))}
          {wave(172)}
        </>
      ) : id === 'goose' ? (
        <>
          <path d="M40 170 q60 -14 150 -4 l-6 18 h-140z" fill="#8a5a2c" stroke="#4a3418" strokeWidth="2" />
          {[70, 104, 138].map((x) => (
            <path
              key={x}
              d={`M${x} 166 v-28 q-14 -12 -4 -36 l12 -10 l10 14 q4 22 -8 32 v28z`}
              fill="#e8e0cb"
              stroke="#4a3418"
              strokeWidth="2"
            />
          ))}
          <path
            d="M250 140 q10 -40 70 -36 q44 4 64 -14 q-4 60 -60 66 q-60 6 -74 -16z"
            fill="#8d979b"
            stroke="#4a3418"
            strokeWidth="2"
          />
          <path d="M254 140 q-20 -30 -10 -66 q4 -20 24 -18 q12 4 8 18 q-10 28 14 38z" fill="#20272a" />
          <circle cx="262" cy="66" r="12" fill="#f7f1e2" />
          <path d="M272 64 l20 4 l-20 5z" fill="#20272a" />
          <circle cx="264" cy="64" r="2.4" />
          {solved && (
            <ellipse cx="316" cy="172" rx="17" ry="13" fill="#fbf6ea" stroke="#4a3418" strokeWidth="2" />
          )}
        </>
      ) : id === 'milky' ? (
        <>
          <rect x="8" y="8" width="404" height="194" fill="#0b1c30" />
          <rect x="8" y="112" width="404" height="90" fill="#a8e4ee" />
          <rect x="8" y="112" width="404" height="16" fill="#e8fcff" />
          {[
            [60, 40],
            [120, 70],
            [200, 30],
            [290, 56],
            [360, 34],
          ].map(([x, y]) => (
            <circle key={x} cx={x} cy={y} r="2" fill="#fff" />
          ))}
          <g>{ship(180, 104)}</g>
          {solved &&
            [
              [40, 160],
              [90, 180],
              [330, 150],
              [370, 184],
              [290, 178],
              [130, 150],
            ].map(([x, y]) => <rect key={x} x={x} y={y} width="22" height="9" rx="4.5" fill="#2a8aa0" />)}
        </>
      ) : (
        <>
          <rect x="8" y="8" width="404" height="194" fill="#0f4f6b" />
          <rect x="8" y="8" width="404" height="56" fill="#bfe4f3" />
          {[0, 1, 2, 3].map((i) => (
            <path
              key={i}
              {...ink}
              stroke="#ffd873"
              strokeWidth={4}
              d={`M${120 - i * 18} ${150 - i * 14} q${-14 - i * 4} ${16 + i * 12} 0 ${32 + i * 26}`}
            />
          ))}
          {solved && (
            <path
              d="M200 70 l20 -44 l46 -8 l40 30 l54 22 l-14 60 l-60 44 l-62 -28z M262 20 l-8 60 l20 30 l-14 56"
              fill="#f2fbff"
              stroke="#4d7f94"
              strokeWidth="3"
            />
          )}
          {!solved && (
            <text x="262" y="138" fontSize="96" textAnchor="middle" fill="#ffd873" fontWeight="800">
              ?
            </text>
          )}
        </>
      )}
    </svg>
  );
}
export default function F87({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [all, setAll] = useState(false);
  const badge = (l: Legend) => (
    <>
      <p>
        <span className="label">
          <Icon name="book" size={16} /> <Say text={d.legend} />: <Say text={d[l.verdict]} />
        </span>
      </p>
      <p>
        <span className="label" style={{ background: 'var(--good)' }}>
          <Icon name="tick" size={16} /> <Say text={d.fact} />
        </span>{' '}
        <Say text={l.real} />
      </p>
    </>
  );
  return (
    <>
      <p>
        <Say text={d.intro} /> <ReadButton small text={d.intro} />
      </p>
      <p className="note">
        <Say text={d.respect} /> <ReadButton small text={d.respect} />
      </p>
      <Rounds
        list={d.list}
        finish={() => {
          setAll(true);
          finish();
        }}
        picture={(l, solved) => (
          <>
            <Chart id={l.id} solved={solved} />
            <p>
              <b>
                <Say text={l.place} />
              </b>
            </p>
            <p>
              <Say text={l.legend} /> <ReadButton small text={l.legend} />
            </p>
            {solved && badge(l)}
          </>
        )}
      />
      {!all && (
        <Button onClick={() => setAll(true)}>
          <Say text={d.all} />
        </Button>
      )}
      {all && (
        <>
          <h3>
            <Say text={d.all} />
          </h3>
          {d.list.map((l) => (
            <div key={l.id} className="entry">
              <p>
                <Say text={l.legend} />
              </p>
              {badge(l)}
              <p>
                <Say text={l.why} />
              </p>
              <Source id={l.source!} />
            </div>
          ))}
        </>
      )}
    </>
  );
}
