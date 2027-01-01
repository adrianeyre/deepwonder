/**
 * Paper models that fold. Each body is a row of upright rectangles joined by flat panels, so every panel is a
 * true flat shape. A body is cut as two side pieces with tabs, one back strip and one tummy strip.
 * The long edges of a strip are exactly as long as the edges of the sides that they meet.
 * All sizes are in millimetres. x runs from nose to tail, y is up and z is to the side.
 */
export type V2 = [number, number];
export type V3 = [number, number, number];
export interface Art {
  d: string;
  fill?: string;
  line?: string;
  width?: number;
  dash?: string;
}
type Section = [x: number, top: number, bottom: number, half: number];
type Face = 'side' | 'top' | 'bottom' | 'tail';
export interface Fin {
  id: string;
  body: number;
  face: Face;
  /** The two ends of the line where it is glued, on that face. */
  a: V2;
  b: V2;
  out: V3;
  /** Outline: along the glue line from 0 to 1, and outwards in millimetres. */
  pts: V2[];
  fill: string;
  line?: string;
  art?: Art[];
  /** Printed twice and glued back to back. */
  two?: boolean;
  /** One for each side of the body. */
  pair?: boolean;
}
export interface Body {
  id: string;
  secs: Section[];
  fill: string;
  belly: string;
  back?: string;
  ends?: [string, string];
  side?: Art[];
  top?: Art[];
  bottom?: Art[];
}
export interface Paper {
  id: string;
  upright?: boolean;
  bodies: Body[];
  fins: Fin[];
}
export type M = [number, number, number, number, number, number];
export interface Panel {
  poly: V2[];
  fill: string;
  art: Art[];
  m: M;
}
export interface Piece {
  /** Key of the name of the piece, and which body or fin it is from. */
  name: string;
  of: string;
  panels: Panel[];
  tabs: V2[][];
  folds: [V2, V2][];
  box: [number, number, number, number];
}
const TAB = 6;
const circle = (x: number, y: number, r: number, q = r) =>
  `M${x - r} ${y}a${r} ${q} 0 1 0 ${2 * r} 0a${r} ${q} 0 1 0 ${-2 * r} 0z`;
const len = (a: number, b: number) => Math.hypot(a, b);

/** A tab outside the edge from p to q. Outside is to the left of that direction on the page. */
function tab(p: V2, q: V2, depth = TAB): V2[] {
  const l = len(q[0] - p[0], q[1] - p[1]);
  const [ux, uy] = [(q[0] - p[0]) / l, (q[1] - p[1]) / l];
  const [nx, ny] = [uy, -ux];
  const k = Math.min(depth, l * 0.3);
  const d = Math.min(depth, l * 0.9);
  return [
    p,
    [p[0] + ux * k + nx * d, p[1] + uy * k + ny * d],
    [q[0] - ux * k + nx * d, q[1] - uy * k + ny * d],
    q,
  ];
}
const boxOf = (all: V2[][]): [number, number, number, number] => {
  const p = all.flat();
  const x = p.map((v) => v[0]);
  const y = p.map((v) => v[1]);
  return [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)];
};
const poly = (p: V2[]) => `M${p.map((v) => v.map((n) => n.toFixed(2)).join(' ')).join('L')}Z`;

/** Dashed guide lines that show where the fins go. */
const guides = (p: Paper, body: number, face: Face): Art[] =>
  p.fins
    .filter((f) => f.body === body && f.face === face)
    .flatMap((f) => {
      const lines = [[f.a, f.b]];
      if (f.pair && face !== 'side')
        lines.push([
          [f.a[0], -f.a[1]],
          [f.b[0], -f.b[1]],
        ]);
      return lines.flatMap(([a, b]) => {
        const d = `M${a.join(' ')}L${b.join(' ')}`;
        return [
          { d, line: '#fff', width: 1.6 },
          { d, line: '#000', width: 0.6, dash: '2 1.4' },
        ];
      });
    });

