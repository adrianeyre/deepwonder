import type { ReactNode } from 'react';
import { say } from '../content';
import { Facts, ReadButton, Rounds, Say, type ActivityProps, type Note, type Round, type Text } from './kit';
import './b.css';

interface Data {
  how: Text;
  size: Text;
  sizes: Record<string, string>;
  ruler: Text;
  looks: Record<string, Text>;
  list: Round[];
  beach: Text;
  steps: Note[];
}
/** Drawn to one scale: 20 units is one centimetre, except for the two that are not cases. */
const CM = 20;
/** A skate case: a box `w` by `h`, with horns at the top and the bottom that can curve in. */
function Skate({
  w,
  h,
  top,
  bottom,
  curl = 0,
  pinch = 0,
  tone = '#5a4326',
  furry,
  side,
}: {
  w: number;
  h: number;
  top: number;
  bottom: number;
  curl?: number;
  pinch?: number;
  tone?: string;
  furry?: boolean;
  side?: boolean;
}) {
  const x = w / 2;
  const y = h / 2;
  const horn = (s: number, up: boolean, len: number) => {
    const v = up ? -1 : 1;
    const bx = s * (x - (up ? pinch : 0));
    const tipX = bx + s * (w * 0.1) - s * curl * (up ? 1 : 0);
    return `M${bx} ${v * y * 0.82} C${bx + s * w * 0.14} ${v * (y + len * 0.4)} ${bx + s * w * 0.12} ${v * (y + len * 0.8)} ${tipX} ${v * (y + len)} C${bx + s * w * 0.02 - s * curl * 0.3} ${v * (y + len * 0.7)} ${bx - s * w * 0.06} ${v * (y + len * 0.35)} ${bx - s * w * 0.16} ${v * y * 0.96}z`;
  };
  return (
    <g fill={tone} stroke="#241a0d" strokeWidth="1.6" strokeLinejoin="round">
      <path
        d={[horn(-1, true, top), horn(1, true, top), horn(-1, false, bottom), horn(1, false, bottom)].join(
          ' ',
        )}
      />
      <path
        d={`M${-x + pinch} ${-y} Q0 ${-y + h * 0.05} ${x - pinch} ${-y} Q${x * 1.08} 0 ${x} ${y} Q0 ${y - h * 0.05} ${-x} ${y} Q${-x * 1.08} 0 ${-x + pinch} ${-y}z`}
      />
      <path
        d={`M${-x * 0.7 + pinch * 0.6} ${-y * 0.78} Q0 ${-y * 0.66} ${x * 0.7 - pinch * 0.6} ${-y * 0.78} Q${x * 0.86} 0 ${x * 0.74} ${y * 0.78} Q0 ${y * 0.68} ${-x * 0.74} ${y * 0.78} Q${-x * 0.86} 0 ${-x * 0.7 + pinch * 0.6} ${-y * 0.78}z`}
        fill="#fff"
        fillOpacity="0.14"
        stroke="none"
      />
      <g stroke="#fff" strokeOpacity="0.16" fill="none">
        {[-0.5, -0.25, 0, 0.25, 0.5].map((k) => (
          <path key={k} d={`M${w * k * 0.8} ${-y * 0.7} Q${w * k} 0 ${w * k * 0.8} ${y * 0.7}`} />
        ))}
      </g>
      {side && (
        <g stroke="#8a6b3c" fill="none">
          {Array.from({ length: 12 }, (_, i) =>
            [-1, 1].map((s) => (
              <path
                key={`${i}${s}`}
                d={`M${s * x} ${-y * 0.7 + (i * h * 0.7) / 11} q${s * 8} 3 ${s * 12} 9`}
              />
            )),
          )}
        </g>
      )}
      {furry && (
        <g stroke="#94794c" strokeWidth="1.4" fill="none">
          {Array.from({ length: 70 }, (_, i) => (
            <path
              key={i}
              d={`M${-x * 0.95 + ((i * 61) % 100) * w * 0.0095} ${-y + ((i * 37) % 100) * h * 0.0098} q${4 + (i % 5) * 2} 7 ${(i % 3) * 5 - 4} ${13 + (i % 4) * 4}`}
            />
          ))}
        </g>
      )}
    </g>
  );
}
function Shark({ w, h, thick, tone }: { w: number; h: number; thick: number; tone: string }) {
  const x = w / 2;
  const y = h / 2;
  const curl = (s: number, v: number) => {
    let p = `M${s * x * 0.86} ${v * y * 0.96}`;
    for (let i = 0; i < 6; i++)
      p += ` c${s * 13} ${v * 2} ${s * 13} ${v * 15} ${s * 2} ${v * 13} c${-s * 9} ${-v * 2} ${-s * 5} ${-v * 12} ${s * 5} ${-v * 5}`;
    return (
      <path key={`${s}${v}`} d={p} fill="none" stroke={tone} strokeWidth={thick} strokeLinecap="round" />
    );
  };
  return (
    <>
      {[-1, 1].flatMap((s) => [curl(s, -1), curl(s, 1)])}
      <path
        d={`M${-x * 0.86} ${-y} Q0 ${-y * 0.9} ${x * 0.86} ${-y} Q${x * 0.72} ${-y * 0.4} ${x} 0 Q${x * 1.04} ${y * 0.6} ${x * 0.86} ${y} Q0 ${y * 0.92} ${-x * 0.86} ${y} Q${-x * 1.04} ${y * 0.6} ${-x} 0 Q${-x * 0.72} ${-y * 0.4} ${-x * 0.86} ${-y}z`}
        fill={tone}
        fillOpacity="0.88"
        stroke="#3a2a12"
        strokeWidth={thick * 0.8}
      />
      <ellipse cy={y * 0.25} rx={x * 0.42} ry={y * 0.36} fill="#f4c552" opacity="0.55" />
      <path
        d={`M${-x * 0.2} ${y * 0.05} q${x * 0.5} ${-y * 0.3} ${x * 0.3} ${y * 0.3} q${-x * 0.3} ${y * 0.22} ${-x * 0.36} ${-y * 0.02}`}
        fill="none"
        stroke="#6b4a1c"
        strokeWidth="3"
        opacity="0.6"
      />
    </>
  );
}
const ART: Record<string, ReactNode> = {
  catshark: <Shark w={2.4 * CM} h={6 * CM} thick={2} tone="#b98a3e" />,
  nursehound: <Shark w={3.6 * CM} h={9 * CM} thick={4.4} tone="#94672a" />,
  thornback: <Skate w={5 * CM} h={6.5 * CM} top={46} bottom={50} tone="#4d3a22" />,
  blonde: <Skate w={7 * CM} h={11 * CM} top={48} bottom={52} pinch={16} tone="#5d4526" />,
  cuckoo: <Skate w={3.8 * CM} h={5.4 * CM} top={104} bottom={30} curl={44} tone="#7a5a2d" />,
  undulate: <Skate w={4.8 * CM} h={7.5 * CM} top={42} bottom={42} tone="#654a28" side />,
  flapper: <Skate w={10.5 * CM} h={16 * CM} top={30} bottom={30} tone="#33281a" furry />,
  whelk: (
    <g fill="#f3e6bd" stroke="#a98d4e" strokeWidth="2">
      {Array.from({ length: 74 }, (_, i) => {
        const a = i * 2.39996;
        const r = Math.sqrt(73 - i) * 10.4;
        return (
          <g key={i} transform={`translate(${Math.cos(a) * r} ${Math.sin(a) * r * 0.78})`}>
            <circle r={13 + (i % 3)} />
            <path d="M-6 -4 q4 -6 9 -4" fill="none" stroke="#fff" strokeWidth="3" />
          </g>
        );
      })}
    </g>
  ),
  moonsnail: (
    <>
      <path
        d="M-96 34 C-120 -64 104 -84 104 22 C100 70 40 84 14 80 L8 52 C40 50 62 34 58 12 C50 -30 -52 -28 -56 20 C-54 40 -44 48 -34 52 L-46 80 C-70 74 -90 60 -96 34z"
        fill="#cdb27c"
        stroke="#8a6c38"
        strokeWidth="2.5"
      />
      <path d="M-56 20 C-52 -28 50 -30 58 12 C44 -10 -40 -10 -56 20z" fill="#9d7f49" />
      {Array.from({ length: 90 }, (_, i) => {
        const a = 2.1 + (i / 90) * 5.1;
        const r = 0.72 + ((i * 7) % 10) / 45;
        return (
          <circle
            key={i}
            cx={4 + Math.cos(a) * 94 * r}
            cy={6 + Math.sin(a) * 68 * r}
            r="1.6"
            fill="#86683a"
            opacity="0.7"
          />
        );
      })}
    </>
  ),
};
export default function F152({ data, finish }: ActivityProps) {
  const d = data as Data;
  const steps = (
    <>
      <h3>
        <Say text={d.beach} />
      </h3>
      <Facts notes={d.steps} />
    </>
  );
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Rounds
        list={d.list}
        finish={finish}
        picture={(r) => {
          const cm = !!d.sizes[r.id];
          return (
            <>
              <svg
                className="b-pic"
                viewBox="0 0 520 440"
                role="img"
                aria-label={say(d.looks[r.id])}
                style={{ maxWidth: 560 }}
              >
                <rect width="520" height="440" fill="#f6eed8" />
                {Array.from({ length: 90 }, (_, i) => (
                  <circle
                    key={i}
                    cx={(i * 137.5) % 520}
                    cy={(i * 89.3) % 440}
                    r={1 + (i % 3) * 0.6}
                    fill="#dcc795"
                  />
                ))}
                <ellipse cx="262" cy="214" rx="150" ry="180" fill="#000" opacity="0.05" />
                <g transform="translate(260 200)">{ART[r.id]}</g>
                {cm && (
                  <g transform="translate(160 396)">
                    <rect
                      x="-8"
                      y="-4"
                      width="216"
                      height="36"
                      rx="4"
                      fill="#ffd873"
                      stroke="#0c2b38"
                      strokeWidth="1.5"
                    />
                    {Array.from({ length: 11 }, (_, i) => (
                      <g key={i}>
                        <line
                          x1={i * CM}
                          x2={i * CM}
                          y1="-4"
                          y2={i % 5 ? 6 : 11}
                          stroke="#0c2b38"
                          strokeWidth="1.6"
                        />
                        {i % 5 === 0 && (
                          <text
                            x={i * CM}
                            y="26"
                            textAnchor="middle"
                            fontSize="14"
                            fontWeight="700"
                            fill="#0c2b38"
                          >
                            {i || '0'}
                          </text>
                        )}
                      </g>
                    ))}
                  </g>
                )}
              </svg>
              <p className="note">
                <Say text={d.looks[r.id]} />{' '}
                {cm && (
                  <>
                    <b>
                      <Say text={d.size} />:
                    </b>{' '}
                    {d.sizes[r.id]}. (<Say text={d.ruler} />)
                  </>
                )}{' '}
                <ReadButton small text={d.looks[r.id]} />
              </p>
            </>
          );
        }}
      />
      {steps}
    </>
  );
}
