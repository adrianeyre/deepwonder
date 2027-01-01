/** Flat paper folding, worked out exactly: every fold cuts the layers along a line and turns one side over. */
export type P = [number, number];
export interface Layer {
  pts: P[];
  /** True when the coloured side of the paper faces the reader. */
  col: boolean;
}
export interface Frame {
  layers: Layer[];
  /** Folds to make next. */
  lines?: [P, P][];
  arrows?: [P, P][];
  creases?: [P, P][];
  /** Turn the paper over next. */
  turn?: boolean;
  eye?: P;
  extra?: { d: string; fill?: string; width?: number }[];
}
const side = (a: P, b: P, p: P) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
export const mirror = (a: P, b: P, p: P): P => {
  const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
  const t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy);
  return [2 * (a[0] + t * dx) - p[0], 2 * (a[1] + t * dy) - p[1]];
};
function part(pts: P[], a: P, b: P, keep: 1 | -1): P[] {
  const out: P[] = [];
  pts.forEach((p, i) => {
    const q = pts[(i + 1) % pts.length];
    const [s, t] = [side(a, b, p) * keep, side(a, b, q) * keep];
    if (s >= -1e-6) out.push(p);
    if ((s > 1e-6 && t < -1e-6) || (s < -1e-6 && t > 1e-6)) {
      const k = s / (s - t);
      out.push([p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]);
    }
  });
  return out;
}
const area = (p: P[]) =>
  Math.abs(p.reduce((n, v, i) => n + v[0] * p[(i + 1) % p.length][1] - p[(i + 1) % p.length][0] * v[1], 0)) /
  2;
/** Folds everything on the same side of the line as `from`. Layers are listed from the bottom to the top. */
export function foldOver(layers: Layer[], a: P, b: P, from: P, behind = false): Layer[] {
  const s = side(a, b, from) > 0 ? 1 : -1;
  const stay = layers.map((l) => ({ ...l, pts: part(l.pts, a, b, s === 1 ? -1 : 1) }));
  const move = layers
    .map((l) => ({ col: !l.col, pts: part(l.pts, a, b, s).map((p) => mirror(a, b, p)) }))
    .reverse();
  const real = (l: Layer) => l.pts.length > 2 && area(l.pts) > 0.5;
  return (behind ? [...move, ...stay] : [...stay, ...move]).filter(real);
}
export const turnOver = (layers: Layer[]): Layer[] =>
  layers.map((l) => ({ col: !l.col, pts: l.pts.map(([x, y]): P => [-x, y]) })).reverse();

const D = 72;
const diamond = (col: boolean): Layer[] => [
  {
    col,
    pts: [
      [-D, 0],
      [0, -D],
      [D, 0],
      [0, D],
    ],
  },
];
const across: [P, P] = [
  [-D, 0],
  [D, 0],
];
const down: [P, P] = [
  [0, -D],
  [0, D],
];

