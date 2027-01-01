import { useMemo, useRef, useState } from 'react';
import { z } from 'zod';
import { play } from '../audio/sound';
import { creature, site as siteOf } from '../content';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  Good,
  Icon,
  Printable,
  Say,
  Slider,
  Toggle,
  thumb,
  useMade,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { ARROWS, KeyArea, Pad, TextBox, Tiles, fill, tag, useImages, words, type Ui } from './D-shared';

interface Subject {
  id: string;
  parts: {
    id: string;
    name: Text;
    at: [number, number];
    /** Other right places, such as the claw on the other side. */
    also?: [number, number][];
    hint: Text;
  }[];
}
interface Data {
  ui: Ui;
  subjects: Subject[];
  facts: Note[];
}
const W = 720;
const H = 540;
const COLOURS = ['#4a4f55', '#2467a8', '#7a4a22', '#2c7a43', '#cf6a16'];
/** A line is its colour, its width and then pairs of whole numbers. */
const Line = z
  .array(
    // A line drawn past the edge is brought back to it. Refusing it would lose every sketch in the save.
    z.number().transform((v) => Math.round(Math.max(0, Math.min(W, v)))),
  )
  .min(4)
  .max(1202);
const Sketch = z.object({
  lines: z.array(Line).max(160),
  labels: z.record(z.string().max(20), z.tuple([z.number(), z.number()])),
  notes: z.string().max(120).default(''),
});
type Sketch = z.infer<typeof Sketch>;
const Shape = z.record(z.string().max(60), Sketch);
const EMPTY: Record<string, Sketch> = {};
const NONE: Sketch = { lines: [], labels: {}, notes: '' };

/** A line that runs off the paper stops at its edge. */
const onPage = (x: number, y: number): [number, number] => [
  Math.round(Math.max(0, Math.min(W, x))),
  Math.round(Math.max(0, Math.min(H, y))),
];
function paint(g: CanvasRenderingContext2D, lines: number[][]) {
  g.lineCap = g.lineJoin = 'round';
  for (const l of lines) {
    g.strokeStyle = COLOURS[l[0]] ?? COLOURS[0];
    g.lineWidth = l[1];
    g.beginPath();
    g.moveTo(l[2], l[3]);
    if (l.length === 4) g.lineTo(l[2] + 0.1, l[3]);
    for (let i = 4; i + 1 < l.length; i += 2) {
      const mx = (l[i - 2] + l[i]) / 2;
      const my = (l[i - 1] + l[i + 1]) / 2;
      g.quadraticCurveTo(l[i - 2], l[i - 1], mx, my);
    }
    g.lineTo(l[l.length - 2], l[l.length - 1]);
    g.stroke();
  }
}
function paper(g: CanvasRenderingContext2D) {
  g.fillStyle = '#fffdf5';
  g.fillRect(0, 0, W, H);
  g.fillStyle = 'rgba(60,110,130,.13)';
  for (let x = 24; x < W; x += 24) for (let y = 24; y < H; y += 24) g.fillRect(x, y, 2, 2);
}
/** Labels sit at the edge of the page, with a line to the part, as in a naturalist's notebook. */
function labels(g: CanvasRenderingContext2D, sub: Subject, at: Sketch['labels']) {
  for (const p of sub.parts) {
    const q = at[p.id];
    if (!q) continue;
    const [x, y] = [q[0] * W, q[1] * H];
    const up = q[1] < 0.5;
    const lx = Math.max(80, Math.min(W - 90, x + (q[0] < 0.5 ? -26 : 26)));
    const ly = Math.max(20, Math.min(H - 20, up ? y - 74 : y + 74));
    g.strokeStyle = '#062a38';
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(lx, ly);
    g.stroke();
    g.fillStyle = '#062a38';
    g.beginPath();
    g.arc(x, y, 5, 0, 7);
    g.fill();
    tag(g, fill(p.name), lx, ly, 17);
  }
}

