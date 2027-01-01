import { useState } from 'react';
import { Choice, Printable, Say, thumb, type ActivityProps, type Note, type Text } from './kit';
import { fill, words, type Ui } from './D-shared';
import { ShoreArt, Sources } from './D-art';

interface Data {
  ui: Ui;
  items: { id: string; beach: 'rocky' | 'sandy' | 'both'; art: string; name: Text }[];
  code: Note[];
  safe: Note[];
}
type Beach = 'any' | 'rocky' | 'sandy';
export default function F181({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const fits = (b: Beach) =>
    d.items.filter((i) => b === 'any' || i.beach === 'both' || i.beach === b).map((i) => i.id);
  const [beach, setBeach] = useState<Beach>('any');
  const [picked, setPicked] = useState(() => fits('any'));
  const shown = d.items.filter((i) => fits(beach).includes(i.id));
  const list = shown.filter((i) => picked.includes(i.id));
  return (
    <div>
      <Choice
        label={w('beach')}
        value={beach}
        set={(b) => {
          setBeach(b);
          setPicked(fits(b));
        }}
        options={(['any', 'rocky', 'sandy'] as const).map((v) => ({ value: v, label: w(v) }))}
      />
      <fieldset className="choice">
        <legend>
          {w('choose')} ({w('chosen', { n: list.length })})
        </legend>
        <div>
          {shown.map((i) => (
            <button
              key={i.id}
              type="button"
              aria-pressed={picked.includes(i.id)}
              onClick={() =>
                setPicked(picked.includes(i.id) ? picked.filter((x) => x !== i.id) : [...picked, i.id])
              }
            >
              {fill(i.name)}
            </button>
          ))}
        </div>
      </fieldset>
      <p>{w('tides')}</p>
      {list.length === 0 ? (
        <p>{w('none')}</p>
      ) : (
        <Printable name={w('sheet')} onPrint={finish}>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '0 2rem' }}>
            <h2 style={{ margin: 0 }}>{w('sheet')}</h2>
            <p style={{ margin: 0, alignSelf: 'end' }}>{w('when')} ____________</p>
          </div>
          <p>{w('intro')}</p>
          <ul
            style={{
              listStyle: 'none',
              padding: 0,
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill,minmax(min(46%,40mm),1fr))',
              gap: '2.5mm',
            }}
          >
            {list.map((i) => (
              <li
                key={i.id}
                style={{
                  border: '1.5px solid #66757c',
                  borderRadius: 8,
                  padding: '1.5mm',
                  textAlign: 'center',
                  breakInside: 'avoid',
                  position: 'relative',
                }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    position: 'absolute',
                    left: '1.5mm',
                    top: '1.5mm',
                    width: '6mm',
                    height: '6mm',
                    border: '2px solid #0c2b38',
                    borderRadius: 3,
                    background: '#fff',
                  }}
                />
                {i.art.startsWith('c:') ? (
                  <img
                    src={thumb(i.art.slice(2))}
                    alt=""
                    style={{ width: '78%', aspectRatio: '4 / 3', objectFit: 'contain' }}
                  />
                ) : (
                  <ShoreArt kind={i.art} />
                )}
                <div style={{ lineHeight: 1.2, fontSize: '0.95rem' }}>
                  <Say text={i.name} />
                </div>
              </li>
            ))}
          </ul>
          <p>
            <b>{w('notes')}</b>
            <span style={{ display: 'block', borderBottom: '1px solid #66757c', height: '7mm' }} />
          </p>
          <div
            className="break"
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,17rem),1fr))',
              gap: '0 2rem',
            }}
          >
            {(['code', 'safe'] as const).map((k) => (
              <section key={k}>
                <h3>{w(k)}</h3>
                <ul>
                  {d[k].map((n, i) => (
                    <li key={i} style={{ marginBottom: '1.5mm' }}>
                      <Say text={n.text} />
                    </li>
                  ))}
                </ul>
                <Sources notes={d[k]} />
              </section>
            ))}
          </div>
          <p>
            <small>{w('noName')}</small>
          </p>
        </Printable>
      )}
    </div>
  );
}