function whale(): Frame[] {
  const s0 = diamond(false);
  const t = Math.tan(Math.PI / 8);
  const L: P = [-D, 0];
  const up: P = [D, -2 * D * t];
  const low: P = [D, 2 * D * t];
  const s1 = foldOver(foldOver(s0, L, up, [0, -D]), L, low, [0, D]);
  const x = (D + mirror(L, up, [0, -D])[0]) / 2;
  const s2 = foldOver(s1, [x, -9], [x, 9], [D, 0]);
  const s3 = foldOver(s2, L, [D, 0], [0, 40], true);
  const [p, q]: [P, P] = [
    [-40, 0],
    [-51.9, -8.3],
  ];
  const s4 = foldOver(s3, p, q, [-D, 0]);
  const eye: P = [34, -13];
  return [
    {
      layers: s0,
      lines: [across],
      arrows: [
        [
          [6, -52],
          [6, 52],
        ],
      ],
    },
    {
      layers: s0,
      creases: [across],
      lines: [
        [L, [29, -t * (D + 29) + 0]],
        [L, [29, t * (D + 29)]],
      ],
      arrows: [
        [
          [2, -58],
          [18, -8],
        ],
        [
          [2, 58],
          [18, 8],
        ],
      ],
    },
    {
      layers: s1,
      lines: [
        [
          [x, -21],
          [x, 21],
        ],
      ],
      arrows: [
        [
          [68, -4],
          [35, -4],
        ],
      ],
    },
    {
      layers: s2,
      lines: [[L, [x, 0]]],
      arrows: [
        [
          [10, 26],
          [10, -24],
        ],
      ],
    },
    {
      layers: s3,
      lines: [[p, q]],
      arrows: [
        [
          [-62, 2],
          [-50, -34],
        ],
      ],
    },
    { layers: s4, eye, extra: [{ d: 'M48 -5Q43 -3 38 -6', width: 1.8 }] },
  ];
}
function penguin(): Frame[] {
  const s0 = diamond(true);
  const T: P = [0, -D];
  const a = (25 * Math.PI) / 180;
  const at = (x: number): P => [x, -D + Math.abs(x) / Math.tan(a)];
  const white = turnOver(s0);
  const s1 = foldOver(foldOver(white, T, at(30), [D, 0]), T, at(-30), [-D, 0]);
  const s2 = turnOver(s1);
  const wide = Math.max(...s2.flatMap((l) => l.pts.map((p) => p[0])));
  const k = wide * 0.62;
  const s3 = foldOver(foldOver(s2, [k, -D], [k * 0.92, D], [D, 0]), [-k, -D], [-k * 0.92, D], [-D, 0]);
  const s4 = foldOver(s3, [-D, 44], [D, 44], [0, D]);
  const s5 = foldOver(s4, [0, -D], [0, D], [40, 0], true);
  const [h0, h1]: [P, P] = [
    [0, -38],
    [-12.8, -53.2],
  ];
  const s6 = foldOver(s5, h0, h1, T);
  return [
    {
      layers: s0,
      lines: [down],
      arrows: [
        [
          [-50, -6],
          [50, -6],
        ],
      ],
      turn: true,
    },
    {
      layers: white,
      creases: [down],
      lines: [
        [T, at(38)],
        [T, at(-38)],
      ],
      arrows: [
        [
          [56, -8],
          [14, 8],
        ],
        [
          [-56, -8],
          [-14, 8],
        ],
      ],
    },
    { layers: s1, turn: true },
    {
      layers: s2,
      lines: [
        [
          [k, 0],
          [k * 0.94, 40],
        ],
        [
          [-k, 0],
          [-k * 0.94, 40],
        ],
      ],
      arrows: [
        [
          [wide, 6],
          [9, 18],
        ],
        [
          [-wide, 6],
          [-9, 18],
        ],
      ],
    },
    {
      layers: s3,
      lines: [
        [
          [-26, 44],
          [26, 44],
        ],
      ],
      arrows: [
        [
          [0, 68],
          [0, 26],
        ],
      ],
    },
    {
      layers: s4,
      lines: [
        [
          [0, -D],
          [0, 44],
        ],
      ],
      arrows: [
        [
          [16, 10],
          [-22, 10],
        ],
      ],
    },
    {
      layers: s5,
      lines: [
        [
          [0, -38],
          [-10.5, -50.5],
        ],
      ],
      arrows: [
        [
          [2, -66],
          [-26, -44],
        ],
      ],
    },
    { layers: s6, eye: [-10, -45] },
  ];
}
function snapper(): Frame[] {
  const h = 62;
  const sq: Layer[] = [
    {
      col: false,
      pts: [
        [-h, -h],
        [h, -h],
        [h, h],
        [-h, h],
      ],
    },
  ];
  const corners = (l: Layer[], r: number) => {
    let out = l;
    for (const [x, y] of [
      [1, 1],
      [1, -1],
      [-1, 1],
      [-1, -1],
    ])
      out = foldOver(out, [x * r, 0], [0, y * r], [x * r, y * r]);
    return out;
  };
  const big: [P, P][] = [
    [
      [h, 0],
      [0, h],
    ],
    [
      [0, h],
      [-h, 0],
    ],
    [
      [-h, 0],
      [0, -h],
    ],
    [
      [0, -h],
      [h, 0],
    ],
  ];
  const s1 = corners(sq, h);
  const s2 = turnOver(s1);
  // The small square now stands on one corner. It is drawn turned, so that its sides are level.
  const c = Math.SQRT1_2;
  const spin = (l: Layer[]) =>
    l.map((q) => ({ ...q, pts: q.pts.map(([x, y]): P => [(x - y) * c, (x + y) * c]) }));
  const r = h * c;
  const s3 = spin(s2);
  const s4 = corners(s3, r);
  const small: [P, P][] = [
    [
      [r, 0],
      [0, r],
    ],
    [
      [0, r],
      [-r, 0],
    ],
    [
      [-r, 0],
      [0, -r],
    ],
    [
      [0, -r],
      [r, 0],
    ],
  ];
  const arrowsTo = (v: number): [P, P][] => [
    [
      [v, v],
      [6, 6],
    ],
    [
      [-v, v],
      [-6, 6],
    ],
    [
      [-v, -v],
      [-6, -6],
    ],
    [
      [v, -v],
      [6, -6],
    ],
  ];
  const s5 = spin(s4);
  const half = foldOver(s5, [-60, 0], [60, 0], [0, 40], true);
  return [
    {
      layers: sq,
      lines: [
        [
          [-h, -h],
          [h, h],
        ],
        [
          [h, -h],
          [-h, h],
        ],
      ],
    },
    {
      layers: sq,
      creases: [
        [
          [-h, -h],
          [h, h],
        ],
        [
          [h, -h],
          [-h, h],
        ],
      ],
      lines: big,
      arrows: arrowsTo(h - 4),
    },
    { layers: s1, turn: true },
    { layers: s3, lines: small, arrows: arrowsTo(r - 3) },
    {
      layers: s5,
      lines: [
        [
          [-r * c, 0],
          [r * c, 0],
        ],
        [
          [0, -r * c],
          [0, r * c],
        ],
      ],
    },
    {
      layers: half,
      arrows: [
        [
          [-46, 24],
          [-22, 4],
        ],
        [
          [46, 24],
          [22, 4],
        ],
      ],
    },
    {
      layers: [],
      extra: [
        { d: 'M-58 2L-30 -46L0 -26L30 -46L58 2L0 -10Z', fill: 'c' },
        { d: 'M-58 2L-30 44L0 28L30 44L58 2L0 14Z', fill: 'c' },
        { d: 'M-58 2L0 -10L58 2L0 14Z', fill: '#b63d20' },
        {
          d: 'M-40 -1l5 8l5 -10l5 9l5 -11l5 10l5 -12l5 10l5 -11l5 12l5 -10l5 11l5 -9l5 10l5 -8',
          fill: '#fff',
        },
        { d: 'M0 -26V-10M0 28V14' },
        { d: 'M-33 -24a7 7 0 1 0 14 0a7 7 0 1 0 -14 0M19 -24a7 7 0 1 0 14 0a7 7 0 1 0 -14 0', fill: '#fff' },
        { d: 'M-29 -23a3 3 0 1 0 6 0a3 3 0 1 0 -6 0M23 -23a3 3 0 1 0 6 0a3 3 0 1 0 -6 0', fill: '#062a38' },
      ],
    },
  ];
}
function boat(): Frame[] {
  const sheet: Layer[] = [
    {
      col: false,
      pts: [
        [-48, -66],
        [48, -66],
        [48, 66],
        [-48, 66],
      ],
    },
  ];
  // The folded sheet is drawn from the middle, with its fold at the top.
  const s1 = foldOver(sheet, [-60, 0], [60, 0], [0, -60]).map((l) => ({
    ...l,
    col: true,
    pts: l.pts.map(([x, y]): P => [x, y - 36]),
  }));
  const s2 = foldOver(foldOver(s1, [0, -36], [48, 12], [48, -36]), [0, -36], [-48, 12], [-48, -36]);
  const hat: Layer[] = [
    {
      col: true,
      pts: [
        [-48, 12],
        [0, -36],
        [48, 12],
      ],
    },
    {
      col: false,
      pts: [
        [-48, 12],
        [48, 12],
        [48, -6],
        [-48, -6],
      ],
    },
  ];
  const dia = (r: number): Layer[] => [
    {
      col: true,
      pts: [
        [-r, 0],
        [0, -r],
        [r, 0],
        [0, r],
      ],
    },
  ];
  const tri: Layer[] = [
    {
      col: true,
      pts: [
        [-46, 0],
        [0, -46],
        [46, 0],
      ],
    },
    {
      col: false,
      pts: [
        [-46, 0],
        [0, -46],
        [46, 0],
      ],
    },
  ];
  return [
    {
      layers: sheet,
      lines: [
        [
          [-48, 0],
          [48, 0],
        ],
      ],
      arrows: [
        [
          [20, -56],
          [20, 54],
        ],
      ],
    },
    {
      layers: s1,
      creases: [
        [
          [0, -36],
          [0, 30],
        ],
      ],
      lines: [
        [
          [0, -36],
          [48, 12],
        ],
        [
          [0, -36],
          [-48, 12],
        ],
      ],
      arrows: [
        [
          [44, -32],
          [6, 8],
        ],
        [
          [-44, -32],
          [-6, 8],
        ],
      ],
    },
    {
      layers: s2,
      lines: [
        [
          [-48, 12],
          [48, 12],
        ],
      ],
      arrows: [
        [
          [26, 28],
          [26, -8],
        ],
      ],
    },
    {
      layers: hat,
      arrows: [
        [
          [-62, 14],
          [-30, 24],
        ],
        [
          [62, 14],
          [30, 24],
        ],
      ],
    },
    {
      layers: dia(46),
      lines: [
        [
          [-46, 0],
          [46, 0],
        ],
      ],
      arrows: [
        [
          [0, 40],
          [0, -32],
        ],
      ],
      extra: [{ d: 'M0 46V0' }],
    },
    {
      layers: tri,
      arrows: [
        [
          [-58, 2],
          [-26, 16],
        ],
        [
          [58, 2],
          [26, 16],
        ],
      ],
    },
    {
      layers: [],
      extra: [
        { d: 'M-22 8L0 -44L22 8Z', fill: 'c' },
        { d: 'M0 -44V8' },
        { d: 'M-70 -14L-22 8H22L70 -14L40 30H-40Z', fill: 'c' },
        { d: 'M-70 -14L0 14L70 -14M0 14V30' },
        { d: 'M-84 36q10 -8 20 0t20 0t20 0t20 0t20 0t20 0t20 0t20 0', width: 2.4 },
      ],
    },
  ];
}
function popup(): Frame[] {
  const card: P[] = [
    [-60, -44],
    [60, -44],
    [60, 44],
    [-60, 44],
  ];
  return [
    {
      layers: [{ col: true, pts: card }],
      lines: [
        [
          [-60, 0],
          [60, 0],
        ],
      ],
      arrows: [
        [
          [30, 38],
          [30, -36],
        ],
      ],
    },
    {
      layers: [
        {
          col: false,
          pts: [
            [-60, -22],
            [60, -22],
            [60, 22],
            [-60, 22],
          ],
        },
      ],
      extra: [
        { d: 'M-16 22V-4M16 22V-4', width: 4 },
        { d: 'M-60 22H60', width: 4 },
      ],
    },
    {
      layers: [],
      extra: [
        { d: 'M-60 4L-40 -48H40L60 4Z', fill: '#fff' },
        { d: 'M-60 4H60L74 46H-74Z', fill: '#fff' },
        { d: 'M-15 -20H15L17 10L19 24H-19L-17 10Z', fill: '#d9eef4' },
        { d: 'M-17 10H17' },
      ],
    },
    {
      layers: [
        {
          col: true,
          pts: [
            [-60, -22],
            [60, -22],
            [60, 22],
            [-60, 22],
          ],
        },
      ],
      extra: [{ d: 'M-60 22H60', width: 4 }],
    },
    {
      layers: [],
      extra: [
        { d: 'M-60 4L-40 -48H40L60 4Z', fill: '#8ed3e6' },
        { d: 'M-60 4H60L74 46H-74Z', fill: '#e9d5a0' },
        { d: 'M-15 -20H15L17 10L19 24H-19L-17 10Z', fill: '#8ed3e6' },
        { d: 'M-17 10H17M-46 -12q6 -6 12 0t12 0' },
      ],
    },
    {
      layers: [],
      extra: [
        { d: 'M-60 4L-40 -48H40L60 4Z', fill: '#8ed3e6' },
        { d: 'M-60 4H60L74 46H-74Z', fill: '#e9d5a0' },
        { d: 'M-34 6Q-16 -28 16 -10L36 -26V26L16 12Q-14 28 -34 6Z', fill: 'c' },
        { d: 'M-21 1a3 3 0 1 0 6 0a3 3 0 1 0 -6 0', fill: '#062a38' },
      ],
    },
  ];
}
export const FOLDS: Record<string, () => Frame[]> = { whale, penguin, snapper, boat, popup };