function side(p: Paper, k: number, sign: 1 | -1): Piece {
  const b = p.bodies[k];
  const s = b.secs;
  const u = [0];
  for (let i = 1; i < s.length; i++) u.push(u[i - 1] + len(s[i][0] - s[i - 1][0], s[i][3] - s[i - 1][3]));
  const total = u[u.length - 1];
  const U = u.map((v) => (sign > 0 ? v : total - v));
  const art = [...(b.side ?? []), ...guides(p, k, 'side')];
  const panels: Panel[] = [];
  const tabs: V2[][] = [];
  const folds: [V2, V2][] = [];
  const edge = (a: V2, c: V2) => {
    const [from, to] = sign > 0 ? [a, c] : [c, a];
    if (len(a[0] - c[0], a[1] - c[1]) < 1) return;
    tabs.push(tab(from, to));
    folds.push([a, c]);
  };
  const at = (i: number, y: number): V2 => [U[i], -y];
  for (let i = 0; i + 1 < s.length; i++) {
    const [p0, p1] = [s[i], s[i + 1]];
    const kx = (U[i + 1] - U[i]) / (p1[0] - p0[0]);
    panels.push({
      poly: [at(i, p0[1]), at(i + 1, p1[1]), at(i + 1, p1[2]), at(i, p0[2])],
      fill: b.fill,
      art,
      m: [kx, 0, 0, -1, U[i] - p0[0] * kx, 0],
    });
    edge(at(i, p0[1]), at(i + 1, p1[1]));
    edge(at(i + 1, p1[2]), at(i, p0[2]));
    if (i) folds.push([at(i, p0[1]), at(i, p0[2])]);
  }
  const e = s.length - 1;
  edge(at(0, s[0][2]), at(0, s[0][1]));
  edge(at(e, s[e][1]), at(e, s[e][2]));
  return {
    name: sign > 0 ? 'sideA' : 'sideB',
    of: b.id,
    panels,
    tabs,
    folds,
    box: boxOf([...panels.map((q) => q.poly), ...tabs]),
  };
}
function strip(p: Paper, k: number, face: 'top' | 'bottom'): Piece {
  const b = p.bodies[k];
  const s = b.secs;
  const col = face === 'top' ? 1 : 2;
  const z = face === 'top' ? 1 : -1;
  const art = [...((face === 'top' ? b.top : b.bottom) ?? []), ...guides(p, k, face)];
  const panels: Panel[] = [];
  const folds: [V2, V2][] = [];
  const tabs: V2[][] = [];
  const fill = face === 'top' ? (b.back ?? b.fill) : b.belly;
  const box = (x0: number, w0: number, x1: number, w1: number): V2[] => [
    [x0, -w0],
    [x1, -w1],
    [x1, w1],
    [x0, w0],
  ];
  const fold = (x: number, w: number) =>
    folds.push([
      [x, -w],
      [x, w],
    ]);
  let x = 0;
  for (let i = 0; i + 1 < s.length; i++) {
    const [p0, p1] = [s[i], s[i + 1]];
    const l = len(p1[0] - p0[0], p1[col] - p0[col]);
    const kx = l / (p1[0] - p0[0]);
    panels.push({ poly: box(x, p0[3], x + l, p1[3]), fill, art, m: [kx, 0, 0, z, x - p0[0] * kx, 0] });
    if (i) fold(x, p0[3]);
    x += l;
  }
  if (face === 'top') {
    const [f, e] = [s[0], s[s.length - 1]];
    const [hf, he] = [f[1] - f[2], e[1] - e[2]];
    const ends = b.ends ?? [b.fill, b.fill];
    const none: M = [1, 0, 0, 1, 0, 0];
    if (hf > 1) panels.push({ poly: box(-hf, f[3], 0, f[3]), fill: ends[0], art: [], m: none });
    if (he > 1) panels.push({ poly: box(x, e[3], x + he, e[3]), fill: ends[1], art: [], m: none });
    fold(0, f[3]);
    fold(x, e[3]);
    const [x0, x1] = [hf > 1 ? -hf : 0, he > 1 ? x + he : x];
    fold(x0, f[3]);
    fold(x1, e[3]);
    tabs.push(tab([x0, f[3]], [x0, -f[3]]), tab([x1, -e[3]], [x1, e[3]]));
  }
  return { name: face, of: b.id, panels, tabs, folds, box: boxOf([...panels.map((q) => q.poly), ...tabs]) };
}
const finBase = (f: Fin) => len(f.b[0] - f.a[0], f.b[1] - f.a[1]);
/** The place on the made model of a point on one of its faces. */
export function onFace(b: Body, face: Face, [p, q]: V2): V3 {
  if (face === 'tail') return [b.secs[b.secs.length - 1][0], p, q];
  let i = 0;
  while (i < b.secs.length - 2 && p > b.secs[i + 1][0]) i++;
  const [s, e] = [b.secs[i], b.secs[i + 1]];
  const k = (p - s[0]) / (e[0] - s[0]);
  const mix = (c: 1 | 2 | 3) => s[c] + (e[c] - s[c]) * k;
  return face === 'side' ? [p, q, mix(3)] : [p, mix(face === 'top' ? 1 : 2), q];
}
/** The true length of a glue line, which is longer than it looks from the side where a panel slopes. */
export function finLength(p: Paper, f: Fin) {
  const [a, b] = [onFace(p.bodies[f.body], f.face, f.a), onFace(p.bodies[f.body], f.face, f.b)];
  return Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) || finBase(f);
}
function fins(p: Paper): Piece[] {
  return p.fins.flatMap((f) => {
    const L = finLength(p, f);
    return ([1, -1] as const)
      .filter((z) => z > 0 || f.two || f.pair)
      .map((z): Piece => {
        const pts = f.pts.map(([a, v]): V2 => [a * L * z, -v]);
        const base: [V2, V2] =
          z > 0
            ? [
                [L, 0],
                [0, 0],
              ]
            : [
                [0, 0],
                [-L, 0],
              ];
        const t = tab(base[0], base[1], f.face === 'tail' ? 3.5 : 5);
        return {
          name: f.id,
          of: p.bodies[f.body].id,
          panels: [
            {
              poly: pts,
              fill: f.fill,
              art: [
                ...(f.art ?? []),
                ...(f.line ? [{ d: poly(f.pts.map(([a, v]) => [a * L, v])), line: f.line, width: 2.4 }] : []),
              ],
              m: [z, 0, 0, -1, 0, 0],
            },
          ],
          tabs: [t],
          folds: [base],
          box: boxOf([pts, t]),
        };
      });
  });
}
export const pieces = (p: Paper): Piece[] => [
  ...p.bodies.flatMap((_, k) => [side(p, k, 1), side(p, k, -1), strip(p, k, 'top'), strip(p, k, 'bottom')]),
  ...fins(p),
];
export interface Placed {
  piece: Piece;
  n: number;
  x: number;
  y: number;
  w: number;
  h: number;
}
const GAP = 5;
const HEAD = 6;
/** Sets the pieces out in rows on sheets that fit both A4 and US Letter paper. */
export function layout(list: Piece[], width: number, height: number): Placed[][] {
  const all = list
    .map((piece, i) => ({
      piece,
      n: i + 1,
      x: 0,
      y: 0,
      w: piece.box[2] - piece.box[0],
      h: piece.box[3] - piece.box[1] + HEAD,
    }))
    .sort((a, b) => b.h - a.h);
  const pages: { items: Placed[]; rows: { y: number; h: number; x: number }[]; end: number }[] = [];
  for (const it of all) {
    let done = false;
    for (const pg of pages) {
      const row = pg.rows.find((r) => r.h >= it.h && r.x + it.w <= width);
      if (row) {
        [it.x, it.y] = [row.x, row.y];
        row.x += Math.max(it.w, 29) + GAP;
      } else if (pg.end + it.h <= height) {
        [it.x, it.y] = [0, pg.end];
        pg.rows.push({ y: pg.end, h: it.h, x: Math.max(it.w, 29) + GAP });
        pg.end += it.h + GAP;
      } else continue;
      pg.items.push(it);
      done = true;
      break;
    }
    if (!done)
      pages.push({
        items: [it],
        rows: [{ y: 0, h: it.h, x: Math.max(it.w, 29) + GAP }],
        end: it.h + GAP,
      });
  }
  return pages.map((p) => p.items);
}
export const LABEL = HEAD;

