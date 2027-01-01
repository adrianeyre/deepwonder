import { useEffect, useId, useMemo, useRef } from 'react';
import { Drawing } from './kit';
import { useStep } from './D-shared';
import { LABEL, fold, type Art, type Paper, type Placed, type V3 } from './D-paper';

/** One printed sheet of paper pieces, at true size. */
export function NetSheet({
  items,
  width,
  name,
  label,
}: {
  items: Placed[];
  width: number;
  name: (p: Placed) => string;
  label: string;
}) {
  // The page and the printed copy are both on the screen's document, so each needs its own names.
  const id = useId();
  const height = Math.ceil(Math.max(...items.map((i) => i.y + i.h))) + 1;
  const p = (pts: [number, number][]) => pts.map((v) => v.map((n) => n.toFixed(2)).join(',')).join(' ');
  return (
    <svg
      viewBox={`-0.5 0 ${width + 1} ${height}`}
      style={{ width: `${width}mm`, maxWidth: '100%', display: 'block', background: '#fff' }}
      role="img"
      aria-label={label}
    >
      {items.map(({ piece, n, x, y }) => (
        <g key={n} transform={`translate(${x - piece.box[0]} ${y + LABEL - piece.box[1]})`}>
          <text x={piece.box[0]} y={piece.box[1] - 1.6} fontSize="3.4" fontWeight="700" fill="#000">
            {name({ piece, n, x, y, w: 0, h: 0 })}
          </text>
          {piece.tabs.map((t, i) => (
            <polygon key={i} points={p(t)} fill="#fff" stroke="#000" strokeWidth="0.35" />
          ))}
          {piece.panels.map((q, i) => (
            <g key={i}>
              <clipPath id={`${id}-${n}-${i}`}>
                <polygon points={p(q.poly)} />
              </clipPath>
              <polygon
                points={p(q.poly)}
                fill={q.fill}
                stroke="#000"
                strokeWidth="0.35"
                strokeLinejoin="round"
              />
              <g clipPath={`url(#${id}-${n}-${i})`}>
                <g transform={`matrix(${q.m.map((v) => v.toFixed(5)).join(' ')})`}>
                  {q.art.map((a, k) => (
                    <path
                      key={k}
                      d={a.d}
                      fill={a.fill ?? 'none'}
                      stroke={a.line}
                      strokeWidth={a.width}
                      strokeDasharray={a.dash}
                    />
                  ))}
                </g>
              </g>
            </g>
          ))}
          {piece.folds.map(([a, b], i) => (
            <g key={i}>
              <line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#fff" strokeWidth="0.7" />
              <line
                x1={a[0]}
                y1={a[1]}
                x2={b[0]}
                y2={b[1]}
                stroke="#000"
                strokeWidth="0.35"
                strokeDasharray="2.2 1.4"
              />
            </g>
          ))}
        </g>
      ))}
    </svg>
  );
}
const paths = new Map<string, Path2D>();
const path = (d: string) => {
  let p = paths.get(d);
  if (!p) paths.set(d, (p = new Path2D(d)));
  return p;
};
/** The model being folded. The same drawings are used as on the printed sheets. */
export function FoldView({
  paper,
  amount,
  turn,
  label,
}: {
  paper: Paper;
  amount: number;
  turn: number;
  label: string;
}) {
  const now = useRef({ t: amount, a: turn });
  const tick = useStep();
  const centre = useMemo(() => {
    const p = fold(paper, 1).flatMap((s) => s.pts);
    const mid = (i: 0 | 1 | 2) => (Math.min(...p.map((v) => v[i])) + Math.max(...p.map((v) => v[i]))) / 2;
    const wide = Math.max(...p.map((v) => v[0])) - Math.min(...p.map((v) => v[0]));
    return { at: [mid(0), mid(1), 0] as V3, zoom: Math.min(3.6, 420 / Math.max(90, wide)) };
  }, [paper]);
  useEffect(() => {
    now.current.a = turn;
  }, [paper, turn]);
  const draw = (g: CanvasRenderingContext2D, s: number, W: number, H: number) => {
    const dt = tick(s);
    const n = now.current;
    n.t += (amount - n.t) * Math.min(1, dt * 5);
    n.a += (turn - n.a) * Math.min(1, dt * 5);
    const bg = g.createRadialGradient(W / 2, H * 0.4, 20, W / 2, H / 2, W * 0.62);
    bg.addColorStop(0, '#eef8fa');
    bg.addColorStop(1, '#a9d6e2');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);
    const k = centre.zoom * (0.72 + 0.28 * n.t);
    const [ca, sa] = [Math.cos(n.a), Math.sin(n.a)];
    const tilt = 0.42;
    const [ct, st] = [Math.cos(tilt), Math.sin(tilt)];
    /** From the model to the screen. The third number is the distance towards the viewer. */
    const look = (v: V3): V3 => {
      const [x, y, z] = paper.upright ? [v[1], -v[0], v[2]] : v;
      const X = x * ca + z * sa;
      const Z = -x * sa + z * ca;
      return [X * k, -(y * ct - Z * st) * k, y * st + Z * ct];
    };
    const place = (v: V3): V3 => {
      const p = look([v[0] - centre.at[0], v[1] - centre.at[1], v[2] - centre.at[2]]);
      return [p[0] + W / 2, p[1] + H / 2, p[2]];
    };
    g.fillStyle = 'rgba(12,43,56,.13)';
    g.beginPath();
    g.ellipse(W / 2, H - 42, 190, 24, 0, 0, 7);
    g.fill();
    const list = fold(paper, n.t).map((q) => {
      const pts = q.pts.map(place);
      return { q, pts, far: pts.reduce((a, b) => a + b[2], 0) / pts.length, face: look(q.out)[2] };
    });
    list.sort((a, b) => a.far - b.far);
    for (const { q, pts, face } of list) {
      g.save();
      g.beginPath();
      for (const v of pts) g.lineTo(v[0], v[1]);
      g.closePath();
      const printed = face > 0 || q.double;
      g.fillStyle = printed ? q.fill : '#fffdf6';
      g.fill();
      g.save();
      g.clip();
      if (printed) {
        const o = place(q.o);
        const [ex, ey] = [look(q.ex), look(q.ey)];
        g.transform(ex[0], ex[1], ey[0], ey[1], o[0], o[1]);
        for (const a of q.art as Art[]) {
          const d = path(a.d);
          if (a.fill) {
            g.fillStyle = a.fill;
            g.fill(d);
          }
          if (a.line) {
            g.strokeStyle = a.line;
            g.lineWidth = a.width ?? 1;
            g.stroke(d);
          }
        }
      }
      g.restore();
      const shade = 0.3 - Math.abs(face) * 0.3;
      g.fillStyle = `rgba(4,26,36,${shade})`;
      g.fill();
      g.strokeStyle = 'rgba(4,26,36,.55)';
      g.lineWidth = 1.1;
      g.lineJoin = 'round';
      g.stroke();
      g.restore();
    }
  };
  return <Drawing width={720} height={430} label={label} draw={draw} />;
}
