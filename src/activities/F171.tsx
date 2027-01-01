import { useState } from 'react';
import { z } from 'zod';
import { creature, site as siteOf } from '../content';
import { Button, Printable, useMade, type ActivityProps, type Text } from './kit';
import {
  PicturePicker,
  TextBox,
  clean,
  fill,
  swap,
  uid,
  usePictures,
  words,
  type Picture,
  type Ui,
} from './D-shared';

interface Data {
  ui: Ui;
  phrases: Text[];
}
const Shape = z.object({
  title: z.string().max(40),
  items: z
    .array(
      z.object({
        id: z.string().max(12),
        ref: z.string().max(80),
        name: z.string().max(40),
        text: z.string().max(160),
      }),
    )
    .max(12),
});
type Museum = z.infer<typeof Shape>;
const EMPTY: Museum = { title: '', items: [] };
const WOOD = ['#7a5230', '#2f3a40', '#b08a3a', '#5b2f22'];

export default function F171({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [made, save] = useMade('F171', Shape, EMPTY);
  const list = usePictures();
  const [on, setOn] = useState<string | null>(null);
  const [pick, setPick] = useState<string | null>(null);
  if (!list) return null;
  const at = made.items.findIndex((i) => i.id === on);
  const item = made.items[at];
  const find = (ref: string) => list.find((p) => p.key === ref);
  const set = (x: Partial<Museum['items'][number]>) =>
    save({ ...made, items: made.items.map((i) => (i.id === on ? { ...i, ...x } : i)) });
  const title = made.title.trim() || w('untitled');
  const id = item && (item.ref.startsWith('c:') ? item.ref.slice(2) : find(item.ref)?.photo?.creature);
  const place = item && find(item.ref)?.photo?.site;
  return (
    <div>
      <p className="note">{w('stay')}</p>
      <TextBox label={w('title')} value={made.title} max={40} set={(v) => save({ ...made, title: v })} />
      <section
        aria-label={w('wall', { title, n: made.items.length })}
        style={{
          background:
            'radial-gradient(ellipse 34% 60% at 20% 0,#fff8,transparent),radial-gradient(ellipse 34% 60% at 52% 0,#fff8,transparent),radial-gradient(ellipse 34% 60% at 84% 0,#fff8,transparent),linear-gradient(#2c6b7c 0 88%,#0c2b38 88% 89%,#8a6238 89%)',
          borderRadius: 16,
          padding: '1.2rem 1rem 3.4rem',
          marginTop: 12,
        }}
      >
        <h3
          style={{
            margin: '0 auto 1.2rem',
            width: 'fit-content',
            background: '#fbf6ea',
            padding: '0.3rem 1.2rem',
            borderRadius: 4,
            overflowWrap: 'anywhere',
            boxShadow: '0 3px 0 #0004',
          }}
        >
          {title}
        </h3>
        {made.items.length === 0 && (
          <p style={{ color: '#fff', textAlign: 'center', margin: '2rem auto' }}>{w('empty')}</p>
        )}
        <ul
          style={{
            listStyle: 'none',
            padding: 0,
            margin: 0,
            display: 'flex',
            flexWrap: 'wrap',
            gap: '1.6rem',
            justifyContent: 'center',
            alignItems: 'flex-start',
          }}
        >
          {made.items.map((i, n) => (
            <li key={i.id} style={{ flex: '0 1 200px' }}>
              <button
                type="button"
                aria-pressed={on === i.id}
                aria-label={w('edit', { n: n + 1, name: i.name })}
                onClick={() => setOn(on === i.id ? null : i.id)}
                style={{
                  display: 'block',
                  width: '100%',
                  padding: 0,
                  background: 'none',
                  border: 0,
                  cursor: 'pointer',
                  outline: on === i.id ? '4px solid #f2b632' : undefined,
                  outlineOffset: 6,
                }}
              >
                <Framed pic={find(i.ref)} gone={w('gone')} colour={WOOD[n % 4]} />
              </button>
              <Label name={i.name} text={i.text} />
            </li>
          ))}
        </ul>
      </section>
      {item ? (
        <section className="entry">
          <h3>{w('edit', { n: at + 1, name: item.name })}</h3>
          <TextBox label={w('name')} value={item.name} max={40} set={(name) => set({ name })} />
          <TextBox label={w('text')} value={item.text} max={160} long set={(text) => set({ text })} />
          <fieldset className="choice">
            <legend>{w('phrases')}</legend>
            <div>
              {[
                ...d.phrases.map((x) => fill(x)),
                ...(id && creature(id) ? [fill(creature(id).size.text)] : []),
                ...(place && siteOf(place) ? [`${siteOf(place).name}, ${siteOf(place).place}.`] : []),
              ].map((x) => (
                <button key={x} type="button" onClick={() => set({ text: clean(x, 160) })}>
                  {x}
                </button>
              ))}
            </div>
          </fieldset>
          <div className="row wrap">
            <Button
              disabled={at === 0}
              onClick={() => save({ ...made, items: swap(made.items, at, at - 1) })}
            >
              {w('earlier')}
            </Button>
            <Button
              disabled={at === made.items.length - 1}
              onClick={() => save({ ...made, items: swap(made.items, at, at + 1) })}
            >
              {w('later')}
            </Button>
            <Button
              kind="quiet"
              icon="bin"
              onClick={() => {
                save({ ...made, items: made.items.filter((i) => i.id !== on) });
                setOn(null);
              }}
            >
              {w('off')}
            </Button>
          </div>
        </section>
      ) : (
        made.items.length > 0 && <p>{w('choose')}</p>
      )}
      <PicturePicker label={w('pick')} list={list} value={pick} set={setPick} />
      <Button
        kind="main"
        disabled={!pick || made.items.length >= 12}
        onClick={() => {
          const p = find(pick ?? '');
          if (!p) return;
          const it = { id: uid(), ref: p.key, name: clean(p.name, 40), text: '' };
          save({ ...made, items: [...made.items, it] });
          setOn(it.id);
          finish();
        }}
      >
        {w('hang')}
      </Button>
      {made.items.length >= 12 && <p>{w('full')}</p>}
      <p>{w('tip')}</p>
      {made.items.length > 0 && (
        <Printable name={title}>
          <h2 style={{ textAlign: 'center', overflowWrap: 'anywhere', margin: '0 0 6mm' }}>{title}</h2>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6mm' }}>
            {made.items.map((i, n) => (
              <figure
                key={i.id}
                className={n && n % 4 === 0 ? 'break' : ''}
                style={{ margin: 0, breakInside: 'avoid', textAlign: 'center' }}
              >
                <Framed pic={find(i.ref)} gone={w('gone')} colour={WOOD[n % 4]} />
                <figcaption>
                  <Label name={i.name} text={i.text} />
                </figcaption>
              </figure>
            ))}
          </div>
          <p style={{ textAlign: 'center' }}>{w('by')}</p>
        </Printable>
      )}
    </div>
  );
}
const Framed = ({ pic, gone, colour }: { pic?: Picture; gone: string; colour: string }) => (
  <span
    style={{
      display: 'grid',
      placeItems: 'center',
      border: `11px solid ${colour}`,
      background: '#fff',
      padding: 9,
      boxShadow: '0 6px 14px #0006, inset 0 0 0 1px #0005',
    }}
  >
    {pic ? (
      <img
        src={pic.src}
        alt={pic.name}
        style={{
          width: '100%',
          aspectRatio: '4 / 3',
          objectFit: pic.photo ? 'cover' : 'contain',
          background: '#d9eef4',
        }}
      />
    ) : (
      <span style={{ padding: 10, color: '#0c2b38' }}>{gone}</span>
    )}
  </span>
);
const Label = ({ name, text }: { name: string; text: string }) => (
  <div
    style={{
      background: '#fffdf6',
      border: '1px solid #b9ab86',
      color: '#0c2b38',
      padding: '0.5rem 0.7rem',
      margin: '0.8rem auto 0',
      width: '88%',
      textAlign: 'left',
      overflowWrap: 'anywhere',
      fontSize: '0.95rem',
    }}
  >
    <b>{name}</b>
    {text && <div>{text}</div>}
  </div>
);
