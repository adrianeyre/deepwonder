import { useState } from 'react';
import { z } from 'zod';
import { Button, Choice, Facts, Printable, Slider, useMade, type ActivityProps, type Text } from './kit';
import { PicturePicker, TextBox, swap, usePictures, words, type Picture, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  ideas: Text[];
}
const Panel = z.object({
  ref: z.string().max(80),
  caption: z.string().max(90),
  bubble: z.string().max(70),
  kind: z.enum(['none', 'speech', 'thought']),
  place: z.enum(['tl', 'tr', 'bl', 'br']),
  back: z.enum(['sea', 'night', 'sun', 'plain']),
  zoom: z.number().min(40).max(160),
  flip: z.boolean(),
});
type Panel = z.infer<typeof Panel>;
const Shape = z.object({ title: z.string().max(40), panels: z.array(Panel).min(2).max(6) });
const blank: Panel = {
  ref: '',
  caption: '',
  bubble: '',
  kind: 'none',
  place: 'tl',
  back: 'sea',
  zoom: 90,
  flip: false,
};
const EMPTY: z.infer<typeof Shape> = { title: '', panels: [blank, blank, blank, blank] };
const BACK = {
  sea: 'linear-gradient(#a8e4f0,#2a86ab)',
  night:
    'radial-gradient(circle at 25% 30%,#7fe0e6 0 2px,transparent 3px),radial-gradient(circle at 78% 62%,#7fe0e6 0 2px,transparent 3px),radial-gradient(circle at 60% 18%,#bff 0 1px,transparent 2px),linear-gradient(#123c5a,#030d18)',
  sun: 'repeating-conic-gradient(from 0deg at 50% 60%,#ffe08a 0 12deg,#ffcc4d 12deg 24deg)',
  plain: '#fff',
};
export default function F175({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [made, save] = useMade('F175', Shape, EMPTY);
  const [at, setAt] = useState(0);
  const list = usePictures();
  if (!list) return null;
  const n = Math.min(at, made.panels.length - 1);
  const p = made.panels[n];
  const set = (x: Partial<Panel>) =>
    save({ ...made, panels: made.panels.map((q, i) => (i === n ? { ...q, ...x } : q)) });
  const find = (ref: string) => list.find((x) => x.key === ref);
  const title = made.title.trim() || w('untitled');
  const alt = (q: Panel, i: number) =>
    w('alt', {
      n: i + 1,
      pic: find(q.ref)?.name ?? w('empty'),
      bubble: q.kind === 'none' ? '' : q.bubble,
      caption: q.caption,
    });
  const wide = made.panels.length % 2;
  const page = (edit: boolean) => (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: edit ? 10 : '4mm' }}>
      {made.panels.map((q, i) => {
        const inner = <Cell panel={q} pic={find(q.ref)} empty={edit ? w('panel', { n: i + 1 }) : ''} />;
        const style = { gridColumn: wide && i === 0 ? '1 / -1' : undefined, breakInside: 'avoid' as const };
        return edit ? (
          <button
            key={i}
            type="button"
            aria-pressed={i === n}
            aria-label={alt(q, i)}
            onClick={() => setAt(i)}
            style={{
              ...style,
              padding: 0,
              border: 0,
              background: 'none',
              cursor: 'pointer',
              outline: i === n ? '4px solid #f2b632' : undefined,
              outlineOffset: 2,
            }}
          >
            {inner}
          </button>
        ) : (
          <figure key={i} aria-label={alt(q, i)} style={{ ...style, margin: 0 }}>
            {inner}
          </figure>
        );
      })}
    </div>
  );
  return (
    <div>
      <p className="note">{w('stay')}</p>
      <TextBox label={w('title')} value={made.title} max={40} set={(v) => save({ ...made, title: v })} />
      <Choice
        label={w('panels')}
        value={String(made.panels.length)}
        set={(v) => {
          const k = Number(v);
          save({ ...made, panels: Array.from({ length: k }, (_, i) => made.panels[i] ?? blank) });
        }}
        options={['2', '3', '4', '5', '6'].map((v) => ({ value: v, label: v }))}
      />
      <p>{w('choose')}</p>
      <div className="grid">
        <div>{page(true)}</div>
        <section>
          <PicturePicker
            label={w('pic', { n: n + 1 })}
            list={list}
            value={p.ref}
            set={(ref) => set({ ref })}
          />
          <TextBox
            label={w('caption', { n: n + 1 })}
            value={p.caption}
            max={90}
            set={(caption) => set({ caption })}
          />
          <Choice
            label={w('kind')}
            value={p.kind}
            set={(kind) => set({ kind })}
            options={(['none', 'speech', 'thought'] as const).map((v) => ({ value: v, label: w(v) }))}
          />
          {p.kind !== 'none' && (
            <>
              <TextBox label={w('bubble')} value={p.bubble} max={70} set={(bubble) => set({ bubble })} />
              <Choice
                label={w('place')}
                value={p.place}
                set={(place) => set({ place })}
                options={(['tl', 'tr', 'bl', 'br'] as const).map((v) => ({ value: v, label: w(v) }))}
              />
            </>
          )}
          {!find(p.ref)?.photo && (
            <Choice
              label={w('back')}
              value={p.back}
              set={(back) => set({ back })}
              options={(['sea', 'night', 'sun', 'plain'] as const).map((v) => ({ value: v, label: w(v) }))}
            />
          )}
          <Slider
            label={w('zoom')}
            min={40}
            max={160}
            step={10}
            value={p.zoom}
            set={(zoom) => set({ zoom })}
            show={w('pct', { n: p.zoom })}
          />
          <div className="row wrap">
            <Button icon="auto" onClick={() => set({ flip: !p.flip })}>
              {w('flip')}
            </Button>
            <Button
              disabled={n === 0}
              onClick={() => (save({ ...made, panels: swap(made.panels, n, n - 1) }), setAt(n - 1))}
            >
              {w('earlier')}
            </Button>
            <Button
              disabled={n === made.panels.length - 1}
              onClick={() => (save({ ...made, panels: swap(made.panels, n, n + 1) }), setAt(n + 1))}
            >
              {w('later')}
            </Button>
            <Button kind="quiet" icon="bin" onClick={() => set(blank)}>
              {w('clear')}
            </Button>
          </div>
        </section>
      </div>
      <h3>{w('ideas')}</h3>
      <Facts notes={d.ideas.map((text) => ({ text }))} />
      <Printable name={title} onPrint={finish}>
        <h2 style={{ margin: '0 0 4mm', textAlign: 'center', overflowWrap: 'anywhere' }}>{title}</h2>
        {page(false)}
        <p style={{ textAlign: 'center', marginBottom: 0 }}>{w('by')}</p>
      </Printable>
    </div>
  );
}
function Cell({ panel: p, pic, empty }: { panel: Panel; pic?: Picture; empty: string }) {
  const low = p.place[0] === 'b';
  const right = p.place[1] === 'r';
  const words = p.bubble.trim();
  return (
    <span
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        border: '3px solid #0c2b38',
        borderRadius: 4,
        overflow: 'hidden',
        background: '#fff',
        color: '#0c2b38',
        textAlign: 'left',
      }}
    >
      <span
        style={{
          position: 'relative',
          display: 'block',
          flex: 1,
          minHeight: 'min(46mm, 30vw)',
          overflow: 'hidden',
          background: pic?.photo ? '#062a38' : BACK[p.back],
        }}
      >
        {pic ? (
          <img
            src={pic.src}
            alt=""
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: pic.photo ? 'cover' : 'contain',
              transform: `translateY(${!words || p.kind === 'none' ? 0 : low ? -10 : 12}%) scale(${(p.zoom / 100) * (p.flip ? -1 : 1)}, ${p.zoom / 100})`,
            }}
          />
        ) : (
          <span
            style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', fontWeight: 700 }}
          >
            {empty && (
              <span style={{ background: '#fbf6ea', padding: '0.2rem 0.6rem', borderRadius: 6 }}>
                {empty}
              </span>
            )}
          </span>
        )}
        {p.kind !== 'none' && words && (
          <span
            style={{
              position: 'absolute',
              [low ? 'bottom' : 'top']: 8,
              [right ? 'right' : 'left']: 8,
              maxWidth: '74%',
              filter: 'drop-shadow(0 0 0 #000)',
            }}
          >
            <span
              style={{
                display: 'block',
                background: '#fff',
                border: '2.5px solid #0c2b38',
                borderRadius: p.kind === 'thought' ? 30 : 16,
                borderStyle: 'solid',
                padding: '0.35rem 0.8rem',
                fontWeight: 700,
                fontSize: '0.95rem',
                lineHeight: 1.2,
                overflowWrap: 'anywhere',
              }}
            >
              {words}
            </span>
            <svg
              width="44"
              height="24"
              viewBox="0 0 44 24"
              aria-hidden="true"
              style={{
                position: 'absolute',
                [low ? 'bottom' : 'top']: '100%',
                [right ? 'right' : 'left']: 22,
                margin: '-3px 0',
                transform: `scale(${right ? -1 : 1}, ${low ? -1 : 1})`,
              }}
            >
              {p.kind === 'speech' ? (
                <path
                  d="M4 1L30 22L24 1"
                  fill="#fff"
                  stroke="#0c2b38"
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />
              ) : (
                <g fill="#fff" stroke="#0c2b38" strokeWidth="2.5">
                  <circle cx="14" cy="9" r="6" />
                  <circle cx="29" cy="18" r="4" />
                </g>
              )}
            </svg>
          </span>
        )}
      </span>
      {p.caption.trim() && (
        <span
          style={{
            background: '#ffe9a8',
            borderTop: '3px solid #0c2b38',
            padding: '0.3rem 0.6rem',
            fontWeight: 700,
            overflowWrap: 'anywhere',
          }}
        >
          {p.caption}
        </span>
      )}
    </span>
  );
}