/** One flat panel of the model in space, part way through folding. */
export interface Solid {
  pts: V3[];
  /** Where the drawing's own origin goes, and one step along each of its directions. */
  o: V3;
  ex: V3;
  ey: V3;
  fill: string;
  art: Art[];
  out: V3;
  double?: boolean;
}
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const cross = (a: V3, b: V3): V3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const unit = (a: V3): V3 => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};
/** Turns a chain of panels from flat to folded. The middle of the chain stays where it is. */
function chain(steps: V2[], from: V2, t: number, keep: number): V2[] {
  const out: V2[] = [from];
  for (const [dx, dy] of steps) {
    const l = len(dx, dy);
    const a = Math.atan2(dy, dx) * t;
    const p = out[out.length - 1];
    out.push([p[0] + Math.cos(a) * l, p[1] + Math.sin(a) * l]);
  }
  const real: V2[] = [from];
  for (const [dx, dy] of steps) real.push([real[real.length - 1][0] + dx, real[real.length - 1][1] + dy]);
  const move: V2 = [real[keep][0] - out[keep][0], real[keep][1] - out[keep][1]];
  return out.map((p) => [p[0] + move[0], p[1] + move[1]]);
}
/** The whole model, from loose flat pieces (0) to finished (1). */
export function fold(p: Paper, t: number): Solid[] {
  const out: Solid[] = [];
  const gap = (1 - t) * 34;
  for (const b of p.bodies) {
    const s = b.secs;
    const n = s.length;
    const keep = Math.floor(n / 2);
    const steps = (c: 1 | 2 | 3) => s.slice(1).map((e, i): V2 => [e[0] - s[i][0], e[c] - s[i][c]]);
    for (const z of [1, -1] as const) {
      const c = chain(steps(3), [s[0][0], s[0][3]], t, keep);
      for (let i = 0; i + 1 < n; i++) {
        const at = (j: number, y: number): V3 => [c[j][0], y, z * (c[j][1] + gap)];
        const dx = s[i + 1][0] - s[i][0];
        const ex: V3 = [(c[i + 1][0] - c[i][0]) / dx, 0, (z * (c[i + 1][1] - c[i][1])) / dx];
        out.push({
          pts: [at(i, s[i][1]), at(i + 1, s[i + 1][1]), at(i + 1, s[i + 1][2]), at(i, s[i][2])],
          o: add(at(i, 0), ex, -s[i][0]),
          ex,
          ey: [0, 1, 0],
          fill: b.fill,
          art: b.side ?? [],
          out: unit([-ex[2] * z * z, 0, z * ex[0]]),
        });
      }
    }
    const e = n - 1;
    const hf = s[0][1] - s[0][2];
    const he = s[e][1] - s[e][2];
    const c = chain([[0, hf], ...steps(1), [0, -he]], [s[0][0], s[0][2]], t, keep + 1);
    const up = gap * 0.9;
    const panel = (
      p0: V2,
      p1: V2,
      w0: number,
      w1: number,
      lift: number,
      sign: number,
      fill: string,
      art: Art[],
      x0: number,
      dx: number,
    ) => {
      const P = (q: V2, z: number): V3 => [q[0], q[1] + lift, z];
      const ex: V3 = [(p1[0] - p0[0]) / dx, (p1[1] - p0[1]) / dx, 0];
      out.push({
        pts: [P(p0, -w0), P(p1, -w1), P(p1, w1), P(p0, w0)],
        o: add(P(p0, 0), ex, -x0),
        ex,
        ey: [0, 0, 1],
        fill,
        art,
        out: unit([-ex[1] * sign, ex[0] * sign, 0]),
      });
    };
    const ends = b.ends ?? [b.fill, b.fill];
    if (hf > 1) panel(c[0], c[1], s[0][3], s[0][3], up, 1, ends[0], [], 0, 1);
    for (let i = 0; i < e; i++)
      panel(
        c[i + 1],
        c[i + 2],
        s[i][3],
        s[i + 1][3],
        up,
        1,
        b.back ?? b.fill,
        b.top ?? [],
        s[i][0],
        s[i + 1][0] - s[i][0],
      );
    if (he > 1) panel(c[e + 1], c[e + 2], s[e][3], s[e][3], up, 1, ends[1], [], 0, 1);
    const d = chain(steps(2), [s[0][0], s[0][2]], t, keep);
    for (let i = 0; i < e; i++)
      panel(
        d[i],
        d[i + 1],
        s[i][3],
        s[i + 1][3],
        -up,
        -1,
        b.belly,
        b.bottom ?? [],
        s[i][0],
        s[i + 1][0] - s[i][0],
      );
  }
  for (const f of p.fins)
    for (const z of f.pair ? [1, -1] : [1]) {
      const m = (v: V3): V3 => [v[0], v[1], v[2] * z];
      const a = m(onFace(p.bodies[f.body], f.face, f.a));
      const b = m(onFace(p.bodies[f.body], f.face, f.b));
      const L = finLength(p, f);
      const ex = unit(sub(b, a));
      const w = m(f.out);
      const dot = ex[0] * w[0] + ex[1] * w[1] + ex[2] * w[2];
      const ey = unit(add(w, ex, -dot));
      const o = add(a, ey, (1 - t) * 60);
      out.push({
        pts: f.pts.map(([u, v]) => add(add(o, ex, u * L), ey, v)),
        o,
        ex,
        ey,
        fill: f.fill,
        art: [
          ...(f.art ?? []),
          ...(f.line ? [{ d: poly(f.pts.map(([u, v]) => [u * L, v])), line: f.line, width: 2.4 }] : []),
        ],
        out: cross(ex, ey),
        double: true,
      });
    }
  return out;
}