export default function F82({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [made, save] = useMade('F82', Shape, EMPTY);
  const [id, setId] = useState(d.subjects[0].id);
  const sub = d.subjects.find((x) => x.id === id)!;
  const mine = made[id] ?? NONE;
  const put = (x: Partial<Sketch>) => save({ ...made, [id]: { ...mine, ...x } });
  const [mode, setMode] = useState<'draw' | 'label'>('draw');
  const [guide, setGuide] = useState(true);
  const [col, setCol] = useState(0);
  const [wide, setWide] = useState(4);
  const [pen, setPen] = useState<[number, number]>([360, 270]);
  const [down, setDown] = useState(false);
  const [part, setPart] = useState(sub.parts[0].id);
  const [msg, setMsg] = useState<{ text: string; good: boolean } | null>(null);
  const live = useRef<number[] | null>(null);
  const [keyLine, setKeyLine] = useState<number[] | null>(null);
  const image = useImages([thumb(id)]);
  const full = mine.lines.length >= 160;
  const cur = sub.parts.find((x) => x.id === part) ?? sub.parts[0];
  const all = sub.parts.every((x) => mine.labels[x.id]);
  const name = creature(id).name;
  const add = (l: number[]) => {
    if (!full) put({ lines: [...mine.lines, l] });
  };
  const lift = () => {
    if (keyLine) add(keyLine);
    setKeyLine(null);
    setDown(false);
  };
  const move = (dx: number, dy: number, big = false) => {
    const k = big ? 24 : 8;
    const to: [number, number] = [
      Math.max(4, Math.min(W - 4, pen[0] + dx * k)),
      Math.max(4, Math.min(H - 4, pen[1] + dy * k)),
    ];
    setPen(to);
    if (down && mode === 'draw' && keyLine) {
      if (keyLine.length > 1190) lift();
      else setKeyLine([...keyLine, ...to]);
    }
  };
  const press = () => {
    if (mode === 'label') return place();
    if (down) return lift();
    if (full) return;
    setDown(true);
    setKeyLine([col, wide, ...pen]);
  };
  const place = () => {
    const [x, y] = [pen[0] / W, pen[1] / H];
    const near = ([px, py]: [number, number]) => Math.hypot(x - px, (y - py) * 0.75) <= 0.105;
    if (![cur.at, ...(cur.also ?? [])].some(near)) {
      play('hint');
      setMsg({ text: w('hint', { hint: fill(cur.hint) }), good: false });
      return;
    }
    play('right');
    setMsg({ text: w('placed', { part: fill(cur.name) }), good: true });
    const next = { ...mine.labels, [cur.id]: [x, y] as [number, number] };
    put({ labels: next });
    const more = sub.parts.find((p) => !next[p.id]);
    if (more) setPart(more.id);
    else if (!all) finish();
  };
  return (
    <div>
      <Tiles
        label={w('which')}
        value={id}
        set={(v) => {
          lift();
          setId(v);
          setPart(d.subjects.find((x) => x.id === v)!.parts[0].id);
          setMsg(null);
        }}
        options={d.subjects.map((x) => ({
          value: x.id,
          label: creature(x.id).name,
          art: <img src={thumb(x.id)} alt="" width={90} height={68} />,
        }))}
      />
      <Choice
        label={w('mode')}
        value={mode}
        set={(m) => {
          lift();
          setMode(m);
        }}
        options={[
          { value: 'draw', label: w('draw') },
          { value: 'label', label: w('label') },
        ]}
      />
      <KeyArea
        label={w('keys')}
        move={move}
        onKey={(k) => !ARROWS[k] && (k === ' ' || k === 'Enter') && (press(), true)}
      >
        <Drawing
          width={W}
          height={H}
          label={w('pad', { name, x: Math.round(pen[0] / 7.2) + '%', y: Math.round(pen[1] / 5.4) + '%' })}
          onPoint={(x, y, ph) => {
            const q = onPage(x, y);
            if (mode === 'label') {
              if (ph === 'down') setPen(q);
              return;
            }
            if (ph === 'down') {
              live.current = full ? null : [col, wide, ...q];
              setPen(q);
            } else if (live.current) {
              const l = live.current;
              const far = Math.hypot(q[0] - l[l.length - 2], q[1] - l[l.length - 1]);
              if (ph === 'move' && far > 3 && l.length < 1190) l.push(...q);
              if (ph === 'up') {
                add(l);
                live.current = null;
              }
            }
          }}
          draw={(g, s) => {
            paper(g);
            const im = image(thumb(id));
            if (im && (guide || mode === 'label')) {
              g.globalAlpha = mode === 'label' ? 0.75 : 0.34;
              g.drawImage(im, 0, 0, W, H);
              g.globalAlpha = 1;
            }
            paint(g, mine.lines);
            if (live.current) paint(g, [live.current]);
            if (keyLine) paint(g, [keyLine]);
            labels(g, sub, mine.labels);
            const r = 10 + Math.sin(s * 2) * 1.5;
            for (const [lw, c] of [
              [6, '#fff'],
              [2.5, down ? '#b63d20' : '#062a38'],
            ] as const) {
              g.lineWidth = lw;
              g.strokeStyle = c;
              g.beginPath();
              g.arc(pen[0], pen[1], r, 0, 7);
              g.moveTo(pen[0] - 18, pen[1]);
              g.lineTo(pen[0] + 18, pen[1]);
              g.moveTo(pen[0], pen[1] - 18);
              g.lineTo(pen[0], pen[1] + 18);
              g.stroke();
            }
          }}
        />
      </KeyArea>
      <div className="row wrap" style={{ alignItems: 'flex-start', gap: '1rem 2rem' }}>
        <Pad move={(x, y) => move(x, y)} labels={[w('up'), w('dn'), w('left'), w('right')]} />
        <div style={{ flex: '1 1 18rem' }}>
          {mode === 'draw' ? (
            <>
              <p>{full ? w('full') : w('keys')}</p>
              <div className="row wrap">
                <Button kind={down ? 'main' : 'plain'} onClick={press}>
                  {w(down ? 'lift' : 'down')}
                </Button>
                <Button
                  icon="again"
                  disabled={!mine.lines.length}
                  onClick={() => put({ lines: mine.lines.slice(0, -1) })}
                >
                  {w('undo')}
                </Button>
                <Button
                  kind="quiet"
                  icon="bin"
                  disabled={!mine.lines.length && !Object.keys(mine.labels).length}
                  onClick={() => put({ lines: [], labels: {} })}
                >
                  {w('clear')}
                </Button>
              </div>
              <Choice
                label={w('colour')}
                value={col}
                set={setCol}
                options={COLOURS.map((_, i) => ({ value: i, label: w(`c${i}`) }))}
              />
              <Slider label={w('thick')} min={2} max={14} step={1} value={wide} set={setWide} />
              <Toggle label={w('guide')} on={guide} set={setGuide} />
            </>
          ) : (
            <>
              <Choice
                label={w('part')}
                value={cur.id}
                set={setPart}
                options={sub.parts.map((x) => ({
                  value: x.id,
                  label: `${fill(x.name)}${mine.labels[x.id] ? ' ✓' : ''}`,
                }))}
              />
              <p>{w('move')}</p>
              <Button kind="main" icon="tick" onClick={place}>
                {w('place')}
              </Button>
            </>
          )}
        </div>
      </div>
      <div aria-live="polite">
        {msg && <p className={`note ${msg.good ? 'good' : ''}`}>{msg.text}</p>}
        {all && <Good>{w('all')}</Good>}
      </div>
      <TextBox label={w('own')} value={mine.notes} max={120} set={(notes) => put({ notes })} />
      <p>
        <Icon name="book" size={18} /> {w('saved')}
      </p>
      <Printable name={w('title', { name })} onPrint={finish}>
        <h3 style={{ marginTop: 0 }}>{w('title', { name })}</h3>
        <Page sub={sub} sketch={mine} label={w('title', { name })} />
        <p>
          <i>{creature(id).species}</i>. {w('date', { site: siteOf(creature(id).site).name })}
        </p>
        <ul>
          {sub.parts
            .filter((x) => mine.labels[x.id])
            .map((x) => (
              <li key={x.id}>
                <Say text={x.name} />
              </li>
            ))}
        </ul>
        {mine.notes && (
          <p>
            <b>{w('own')}:</b> {mine.notes}
          </p>
        )}
      </Printable>
      <Facts notes={d.facts} />
    </div>
  );
}
/** The finished page as a picture, which prints everywhere. */
function Page({ sub, sketch, label }: { sub: Subject; sketch: Sketch; label: string }) {
  const src = useMemo(() => {
    const c = document.createElement('canvas');
    c.width = W * 2;
    c.height = H * 2;
    const g = c.getContext('2d');
    if (!g) return '';
    g.scale(2, 2);
    paper(g);
    paint(g, sketch.lines);
    labels(g, sub, sketch.labels);
    return c.toDataURL('image/png');
  }, [sub, sketch]);
  return src ? <img src={src} alt={label} style={{ width: '100%', border: '1px solid #ccc' }} /> : null;
}
