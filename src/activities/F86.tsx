import { useState, type ReactNode } from 'react';
import { creature, say, t } from '../content';
import { Choice, Dropdown, Good, ReadButton, Say, Source, thumb, type ActivityProps, type Text } from './kit';
import './b.css';

type P = [number, number];
interface Data {
  pick: Text;
  how: Text;
  bones: Text;
  organs: Text;
  both: Text;
  show: Text;
  parts: Text;
  found: Text;
  label: Text;
  note: Text;
  scans: {
    id: string;
    source: string;
    intro: Text;
    parts: { id: string; name: Text; text: Text; source?: string }[];
  }[];
}

/** A smooth line through a few points, as evenly spaced samples with their directions. */
function along(points: P[], n: number) {
  const fine: P[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [a, b, c, e] = [
      points[i - 1] ?? points[i],
      points[i],
      points[i + 1],
      points[i + 2] ?? points[i + 1],
    ];
    for (let k = 0; k < 40; k++) {
      const u = k / 40;
      const q = (j: 0 | 1) =>
        0.5 *
        (2 * b[j] +
          (c[j] - a[j]) * u +
          (2 * a[j] - 5 * b[j] + 4 * c[j] - e[j]) * u * u +
          (3 * b[j] - a[j] - 3 * c[j] + e[j]) * u ** 3);
      fine.push([q(0), q(1)]);
    }
  }
  fine.push(points.at(-1)!);
  const sum = [0];
  for (let i = 1; i < fine.length; i++)
    sum.push(sum[i - 1] + Math.hypot(fine[i][0] - fine[i - 1][0], fine[i][1] - fine[i - 1][1]));
  return Array.from({ length: n }, (_, i) => {
    const want = (sum.at(-1)! * i) / (n - 1);
    let j = sum.findIndex((s) => s >= want);
    if (j < 1) j = 1;
    const u = (want - sum[j - 1]) / (sum[j] - sum[j - 1] || 1);
    const [x1, y1] = fine[j - 1];
    const [x2, y2] = fine[j];
    return { x: x1 + (x2 - x1) * u, y: y1 + (y2 - y1) * u, a: Math.atan2(y2 - y1, x2 - x1) };
  });
}
const r1 = (n: number) => n.toFixed(1);
/** Bones along a line, largest at `big` along its length, with a spike on top of each. */
function Vertebrae({
  line,
  n,
  size,
  spike = 1.4,
  big = 0.45,
}: {
  line: P[];
  n: number;
  size: number;
  spike?: number;
  big?: number;
}) {
  return (
    <>
      {along(line, n).map((p, i) => {
        const u = i / (n - 1);
        const s = size * (1 - Math.abs(u - big) ** 1.4 * 1.15) + 1;
        return (
          <g key={i} transform={`translate(${r1(p.x)} ${r1(p.y)}) rotate(${r1((p.a * 180) / Math.PI)})`}>
            {spike > 0 && u < 0.86 && (
              <path
                d={`M${-s * 0.35} ${-s * 0.4} L${s * 0.1} ${-s * (0.5 + spike)} L${s * 0.45} ${-s * 0.4}z`}
              />
            )}
            <rect x={-s * 0.5} y={-s * 0.5} width={s} height={s} rx={s * 0.3} />
          </g>
        );
      })}
    </>
  );
}
/** Pairs of ribs that hang from part of the backbone. */
function Ribs({
  line,
  from,
  to,
  n,
  long,
  lean = 0.5,
}: {
  line: P[];
  from: number;
  to: number;
  n: number;
  long: number;
  lean?: number;
}) {
  const all = along(line, 101);
  return (
    <g fill="none" strokeWidth="3" strokeLinecap="round">
      {Array.from({ length: n }, (_, i) => {
        const u = i / (n - 1);
        const p = all[Math.round((from + (to - from) * u) * 100)];
        const l = long * (0.62 + 0.38 * Math.sin(Math.PI * (0.18 + u * 0.72)));
        return (
          <path
            key={i}
            d={`M${r1(p.x)} ${r1(p.y)} q${r1(l * 0.42)} ${r1(l * 0.3)} ${r1(l * lean * 0.55)} ${r1(l * 0.78)} q${r1(-l * 0.06)} ${r1(l * 0.14)} ${r1(-l * 0.2)} ${r1(l * 0.2)}`}
          />
        );
      })}
    </g>
  );
}
/** Upper arm, two forearm bones, a wrist and rows of finger bones, inside a flipper from `a` to `b`. */
function Hand({
  a,
  b,
  wide,
  fingers = 5,
  joints = 5,
}: {
  a: P;
  b: P;
  wide: number;
  fingers?: number;
  joints?: number;
}) {
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const turn = (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI;
  const f = (x: number) => r1(x * len);
  return (
    <g transform={`translate(${a[0]} ${a[1]}) rotate(${r1(turn)})`} strokeLinecap="round" fill="none">
      <path d={`M0 0 L${f(0.15)} 0`} strokeWidth={wide * 0.42} />
      <path
        d={`M${f(0.2)} ${-wide * 0.2} L${f(0.38)} ${-wide * 0.26} M${f(0.2)} ${wide * 0.2} L${f(0.38)} ${wide * 0.24}`}
        strokeWidth={wide * 0.24}
      />
      {[-0.32, 0, 0.32].map((y) => (
        <circle key={y} cx={f(0.45)} cy={y * wide} r={wide * 0.12} fill="currentColor" stroke="none" />
      ))}
      {Array.from({ length: fingers }, (_, i) => {
        const y = fingers === 1 ? 0 : (i / (fingers - 1) - 0.5) * wide;
        const reach = 0.5 + 0.47 * (1 - Math.abs(i - fingers * 0.35) / fingers);
        return Array.from({ length: joints }, (_, j) => {
          const s = 0.5 + ((reach - 0.5) * j) / joints;
          const e = 0.5 + ((reach - 0.5) * (j + 0.72)) / joints;
          return (
            <path
              key={`${i}-${j}`}
              strokeWidth={wide * 0.13}
              d={`M${f(s)} ${r1(y * (1 - (s - 0.5) * 0.9))} L${f(e)} ${r1(y * (1 - (e - 0.5) * 0.9))}`}
            />
          );
        });
      })}
    </g>
  );
}
const Teeth = ({ a, b, n, size, up }: { a: P; b: P; n: number; size: number; up?: boolean }) => (
  <>
    {Array.from({ length: n }, (_, i) => {
      const x = a[0] + ((b[0] - a[0]) * i) / (n - 1);
      const y = a[1] + ((b[1] - a[1]) * i) / (n - 1);
      return (
        <path
          key={i}
          d={`M${r1(x - size * 0.4)} ${r1(y)} l${r1(size * 0.4)} ${up ? -size : size} l${r1(size * 0.4)} ${up ? size : -size}z`}
        />
      );
    })}
  </>
);
const Eye = ({ at, r }: { at: P; r: number }) => (
  <circle cx={at[0]} cy={at[1]} r={r} fill="#06283a" stroke="none" />
);
const Lung = ({ at, w, h, turn = 0 }: { at: P; w: number; h: number; turn?: number }) => (
  <g transform={`translate(${at[0]} ${at[1]}) rotate(${turn})`}>
    <path
      d={`M${-w} ${h * 0.1} C${-w * 0.8} ${-h * 1.1} ${w * 0.5} ${-h * 1.1} ${w} ${-h * 0.05} C${w * 0.5} ${h * 0.75} ${-w * 0.5} ${h * 1.05} ${-w} ${h * 0.1}z`}
    />
    <path
      d={`M${-w * 0.8} 0 L${w * 0.7} ${-h * 0.05} M${-w * 0.35} 0 l${w * 0.25} ${-h * 0.5} M${-w * 0.2} 0 l${w * 0.3} ${h * 0.4} M${w * 0.15} 0 l${w * 0.2} ${-h * 0.4}`}
      fill="none"
      stroke="#06283a"
      strokeWidth="1.6"
      opacity="0.65"
    />
  </g>
);
const Heart = ({ at, s }: { at: P; s: number }) => (
  <g transform={`translate(${at[0]} ${at[1]}) scale(${s})`}>
    <path d="M-9 -4 C-11 -13 2 -14 3 -7 C6 -13 14 -9 11 -1 C9 7 2 11 -1 14 C-5 9 -9 4 -9 -4z" />
    <path d="M1 -9 q1 -8 7 -9 M-4 -10 q-1 -7 -6 -8" fill="none" strokeWidth="3" />
  </g>
);

const cetacean = (
  spine: P[],
  o: {
    n: number;
    size: number;
    ribs: number;
    hand: [P, P, number, number?, number?];
    hip: P;
    lung: [P, number, number, number];
    heart: [P, number];
    skull: ReactNode;
    spike?: number;
  },
) => ({
  skull: o.skull,
  spine: <Vertebrae line={spine} n={o.n} size={o.size} spike={o.spike} />,
  ribs: <Ribs line={spine} from={0.08} to={0.36} n={10} long={o.ribs} />,
  hand: <Hand a={o.hand[0]} b={o.hand[1]} wide={o.hand[2]} fingers={o.hand[3]} joints={o.hand[4]} />,
  hip: (
    <path
      d={`M${o.hip[0]} ${o.hip[1]} l18 -3 M${o.hip[0] + 8} ${o.hip[1] + 5} l5 5`}
      fill="none"
      strokeWidth="5"
      strokeLinecap="round"
    />
  ),
  lungs: <Lung at={o.lung[0]} w={o.lung[1]} h={o.lung[2]} turn={o.lung[3]} />,
  heart: <Heart at={o.heart[0]} s={o.heart[1]} />,
});
const DOLPHIN: P[] = [
  [108, 198],
  [190, 162],
  [290, 158],
  [384, 181],
  [448, 193],
];
const ORCA: P[] = [
  [112, 222],
  [195, 198],
  [290, 205],
  [390, 260],
  [446, 282],
];
const HUMPBACK: P[] = [
  [150, 172],
  [220, 160],
  [300, 157],
  [370, 150],
  [430, 139],
];
const SPERM: P[] = [
  [176, 168],
  [240, 146],
  [308, 155],
  [368, 196],
  [440, 238],
];
const NARWHAL: P[] = [
  [200, 180],
  [280, 160],
  [350, 156],
  [412, 160],
  [452, 168],
];
const SEALION: P[] = [
  [82, 162],
  [130, 160],
  [200, 146],
  [300, 138],
  [394, 138],
];
const PENGUIN: P[] = [
  [60, 184],
  [84, 150],
  [130, 128],
  [220, 106],
  [330, 116],
  [420, 124],
];
const SHARK: P[] = [
  [98, 212],
  [200, 196],
  [340, 194],
  [382, 176],
  [462, 106],
];
const CLOWN: P[] = [
  [112, 168],
  [200, 160],
  [280, 153],
  [346, 149],
];
const HORSE: P[] = [
  [258, 52],
  [262, 84],
  [246, 124],
  [240, 168],
  [236, 220],
  [240, 270],
  [240, 316],
  [224, 342],
  [214, 318],
];
const TURTLE: P[] = [
  [62, 214],
  [92, 182],
  [150, 142],
  [230, 116],
  [310, 104],
  [372, 108],
];

/** Every drawing sits on the game's own side view, which is 480 by 360. */
const DRAW: Record<string, Record<string, ReactNode>> = {
  'bottlenose-dolphin': {
    ...cetacean(DOLPHIN, {
      n: 34,
      size: 9,
      ribs: 64,
      hand: [[156, 224], [200, 264], 20, 5, 5],
      hip: [276, 188],
      lung: [[182, 188], 44, 20, -10],
      heart: [[146, 210], 0.95],
      skull: (
        <>
          <path d="M20 233 L70 219 Q78 196 96 192 Q114 192 114 206 Q112 222 92 226 L66 229 L22 238z" />
          <path d="M20 242 L66 236 L98 231 L94 240 L62 244 L24 246z" />
          <Teeth a={[28, 238]} b={[64, 231]} n={12} size={4} />
          <Eye at={[88, 214]} r={5} />
        </>
      ),
    }),
    melon: <path d="M52 215 Q58 192 80 187 Q86 196 72 214 Q62 222 52 215z" />,
  },
  orca: cetacean(ORCA, {
    n: 32,
    size: 11,
    ribs: 66,
    hand: [[132, 260], [214, 285], 28, 5, 4],
    hip: [296, 254],
    lung: [[186, 226], 48, 21, 4],
    heart: [[142, 240], 1.1],
    skull: (
      <>
        <path d="M22 236 L66 216 Q82 198 104 202 Q122 212 116 228 Q104 240 78 240 L26 244z" />
        <path d="M24 254 L74 250 L110 238 L106 250 L74 260 L30 262z" />
        <Teeth a={[32, 243]} b={[74, 240]} n={9} size={7} />
        <Teeth a={[36, 254]} b={[74, 250]} n={8} size={7} up />
        <Eye at={[92, 224]} r={5} />
      </>
    ),
  }),
  'humpback-whale': cetacean(HUMPBACK, {
    n: 38,
    size: 8.5,
    ribs: 60,
    hand: [[166, 214], [258, 229], 15, 4, 8],
    hip: [282, 176],
    lung: [[206, 184], 42, 17, -4],
    heart: [[168, 200], 1.1],
    skull: (
      <>
        <path d="M18 175 Q80 156 128 160 Q152 164 152 180 Q140 192 118 186 Q70 172 20 180z" />
        <path d="M18 184 Q70 212 128 206 Q146 200 148 190 L140 188 Q124 198 104 198 Q60 196 22 180z" />
        <g strokeWidth="1.5" fill="none">
          {Array.from({ length: 19 }, (_, i) => (
            <path
              key={i}
              d={`M${36 + i * 4.6} ${r1(177 - Math.sin(i / 7) * 1.4)} v${r1(8 + Math.sin((i / 18) * Math.PI) * 10)}`}
            />
          ))}
        </g>
        <Eye at={[134, 180]} r={4} />
      </>
    ),
  }),
  'sperm-whale': {
    ...cetacean(SPERM, {
      n: 30,
      size: 11,
      ribs: 62,
      hand: [[190, 208], [222, 236], 22, 5, 4],
      hip: [318, 196],
      lung: [[228, 176], 40, 19, -6],
      heart: [[182, 192], 1.1],
      skull: (
        <>
          <path d="M40 212 L112 196 Q124 158 160 154 Q178 160 176 182 Q168 206 140 208 L44 218z" />
          <path d="M34 229 L110 222 L146 210 L146 219 L112 230 L36 235z" />
          <Teeth a={[42, 228]} b={[108, 222]} n={14} size={6} up />
          <Eye at={[140, 199]} r={4} />
        </>
      ),
    }),
    case: <path d="M22 158 Q50 124 122 128 Q148 134 124 154 Q112 176 100 190 L36 204 Q18 190 22 158z" />,
    brain: (
      <path d="M146 172 q0 -12 12 -12 q12 1 11 12 q-2 10 -12 9 q-10 0 -11 -9z M151 170 q6 -5 14 0 M152 176 q6 -4 12 0" />
    ),
  },
  narwhal: {
    ...cetacean(NARWHAL, {
      n: 28,
      size: 8.5,
      ribs: 48,
      hand: [[222, 204], [258, 224], 15, 5, 4],
      hip: [342, 184],
      lung: [[266, 176], 34, 14, -8],
      heart: [[226, 190], 0.8],
      skull: (
        <>
          <path d="M150 196 L172 184 Q182 168 198 172 Q208 182 202 194 Q190 202 172 200 L152 203z" />
          <path d="M154 208 L180 205 L202 197 L198 205 L178 211 L156 212z" />
          <Eye at={[186, 191]} r={3.5} />
        </>
      ),
    }),
    hip: null,
    tusk: (
      <>
        <path d="M16 217 L166 190 L168 198 L18 221z" />
        <g stroke="#06283a" strokeWidth="1.6" fill="none">
          {Array.from({ length: 17 }, (_, i) => (
            <path key={i} d={`M${26 + i * 7.6} ${r1(214 - i * 1.36)} l5 ${r1(5 + i * 0.12)}`} />
          ))}
        </g>
      </>
    ),
  },
  'california-sea-lion': {
    skull: (
      <>
        <path d="M27 170 L50 158 Q62 144 80 150 Q90 160 82 170 L54 176 L30 178z" />
        <path d="M32 184 L58 181 L82 173 L78 182 L56 188 L34 189z" />
        <Teeth a={[33, 178]} b={[56, 175]} n={6} size={6} />
        <Eye at={[60, 163]} r={5} />
      </>
    ),
    spine: <Vertebrae line={SEALION} n={32} size={8.5} spike={1.2} big={0.3} />,
    ribs: <Ribs line={SEALION} from={0.24} to={0.62} n={12} long={52} />,
    hand: <Hand a={[176, 180]} b={[262, 236]} wide={24} joints={4} />,
    foot: (
      <>
        <path d="M356 134 l22 -6 l8 14 l-22 4z" />
        <Hand a={[376, 144]} b={[464, 137]} wide={17} joints={3} />
      </>
    ),
    lungs: <Lung at={[214, 166]} w={42} h={16} turn={-6} />,
    heart: <Heart at={[176, 176]} s={0.95} />,
  },
  'emperor-penguin': {
    skull: (
      <>
        <path d="M36 284 Q38 240 34 214 Q30 186 50 180 Q68 184 64 206 Q56 228 46 240 Q42 262 36 284z" />
        <Eye at={[50, 202]} r={6} />
      </>
    ),
    spine: <Vertebrae line={PENGUIN} n={34} size={9} spike={0.9} big={0.5} />,
    ribs: (
      <>
        <Ribs line={PENGUIN} from={0.34} to={0.62} n={8} long={84} />
        <path d="M130 212 Q200 236 288 214 Q250 246 196 244 Q150 238 130 212z" />
      </>
    ),
    hand: <Hand a={[136, 166]} b={[372, 186]} wide={24} fingers={2} joints={2} />,
    foot: (
      <g fill="none" strokeLinecap="round">
        <path d="M352 132 L322 176" strokeWidth="9" />
        <path d="M322 176 L396 172" strokeWidth="8" />
        <path d="M396 172 L432 176" strokeWidth="7" />
        <path d="M432 176 l28 -9 M432 176 l30 2 M432 176 l27 12" strokeWidth="4.5" />
      </g>
    ),
    stomach: <path d="M236 176 Q250 156 288 164 Q318 176 300 200 Q272 220 250 206 Q234 194 236 176z" />,
    lungs: <Lung at={[186, 142]} w={42} h={18} turn={-10} />,
    heart: <Heart at={[166, 188]} s={1.2} />,
  },
  'green-turtle': {
    skull: (
      <>
        <path d="M20 232 Q22 206 48 198 Q72 196 78 214 Q74 234 52 240 Q34 250 22 246z" />
        <Eye at={[42, 218]} r={7} />
      </>
    ),
    shell: (
      <g fillOpacity="0.35" strokeWidth="2.6">
        <path
          d="M76 160 Q90 78 210 54 Q330 36 368 92 Q366 170 296 216 Q214 246 128 222 Q84 206 76 160z"
          fillOpacity="0.12"
        />
        {along(TURTLE.slice(1), 9)
          .slice(1, 8)
          .map((p, i) => {
            const s = Math.sin(((i + 1.4) / 9) * Math.PI);
            return (
              <g key={i}>
                <path
                  d={`M${r1(p.x - 10)} ${r1(p.y + 8)} Q${r1(p.x + 8)} ${r1(p.y + 50 * s)} ${r1(p.x + 12)} ${r1(p.y + 98 * s)} L${r1(p.x + 40)} ${r1(p.y + 90 * s)} Q${r1(p.x + 34)} ${r1(p.y + 44 * s)} ${r1(p.x + 18)} ${r1(p.y + 2)}z`}
                />
                <path
                  d={`M${r1(p.x - 10)} ${r1(p.y - 6)} Q${r1(p.x - 16)} ${r1(p.y - 30 * s)} ${r1(p.x - 10)} ${r1(p.y - 56 * s)} L${r1(p.x + 18)} ${r1(p.y - 58 * s)} Q${r1(p.x + 14)} ${r1(p.y - 30 * s)} ${r1(p.x + 18)} ${r1(p.y - 12)}z`}
                />
              </g>
            );
          })}
      </g>
    ),
    spine: <Vertebrae line={TURTLE} n={24} size={9} spike={0} big={0.4} />,
    hand: (
      <>
        <path d="M130 214 L150 250" strokeWidth="13" strokeLinecap="round" fill="none" />
        <Hand a={[152, 256]} b={[332, 298]} wide={40} joints={4} />
      </>
    ),
    foot: <Hand a={[352, 152]} b={[462, 178]} wide={26} joints={3} />,
    lungs: (
      <>
        <Lung at={[214, 150]} w={62} h={20} turn={-12} />
        <Lung at={[206, 96]} w={54} h={16} turn={-14} />
      </>
    ),
  },
  'blacktip-reef-shark': {
    skull: (
      <>
        <path d="M18 222 Q54 200 92 204 L100 216 L72 222z" />
        <path d="M44 228 Q70 222 98 222 L96 231 Q70 232 50 235z" />
        <Teeth a={[50, 227]} b={[88, 223]} n={9} size={5} />
        <Eye at={[74, 212]} r={4} />
      </>
    ),
    spine: <Vertebrae line={SHARK} n={52} size={6} spike={0.7} big={0.2} />,
    gills: (
      <g fill="none" strokeWidth="4" strokeLinecap="round">
        {[0, 1, 2, 3, 4].map((i) => (
          <path key={i} d={`M${98 + i * 7} ${212 - i} q6 9 0 19`} />
        ))}
      </g>
    ),
    fins: (
      <g fill="none" strokeWidth="3" strokeLinecap="round">
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <path key={i} d={`M${176 + i * 6} 167 L${204 + i * 4} ${166 - 44 * (1 - Math.abs(i - 3) / 5)}`} />
        ))}
        {[0, 1, 2, 3, 4].map((i) => (
          <path key={`p${i}`} d={`M${144 + i * 5} ${236 - i} L${200 - i * 7} ${254 - i * 4}`} />
        ))}
        {[0, 1, 2, 3].map((i) => (
          <path key={`t${i}`} d={`M${376 + i * 5} ${182 - i * 4} L${412 - i * 2} ${230 - i * 14}`} />
        ))}
        {[0, 1, 2].map((i) => (
          <path key={`d${i}`} d={`M${314 + i * 5} 172 l3 -8`} />
        ))}
      </g>
    ),
    liver: <path d="M170 214 Q210 200 290 210 Q318 216 292 224 Q220 236 176 226 Q164 220 170 214z" />,
    heart: <Heart at={[146, 226]} s={0.55} />,
  },
  clownfish: {
    skull: (
      <>
        <path d="M22 206 Q40 170 78 136 Q104 122 118 142 Q124 164 112 184 Q84 206 44 212z" />
        <path d="M24 214 L60 216 L92 204 L86 220 L50 230 L28 224z" />
        <path d="M104 178 Q130 178 132 206 Q126 236 104 238 Q90 218 104 178z" fillOpacity="0.45" />
        <Eye at={[86, 172]} r={12} />
      </>
    ),
    spine: <Vertebrae line={CLOWN} n={24} size={11} spike={2.4} big={0.3} />,
    ribs: <Ribs line={CLOWN} from={0.08} to={0.5} n={9} long={78} lean={0.7} />,
    fins: (
      <g fill="none" strokeWidth="2.6" strokeLinecap="round">
        {Array.from({ length: 9 }, (_, i) => (
          <path
            key={i}
            d={`M${148 + i * 12} ${100 - Math.sin(i / 3) * 6} l${2 + i * 1.6} ${-46 + Math.abs(i - 3) * 5}`}
          />
        ))}
        {Array.from({ length: 8 }, (_, i) => (
          <path
            key={`b${i}`}
            d={`M${266 + i * 9} ${96 + i * 3} l${8 + i * 2} ${-42 + Math.abs(i - 3) * 4}`}
          />
        ))}
        {Array.from({ length: 8 }, (_, i) => (
          <path
            key={`a${i}`}
            d={`M${258 + i * 10} ${238 - i * 5} l${10 + i * 2} ${32 - Math.abs(i - 3) * 4}`}
          />
        ))}
        {Array.from({ length: 9 }, (_, i) => (
          <path key={`t${i}`} d={`M348 ${140 + i * 2} L${444 - Math.abs(i - 4) * 5} ${92 + i * 14}`} />
        ))}
        {Array.from({ length: 7 }, (_, i) => (
          <path key={`p${i}`} d={`M190 222 L${262 - Math.abs(i - 3) * 5} ${186 + i * 10}`} />
        ))}
        {Array.from({ length: 5 }, (_, i) => (
          <path key={`v${i}`} d={`M168 262 L${206 + i * 7} ${304 - i * 6}`} />
        ))}
      </g>
    ),
    gills: (
      <g fill="none" strokeWidth="4" strokeLinecap="round">
        {[0, 1, 2, 3].map((i) => (
          <path key={i} d={`M${106 + i * 7} ${184 + i} q12 20 0 42`} />
        ))}
      </g>
    ),
    bladder: <path d="M158 184 Q196 168 238 180 Q250 190 234 198 Q196 208 162 198 Q152 190 158 184z" />,
    heart: <Heart at={[140, 240]} s={0.85} />,
  },
  seahorse: {
    skull: (
      <>
        <path d="M204 90 L230 62 Q232 40 252 36 Q270 42 266 64 Q258 78 242 76 L208 97z" />
        <path d="M246 36 l2 -18 l6 10 l5 -9 l0 18z" />
        <Eye at={[246, 54]} r={5} />
      </>
    ),
    spine: <Vertebrae line={HORSE} n={42} size={6} spike={0} big={0.3} />,
    rings: (
      <g fill="none" strokeWidth="2.6">
        {along(HORSE, 40)
          .slice(6, 38)
          .map((p, i) => {
            const w = i < 12 ? 13 + Math.sin((i / 11) * Math.PI) * 15 : 15 - (i - 12) * 0.62;
            const c = Math.cos(p.a + Math.PI / 2);
            const s = Math.sin(p.a + Math.PI / 2);
            return (
              <path
                key={i}
                d={`M${r1(p.x - c * w)} ${r1(p.y - s * w)} L${r1(p.x + c * w)} ${r1(p.y + s * w)}`}
                strokeLinecap="round"
              />
            );
          })}
      </g>
    ),
    fins: (
      <g fill="none" strokeWidth="2.4" strokeLinecap="round">
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <path key={i} d={`M264 ${142 + i * 6} l${20 - Math.abs(i - 2) * 3} ${-6 + i * 3}`} />
        ))}
      </g>
    ),
    pouch: <path d="M220 186 Q206 204 214 226 Q222 238 230 228 L232 192z" />,
  },
  octopus: {
    arms: (
      <g fill="none" strokeLinecap="round" opacity="0.75">
        {[
          'M246 178 Q292 190 318 174 Q336 156 298 144',
          'M252 188 Q300 200 360 196 T440 203 Q470 200 458 187',
          'M248 194 Q290 206 330 220 T404 224 Q412 218 396 209',
          'M240 198 Q254 212 266 226 T297 237',
          'M226 198 Q196 218 160 226 T108 215',
          'M216 194 Q160 204 110 203 T16 216',
          'M212 188 Q160 192 120 181 T62 179 Q30 182 36 171',
        ].map((p, i) => (
          <g key={p}>
            <path d={p} strokeWidth={7} />
            <path d={p} strokeWidth="2.4" stroke="#06283a" strokeDasharray={`1 ${7 + (i % 2)}`} />
          </g>
        ))}
      </g>
    ),
    beak: <path d="M226 198 q12 -13 22 -3 q-9 1 -10 7 q-7 4 -12 -4z M230 206 q8 8 17 1 l-7 -5z" />,
    brain: (
      <path
        fillRule="evenodd"
        d="M202 152 q14 -8 22 3 q5 12 -7 18 q-16 4 -20 -9 q-1 -8 5 -12z M208 159 q7 -4 10 2 q1 6 -5 7 q-7 0 -5 -9z"
      />
    ),
    hearts: (
      <>
        <Heart at={[158, 149]} s={0.62} />
        <circle cx="146" cy="138" r="5" />
        <circle cx="146" cy="162" r="5" />
      </>
    ),
    gills: (
      <g fill="none" strokeWidth="2.6" strokeLinecap="round">
        {[133, 167].map((y) => (
          <g key={y}>
            <path d={`M126 ${y} H160`} />
            {[0, 1, 2, 3, 4].map((i) => (
              <path key={i} d={`M${130 + i * 6} ${y - 5} l3 5 l-3 5`} />
            ))}
          </g>
        ))}
      </g>
    ),
    ink: <path d="M172 158 q10 -5 16 2 q3 9 -7 10 q-11 -1 -9 -12z" />,
    siphon: <path d="M184 172 q14 -5 26 6 l-4 8 q-12 -8 -24 -6z" />,
  },
};
const ORGANS = new Set([
  'lungs',
  'heart',
  'melon',
  'case',
  'brain',
  'stomach',
  'gills',
  'liver',
  'bladder',
  'pouch',
  'hearts',
  'ink',
  'siphon',
]);