const ORANGE = '#ef7d22';
const INK = '#14191c';
const bandOn = (x0: number, x1: number, bulge: number): Art => ({
  d: `M${x0} 50Q${x0 + bulge} 0 ${x0} -50H${x1}Q${x1 + bulge} 0 ${x1} 50Z`,
  fill: '#fff',
  line: INK,
  width: 1.8,
});
const hex = (x: number, z: number, a: number, b: number): Art => ({
  d: `M${x - a} ${z}L${x - a * 0.6} ${z - b}H${x + a * 0.6}L${x + a} ${z}L${x + a * 0.6} ${z + b}H${x - a * 0.6}Z`,
  fill: '#9a7a3e',
  line: '#46351a',
  width: 1.2,
});
const spots = (n: number, x0: number, x1: number, y0: number, y1: number, fill: string, r = 1.1): Art => ({
  d: Array.from({ length: n }, (_, i) =>
    circle(
      x0 + ((i * 0.618) % 1) * (x1 - x0),
      y0 + ((i * 0.755 + 0.2) % 1) * (y1 - y0),
      r * (0.6 + ((i * 7) % 5) / 6),
    ),
  ).join(''),
  fill,
});

export const PAPERS: Paper[] = [
  {
    id: 'clownfish',
    bodies: [
      {
        id: 'body',
        fill: ORANGE,
        belly: ORANGE,
        ends: ['#d9661a', ORANGE],
        secs: [
          [0, 5, -5, 5],
          [16, 18, -14, 11],
          [42, 27, -22, 15],
          [70, 19, -15, 10],
          [92, 8, -8, 5],
        ],
        side: [
          bandOn(22, 31, 6),
          bandOn(51, 61, -7),
          bandOn(82, 87, 0),
          { d: circle(12, 5, 4.2), fill: INK },
          { d: circle(10.8, 6.4, 1.3), fill: '#fff' },
          { d: 'M0 -2Q5 -5 8 -3', line: INK, width: 1 },
        ],
        top: [bandOn(22, 31, 0), bandOn(51, 61, 0), bandOn(82, 87, 0)],
        bottom: [bandOn(22, 31, 0), bandOn(51, 61, 0), bandOn(82, 87, 0)],
      },
    ],
    fins: [
      {
        id: 'tail',
        body: 0,
        face: 'tail',
        a: [-7, 0],
        b: [7, 0],
        out: [1, 0, 0],
        two: true,
        fill: ORANGE,
        line: INK,
        pts: [
          [0, 0],
          [-0.3, 12],
          [-0.1, 23],
          [0.5, 27],
          [1.1, 23],
          [1.3, 12],
          [1, 0],
        ],
      },
      {
        id: 'backA',
        body: 0,
        face: 'top',
        a: [18, 0],
        b: [40, 0],
        out: [-0.1, 1, 0],
        two: true,
        fill: ORANGE,
        line: INK,
        pts: [
          [0, 0],
          [0.15, 8],
          [0.45, 11],
          [0.8, 10],
          [1, 6],
          [1, 0],
        ],
      },
      {
        id: 'backB',
        body: 0,
        face: 'top',
        a: [44, 0],
        b: [68, 0],
        out: [0.3, 1, 0],
        two: true,
        fill: ORANGE,
        line: INK,
        pts: [
          [0, 0],
          [0.05, 8],
          [0.4, 15],
          [0.85, 15],
          [1.05, 7],
          [1, 0],
        ],
      },
      {
        id: 'under',
        body: 0,
        face: 'bottom',
        a: [48, 0],
        b: [66, 0],
        out: [0.3, -1, 0],
        two: true,
        fill: ORANGE,
        line: INK,
        pts: [
          [0, 0],
          [0.1, 9],
          [0.5, 15],
          [0.95, 12],
          [1, 0],
        ],
      },
      {
        id: 'arm',
        body: 0,
        face: 'side',
        a: [36, 2],
        b: [36, -9],
        out: [0.8, -0.1, 0.8],
        pair: true,
        fill: ORANGE,
        line: INK,
        pts: [
          [0, 0],
          [-0.35, 9],
          [-0.2, 17],
          [0.5, 20],
          [1.2, 17],
          [1.35, 9],
          [1, 0],
        ],
      },
    ],
  },
  {
    id: 'orca',
    bodies: [
      {
        id: 'body',
        fill: '#171c20',
        belly: '#fff',
        secs: [
          [0, 3, -9, 7],
          [20, 14, -15, 13],
          [56, 22, -19, 18],
          [96, 16, -13, 12],
          [134, 5, -5, 4],
        ],
        side: [
          { d: 'M-5 -5L20 -7Q42 -11 58 -10Q74 -12 84 -3Q92 5 104 3Q98 -9 82 -14L70 -40H-5Z', fill: '#fff' },
          { d: 'M14 4Q22 9 31 5Q27 0 19 1Q14 1 14 4Z', fill: '#fff' },
          { d: 'M58 25Q62 11 82 12Q72 16 73 25Z', fill: '#8b969b' },
          { d: circle(12.5, -1, 1.4), fill: '#5d686e' },
        ],
        top: [{ d: 'M60 -30Q72 -8 84 -8Q76 0 84 8Q72 8 60 30L52 30Q62 0 52 -30Z', fill: '#8b969b' }],
        bottom: [
          { d: 'M134 -9H96L80 -30H140V-9ZM134 9H96L80 30H140V9ZM100 -4L140 -9V9L100 4Z', fill: '#171c20' },
        ],
      },
    ],
    fins: [
      {
        id: 'backA',
        body: 0,
        face: 'top',
        a: [58, 0],
        b: [78, 0],
        out: [0.1, 1, 0],
        two: true,
        fill: '#171c20',
        pts: [
          [0, 0],
          [0.3, 14],
          [0.62, 30],
          [0.95, 38],
          [0.92, 22],
          [1.02, 9],
          [1, 0],
        ],
      },
      {
        id: 'arm',
        body: 0,
        face: 'side',
        a: [34, -12],
        b: [50, -12],
        out: [0.3, -0.6, 1],
        pair: true,
        fill: '#171c20',
        pts: [
          [0, 0],
          [-0.05, 14],
          [0.2, 25],
          [0.6, 28],
          [1.05, 22],
          [1.2, 10],
          [1, 0],
        ],
      },
      {
        id: 'fluke',
        body: 0,
        face: 'side',
        a: [118, 0],
        b: [132, 0],
        out: [0.2, 0, 1],
        pair: true,
        fill: '#171c20',
        pts: [
          [0, 0],
          [0.5, 9],
          [1.4, 25],
          [2.1, 31],
          [1.9, 18],
          [1.5, 6],
          [1.35, 0],
          [1, 0],
        ],
      },
    ],
  },
  {
    id: 'emperor-penguin',
    upright: true,
    bodies: [
      {
        id: 'body',
        fill: '#242f38',
        back: '#2f3d48',
        belly: '#fff',
        ends: ['#14191c', '#2f3d48'],
        secs: [
          [0, 5, -5, 6],
          [12, 11, -11, 11],
          [30, 10, -10, 10],
          [50, 18, -19, 17],
          [96, 22, -25, 21],
          [122, 16, -18, 17],
        ],
        side: [
          { d: 'M-2 -40V40H30Q34 0 26 -40Z', fill: '#14191c' },
          { d: 'M17 1Q25 6 37 -1Q46 -8 44 -30H30Q36 -12 22 -8Q15 -5 17 1Z', fill: '#f4b52b' },
          { d: 'M38 -40Q38 -8 52 -2Q80 5 126 2V-40Z', fill: '#fff' },
          { d: 'M38 -40Q38 -12 48 -7L56 -40Z', fill: '#fbe6a6' },
          { d: circle(9, -4, 2), fill: '#d9e2e6' },
          { d: circle(9, -4, 1.3), fill: '#000' },
        ],
        top: [{ d: 'M-2 -40H28V40H-2Z', fill: '#14191c' }],
        bottom: [
          { d: 'M-2 -40H27V40H-2Z', fill: '#14191c' },
          { d: 'M27 -40H44Q54 0 44 40H27Z', fill: '#fbe6a6' },
        ],
      },
    ],
    fins: [
      {
        id: 'beak',
        body: 0,
        face: 'bottom',
        a: [13, 0],
        b: [20, 0],
        out: [0.2, -1, 0],
        two: true,
        fill: INK,
        pts: [
          [0, 0],
          [0.15, 9],
          [0.7, 19],
          [1.05, 21],
          [0.85, 10],
          [1, 0],
        ],
        art: [{ d: 'M3 4L6 17L5.4 5Z', fill: '#e58f8a' }],
      },
      {
        id: 'arm',
        body: 0,
        face: 'side',
        a: [53, 6],
        b: [53, -5],
        out: [1, 0, 0.35],
        pair: true,
        fill: '#1c252c',
        pts: [
          [0, 0],
          [-0.25, 14],
          [-0.15, 32],
          [0.3, 48],
          [0.7, 46],
          [1.1, 28],
          [1.2, 12],
          [1, 0],
        ],
      },
      {
        id: 'foot',
        body: 0,
        face: 'bottom',
        a: [120, 3],
        b: [120, 15],
        out: [0, -1, 0],
        pair: true,
        fill: INK,
        pts: [
          [0, 0],
          [-0.05, 11],
          [0.1, 15],
          [0.26, 11],
          [0.48, 17],
          [0.72, 11],
          [0.92, 14],
          [1.05, 10],
          [1, 0],
        ],
      },
    ],
  },
  {
    id: 'scalloped-hammerhead',
    bodies: [
      {
        id: 'body',
        fill: '#8d938d',
        belly: '#fff',
        secs: [
          [20, 7, -7, 9],
          [44, 14, -13, 14],
          [80, 16, -14, 15],
          [118, 9, -8, 8],
          [150, 4, -4, 4],
        ],
        side: [
          { d: 'M15 -3Q50 -8 82 -5Q120 -1 155 -2V-40H15Z', fill: '#fff' },
          { d: 'M36 6L38 -4M40 7L42 -4M46 7L48 -4M50 7L52 -4M54 7L56 -4', line: '#3f4643', width: 1 },
        ],
      },
      {
        id: 'head',
        fill: '#8d938d',
        belly: '#fff',
        secs: [
          [0, 2.5, -2.5, 28],
          [10, 4, -4, 31],
          [20, 4, -4, 9],
        ],
        side: [
          { d: circle(5, 0, 2.6), fill: '#e8ecec' },
          { d: circle(5, 0, 1.7), fill: '#000' },
        ],
        top: [{ d: 'M0 0L5 0M0 -14L5 -12M0 14L5 12', line: '#5d645f', width: 1.4 }],
        bottom: [{ d: 'M14 -7Q8 0 14 7', line: '#7a4b4b', width: 1.6 }],
      },
    ],
    fins: [
      {
        id: 'tail',
        body: 0,
        face: 'tail',
        a: [-4, 0],
        b: [4, 0],
        out: [1, 0, 0],
        two: true,
        fill: '#8d938d',
        pts: [
          [0, 0],
          [-1.5, 11],
          [-1.7, 17],
          [0.4, 12],
          [3.4, 34],
          [4.4, 38],
          [4.1, 28],
          [1, 0],
        ],
      },
      {
        id: 'backA',
        body: 0,
        face: 'top',
        a: [54, 0],
        b: [74, 0],
        out: [0.1, 1, 0],
        two: true,
        fill: '#8d938d',
        pts: [
          [0, 0],
          [0.4, 18],
          [0.85, 33],
          [1.05, 32],
          [0.9, 14],
          [1.1, 4],
          [1, 0],
        ],
      },
      {
        id: 'backB',
        body: 0,
        face: 'top',
        a: [122, 0],
        b: [132, 0],
        out: [0.3, 1, 0],
        two: true,
        fill: '#8d938d',
        pts: [
          [0, 0],
          [0.5, 8],
          [0.9, 9],
          [1.7, 3],
          [1, 0],
        ],
      },
      {
        id: 'arm',
        body: 0,
        face: 'side',
        a: [58, -8],
        b: [76, -8],
        out: [0.35, -0.3, 1],
        pair: true,
        fill: '#8d938d',
        pts: [
          [0, 0],
          [0.3, 16],
          [0.9, 34],
          [1.15, 35],
          [1.1, 18],
          [1.15, 6],
          [1, 0],
        ],
      },
    ],
  },
  {
    id: 'green-turtle',
    bodies: [
      {
        id: 'shell',
        fill: '#7f6532',
        belly: '#efe0a8',
        ends: ['#7f6532', '#7f6532'],
        secs: [
          [0, 4, -4, 20],
          [20, 17, -8, 36],
          [58, 21, -8, 38],
          [94, 4, -4, 12],
        ],
        side: [
          { d: 'M-5 -3H100V-20H-5Z', fill: '#efe0a8' },
          {
            d: 'M-5 -3H100M8 -3V6M20 -3L26 30M34 -3L36 30M48 -3L46 30M58 -3L64 30M72 -3V30M84 -3V20',
            line: '#46351a',
            width: 1.2,
          },
        ],
        top: [
          hex(8, 0, 9, 9),
          hex(27, 0, 11, 10),
          hex(47, 0, 11, 11),
          hex(67, 0, 11, 10),
          hex(85, 0, 9, 7),
          {
            d: 'M8 9L12 40M20 10L26 40M37 11V40M57 11V40M77 10L74 40M8 -9L12 -40M20 -10L26 -40M37 -11V-40M57 -11V-40M77 -10L74 -40',
            line: '#46351a',
            width: 1.2,
          },
        ],
        bottom: [{ d: 'M-5 0H100M20 -40V40M39 -40V40M58 -40V40', line: '#b39a57', width: 1.2 }],
      },
      {
        id: 'head',
        fill: '#7d7a45',
        belly: '#efe0a8',
        secs: [
          [-30, 2, -4, 5],
          [-20, 7, -6, 8],
          [0, 4, -4, 6],
        ],
        side: [
          { d: 'M-35 -2L-22 -3H5V-20H-35Z', fill: '#efe0a8' },
          { d: circle(-21, 2, 2.7), fill: INK },
          { d: circle(-21.8, 2.9, 0.8), fill: '#fff' },
          { d: 'M-30 -2L-21 -3', line: INK, width: 0.9 },
        ],
        top: [{ d: 'M-26 0H-4M-22 -4L-12 -5M-22 4L-12 5M-17 -9V9M-9 -9V9', line: '#4a4826', width: 1 }],
      },
    ],
    fins: [
      {
        id: 'arm',
        body: 0,
        face: 'side',
        a: [21, -4],
        b: [36, -4],
        out: [-0.1, -0.15, 1],
        pair: true,
        fill: '#7d7a45',
        line: '#d9cc8c',
        pts: [
          [0, 0],
          [-0.55, 16],
          [-0.4, 32],
          [0.5, 50],
          [1.5, 60],
          [1.9, 57],
          [1.5, 38],
          [1.15, 18],
          [1, 0],
        ],
        art: [spots(16, 0, 18, 8, 46, '#4a4826', 1.8)],
      },
      {
        id: 'leg',
        body: 0,
        face: 'side',
        a: [66, -4],
        b: [80, -4],
        out: [0.6, -0.15, 1],
        pair: true,
        fill: '#7d7a45',
        line: '#d9cc8c',
        pts: [
          [0, 0],
          [-0.1, 14],
          [0.3, 25],
          [1, 28],
          [1.35, 18],
          [1, 0],
        ],
        art: [spots(8, 2, 13, 5, 22, '#4a4826', 1.6)],
      },
    ],
  },
  {
    id: 'shore-crab',
    bodies: [
      {
        id: 'body',
        fill: '#55703a',
        belly: '#e9dfae',
        ends: ['#465c2f', '#55703a'],
        secs: [
          [0, 3, -4, 20],
          [12, 11, -8, 30],
          [36, 10, -7, 25],
          [48, 3, -4, 14],
        ],
        side: [
          { d: 'M-5 -3H60V-20H-5Z', fill: '#e9dfae' },
          { d: 'M1 3L3 7L5 4L7 9L9 6L11 11', line: '#2d3d1b', width: 1.2 },
        ],
        top: [
          spots(46, 1, 46, -26, 26, '#33471f'),
          spots(30, 3, 45, -24, 24, '#a9b975', 0.8),
          {
            d: 'M14 -11Q22 -5 20 0Q22 5 14 11M24 -14Q32 -8 40 -10M24 14Q32 8 40 10',
            line: '#33471f',
            width: 1.2,
          },
        ],
        bottom: [
          { d: 'M16 0L46 -7V7ZM12 -30V30M22 -30V-7M22 30V7M32 -30V-10M32 30V10', line: '#a5985a', width: 1 },
        ],
      },
    ],
    fins: [
      {
        id: 'claw',
        body: 0,
        face: 'side',
        a: [2, -1],
        b: [11, -1],
        out: [-0.8, 0, 1],
        pair: true,
        fill: '#5f7a3e',
        line: '#33471f',
        pts: [
          [0, 0],
          [-0.1, 12],
          [-0.8, 20],
          [-1.1, 30],
          [-0.7, 40],
          [0.1, 50],
          [0.05, 38],
          [0.3, 34],
          [0.75, 38],
          [0.65, 48],
          [1.3, 38],
          [1.4, 26],
          [1, 14],
          [1, 0],
        ],
        art: [spots(9, -2, 10, 6, 32, '#33471f')],
      },
      {
        id: 'leg',
        body: 0,
        face: 'side',
        a: [13, -2],
        b: [35, -2],
        out: [0.2, -0.35, 1],
        pair: true,
        fill: '#5f7a3e',
        line: '#33471f',
        pts: [
          [0, 0],
          [-0.12, 20],
          [-0.3, 38],
          [-0.03, 24],
          [0.12, 9],
          [0.27, 9],
          [0.27, 26],
          [0.2, 46],
          [0.41, 27],
          [0.44, 9],
          [0.58, 9],
          [0.7, 26],
          [0.76, 46],
          [0.88, 27],
          [0.75, 9],
          [0.86, 8],
          [1.12, 22],
          [1.4, 38],
          [1.28, 20],
          [1, 0],
        ],
      },
      {
        id: 'eye',
        body: 0,
        face: 'top',
        a: [3, 7],
        b: [8, 7],
        out: [-0.3, 1, 0.1],
        pair: true,
        fill: '#c9b75c',
        pts: [
          [0.1, 0],
          [0.2, 6],
          [-0.2, 8],
          [-0.1, 12],
          [0.5, 13.5],
          [1.1, 12],
          [1.2, 8],
          [0.8, 6],
          [0.9, 0],
        ],
        art: [{ d: circle(2.5, 10, 2), fill: '#000' }],
      },
    ],
  },
];