export default function F86({ data, arg, finish }: ActivityProps) {
  const d = data as Data;
  const [id, setId] = useState(d.scans.some((s) => s.id === arg) ? arg! : d.scans[0].id);
  const [layer, setLayer] = useState<'both' | 'bones' | 'organs'>('both');
  const [part, setPart] = useState<string | null>(null);
  const [seen, setSeen] = useState<string[]>([]);
  const s = d.scans.find((x) => x.id === id)!;
  const draw = DRAW[id];
  const now = s.parts.find((p) => p.id === part);
  const choose = (p: string) => {
    setPart(p);
    const next = seen.includes(p) ? seen : [...seen, p];
    setSeen(next);
    if (next.length === s.parts.length && seen.length !== next.length) finish();
  };
  const shown = s.parts.filter((p) => layer === 'both' || (layer === 'organs') === ORGANS.has(p.id));
  // Large, flat parts go underneath, so that every part can be pressed.
  const order = [
    'shell',
    'case',
    'arms',
    'spine',
    'ribs',
    'skull',
    'rings',
    'lungs',
    'liver',
    'bladder',
    'stomach',
  ];
  const layers = [...shown].sort((a, b) => (order.indexOf(a.id) + 1 || 99) - (order.indexOf(b.id) + 1 || 99));
  return (
    <>
      <Dropdown
        label={<Say text={d.pick} />}
        value={id}
        set={(v) => {
          setId(v);
          setPart(null);
          setSeen([]);
        }}
        options={d.scans.map((x) => ({ value: x.id, label: creature(x.id).name }))}
      />
      <p className="lead">
        <Say text={s.intro} /> <ReadButton small text={s.intro} />
      </p>
      <div className="b-two">
        <div>
          <div className="b-xray">
            <svg viewBox="0 0 480 360" role="img" aria-label={`${creature(id).name}. ${say(d.label)}`}>
              <defs>
                <pattern id="xgrid" width="24" height="24" patternUnits="userSpaceOnUse">
                  <path d="M24 0H0V24" fill="none" stroke="#5fc9e6" strokeOpacity="0.14" />
                </pattern>
                <filter id="xglow" x="-10%" y="-10%" width="120%" height="120%">
                  <feGaussianBlur stdDeviation="1.6" result="b" />
                  <feMerge>
                    <feMergeNode in="b" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
              </defs>
              <rect width="480" height="360" fill="url(#xgrid)" />
              <image
                href={thumb(id)}
                width="480"
                height="360"
                opacity="0.42"
                style={{
                  filter:
                    'grayscale(1) contrast(0.7) brightness(0.9) sepia(1) hue-rotate(155deg) saturate(2.6)',
                }}
              />
              <g filter="url(#xglow)">
                {layers.map((p) => {
                  const on = part === p.id;
                  const organ = ORGANS.has(p.id);
                  const colour = on ? '#ffd257' : organ ? '#7fe3c4' : '#eafaff';
                  return (
                    <g
                      key={p.id}
                      className="b-part"
                      fill={colour}
                      stroke={colour}
                      color={colour}
                      strokeWidth={organ ? 1.5 : 0.8}
                      opacity={on ? 1 : organ ? 0.74 : 0.88}
                      onClick={() => choose(p.id)}
                    >
                      <title>{say(p.name)}</title>
                      {draw[p.id]}
                    </g>
                  );
                })}
              </g>
            </svg>
          </div>
          <p>
            <small>
              <Say text={d.note} />
            </small>
          </p>
        </div>
        <div>
          <Choice
            label={say(d.show)}
            value={layer}
            options={(['both', 'bones', 'organs'] as const).map((x) => ({ value: x, label: say(d[x]) }))}
            set={setLayer}
          />
          <p>
            <Say text={d.how} />
          </p>
          <ul className="b-list" aria-label={say(d.parts)}>
            {shown.map((p) => (
              <li key={p.id}>
                <button type="button" aria-pressed={part === p.id} onClick={() => choose(p.id)}>
                  {seen.includes(p.id) ? '✓ ' : ''}
                  <Say text={p.name} />
                </button>
              </li>
            ))}
          </ul>
          <div aria-live="polite">
            {now && (
              <Good>
                <b>
                  <Say text={now.name} />
                </b>
                <p>
                  <Say text={now.text} /> <ReadButton small text={[now.name, now.text]} />
                </p>
                {now.source && <Source id={now.source} />}
              </Good>
            )}
          </div>
          <p>
            <Say text={d.found} />: {t('roundOf', { n: seen.length, all: s.parts.length })}
          </p>
          <Source id={s.source} />
        </div>
      </div>
    </>
  );
}
